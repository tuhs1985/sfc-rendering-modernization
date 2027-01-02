"""Post-exit cross-check. Only native owner decisions describe submission.

Classifying a triangle says nothing about pixel survival, effects or cloaking.
"""
from collections import Counter,defaultdict

import numpy as np
from draw_visibility import model,require,PRIMARY
from review_ship_spans import geometry


def indexed(mesh,packet):
    vertices=np.column_stack((mesh['points'],np.ones(len(mesh['points']))))
    tris=np.array([[mesh['corners'][off+j][0] for j in range(3)] for _,off in mesh['polygons']])
    points,normals,_=geometry(mesh,packet)
    return vertices,tris,points,normals


def classify(mesh,mv,projection,width):
    vertices,tris,points,normals=mesh
    clip=vertices@(projection@mv).T
    require(np.isfinite(clip).all(),'Nonfinite clip space')
    x,y,z,w=clip.T
    planes=np.array([x+w,w-x,y+w,w-y,z,w-z])
    outside=np.flatnonzero(planes.max(axis=1)<0)
    if len(outside):
        mask='+'.join(('left','right','bottom','top','near','far')[i] for i in outside)
        gap=None
        if mask in ('left','right') and np.all(w>0):
            gap=round(float((np.min(np.abs(x/w))-1)*width/2),3)
        return 'outside',mask,gap
    eye=np.linalg.solve(mv,[0.,0.,0.,1.])[:3]
    front=np.einsum('ij,ij->i',normals,eye-points)>0
    whole=(planes.min(axis=0)[tris]>=0).all(axis=1)
    return ('front' if np.any(front&whole) else 'uncertain'),None,None


def crosscheck(meshes,scenes,poses,entries=None):
    """Use direct submissions plus staged owners, or only the v61 saved poses."""
    counts=defaultdict(Counter)
    exceptions=[]
    observed=0
    def inspect(f,ids,camera,identity,transform):
        nonlocal observed
        owner,revision=identity
        key=f'{owner}/{revision}'
        submitted=bool(ids.get(owner,0)&4)
        status,plane,gap='missing',None,None
        if identity in meshes and transform is not None and camera is not None and not f.faults:
            view,projection=np.array(camera[:32]).reshape(2,4,4)
            status,plane,gap=classify(meshes[identity],view@np.reshape(transform,(4,4)),
                                      projection,camera[34])
        counts[key][('submitted_' if submitted else 'omitted_')+status]+=1
        observed+=1
        if status!=('front' if submitted else 'outside') and len(exceptions)<32:
            exceptions.append(dict(frame=f.frame,identity=key,submitted=submitted,
                                   status=status,plane=plane,gap_pixels=gap))
    if entries is None:
        by_frame={p['frame']:p for p in poses}
        for f,ids,cameras in scenes:
            if f.primary and f.frame in by_frame:
                for i in by_frame[f.frame]['instances']:
                    inspect(f,ids,cameras['draw'],(i['owner_epoch'],i['revision']),i['model'])
    else:
        for f,ids,cameras,calls,roster,_ in entries:
            if not f.primary: continue
            drawn=set()
            for c in calls:
                if c.kind==PRIMARY:
                    inspect(f,ids,cameras['draw'],(c.owner,c.revision),model(c.pose))
                    drawn.add(c.owner)
            for owner,c in roster.items():
                if owner not in drawn:
                    inspect(f,ids,cameras['draw'],(owner,c.revision),model(c.pose))
    return dict(comparisons=observed,by_owner_revision=dict(counts),examples=exceptions,
                basis='draws_and_roster' if entries is not None else 'sampled_poses')

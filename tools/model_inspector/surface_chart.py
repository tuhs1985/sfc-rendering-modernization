"""Inspection-only unfolding from a selected triangle across shared geometric edges."""
from collections import defaultdict
import heapq
import numpy as np


def chart(mesh,anchor,width,height):
    positions=np.asarray(mesh['positions'],float)
    # Weld exact positions only. Separate UVs at a shared position are still adjacent.
    xyz,keys=np.unique(positions,axis=0,return_inverse=True)
    keys=keys.reshape(-1)
    triangles=keys[[c[0] for c in mesh['corners']]].reshape(-1,3)
    seed=int(anchor['face'])
    active=set(np.asarray(mesh['indices'])[::3]//3)
    if seed not in active:
        raise ValueError('Stamp outside visible materials. Shift-click to place again.')
    edges=defaultdict(list)
    for face in active:
        a,b,c=triangles[face]
        if len({a,b,c})!=3:continue
        for i,j,k in ((a,b,c),(b,c,a),(c,a,b)):
            edges[i,j].append((face,k))
    p=np.array(anchor['point'])
    right=np.array(anchor['right'])
    down=np.cross(right,anchor['normal'])
    scale=np.array([width,height])
    local=(xyz[triangles[seed]]-p)@np.array([right,down]).T
    if np.max(np.abs((xyz[triangles[seed]]-p)@anchor['normal']))>1e-4:
        raise ValueError('Model changed. Reopen the hull.')
    mapped=dict(zip(triangles[seed],local))
    visited=set()
    queue=[(0.,seed)]
    result=np.zeros((len(triangles),3,2))
    while queue:
        _,face=heapq.heappop(queue)
        if face in visited:continue
        visited.add(face)
        a,b,c=triangles[face]
        original=xyz[[a,b,c]]
        flat=np.array([mapped[i] for i in (a,b,c)])
        uv=flat/scale+.5
        if (uv.min(axis=0)>1).any() or (uv.max(axis=0)<0).any():continue
        e=np.roll(flat,-1,axis=0)-flat
        ratio=np.linalg.norm(e,axis=1)/np.maximum(1e-12,np.linalg.norm(np.roll(original,-1,axis=0)-original,axis=1))
        if ratio.min()<.55 or ratio.max()>1.65:continue
        result[face]=uv
        for i,j,k in ((a,b,c),(b,c,a),(c,a,b)):
            neighbours=edges[j,i]
            if len(neighbours)!=1 or len(edges[i,j])!=1:continue
            other,v=neighbours[0]
            if other in visited:continue
            axis=mapped[j]-mapped[i]
            length=np.linalg.norm(axis)
            if length<1e-10:continue
            axis/=length
            perp=np.array([-axis[1],axis[0]])
            if np.dot(mapped[k]-mapped[i],perp)>0:perp=-perp
            delta=xyz[v]-xyz[i]
            along=np.dot(delta,xyz[j]-xyz[i])/np.linalg.norm(xyz[j]-xyz[i])
            rise=np.sqrt(max(0,np.dot(delta,delta)-along**2))
            if rise<1e-10:continue
            mapped.setdefault(v,mapped[i]+axis*along+perp*rise)
            if np.dot(mapped[v]-mapped[i],perp)<=0:continue
            heapq.heappush(queue,(np.linalg.norm((mapped[i]+mapped[j])/scale),other))
    if not result[seed].any():raise ValueError('Degenerate stamp anchor')
    return result.reshape(-1,2)

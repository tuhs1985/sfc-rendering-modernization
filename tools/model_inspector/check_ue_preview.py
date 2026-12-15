"""Local GPU regression. Supply explicit copied FCA, Pilot pack and appearance profile."""
import argparse
import copy
import math
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image

from ue_preview import ROOT, inspect, camera, unit, render, profile

def make(m):
    pts=np.array(inspect(m,0)['points'])
    focus=(pts.max(axis=0)+pts.min(axis=0))*.5
    radius=np.linalg.norm(np.ptp(pts,axis=0))*.5
    d=np.array([math.sin(.46)*math.cos(.54),math.sin(.54),math.cos(.46)*math.cos(.54)])
    return dict(model=str(m),position=list(focus+d*radius*3.25),direction=list(-d),width=840,height=640)

def anchored(model,pack):
    req=make(model)
    data=inspect(req['model'],0)
    tri=np.array(data['points'])[[v[0] for v in data['corners']]].reshape(-1,3,3)
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    n/=np.maximum(1e-12,np.linalg.norm(n,axis=1)[:,None])
    v=unit(np.array(req['direction']))
    n[np.dot(n,v)>0]*=-1
    b=tri.mean(1)
    # Choose a visible point on the upper hull
    ray=v+np.array(camera(req['position'],v,840,640)['view'])[:2,:3].T@np.array([104.,-4.])/1094
    eye=np.array(req['position'])
    mats=np.stack([tri[:,1]-tri[:,0],tri[:,2]-tri[:,0],np.broadcast_to(-ray,b.shape)],axis=2)
    hit=np.linalg.pinv(mats)@(eye-tri[:,0])[:,:,None]
    u,w,t=hit[:,:,0].T
    i=int(np.argmin(np.where((u>=0)&(w>=0)&(u+w<=1)&(t>0)&(np.abs(np.linalg.det(mats))>1e-10),t,np.inf)))
    b[i]=eye+t[i]*ray
    right=unit(np.cross(v,[0,1,0]));right=unit(right-n[i]*np.dot(n[i],right))
    req['art']=dict(face=i,point=b[i].tolist(),right=right.tolist(),normal=n[i].tolist(),path=str(pack),id='rupture-a',turns=0,mirror=False,tier=3,scale=1)
    return req

def run(model,pack,appearance):
    request=anchored(model,pack)
    config=profile(appearance)
    output=ROOT/'artifacts/inspector/checks'
    output.mkdir(parents=True,exist_ok=True)

    def sample(name,changes=None,art=None):
        settings=copy.deepcopy(config)
        settings['values'].update(changes or {})
        req=copy.deepcopy(request)
        if art is False:
            req.pop('art')
        else:
            req['art'].update(art or {})
        with tempfile.TemporaryDirectory(dir=output) as tmp:
            image,r=render(req,settings,Path(tmp))
            if not r['ray_tracing_representation']:
                raise ValueError('Ray tracing geometry unavailable')
            image.save(output/f'gpu-{name}.png')
            return np.asarray(image,dtype=np.int16)

    def delta(name,a,b):
        d=np.abs(a-b).max(axis=2)
        count=int((d>3).sum())
        print(name,count,'pixels over 3, peak',d.max(),flush=True)
        if count==0:raise ValueError('No visible effect: '+name)

    baseline=sample('original',art=False)
    for name,changes in [('shadows',dict(light0_shadows=False,light1_shadows=False)),
                         ('emission',dict(emissive_enabled=False)),
                         ('roughness',dict(roughness_map_enabled=False,roughness=.05)),
                         ('GI',dict(gi_method='None')),('reflections',dict(reflection_method='Lumen'))]:
        delta(name,baseline,sample(name,changes,False))
    heavy=sample('heavy')
    delta('heavy',baseline,heavy)
    delta('heat',heavy,sample('cold',dict(damage_emissive_strength=0)))
    delta('mirrored rotation',heavy,sample('mirrored',art=dict(turns=1,mirror=True)))
    delta('repair',heavy,sample('light',art=dict(tier=1)))

    # Vary just one map per comparison with temporal lighting disabled.
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        import shutil
        dest=Path(tmp)
        for f in pack.parent.iterdir():
            if f.suffix in ('.png','.json'):shutil.copyfile(f,dest/f.name)
        art=dict(path=str(dest/pack.name))
        fixed=dict(gi_method='None',reflection_method='None',damage_emissive_strength=0)
        ref=sample('detail',fixed,art)
        for name,colour in [('normal-dx',(128,128,255)),('roughness',0)]:
            file=dest/('heavy-'+name+'.png')
            with Image.open(file) as im:
                flat=Image.new(im.mode,im.size,colour)
            flat.save(file)
            delta(name,ref,sample(name+'-flat',fixed,art))
            shutil.copyfile(pack.parent/file.name,file)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('model','pack','appearance'):parser.add_argument(name,type=Path)
    run(**vars(parser.parse_args()))

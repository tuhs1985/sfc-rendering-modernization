"""Offline normal-variance experiment. Never publish, save settings or create game assets."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
from PIL import Image

from assess_surface_detail import blocks, variance_mip
from qualify_ship_surfaces import ROOT, BASE, LAB

sys.path[:0]=[str(ROOT/'src/rendering/ue'),str(ROOT/'src/assets')]
from roughness_preparation import RoughnessPreparation


def base_hull():
    info=json.loads((BASE/'fca/scene.json').read_text())
    recipe=RoughnessPreparation(json.loads((BASE/'sample16.json').read_text()))
    if not recipe.enabled:
        raise ValueError('Need original roughness controls')
    matches=0
    for image in info['images'].values():
        raw=(BASE/'fca'/image['file']).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=image['sha256']:
            raise ValueError('Changed input image')
        source=SimpleNamespace(**image,bgra=raw,decoded_sha256=image['sha256'])
        header,data=recipe.derive(source)
        rough=np.frombuffer(data,'u1').reshape(image['height'],image['width'],4)[...,0].astype('f4')
        if not np.array_equal(variance_mip(rough,None),blocks(rough)):
            raise ValueError('No-normal path changed')
        if hashlib.sha256(data).hexdigest()!=header['sha256']:
            raise ValueError('Source roughness changed')
        matches+=1
    return matches


def read(path,mode):
    with Image.open(path) as img:
        if img.mode!=mode or img.size!=(1024,1024):
            raise ValueError('Expected released Progressive-01 maps')
        return np.asarray(img).copy()


def ndf(n,r,h):
    # A linear GGX distribution term at a fixed half-vector. No tone curve,
    # exposure, light, emissive or reflection change enters the comparison.
    dot=np.maximum(0,n[...,0]*h[0]+n[...,1]*h[1]+n[...,2]*h[2])
    a2=np.maximum(.08,r)**4
    return a2/(np.pi*(dot*dot*(a2-1)+1)**2)


def compare(pack,tier):
    colour=read(pack/f'{tier}-color.png','RGBA')
    emit=read(pack/f'{tier}-emissive.png','RGB')
    rough=read(pack/f'{tier}-roughness.png','L')
    detail=read(pack/f'{tier}-normal-dx.png','RGB')
    protected=[arr.copy() for arr in (colour,emit,rough,detail)]
    alpha=colour[...,3].astype('f4')/255.
    normal=detail.astype('f4')/127.5-1
    normal/=np.maximum(1e-12,np.linalg.norm(normal,axis=-1,keepdims=True))
    r=rough.astype('f4')/255.
    weight=blocks(alpha)
    mean=blocks(normal*alpha[...,None])/np.maximum(weight[...,None],1e-9)
    mean/=np.maximum(1e-12,np.linalg.norm(mean,axis=-1,keepdims=True))
    base=blocks(r)
    proposed=variance_mip(r,normal,alpha)
    # Run swatches in the fully painted interiors. At the boundary the shader
    # still needs stamp-aware filtering and an independent alpha guarantee.
    valid=weight>.99
    if not valid.any() or np.any(proposed<base-1e-6):
        raise ValueError('Roughness test invalid')
    errors=[]
    for theta in np.linspace(-.6,.6,25):
        for axis in (0,1):
            half=(np.sin(theta)*(axis==0),np.sin(theta)*(axis==1),np.cos(theta))
            target=(blocks(ndf(normal,r,half)*alpha)/np.maximum(weight,1e-9))[valid]
            errors.append([float(np.mean(np.abs(ndf(mean,x,half)[valid]-target))) for x in (base,proposed)])
    for a,b in zip((colour,emit,rough,detail),protected):
        np.testing.assert_array_equal(a,b)
    err=np.array(errors)
    return dict(opaque=int(valid.sum()), mean_added=float((proposed-base)[valid].mean()),
                changed=int(((proposed-base)[valid]>1/255).sum()), angles=len(err),
                smaller_error=int((err[:,1]<err[:,0]).sum()), mean_abs=err.mean(0).tolist(),
                max_abs=err.max(0).tolist(), preserved=['albedo_and_alpha','emissive','roughness','normals'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pack',type=Path)
    args=p.parse_args()
    report={'hull_no_normal':base_hull()}
    for name in ('light','medium','heavy'):
        report[name]=compare(args.pack,name)
    print(json.dumps(report))
    (LAB/'variance.json').write_text(json.dumps(report,indent=2))

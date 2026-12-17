"""Offline local stretch audit. Retain gallery IDs and all geometry gates."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
from score_damage_thresholds import OUT,artwork,b,ceiling


def local(xyz,uv,tile,region,atlas):
    edges=xyz[:,1:]-xyz[:,:1]
    area=np.linalg.norm(np.cross(edges[:,0],edges[:,1]),axis=1)/2
    jac=np.linalg.pinv(edges)@(uv[:,1:]-uv[:,:1])*tile
    hi,lo=np.linalg.svd(jac,compute_uv=False).T
    lo=np.maximum(lo,1e-10)
    stretch=np.maximum(hi,1/lo)
    aspect=hi/lo
    # Sample even compressed UV slivers in proportion to receiving triangle area.
    count=np.clip(np.ceil(area*4),16,8192).astype(int)
    ids=np.repeat(np.arange(len(count)),count)
    n=np.arange(len(ids))-np.repeat(np.cumsum(count)-count,count)+.5
    a=np.sqrt((n*.7548776662466927)%1)
    d=(n*.5698402909980532)%1
    coords=np.einsum('ij,ijk->ik',np.stack([1-a,a*(1-d),a*d],axis=1),uv[ids])
    art=b.rc.q.sample(atlas,coords,region)
    def mass(v):
        return np.bincount(ids,weights=v,minlength=len(count))*area/count
    return stretch,aspect,mass(art[:,0]),mass(art[:,0]*art[:,1:].max(1)**2)


def assess(stretch,aspect,area,bright):
    risk=np.maximum(stretch,aspect)
    weight=area+2*bright
    if not weight.sum():
        raise ValueError('No sampled pigment')
    weight=weight/weight.sum()
    order=np.argsort(-risk)
    tail=np.minimum(weight[order],np.maximum(0,.01-np.r_[0,weight[order].cumsum()[:-1]]))
    severity=np.clip(np.log2(np.maximum(risk,2)/2)/2,0,1)
    worst=tail@severity[order]/.01
    extent=weight@severity
    return dict(painted=area.sum(),bad_area=area[risk>2].sum()/area.sum(),
                bad_bright=bright[risk>2].sum()/max(bright.sum(),1e-12),
                tail=worst,extent=extent,penalty=30*(worst+extent))


def run(game,profile):
    atlas=artwork(game,profile)
    xyz=np.load(OUT/'geometry.npz')['xyz']
    tile=b.TILE*ceiling(np.ptp(xyz,axis=(0,1)).max())
    rows=json.loads((OUT/'fits.json').read_text())
    with (OUT/'ranking.csv').open() as stream:
        ranks=list(csv.DictReader(stream))
    output=[]
    for r in ranks:
        m=rows[int(r['index'])]
        assert r['joint']==m['pair'] and int(r['trial'])==m['trial']
        values=local(xyz[m['ids']],np.asarray(m['coords']),tile,m['region'],atlas)
        metrics=assess(*values)
        revised=round(max(0,float(r['score'])-metrics['penalty']),3)
        output.append(dict(**r,**metrics,revised=revised))
    output.sort(key=lambda r:(-r['revised'],int(r['rank'])))
    for i,r in enumerate(output,1):
        r['new_order']=i
    from gallery_damage_thresholds import gallery
    gallery(output,revised=True)
    with (OUT/'stretch.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,list(output[0]))
        writer.writeheader()
        writer.writerows(output)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for key in ['game','profile']:
        parser.add_argument('--'+key,type=Path,required=True)
    run(**vars(parser.parse_args()))

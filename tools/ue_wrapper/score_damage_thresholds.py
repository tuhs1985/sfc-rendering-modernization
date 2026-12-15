"""Rank saved FCA fits by heavy ship artwork. Offline diagnostic, no policy change."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
from damage_thresholds import OUT,b,ce,ceiling,fits


def footprint(xyz,uv,tile):
    """Union of covered source texel centres plus worst local strain per texel."""
    strain=np.full((256,256),-1.)
    edges=xyz[:,1:]-xyz[:,:1]
    diff=uv[:,1:]-uv[:,:1]
    ratios=np.linalg.svd(np.linalg.pinv(edges)@diff*tile,compute_uv=False)
    distortion=np.minimum(1,np.abs(np.log2(np.maximum(ratios,1e-12))).max(1))
    p=uv*256-.5
    low=np.maximum(0,np.ceil(p.min(1)).astype(int))
    high=np.minimum(255,np.floor(p.max(1)).astype(int))
    for f in np.flatnonzero((high>=low).all(1)&(abs(np.linalg.det(diff))>1e-16)):
        x,y=low[f]
        r,t=high[f]
        yy,xx=np.ogrid[y:t+1,x:r+1]
        a,d=np.linalg.inv(diff[f]*256)
        u=(xx-p[f,0,0])*a[0]+(yy-p[f,0,1])*d[0]
        v=(xx-p[f,0,0])*a[1]+(yy-p[f,0,1])*d[1]
        patch=strain[y:t+1,x:r+1]
        np.maximum(patch,distortion[f],out=patch,where=(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8))
    return strain


def measure(strain,alpha,bright):
    inside=strain>=0
    mass=alpha.sum()
    if mass<=0:
        raise ValueError('No artwork')
    loss=1-alpha[inside].sum()/mass
    glow=alpha*bright
    missing=1-glow[inside].sum()/glow.sum() if glow.sum()>0 else loss
    cut=0.
    perimeter=0.
    for axis in (0,1):
        a,d=np.moveaxis(alpha,axis,0),np.moveaxis(inside,axis,0)
        cut+=np.sum(np.minimum(a[:-1],a[1:])*(d[:-1]!=d[1:]))
        perimeter+=np.abs(np.diff(a,axis=0,prepend=0.,append=0.)).sum()
    cut=cut/max(perimeter,1e-12)
    distortion=(alpha*np.maximum(0,strain)).sum()/max(1e-12,alpha[inside].sum())
    score=100*max(0,1-.35*loss-.25*min(1,cut*2)-.25*missing-.15*distortion)
    return dict(score=round(score,3),lost=loss,cut=cut,bright_lost=missing,strain=distortion)


def artwork(game,profile):
    b.rc.initialize_art(profile.read_bytes(),OUT/'damage-source.json')
    return ce.artwork(game)[:,:,[2,21,22,23,24,25,26]]


def visible(rows,xyz,atlas):
    """Screen-space proxy. Ignore silhouettes, measure painted discontinuities."""
    from view_damage_thresholds import view
    size=1170
    scale=size/340
    scores=[[] for _ in rows]
    for k in range(20):
        h=1-(k+.5)/10
        angle=k*2.39996323
        radius=np.sqrt(1-h*h)
        direction=[radius*np.cos(angle),h,radius*np.sin(angle)]
        ids,w,z=view(xyz,np.zeros(3),direction,340,size)
        edges=[]
        for a in [0,1]:
            i=np.moveaxis(ids,a,0)
            y,x=np.where((i[1:]!=i[:-1])&(i[1:]>=0)&(i[:-1]>=0))
            edges.append(np.stack([y*size+x if a==0 else x*size+y,
                                   (y+1)*size+x if a==0 else x*size+y+1],1))
        positions=np.concatenate(edges)
        faces=ids.ravel()[positions]
        weights=w.reshape(-1,3)[positions]
        position=np.einsum('ijk,ijkl->ijl',weights,xyz[faces])
        close=np.linalg.norm(position[:,0]-position[:,1],axis=1)<3/scale
        faces,weights=faces[close],weights[close]
        order=np.argsort(faces.ravel())
        splits=np.split(order//2,np.cumsum(np.bincount(faces.ravel(),minlength=len(xyz)))[:-1])
        lookup=np.full(len(xyz),-1)
        for n,m in enumerate(rows):
            indices=m['ids']
            subset=np.unique(np.concatenate([splits[i] for i in indices]))
            if not len(subset):
                continue
            lookup[indices]=np.arange(len(indices))
            local=lookup[faces[subset]]
            lookup[indices]=-1
            uv=np.einsum('ijk,ijkl->ijl',weights[subset],np.asarray(m['coords'])[local])
            discontinuous=(local<0).any(1)|(np.linalg.norm(uv[:,0]-uv[:,1],axis=1)>.025)
            values=b.rc.q.sample(atlas,uv,m['region'])
            alpha=values[:,:,0]*(local>=0)
            intensity=values[:,:,1:].max(2)
            jump=abs(alpha[:,0]-alpha[:,1])*discontinuous
            cost=(jump*(.55+.45*intensity.max(1))).sum()/scale
            support=alpha.max(1).sum()
            if support>1:
                scores[n].append((cost,support,direction))
    return scores


def apply_visibility(r,views):
    if not views:
        r.update(screen_cut=None,direction=None,gate='unseen',score=0.)
        return
    strong=[v for v in views if v[1]>=max(t[1] for t in views)*.25]
    peak,_,direction=max(strong)
    # Equivalent cut length relative to the square root of the pigment area.
    fraction=peak/r['width']
    r.update(screen_cut=fraction,direction=list(map(float,direction)),
             score=round(max(0,r['score']-30*fraction/(fraction+.65)),3))


def rank(rows,xyz,atlas):
    y,x=np.mgrid[:256,:256]
    uv=(np.stack([x,y],axis=-1)+.5)/256
    stamps=[b.rc.q.sample(atlas,uv,r) for r in range(3)]
    tile=b.TILE*ceiling(np.ptp(xyz,axis=(0,1)).max())
    screens=visible(rows,xyz,atlas)
    result=[]
    for index,m in enumerate(rows):
        art=stamps[m['region']]
        fields=measure(footprint(xyz[m['ids']],np.asarray(m['coords']),tile),
                       art[:,:,0],art[:,:,1:].max(-1)**2)
        gate='fold' if m['folds'] else 'stretch' if m['stretch']>2 else 'other' if not fits(m,1,.08) else 'review'
        result.append(dict(index=index,joint=m['pair'],trial=m['trial'],**fields,
                           gate=gate,current=fits(m,.05,.08),peak=m['boundary'],stretch=m['stretch']))
        result[-1]['width']=tile*np.sqrt(art[:,:,0].sum())/256
        apply_visibility(result[-1],screens[index])
    result.sort(key=lambda r:(-r['score'],r['index']))
    for i,r in enumerate(result,1):
        r['rank']=i
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for key in ['game','profile']:
        parser.add_argument('--'+key,type=Path,required=True)
    args=parser.parse_args()
    rows=json.loads((OUT/'fits.json').read_text())
    results=rank(rows,np.load(OUT/'geometry.npz')['xyz'],artwork(args.game,args.profile))
    with (OUT/'ranking.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print(len(results))

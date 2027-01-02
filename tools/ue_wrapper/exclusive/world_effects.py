"""Diagnostic reconstruction from submitted triangles, local art and UE depth.

Input order, colours, XYZRHW, UV and texture labels come from CONTACT-003.
Texture pixels, filtering, blend and stage state are hypotheses. No native
framebuffer, no invented shield shape and no changes to the measured UE layer.
"""
from collections import Counter
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
from world_session import scenery,require,sha

# These tuples are for this closed recording only. An object ID is not an
# asset identity. Cross-check the prior effect evidence and recorded cells.
SOURCES={
    'pause':('fx1.bmp','86e8ee2700ff98058481ede6375f7d4da4d4b4b224e3704890ce1e7401a18f21',(175,0),(1,2,0)),
    'drone':('fx0.bmp','d12dd3b782d99772914b81fea810927339e8b62420b323c727b2505b4b84e915',(178,0),(1,1,0)),
    'shield':('shields.bmp','d7587501edac204f65b063847553a341b137b4d1335f7f163bb067b5e236e6b5',(160,160),(1,169,0))}


def catalog():
    images={}
    for k,(name,digest,*_) in SOURCES.items():
        path=scenery.MODELS.parent/'Textures'/name
        require(path.resolve()==path and sha(path)==digest,'Changed effect candidate')
        with Image.open(path) as im:
            require(im.format=='BMP' and im.size==(256,256),'Unexpected local effect format')
            images[k]=np.asarray(im.convert('RGB'))
        require(sha(path)==digest,'Effect image changed while reading')
    return images


def texels(image,u,v):
    # Decode BMP rows in display order. Native V increases upwards.
    x,y=u*256-.5,(1-v)*256-.5
    i,j=np.floor(x).astype(int),np.floor(y).astype(int)
    a,b=(x-i)[:,None],(y-j)[:,None]
    i1,j1=np.clip(i+1,0,255),np.clip(j+1,0,255)
    i,j=np.clip(i,0,255),np.clip(j,0,255)
    return (1-b)*((1-a)*image[j,i]+a*image[j,i1])+b*((1-a)*image[j1,i]+a*image[j1,i1])


def validate(op):
    k=op['kind']
    name,_,birth,stage=SOURCES[k]
    points=op['points']
    require(tuple(op['stage'])==stage and op['binding']==birth and 0<len(points)<=216 and
            len(points)%3==0,'Different sampled effect target or topology')
    ids={}
    for row in points:
        i,x,y,z,colour,w,u,v=row
        require(ids.setdefault(i,row)==row and 0<=i<216 and max(abs(x),abs(y))<=4096 and
                0<=z<=1 and 0<w<=1 and 0<=u<=1 and 0<=v<=1 and
                colour>>24==255,'Invalid projected vertex')
    if k!='shield':
        require(len(points)==6 and len(ids)==4 and all(p[4]==0xffffffff for p in points),
                'Not an expected sprite')
        xs,ys=sorted({p[6] for p in points}),sorted({p[7] for p in points})
        cell=(70/255,187/255,18/255,51/255) if k=='pause' else (.75,255/256,.5,191/256)
        require(len(xs)==len(ys)==2 and np.allclose(xs+ys,cell,rtol=0,atol=1.e-6) and
                len({p[6:] for p in points})==4,'Unexpected texture rectangle for '+name)
        if k=='pause':
            require(all(p[3]==0 and p[5]==1 for p in points),'Unexpected overlay depth')


def fragments(points,x,y,w,h,budget):
    """Samples at the same 2x positions as UE. Use a half-open edge rule."""
    a,b,c=points
    verts=np.array([[2*(p[1]-x),2*(p[2]-y)] for p in points])
    low=np.maximum(np.floor(verts.min(axis=0)).astype(int),0)
    high=np.minimum(np.ceil(verts.max(axis=0)).astype(int),[2*w,2*h])
    if (low>=high).any():
        return
    cost=int(np.prod(high-low))
    require(cost<=budget[0],'Projected effect exceeds diagnostic budget')
    budget[0]-=cost
    X,Y=verts.T
    area=(X[1]-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(Y[1]-Y[0])
    if abs(area)<1.e-8:
        return
    sign=1 if area>0 else -1
    weights=[]
    hit=True
    for i,j in ((1,2),(2,0),(0,1)):
        dx=sign*(X[j]-X[i])
        dy=sign*(Y[j]-Y[i])
        # Express the shared edge in canonical orientation for exact ties.
        top=dy<0 or (dy==0 and dx>0)
        origin=i if (top==(sign>0)) else j
        e=dx*(np.arange(low[1],high[1])[:,None]+.5-Y[origin])-dy*(np.arange(low[0],high[0])[None,:]+.5-X[origin])
        hit=hit & (e>=0 if top else e>0)
        weights.append(e)
    yy,xx=np.nonzero(hit)
    if not len(yy):
        return
    bary=np.stack([e[yy,xx] for e in weights],axis=1)/abs(area)
    depth=bary@np.array([p[3] for p in points])
    q=bary*np.array([p[5] for p in points])
    uv=q@np.array([p[6:] for p in points])/q.sum(axis=1)[:,None]
    modulate=bary@np.array([[(p[4]>>s)&255 for s in (16,8,0)] for p in (a,b,c)])
    yield yy+low[1],xx+low[0],depth,uv,modulate


def draw(base,view,depth,ops,images):
    # Resolve the visible additive contribution on four subpixels. This tests
    # occlusion against UE, not the translated driver's exact sample pattern.
    x,y,w,h=view['viewport']
    require(0<=x<x+w<=base.shape[1] and 0<=y<y+h<=base.shape[0] and
            base.dtype==np.uint8 and base.shape[2]==3,'Wrong effect image')
    d=np.frombuffer(depth,'<f4').reshape(base.shape[0]*2,base.shape[1]*2)[:2*h,:2*w]
    p=view['projection'][2]
    with np.errstate(invalid='ignore',divide='ignore'):
        hull=-p[2]+np.float32(p[3]*30500./15.897722721099854)/d
    occupied=np.isfinite(d)&(d>0)&(hull>=0)&(hull<1)
    effects=[op for op in ops if op['kind'] in SOURCES]
    require(all(a['order']<b['order'] and a['request']<b['request'] for a,b in zip(effects,effects[1:]))
            and (not effects or all(o['order']>effects[-1]['order'] for o in ops if o['kind']=='letter')),
            'Unexpected operation order')
    counts={}
    budget=[16*1024**2]
    result=base.copy()
    if not effects:
        return result,counts
    # Allocate only the bounding rectangle of the recorded effects.
    points=np.array([p[1:3] for op in effects for p in op['points']])
    for op in effects:
        validate(op)
    left,top=np.maximum(np.floor(points.min(axis=0)).astype(int),[x,y])
    right,bottom=np.minimum(np.ceil(points.max(axis=0)).astype(int),[x+w,y+h])
    require(left<right and top<bottom,'No on-screen effect')
    add=np.zeros((2*(bottom-top),2*(right-left),3),dtype=np.float32)
    for op in effects:
        kind=op['kind']
        stats=counts.setdefault(kind,Counter())
        stats['batches']+=1
        for start in range(0,len(op['points']),3):
            stats['triangles']+=1
            for yy,xx,z,uv,rgb in fragments(op['points'][start:start+3],x,y,w,h,budget):
                body=occupied[yy,xx]
                hidden=body&(z>hull[yy,xx])
                keep=~hidden
                stats['behind']+=int(hidden.sum())
                stats['over_hull']+=int((body&keep).sum())
                stats['over_sky']+=int((~body).sum())
                values=texels(images[kind],*uv[keep].T)*rgb[keep]/255
                stats['emitting']+=int(np.any(values>.5,axis=1).sum())
                add[yy[keep]-2*(top-y),xx[keep]-2*(left-x)]+=values
    src=base[top:bottom,left:right]
    sub=np.repeat(np.repeat(src,2,axis=0),2,axis=1)
    sub=np.minimum(sub+add,255)
    result[top:bottom,left:right]=np.rint(sub.reshape(bottom-top,2,right-left,2,3).mean(axis=(1,3))).astype(np.uint8)
    require((result>=base).all(),'Unexpected non-additive result')
    return result,counts

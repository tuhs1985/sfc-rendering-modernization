"""Offline chart rasterizer for the UE tagged lookup atlas."""
from collections import defaultdict
import numpy as np


def rectangles(xyz, faces, density, width, height):
    # Align the longest edge horizontally so narrow triangles cost little space.
    pending=[]
    for face in sorted(faces):
        t=xyz[face]
        edges=np.roll(t,-1,axis=0)-t
        u=edges[np.argmax(np.square(edges).sum(1))]
        n=np.cross(edges[0],edges[1])
        if np.linalg.norm(n)<1e-10:
            continue
        u=u/np.linalg.norm(u)
        v=np.cross(n/np.linalg.norm(n),u)
        xy=(t-t[0])@np.stack([u,v],1)*density
        xy-=xy.min(0)
        extent=np.ceil(xy.max(0))+4
        if not np.all(extent<=[width,height]):
            raise ValueError('Oversized atlas face')
        pending.append((face,xy+2,*map(int,extent)))
    x=y=row=0
    for face,xy,w,h in sorted(pending,key=lambda r:-r[3]):
        if x+w>width:
            x=0
            y+=row
            row=0
        if y+h>height:
            raise ValueError('Atlas overflow')
        yield face,xy,x,y,w,h
        row=max(row,h)
        x+=w


def fit_density(xyz,layout,target,width=1024,height=4096):
    """Trial-pack chart rectangles before allocating. Never change scar geometry."""
    faces={face for chart in layout['charts'] for face,_,_ in chart['rows']}
    for step in range(11):
        density=target*(1-step*.05)
        try:
            for _ in rectangles(xyz,faces,density,width,height):
                pass
        except ValueError as exc:
            if str(exc) not in ('Oversized atlas face','Atlas overflow'):
                raise
        else:
            return density
    raise ValueError('Atlas overflow')


def guarded_support(masks,sample):
    """Break ties on unpainted texels by proximity to actual pigment.

    Bilinear filtering ignores unrelated tags. Keep a narrow UV guard around
    each mark without taking a single painted sample from another mark.
    """
    union=masks.sum(2)
    mask=union>0
    proximity=np.zeros_like(union,dtype=float)
    for step in range(8):
        proximity+=mask
        pad=np.pad(mask,1,mode='wrap')
        mask=np.logical_or.reduce([pad[i:i+len(mask),j:j+mask.shape[1]]
                                   for i in range(3) for j in range(3)])
    table=np.stack([union,proximity],-1)
    def support(coords,region):
        alpha,guard=sample(table,coords,region).T
        return np.where(alpha>0,alpha,guard*.1-1)
    return support


def build(xyz,layout,density,support,width=1024,height=4096,*,by_chart=False,fit=False,frame=None,repair=None):
    """Store one UV and chart tag per texel, leaving artwork and lighting live."""
    if not np.isfinite(density) or density<=0 or len(xyz)!=layout['faces']:
        raise ValueError('Invalid atlas dimensions')
    by_face=defaultdict(list)
    for i,scar in enumerate(layout['charts']):
        tag=1+3*i+scar['region']
        if tag>65535:
            raise ValueError('Atlas tag overflow')
        for face,tri,uv in scar['rows']:
            by_face[face].append((tag,tri,uv))
    try:
        rects=list(rectangles(xyz,by_face,density,width,height))
    except ValueError as exc:
        if not fit or str(exc) not in ('Oversized atlas face','Atlas overflow'):
            raise
        density=fit_density(xyz,layout,density,width,height)
        rects=list(rectangles(xyz,by_face,density,width,height))
    if not rects:
        raise ValueError('Empty atlas')
    rows=max(y+h for _,_,_,y,_,h in rects)
    tex=np.zeros((rows,width,4),'<u2')
    corners=np.full((len(xyz),3,2),-1.,dtype='f')
    for face,xy,x,y,w,h in rects:
        if repair is not None and face not in repair:
            continue
        corners[face]=(xy+[x,y])/[width,rows]
        inverse=np.linalg.inv(np.column_stack([xy,np.ones(3)]))
        for start in range(0,h,64):
            yy,xx=np.mgrid[start:min(h,start+64),:w]
            bary=np.stack([xx+.5,yy+.5,np.ones_like(xx)],-1)@inverse
            score=np.full(xx.shape,-1.)
            block=tex[y+start:y+start+len(xx),x:x+w]
            for tag,tri,uv in by_face[face]:
                if abs(np.linalg.det(tri))<1e-12:
                    continue
                weights=bary@np.linalg.inv(tri)
                # Extend only across outer edges for bilinear guard pixels.
                external=np.all(np.abs(np.asarray(tri)[[[1,2],[2,0],[0,1]]])<1e-7,axis=1).any(1)
                inside=(external | (weights>=-1e-7)).all(-1)
                coords=weights[inside]@uv
                strength=support(coords,(tag-1)//3 if by_chart else (tag-1)%3)
                wins=strength>score[inside]
                iy,ix=np.nonzero(inside)
                idx=iy[wins],ix[wins]
                score[idx]=strength[wins]
                block[idx[0],idx[1],:2]=np.rint(np.clip(coords[wins],0,1)*65535)
                block[idx[0],idx[1],2:]=[65535,tag]
                if frame is not None and len(idx[0]):
                    block[idx[0],idx[1],2]=frame(face,tri,uv,bary[idx])
    return tex,corners


def sample(tex,corners,faces,bary,*,by_chart=False):
    """Mirror DamageLookup.usf nearest-tag filtering on the packed uint2 data."""
    addr=np.einsum('ij,ijk->ik',bary,corners[faces])
    size=np.array(tex.shape[1::-1])
    valid=((addr>=0)&(addr<1)).all(1)
    p=np.where(valid[:,None],addr,0)*size
    tag=tex[tuple(p.astype(int).T[::-1])][:,3].astype(int)
    base=np.floor(p-.5).astype(int)
    f=p-.5-base
    uv=np.zeros_like(p)
    total=np.zeros(len(tag))
    for off in ((0,0),(1,0),(0,1),(1,1)):
        data=tex[tuple(np.clip(base+off,0,size-1).T[::-1])]
        w=np.where(off,f,1-f).prod(1)*(data[:,3]==tag)
        uv+=w[:,None]*data[:,:2]
        total+=w
    return uv/(65535*np.maximum(total[:,None],1e-6)),np.where(valid&(tag>0),(tag-1)//3 if by_chart else (tag-1)%3,-1)

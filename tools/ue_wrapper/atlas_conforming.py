"""Matched conforming triangle batches. Isolated sampling diagnostic only."""
import numpy as np
from atlas_probe import b,ROOT,SIZE,grid


def clip(poly,axis,bound,sign):
    # Clip all interpolants together so introduced vertices stay on the face.
    result=[]
    for a,d in zip(poly,np.roll(poly,-1,axis=0)):
        left=(a[axis]-bound)*sign
        right=(d[axis]-bound)*sign
        if left>=0:
            result.append(a)
        if (left<0<right) or (right<0<left):
            result.append(a+(d-a)*left/(left-right))
    return result


def batches(points):
    pitch=320/6
    center=(np.array(b.rc.q.SCARS[2][:2])+.5)/256
    for face in points:
        lo=np.maximum(0,np.floor(face.min(0)/pitch).astype(int))
        hi=np.minimum(6,np.ceil(face.max(0)/pitch).astype(int))
        for x in range(lo[0],hi[0]):
            for y in range(lo[1],hi[1]):
                origin=np.array([x,y])*pitch
                poly=face
                for axis in range(2):
                    poly=clip(poly,axis,origin[axis],1)
                    poly=clip(poly,axis,origin[axis]+pitch,-1)
                for k in range(1,len(poly)-1):
                    tri=np.array([poly[0],poly[k],poly[k+1]])
                    if abs(np.linalg.det(tri[1:]-tri[0]))<1e-9:
                        continue
                    uv=center+(tri-origin-pitch/2)/b.TILE
                    yield np.concatenate([tri*SIZE/320,uv],-1)


def pigment_bounds(tex):
    occupied=tex.max(axis=2)>0
    return np.pad(occupied.cumsum(0).cumsum(1),((1,0),(1,0)))


def touches_pigment(uv, integral):
    # Include all four bilinear taps and the clamp border.
    texels=uv*256-.5
    x,y=np.floor(texels.min(1)).astype(int).clip(0,255).T
    u,v=(np.floor(texels.max(1)).astype(int)+2).clip(1,256).T
    return integral[v,u]-integral[y,u]-integral[v,x]+integral[y,x]>0


def feathered(m,integral,*,spatial=False):
    from damage_local_repair import fade
    width=float(m['tile'])*3/256
    cuts=m['cuts']
    batch=np.concatenate([m['screen'],m['uv'],m['xyz']],-1)
    indices=np.arange(len(batch))
    pieces=[]
    owners=[]
    for level in range(20):
        xyz=batch[:,:,4:]
        centre=xyz.mean(1)
        radius=np.linalg.norm(xyz-centre[:,None],axis=-1).max(1)
        # The centre-to-cut distance must exceed the whole triangle plus fade
        # width before we can safely skip tessellation on this triangle.
        split=(radius>width*.40)&(level<19)&touches_pigment(batch[:,:,2:4],integral)
        for scale in np.unique(np.ceil(np.log2(np.maximum(radius,1e-9)))):
            bound=2.**scale
            mask=(radius>bound/2)&(radius<=bound)&split
            if mask.any():
                split[mask]=fade(centre[mask],cuts,width+bound)<1
        keep=batch[~split]
        if len(keep):
            f=fade(keep[:,:,4:].reshape(-1,3),cuts,width).reshape(-1,3,1)
            channels=[keep[:,:,4:],keep[:,:,2:4],f] if spatial else [keep[:,:,:4],f]
            pieces.append(np.concatenate(channels,-1))
            owners.append(indices[~split])
        if not split.any():
            break
        tri=batch[split]
        length=np.linalg.norm(tri[:,:,4:]-tri[:,[1,2,0],4:],axis=2)
        order=(length.argmax(1)[:,None]+np.arange(3))%3
        a,d,e=tri[np.arange(len(tri))[:,None],order].transpose(1,0,2)
        mid=(a+d)/2
        batch=np.stack([[a,mid,e],[mid,d,e]]).transpose(2,0,1,3).reshape(-1,3,7)
        indices=indices[split].repeat(2)
        if len(indices)>100000:
            raise ValueError('Refinement budget exceeded')
    parent=np.concatenate(owners)
    order=np.argsort(parent,kind='stable')
    result=np.concatenate(pieces)[order]
    return (result,parent[order]) if spatial else result


def conforming(name,masks):
    region=2
    if name.startswith('fca'):
        with np.load(ROOT/(name+'.npz')) as m:
            region=int(m['region'])
            tris=feathered(m,pigment_bounds(b.rc.q.sample(masks,grid(256,256)/256,region)))
    elif name=='xss':
        tris=np.array(list(batches(np.load(ROOT/'xss.npy').astype(float)*320/SIZE)))
    else:
        points=b.xyz_m(b.panel(int(name[5:])))[:,:,[0,2]]
        tris=np.array(list(batches(points)))
    tex=b.rc.q.sample(masks,grid(256,256)/256,region)
    tex[[0,-1],:]=0
    tex[:,[0,-1]]=0
    return tex,tris

"""Measure visible alpha across equally weighted solid-angle directions, offline."""
import numpy as np
import qualify_wrap_mapping as q


def visible_samples(xyz, size=480, count=16):
    # Fibonacci sphere, orthographic depth test against the entire original mesh.
    xyz = xyz - (xyz.min((0,1))+xyz.max((0,1)))/2
    xyz *= (size-2)/(2*np.linalg.norm(xyz,axis=2).max())
    for i in range(count):
        angle = i*np.pi*(3-np.sqrt(5))
        y = 1-(2*i+1)/count
        view = np.array([np.cos(angle)*np.sqrt(1-y*y),y,np.sin(angle)*np.sqrt(1-y*y)])
        right = np.cross(view,[0,1,0])
        right /= np.linalg.norm(right)
        points = xyz @ np.stack([right,np.cross(view,right),view],axis=1)+size/2
        depth = np.full((size,size),-np.inf)
        face = np.full((size,size),-1)
        coords = np.empty((size,size,3))
        low = np.ceil(points[:,:,:2].min(1)).astype(int)
        high = np.floor(points[:,:,:2].max(1)).astype(int)+1
        for j in np.flatnonzero((high>low).all(1)):
            a,b,c = points[j]
            dx,dy,dz = b-a
            ex,ey,ez = c-a
            det = dx*ey-ex*dy
            if abs(det)<1e-12:
                continue
            x,y = low[j]
            end,bottom = high[j]
            u = np.arange(x,end)-a[0]
            v = np.arange(y,bottom)[:,None]-a[1]
            s,t = (u*ey-v*ex)/det,(v*dx-u*dy)/det
            z = a[2]+dz*s+ez*t
            box = np.s_[y:bottom,x:end]
            mask = (s>=0)&(t>=0)&(s+t<=1)&(depth[box]<z)
            depth[box][mask] = z[mask]
            face[box][mask] = j
            coords[box][mask] = np.stack([1-s[mask]-t[mask],s[mask],t[mask]],axis=-1)
        hit = face>=0
        yield face[hit],coords[hit]


def coverage(samples, uv, region, atlas):
    total = np.zeros(3)
    pixels = 0
    for ids, weights in samples:
        paint = region[ids]>=0
        tex = np.einsum('ij,ijk->ik',weights[paint],uv[ids[paint]])
        total += q.sample(atlas[...,3:24:8],tex,region[ids[paint]]).sum(0)
        pixels += len(ids)
    return total/pixels

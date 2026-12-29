"""Numerical sampling shared by the offline assembler and visual checks."""
import numpy as np
from damage_surface import SCARS
from damage_footprint import load


def sample(atlas,uv,region):
    pixel=uv*256-.5
    selected=np.where(pixel[...,0]+pixel[...,1]<135,0,np.where(pixel[...,0]-pixel[...,1]<-13,1,2))
    valid=(region>=0)&(selected==region)&(uv>=0).all(-1)&(uv<=1).all(-1)
    low=np.floor(pixel).astype(int);frac=pixel-low
    out=np.zeros((*uv.shape[:-1],atlas.shape[-1]))
    for x,y in ((0,0),(0,1),(1,0),(1,1)):
        w=(frac[...,0] if x else 1-frac[...,0])*(frac[...,1] if y else 1-frac[...,1])
        out+=atlas[(low[...,1]+y)%256,(low[...,0]+x)%256]*w[...,None]
    return out*valid[...,None]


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

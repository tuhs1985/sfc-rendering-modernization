"""Opt-in offline damage card reader. Coordinates in stamp-local metres."""
from dataclasses import dataclass
from functools import cached_property
import json
import math

import numpy as np
from PIL import Image


TIERS = ('light','medium','heavy')


def _half(image,axis):
    """Box average each axis, sharing boundary texels at odd resolutions."""
    a = np.moveaxis(image,axis,0)
    if len(a)==1:
        return image
    n = len(a)//2
    if len(a)%2==0:
        return np.moveaxis((a[::2]+a[1::2])*.5,0,axis)
    end = np.arange(n+1)*len(a)/n
    index = np.floor(end).astype(int)
    sums = np.zeros((len(a)+1,*a.shape[1:]),dtype=np.float64)
    np.cumsum(a,axis=0,out=sums[1:])
    areas = sums[index]
    areas[:-1] += (end-index)[:-1,None,None]*a[index[:-1]]
    return np.moveaxis((np.diff(areas,axis=0)*(n/len(a))).astype(a.dtype),0,axis)


@dataclass
class Stamp:
    width_m: float
    height_m: float
    tiers: tuple

    @cached_property
    def pyramids(self):
        # Downsample only the cropped, premultiplied stamp, never adjacent art.
        chains = []
        for pixels in self.tiers:
            chain = [pixels]
            while max(chain[-1].shape[:2])>1:
                chain.append(_half(_half(chain[-1],0),1))
            chains.append(chain)
        return chains

    def sample(self,xy,tier,lod=0):
        """Premultiplied RGB, alpha, emission RGB, roughness in local metres."""
        if isinstance(tier,bool) or not isinstance(tier,(int,np.integer)) or not 0<=tier<3:
            raise ValueError('Expected tier 0, 1 or 2')
        if not math.isfinite(lod) or lod<0:
            raise ValueError('Invalid filter level')
        if lod==0:
            return self._bilinear(xy,self.tiers[tier])
        chain = self.pyramids[tier]
        level = min(lod,len(chain)-1)
        low = math.floor(level)
        first = self._bilinear(xy,chain[low])
        if low==level:
            return first
        return first+(level-low)*(self._bilinear(xy,chain[low+1])-first)

    @cached_property
    def alpha_planes(self):
        if len({t.shape[:2] for t in self.tiers})==1:
            return np.stack([t[...,3] for t in self.tiers],axis=-1)

    def alpha_at(self,xy):
        """Same bilinear interpolation, fetching only the three coverage values."""
        if self.alpha_planes is None:
            return np.stack([self._bilinear(xy,t)[:,3] for t in self.tiers],axis=-1)
        return self._bilinear(xy,self.alpha_planes)

    def _bilinear(self,xy,pixels):
        height,width = pixels.shape[:2]
        p = np.asarray(xy)*[width/self.width_m,height/self.height_m]+[width/2-.5,height/2-.5]
        inside = ((p>=-.5)&(p<[width-.5,height-.5])).all(-1)
        x,y = np.floor(p).astype(int).T
        u,v = (p-np.floor(p)).T
        result = np.zeros((len(p),pixels.shape[-1]))
        for i,j in ((0,0),(0,1),(1,0),(1,1)):
            ok = inside&(x+i>=0)&(x+i<width)&(y+j>=0)&(y+j<height)
            weight = (u if i else 1-u)*(v if j else 1-v)
            result[ok] += pixels[y[ok]+j,x[ok]+i]*weight[ok,None]
        return result


def read_pack(manifest,feather):
    """Read an optional v1 preview pack. No selection delegates to original artwork."""
    if manifest is None:
        return None
    import sys
    from pathlib import Path
    if str(Path(__file__).resolve().parents[2]/'src/rendering/ue') not in sys.path:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/rendering/ue'))
    from damage_footprint import alpha

    def unique(items):
        result = dict(items)
        if len(result)!=len(items):
            raise ValueError('Duplicate pack field')
        return result

    data = json.loads(manifest.read_text(encoding='utf-8-sig'),object_pairs_hook=unique)
    root = manifest.resolve().parent
    levels = data.get('levels') if isinstance(data,dict) else None
    if (not isinstance(levels,list) or len(levels)!=3 or
            not all(isinstance(v,dict) for v in levels) or
            type(data.get('version')) is not int or data['version']!=1 or
            data.get('alpha') not in ('authored','black-key') or
            not isinstance(data.get('stamps'),list)):
        raise ValueError('Expected v1, explicit alpha, three tiers and stamps')
    if any('tier' in level for level in levels):
        if not all(level.get('tier') in TIERS for level in levels):
            raise ValueError('Label all three tiers or use light, medium, heavy order')
        named = {level['tier']:level for level in levels}
        if len(named)!=3:
            raise ValueError('Duplicate tier')
        levels = [named[name] for name in TIERS]

    def read(name,mode,authored=False,size=None):
        if not isinstance(name,str) or not name:
            raise ValueError('Missing artwork path')
        path = (root/name).resolve()
        if Path(name).drive or Path(name).root or not path.is_relative_to(root):
            raise ValueError('Artwork outside pack')
        with Image.open(path) as im:
            if authored and 'A' not in im.getbands():
                raise ValueError('Missing authored alpha')
            if size and size!=im.size:
                raise ValueError('Misaligned companion')
            return np.asarray(im.convert(mode))

    cards = []
    for level in levels:
        rgba = read(level.get('color'),'RGBA',data['alpha']=='authored')
        size = rgba.shape[1],rgba.shape[0]
        a = rgba[...,3] if data['alpha']=='authored' else alpha(rgba[...,:3],*feather)
        emission = read(level['illumination'],'RGB',size=size) if 'illumination' in level else np.zeros_like(rgba[...,:3])
        rough = read(level['roughness'],'L',size=size) if 'roughness' in level else np.full_like(a,255)
        cards.append((rgba[...,:3],a,emission,rough))
    stamps = {}
    for spec in data['stamps']:
        if not isinstance(spec,dict) or ('rect' in spec)==('rects' in spec):
            raise ValueError('Provide one shared rect or named tier rects')
        key,width = spec.get('id'),spec.get('width_m')
        if (not isinstance(key,str) or not key.strip() or key in stamps or
                type(width) not in (float,int) or not math.isfinite(width) or width<=0):
            raise ValueError('Invalid or duplicate stamp')
        rects = spec.get('rects',{tier:spec.get('rect') for tier in TIERS})
        if not isinstance(rects,dict) or set(rects)!=set(TIERS):
            raise ValueError('Expected light, medium and heavy rectangles')
        patches = []
        for tier,(rgb,a,light,rough) in zip(TIERS,cards):
            rect = rects[tier]
            if not isinstance(rect,list) or len(rect)!=4 or not all(type(v) is int for v in rect):
                raise ValueError('Expected integer x, y, width and height')
            x,y,w,h = rect
            if min(x,y)<0 or min(w,h)<=0 or x+w>a.shape[1] or y+h>a.shape[0]:
                raise ValueError('Invalid stamp bounds')
            if patches and h*patches[0].shape[1]!=w*patches[0].shape[0]:
                raise ValueError('Pad tier art to a common aspect ratio')
            sl = np.s_[y:y+h,x:x+w]
            values = np.dstack((rgb[sl],np.full_like(a[sl],255),light[sl],rough[sl]))
            patches.append(values.astype(np.float32)/255*(a[sl][...,None].astype(np.float32)/255))
        stamps[key] = Stamp(width,width*h/w,tuple(patches))
    if not stamps:
        raise ValueError('Empty pack')
    return stamps

@dataclass
class Binding:
    key: str
    stamp: Stamp
    local: dict

    def sample(self,face,barycentric,tier,lod=0):
        return self.stamp.sample(barycentric@self.local[face],tier,lod)


def bind(marks,pack,layout,pivot,physical_tile):
    """Preview only. Convert fitted charts to metres once for all damage levels."""
    order = np.random.default_rng([0x43415244,layout]).permutation(sorted(pack))
    result = []
    for i,mark in enumerate(marks):
        key = str(order[i%len(order)])
        center = pivot(mark)
        scale = physical_tile(mark['uv'])
        local = {face:(uv-center)*scale for face,uv in mark['uv'].items()}
        result.append(Binding(key,pack[key],local))
    return result

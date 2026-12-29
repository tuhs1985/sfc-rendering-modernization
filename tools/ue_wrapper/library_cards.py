"""Offline, content-addressed material crops and chart binding for library v2."""
import json
import math
import struct
import numpy as np

import damage_library as lib
import damage_relief
from damage_cards import Stamp, read_pack

LIMIT=192*1024*1024


class Pack:
    def __init__(self,path,feather):
        self.stamps=read_pack(lib.safe(path.absolute()),feather)
        self.relief=damage_relief.read(path.absolute())
        self.relief_hash=lib.digest(lib.encode([lib.digest(m.tobytes()) for name in sorted(self.relief)
                                                for tier in self.relief[name] for m in tier]))
        self.identify()

    def identify(self):
        rows=[]
        self.parts=[]
        if not self.stamps:
            raise ValueError('Empty damage pack')
        for name,stamp in sorted(self.stamps.items()):
            dims=[]
            for pixels in stamp.tiers:
                alpha=pixels[...,3]
                if not np.any(alpha>0):
                    raise ValueError('Empty damage tier for '+name)
                dims.append([*alpha.shape,lib.digest(alpha.astype('<f4',copy=False).tobytes())])
                self.parts.append(pixels.astype('<f4',copy=False).tobytes())
            rows.append([name,stamp.width_m,stamp.height_m,dims])
        self.header=lib.encode(rows)
        if len(self.header)>lib.PAGE or sum(map(len,self.parts))+4+len(self.header)>LIMIT:
            raise ValueError('Pack exceeds offline cache bounds')
        self.shape=lib.digest(self.header)
        self.material=lib.digest(self.header+lib.encode([lib.digest(p) for p in self.parts]))

    def planes(self,directory):
        # GPU sheet order is canonical and independent of manifest order.
        if len(self.stamps)>16 or any(p.shape[:2]!=(256,256) for s in self.stamps.values() for p in s.tiers):
            return None
        sheet=np.zeros((3,3,1024,1024,4),np.uint8)
        for i,name in enumerate(sorted(self.stamps)):
            y,x=divmod(i,4)
            for tier,p in enumerate(self.stamps[name].tiers):
                cell=sheet[tier,:,256*y:256*(y+1),256*x:256*(x+1)]
                a=p[:,:,3:4]
                straight=np.rint(255*np.clip(p/np.where(a>0,a,1),0,1)).astype(np.uint8)
                cell[0,:,:,:3]=straight[:,:,[2,1,0]]
                cell[0,:,:,3]=np.rint(a[:,:,0]*255)
                cell[1,:,:,:3]=straight[:,:,[6,5,4]]
                cell[2,:,:,:3]=straight[:,:,7:8]
                cell[1:,:,:,3]=255
                if self.relief:
                    damage_relief.encode(cell,*self.relief[name][tier])
        raw=sheet.tobytes()
        sha=lib.digest(raw)
        target=lib.safe(directory/(sha+'.planes'))
        if not target.is_file() or target.stat().st_size!=len(raw) or lib.digest(target.read_bytes())!=sha:
            lib.atomic(target,raw)
        if lib.digest(target.read_bytes())!=sha:
            raise ValueError('Invalid progressive material planes')
        return sha

    def store(self,directory,*,planes=None):
        if planes:
            from damage_lookup import INDEX_MAGIC
            raw=INDEX_MAGIC+bytes.fromhex(lib.checked(planes))+self.header
        else:
            raw=struct.pack('<I',len(self.header))+self.header+b''.join(self.parts)
        key=lib.digest(raw)
        path=lib.safe(directory/(key+'.pack'))
        if not path.is_file() or path.stat().st_size!=len(raw) or path.read_bytes()!=raw:
            lib.atomic(path,raw)
        return key


def restore(directory,key):
    with lib.safe(directory/(lib.checked(key)+'.pack')).open('rb') as f:
        raw=f.read(LIMIT+1)
    if not 4<len(raw)<=LIMIT or lib.digest(raw)!=key:
        raise ValueError('Damaged material cache')
    offset=4+int.from_bytes(raw[:4],'little')
    if offset>lib.PAGE+4:
        raise ValueError('Oversized pack header')
    pack=Pack.__new__(Pack)
    pack.relief={}
    pack.stamps={}
    for name,w,h,tiers in json.loads(raw[4:offset]):
        parts=[]
        if len(tiers)!=3 or not (0<w<math.inf and 0<h<math.inf):
            raise ValueError('Invalid dimensions')
        for rows,cols,sha in tiers:
            if not (0<rows<=LIMIT and 0<cols<=LIMIT):
                raise ValueError('Invalid crop')
            end=offset+rows*cols*32
            pixels=np.frombuffer(raw,'<f4',rows*cols*8,offset).reshape(rows,cols,8)
            parts.append(pixels)
            offset=end
        pack.stamps[name]=Stamp(w,h,tuple(parts))
    pack.identify()
    if offset!=len(raw) or lib.digest(raw[4:4+len(pack.header)])!=pack.shape:
        raise ValueError('Mismatched pack header')
    return pack


def rasterize(mapped,xyz,pack,family,normals=None):
    """Pack already positioned custom charts. Original SFC layouts have their own rasterizer."""
    import library_atlas as atlas
    factor=lib.scar_factor(np.ptp(xyz,axis=(0,1)).max(),family)
    keys=[chart['key'] for chart in mapped['charts']]
    density=min(32.,3.8/factor)
    # Retain the full chart tag. Its region suffix alone cannot identify custom artwork.
    def support(coords,index):
        stamp=pack.stamps[keys[index]]
        inside=((coords>=0)&(coords<=1)).all(1)
        strength=np.full(len(coords),-1.)
        if inside.any():
            p=(coords[inside]-.5)*[stamp.width_m,stamp.height_m]
            # A late hit cannot reserve texels for stages it will never display.
            age=mapped['charts'][index]['age']
            strength[inside]=stamp.alpha_at(p)[:,:3-age].max(1)-.5
        return strength
    from damage_continuation import extend, cut_length
    sizes=[np.array([pack.stamps[k].width_m,pack.stamps[k].height_m]) for k in keys]
    expanded=dict(mapped,charts=[dict(c,rows=list(c['rows'])) for c in mapped['charts']])
    extend(xyz,expanded,support,density,sizes,allowed=mapped.get('allowed'))
    frame=damage_relief.orientations(xyz,normals) if pack.relief else None

    def build(charts):
        from damage_acceleration import rasterize
        return rasterize(pack,normals,xyz,charts,density,support,frame,atlas.build)

    # Compare the actual packed lookup. A continuation can move an abrupt
    # cutoff to a longer edge on the far side of a narrow panel.
    changed=any(len(a['rows'])!=len(b['rows'])
                for a,b in zip(mapped['charts'],expanded['charts']))
    try:
        tex,corners=build(expanded)
    except ValueError as exc:
        if not changed or str(exc) not in ('Oversized atlas face','Atlas overflow'):
            raise
        import warnings
        warnings.warn('Card continuation exceeded atlas capacity. Retrying original footprint.')
        tex,corners=build(mapped)
    else:
        stamps=[pack.stamps[key] for key in keys]
        ages=[c['age'] for c in mapped['charts']]
        score=cut_length(xyz,tex,corners,stamps,ages) if changed else 0
        if score>0:
            try:
                prior,prior_corners=build(mapped)
            except ValueError as exc:
                # Shelf packing can change when the set of rectangles changes.
                if str(exc) not in ('Oversized atlas face','Atlas overflow'):
                    raise
            else:
                if cut_length(xyz,prior,prior_corners,stamps,ages)<score:
                    tex,corners=prior,prior_corners
                del prior,prior_corners
    if frame:
        first=np.array([c['age'] for c in mapped['charts']])
        valid=tex[...,3]>0
        charts=(tex[...,3][valid].astype(int)-1)//3
        cells=np.array([sorted(pack.stamps).index(k) for k in keys])
        tex[...,2][valid]=17+48*tex[...,2][valid].astype(int)+16*first[charts]+cells[charts]
    return tex,corners,keys

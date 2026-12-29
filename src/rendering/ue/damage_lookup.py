"""Immutable offline lookup payload. No generator or source artwork on read."""
import json
from struct import Struct
import numpy as np
import damage_library as lib

HEADER=Struct('<8s32sIII')
MAGIC=b'SFCAT001'
MAX_BYTES=40*1024*1024


def encode(layout_sha,tex,corners):
    height,width,channels=tex.shape
    if channels!=4 or corners.shape!=(len(corners),3,2) or tex.dtype!='<u2':
        raise ValueError('Invalid atlas arrays')
    head=HEADER.pack(MAGIC,bytes.fromhex(lib.checked(layout_sha)),width,height,len(corners))
    return head+corners.astype('<f4',copy=False).tobytes()+tex.tobytes()


def decode(raw,layout_sha,faces):
    if not HEADER.size<=len(raw)<=MAX_BYTES:
        raise ValueError('Atlas size outside bounds')
    magic,key,w,h,n=HEADER.unpack_from(raw)
    if (magic!=MAGIC or key.hex()!=layout_sha or n!=faces or not n or
        not 0<w<=1024 or not 0<h<=4096 or len(raw)!=HEADER.size+24*n+8*w*h):
        raise ValueError('Invalid atlas identity or dimensions')
    corners=np.frombuffer(raw,'<f4',n*6,HEADER.size).reshape(n,3,2)
    valid=((corners>=0)&(corners<1)).all((1,2))
    if not valid.any() or not np.all(corners[~valid]==-1):
        raise ValueError('Invalid atlas addresses')
    return np.frombuffer(raw,'<u2',offset=HEADER.size+24*n).reshape(h,w,4),corners


def read(directory,layout_sha,faces,sha):
    path=lib.safe(directory/(lib.checked(sha)+'.atlas'))
    with path.open('rb') as stream:
        raw=stream.read(MAX_BYTES+1)
    if lib.digest(raw)!=sha:
        raise ValueError('Corrupt atlas')
    return decode(raw,layout_sha,faces)



def resolve(directory,marker,asset,*,source,lod,family,variant,metres,images,profile):
    """Worker-only lookup using the independently verified source and current packet.

    Return None for local fallback. No geometry inference, generator or mutable
    selection state. The caller owns session and revision qualification.
    """
    from types import SimpleNamespace
    try:
        query=lib.slot(asset.model,lod,family,variant)
        rows=list(lib.entries(directory,marker,query))
        if len(rows)!=1 or not rows[0].get('atlas') or rows[0]['source']!=source:
            return None
        row=rows[0]
        geometry=SimpleNamespace(points=asset.positions,polygons=asset.polygons,corners=asset.corners)
        key=lib.layout_key(geometry,lod,metres,family,images,variant,profile)
        if key!=row['key']:
            return None
        tex,corners=read(directory,row['layout'],len(asset.polygons),row['atlas'])
        return row['atlas'],tex,corners
    except (OSError,ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError):
        return None


SCHEMA='sfc.ue.damage-selection.v2'
BINDING='card-local-metres.1'
DIRECT='authored-footprint.3'


# The compact format is bound to the GPU sheets, never a truncated legacy pack.
INDEX_MAGIC=b'SFCCARD1'


def card_header(directory,ref,planes):
    path=lib.safe(directory/(lib.checked(ref)+'.pack'))
    with path.open('rb') as stream:
        prefix=stream.read(8)
        compact=prefix==INDEX_MAGIC
        limit=lib.PAGE+40 if compact else 192*1024**2
        raw=prefix+stream.read(limit+1-len(prefix))
    if not 4<len(raw)<=limit or lib.digest(raw)!=ref:
        raise ValueError('Invalid card cache')
    if compact:
        if raw[8:40]!=bytes.fromhex(lib.checked(planes)):
            raise ValueError('Damage sheet identity mismatch')
        return raw[40:]
    size=int.from_bytes(raw[:4],'little')
    if not 0<size<=lib.PAGE or 4+size>len(raw):
        raise ValueError('Invalid card header')
    header=raw[4:4+size]
    if 4+size+sum(h*w*32 for _,_,_,tiers in json.loads(header)
                  for h,w,_ in tiers)!=len(raw):
        raise ValueError('Invalid payload length')
    return header


def card_index(directory,ref,planes,relief,placement):
    from types import SimpleNamespace
    header=card_header(directory,ref,planes)
    stamps=set()
    for name,width,height,tiers in json.loads(header):
        if not isinstance(name,str) or not name or name in stamps or len(tiers)!=3 or not (
                0<width<float('inf') and 0<height<float('inf')):
            raise ValueError('Invalid stamp')
        stamps.add(name)
        for h,w,alpha in tiers:
            if type(h)!=int or type(w)!=int or (h,w)!=(256,256):
                raise ValueError('Invalid GPU crop')
            lib.checked(alpha)
    if not 1<=len(stamps)<=16:
        raise ValueError('Invalid stamp count')
    return SimpleNamespace(shape=lib.digest(header),stamps=stamps,relief=relief,placement=placement)


def binding_key(row,pack):
    policy='card-relief-age.2' if getattr(pack,'relief',False) else BINDING
    placement=getattr(pack,'placement',None)
    if placement is None:
        return lib.digest(lib.encode([policy,row['layout'],pack.shape]))
    if placement not in ('authored-footprint.2',DIRECT):
        raise ValueError('Unsupported card placement')
    return lib.digest(lib.encode([policy,placement,row['key'],pack.shape]))


def read_binding(directory,row,pack,faces):
    key=binding_key(row,pack)
    link=lib.safe(directory/('binding-'+key))
    with link.open('rb') as f:
        sha=lib.checked(f.read(65).decode('ascii'))
    binding=lib.read(directory,sha,lib.PAGE*16)
    if binding['key']!=key or not binding['ids'] or any(k not in pack.stamps for k in binding['ids']):
        raise ValueError('Invalid stamp binding')
    tex,corners=read(directory,key,faces,binding['atlas'])
    if not tex[...,3].any() or int(tex[...,3].max())>3*len(binding['ids']):
        raise ValueError('Unusable stamp tags')
    return binding,tex,corners


def selected(directory):
    with lib.safe(directory/'selected.json').open('rb') as f:
        raw=f.read(lib.PAGE+1)
    if len(raw)>lib.PAGE:
        raise ValueError('Oversized selection')
    doc=json.loads(raw)
    if doc['schema']!=SCHEMA:
        raise ValueError('Unknown selection')
    return doc

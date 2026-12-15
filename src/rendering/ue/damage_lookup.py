"""Immutable offline lookup payload. No generator or source artwork on read."""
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

"""Read-only SFC MOD geometry and ordered packet identity. No Blender dependency."""
from dataclasses import dataclass
from math import isfinite
from struct import unpack_from, iter_unpack, pack
import hashlib


@dataclass(frozen=True)
class Geometry:
    points: tuple
    polygons: tuple
    corners: tuple
    piece_ids: tuple = ()  # Per triangle, omitted when every ID is zero.


def read(data):
    if len(data)<44 or data[:4]!=b'MDLS' or unpack_from('<I',data,4)[0]!=len(data)-8:
        raise ValueError('Invalid model header')
    cursor = 44
    variants = []
    while cursor<len(data):
        if cursor+8>len(data):
            raise ValueError('Truncated section')
        kind,size = unpack_from('<4sI',data,cursor)
        cursor += 8
        if size+(-size)%4>len(data)-cursor:
            raise ValueError('Unsupported section bounds')
        if kind==b'MOD0':
            variants.append(triangles(memoryview(data)[cursor:cursor+size]))
        cursor += size+(-size)%4
    if not variants:
        raise ValueError('No usable variant')
    return variants


def triangles(block):
    if len(block)<16:
        raise ValueError('Truncated mesh')
    n,m,tag,size = unpack_from('<II4sI',block)
    if not n or not m or tag!=b'VTXS' or size!=12*n or 16+size>len(block):
        raise ValueError('Unsupported mesh layout')
    points = tuple(iter_unpack('<fff',block[16:16+size]))
    if not all(isfinite(x) for point in points for x in point):
        raise ValueError('Nonfinite position')
    faces,corners,pieces = [],[],[]
    start=16+size
    for _ in range(m):
        if len(block)-start<28:
            raise ValueError('Truncated polygon header')
        tag,length,count,material = unpack_from('<4sIII',block,start)
        end=start+8+length
        if tag!=b'POLY' or count<3 or length!=20+28*count or end>len(block):
            raise ValueError('Invalid polygon layout')
        polygon=[]
        piece=None
        for offset in range(start+28,end,28):
            # A global vertex reference followed by a separate break piece ID.
            index,owner,*values = unpack_from('<HH5f',block,offset)
            if piece is not None and piece!=owner:
                raise ValueError('Inconsistent polygon piece IDs')
            piece=owner
            if index>=n or not all(map(isfinite,values)):
                raise ValueError('Unsupported corner')
            polygon.append((index,tuple(values[:3]),tuple(values[3:])))
        # Max's first-corner fan. Keep degenerate faces for ordered correspondence.
        for i in range(1,count-1):
            faces.append((material,len(corners)))
            pieces.append(piece)
            corners.extend((polygon[0],polygon[i],polygon[i+1]))
        start=end
    if start!=len(block):
        raise ValueError('Unexpected trailing mesh data')
    return Geometry(points,tuple(faces),tuple(corners),tuple(pieces) if any(pieces) else ())


def ordered_geometry(g,source_sha,lod,metres):
    if not isfinite(metres) or metres<=0:
        raise ValueError('Invalid scale')
    h = hashlib.sha256(source_sha.encode('ascii'))
    h.update(pack('<IdII',lod,metres,len(g.points),len(g.polygons)))
    for p in g.points:
        h.update(pack('<3f',*p))
    for poly in g.polygons:
        h.update(pack('<II',*poly))
    for index,normal,uv in g.corners:
        h.update(pack('<I5f',index,*normal,*uv))
    # Existing packet-like objects and unpartitioned disk models keep their keys.
    pieces = getattr(g,'piece_ids',())
    if pieces:
        if len(pieces)!=len(g.polygons):
            raise ValueError('Invalid piece count')
        h.update(b'PIEC')
        for piece in pieces:
            h.update(pack('<H',piece))
    return h.hexdigest()


def match(variants,packet):
    hits = [i for i,g in enumerate(variants) if g==packet]
    if len(hits)!=1:
        raise ValueError('Missing or ambiguous ordered correspondence')
    return hits[0]

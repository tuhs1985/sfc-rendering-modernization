"""Qualified source-alpha footprints for optional surface preparation workers.

No file IO occurs on import or construction. Hulls conservatively enclose all
nine primary alpha masks, including bilinear wrap and shader region boundaries.
Colour alpha gates diffuse, companion emission and damage roughness together.
"""
from dataclasses import dataclass
import hashlib
from io import BytesIO
import json
from math import isfinite
from pathlib import Path
import numpy as np
from PIL import Image


@dataclass(frozen=True)
class Footprint:
    hulls: tuple
    digest: str
    feather: tuple
    source_hashes: tuple
    ink: tuple


def alpha(rgb,start,stop):
    """Byte-for-byte damage_alpha.h: encoded RGB max, half-up byte rounding."""
    if not (isfinite(start) and isfinite(stop) and 0 <= start <= stop <= 1):
        raise ValueError('invalid damage alpha thresholds')
    value=np.asarray(rgb).max(axis=-1).astype(float)/255
    if stop<=start:
        return np.where(value>start,255,0).astype(np.uint8)
    t=np.clip((value-start)/(stop-start),0,1)
    return np.floor(255*t*t*(3-2*t)+.5).astype(np.uint8)


def _turn(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def hull(points):
    pts=sorted(set(map(tuple,points)));halves=[]
    for seq in (pts,pts[::-1]):
        half=[]
        for p in seq:
            while len(half)>=2 and _turn(half[-2],half[-1],p)<=0:half.pop()
            half.append(p)
        halves.append(half[:-1])
    return np.asarray(halves[0]+halves[1])
def clip(poly,n,b):
    out=[]
    for p,q in zip(poly,poly[1:]+poly[:1]):
        vp=p[0]*n[0]+p[1]*n[1]-b;vq=q[0]*n[0]+q[1]*n[1]-b
        if vp>=-1e-10:out.append(p)
        if (vp>=0)!=(vq>=0):
            t=vp/(vp-vq);out.append((p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])))
    return out
VIEW=[((1,0),-.5),((-1,0),-255.5),((0,1),-.5),((0,-1),-255.5)]
PARTS=[[((-1,-1),-135)],[((1,1),135),((-1,1),13)],[((1,1),135),((1,-1),-13)]]

def cross(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]

def intersects(points,hull):
    """Conservative convex polygon/triangle SAT, including containment."""
    he=np.roll(hull,-1,axis=0)-hull
    normals=np.stack((-he[:,1],he[:,0]),axis=1)
    hp=hull@normals.T
    tp=points@normals.T
    keep=~((tp.max(1)<hp.min(0)-1e-8)|(tp.min(1)>hp.max(0)+1e-8)).any(1)
    te=np.roll(points,-1,axis=1)-points
    axes=np.stack((-te[:,:,1],te[:,:,0]),axis=2)
    hp=np.einsum('pd,fed->fep',hull,axes)
    tp=np.einsum('fcd,fed->fec',points,axes)
    keep &= ~((tp.max(2)<hp.min(2)-1e-8)|(tp.min(2)>hp.max(2)+1e-8)).any(1)
    return keep

def edge_intersections(points,hull):
    """Clip every triangle edge against every convex hull half-plane."""
    edge=np.roll(hull,-1,axis=0)-hull
    p=points[:,:,None,:]-hull[None,None,:,:]
    d=(np.roll(points,-1,axis=1)-points)[:,:,None,:]
    value=cross(edge,p)
    delta=cross(edge,d)
    parallel=abs(delta)<1e-12
    forbidden=(parallel & (value < -1e-8)).any(2)
    roots=-value/np.where(parallel,1.,delta)
    low=np.maximum(0,np.where(delta>1e-12,roots,-np.inf).max(2))
    high=np.minimum(1,np.where(delta<-1e-12,roots,np.inf).min(2))
    return (~forbidden)&(low<=high+1e-9)



def _unique(pairs):
    out={}
    for key,value in pairs:
        if key in out:raise ValueError('duplicate damage manifest field')
        out[key]=value
    return out


def _read_bounded(path,limit):
    with Path(path).open('rb') as source:
        raw=source.read(limit+1)
    if not raw or len(raw)>limit:
        raise ValueError('damage source size exceeds bounded input')
    return raw


def load(manifest,start,stop):
    """Read nine qualified originals once, on the dedicated optional worker."""
    from damage_resources import PAIRS
    from damage_surface import SCARS
    raw=_read_bounded(manifest,65536)
    if len(raw)>65536:raise ValueError('damage manifest exceeds 64 KiB')
    doc=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique)
    if doc.get('schema')!='sfc.damage-originals.v1':raise ValueError('damage source schema')
    root=Path(doc['root'])
    if not root.is_absolute():raise ValueError('damage source root must be absolute')
    rows=doc.get('pairs')
    if not isinstance(rows,list) or len(rows)!=9:raise ValueError('need all nine damage sources')
    indexed={}
    for row in rows:
        family,tier=row.get('family'),row.get('severity')
        if type(family) is not int or type(tier) is not int or not 0<=family<3 or not 0<=tier<3:
            raise ValueError('damage source family/severity')
        index=3*family+tier
        if index in indexed or (row.get('primary'),row.get('companion'))!=PAIRS[index]:
            raise ValueError('damage source pair identity')
        indexed[index]=row
    masks=[];hashes=[];heavy=None
    for index in range(9):
        name=indexed[index]['primary'];path=root/name;raw=_read_bounded(path,4*1024*1024)
        if not raw or len(raw)>4*1024*1024:raise ValueError('damage source encoded size')
        with Image.open(BytesIO(raw)) as image:
            if image.format!='BMP' or image.size!=(256,256):raise ValueError('unsupported damage atlas')
            rgb=np.asarray(image.convert('RGB'))
        keyed=alpha(rgb,start,stop)
        masks.append(keyed>0)
        hashes.append((name,hashlib.sha256(raw).hexdigest()))
        if index==2:heavy=keyed
    identity=dict(version=1,source_hashes=hashes,feather=[start,stop],margin=1.01,
                  partition='sample-coordinate-diagonals',address='wrap',dimensions=[256,256])
    digest=hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return from_mask(np.logical_or.reduce(masks),digest,(start,stop),tuple(hashes),heavy,SCARS)


def support_runs(mask):
    """Inclusive contiguous spans. Adjacent bilinear rectangles overlap."""
    padded=np.pad(np.asarray(mask,dtype=bool),((0,0),(1,1)))
    y,x=np.nonzero(padded[:,1:]!=padded[:,:-1])
    for i in range(0,len(x),2):
        yield int(y[i]),int(x[i]),int(x[i+1])-1


def from_mask(mask,digest,feather,source_hashes,heavy,scars):
    """Build support from complete bilinear rectangles before partitioning."""
    if np.asarray(mask).shape!=(256,256):raise ValueError('unsupported footprint dimensions')
    points=[[],[],[]]
    for y,x,end in support_runs(mask):
        for dx in (-256,0,256):
            left,right=x+dx-1.01,end+dx+1.01
            if right<-.5 or left>255.5:continue
            for dy in (-256,0,256):
                top,bottom=y+dy-1.01,y+dy+1.01
                if bottom<-.5 or top>255.5:continue
                rect=[(left,top),(right,top),(right,bottom),(left,bottom)]
                for region in range(3):
                    poly=rect
                    for normal,bound in VIEW+PARTS[region]:
                        if not poly:break
                        poly=clip(poly,normal,bound)
                    points[region].extend(poly)
    hulls=[]
    for region,vertices in enumerate(points):
        polygon=hull(vertices)
        if len(polygon)<3:raise ValueError('empty damage footprint')
        center=np.asarray(scars[region][:2]);sides=np.roll(polygon,-1,axis=0)-polygon
        if (cross(sides,center-polygon)<-1e-8).any():raise ValueError('damage anchor outside footprint')
        if np.linalg.norm(polygon-center,axis=1).max()>scars[region][2]+1e-6:
            raise ValueError('damage source exceeds qualified chart envelope')
        hulls.append(tuple(map(tuple,polygon.tolist())))
    y,x=np.indices((256,256));region=np.where(x+y<135,0,np.where(x-y<-13,1,2))
    ink=tuple(float(np.asarray(heavy)[region==r].sum())/255*10000/65536 for r in range(3))
    if min(ink)<=0:raise ValueError('empty standard heavy motif')
    return Footprint(tuple(hulls),digest,tuple(feather),tuple(source_hashes),ink)

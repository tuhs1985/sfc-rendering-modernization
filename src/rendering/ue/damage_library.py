"""Versioned offline layout identity and immutable, bounded index pages.

No selection or game access on import. The caller owns publication of a verified
root. An untrusted alias is an index key only, never an output path.
"""
import hashlib
import json
import os
from pathlib import PureWindowsPath
import re
import tempfile
from math import isfinite
from sfc_mod_geometry import ordered_geometry

SCHEMA='sfc.ue.damage-library.v2'
GENERATOR='exterior-atlas.2'
PAGE=65536
FANOUT=48


def encode(value):
    return json.dumps(value,sort_keys=True,allow_nan=False,separators=(',',':')).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(value):
    if not isinstance(value,str) or not re.fullmatch('[0-9a-f]{64}',value):
        raise ValueError('Invalid SHA-256')
    return value


def alias(path):
    path=str(path).replace(chr(92),'/')
    if (not path.lower().endswith('.mod') or PureWindowsPath(path).anchor or
        any(not part or part.endswith(('.',' ')) or ':' in part or chr(0) in part
            for part in path.split('/'))):
        raise ValueError('Expected relative model alias')
    return path.casefold()


def slot(path,lod,family,variant):
    if (any(type(v) is not int or v<0 for v in (lod,family,variant)) or family>2):
        raise ValueError('Invalid layout slot')
    return [alias(path),lod,family,variant]


def scar_factor(span,family):
    """Scale small craft linearly. Larger stations use the approved square-root rule."""
    if not isfinite(span) or span<=0:
        raise ValueError('Invalid hull span')
    ratio=span/305.
    return ratio**.5 if family==1 and ratio>1 else min(1.,ratio)


def layout_key(geometry,lod,scale,family,images,variant,profile,card=None):
    from damage_surface_preparation import SurfacePreparation
    slot('key.mod',lod,family,variant)
    if len(images)!=18:
        raise ValueError('Expected all nine primary and companion pairs')
    # All families contribute to the original support union. Keep companion order.
    prep=SurfacePreparation(profile)
    opts={k:[float(x) for x in v] if isinstance(v,tuple) else float(v)
          for k,v in prep.options.items()}
    return digest(encode(dict(schema=SCHEMA,generator=GENERATOR+('.station-sqrt2' if family==1 else ''),
        geometry=ordered_geometry(geometry,'',lod,scale),family=family,variant=variant,
        options=opts,feather=prep._feather,art=[checked(x) for x in images],
        card=None if card is None else checked(card))))


def entry(path,source,lod,family,variant,key,layout,atlas=None):
    return dict(path=slot(path,lod,family,variant)[0],source=checked(source),
                lod=lod,family=family,variant=variant,key=checked(key),layout=checked(layout),**({} if atlas is None else dict(atlas=checked(atlas))))


def _address(row):
    return slot(row['path'],row['lod'],row['family'],row['variant'])


def safe(path):
    if path.absolute()!=path.resolve() or path.is_symlink() or (
            hasattr(path,'is_junction') and path.is_junction()):
        raise ValueError('Redirected library path')
    return path


def atomic(path,raw):
    safe(path)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as pending:
        try:
            pending.write(raw)
            pending.flush()
            os.fsync(pending.fileno())
        except BaseException:
            pending.close()
            os.unlink(pending.name)
            raise
    try:
        os.replace(pending.name,path)
    finally:
        if os.path.exists(pending.name):
            os.unlink(pending.name)


def store(directory,raw):
    key=digest(raw)
    path=safe(directory/(key+'.json'))
    if not path.is_file() or path.stat().st_size!=len(raw) or path.read_bytes()!=raw:
        atomic(path,raw)
    return key


def read(directory,key,limit):
    path=safe(directory/(checked(key)+'.json'))
    with path.open('rb') as stream:
        raw=stream.read(limit+1)
    if len(raw)>limit or digest(raw)!=key:
        raise ValueError('Invalid library object')
    return json.loads(raw)


def index(directory,rows):
    """Build and verify an immutable tree without switching any active marker."""
    rows=sorted((entry(**r) for r in rows),key=_address)
    if any(_address(a)==_address(b) for a,b in zip(rows,rows[1:])):
        raise ValueError('Duplicate model slot')
    nodes=rows
    leaf=True
    while nodes:
        parents=[]
        for i in range(0,len(nodes),FANOUT):
            group=nodes[i:i+FANOUT]
            raw=encode({'rows' if leaf else 'children':group})
            if len(raw)>PAGE:
                raise ValueError('Index page exceeds bound')
            parents.append(dict(last=_address(group[-1]) if leaf else group[-1]['last'],
                                sha=store(directory,raw)))
        if len(parents)==1:
            break
        leaf=False
        nodes=parents
    result=dict(schema=SCHEMA,count=len(rows),root=parents[0]['sha'] if rows else None)
    if list(entries(directory,result))!=rows:
        raise ValueError('Index round trip failed')
    return result


def entries(directory,marker,query=None):
    if marker['schema']!=SCHEMA or type(marker['count']) is not int or marker['count']<0:
        raise ValueError('Invalid library marker')
    def walk(key,depth):
        if depth>16:
            raise ValueError('Excessive index depth')
        page=read(directory,key,PAGE)
        if 'rows' in page:
            for row in page['rows']:
                if query is None or _address(row)==query:
                    yield entry(**row)
        else:
            for child in page['children']:
                if query is None or query<=child['last']:
                    yield from walk(child['sha'],depth+1)
                    if query is not None:
                        return
    count=0
    if marker['root'] is not None:
        for row in walk(marker['root'],0):
            count+=1
            yield row
    if query is None and count!=marker['count']:
        raise ValueError('Index count mismatch')


def lookup(directory,marker,path,lod,family,variant,source,key):
    matches=list(entries(directory,marker,slot(path,lod,family,variant)))
    if len(matches)==1 and matches[0]['source']==source and matches[0]['key']==key:
        return matches[0]['layout']
    return None


def read_layout(directory,key,sha,faces):
    """Check the serialized chart boundary before reuse or publication."""
    import numpy as np
    data=read(directory,sha,256*1024*1024)
    if (data['schema']!=SCHEMA or data['key']!=checked(key) or
        type(faces) is not int or faces<1 or data['faces']!=faces or not data['charts']):
        raise ValueError('Layout identity mismatch')
    for chart in data['charts']:
        if type(chart['region']) is not int or chart['region'] not in range(3) or not chart['rows']:
            raise ValueError('Invalid scar')
        ids,triangles,coords=zip(*chart['rows'],strict=True)
        bary=np.asarray(triangles,dtype=float)
        uv=np.asarray(coords,dtype=float)
        if (any(type(i) is not int or not 0<=i<faces for i in ids) or
            bary.shape!=(len(ids),3,3) or uv.shape!=(len(ids),3,2) or
            not np.isfinite(uv).all() or not np.isfinite(bary).all() or
            bary.min() < -1e-5 or bary.max()>1.00001 or
            not np.allclose(bary.sum(2),1,atol=1e-6,rtol=0)):
            raise ValueError('Invalid chart mapping')
    return data

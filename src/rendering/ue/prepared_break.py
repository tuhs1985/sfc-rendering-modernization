"""Offline BRK correspondence. Only exact packet matches may use a prepared slice."""
from collections import defaultdict
from itertools import product, groupby
from struct import pack, unpack_from
import hashlib
import json

import damage_library as lib
from sfc_mod_geometry import read


def fingerprint(points, corners):
    h = hashlib.sha256(pack('<II', len(points), len(corners)))
    for p in points:
        h.update(pack('<3f', *p))
    for index, normal, uv in corners:
        h.update(pack('<I5f', index, *normal, *uv))
    return h.hexdigest()


def decode(raw, lod):
    data = bytearray(raw)
    cursor = 44
    groups = []
    while cursor < len(data):
        if len(data)-cursor < 8:
            raise ValueError('Truncated breakup header')
        tag, size = unpack_from('<4sI', data, cursor)
        if cursor + 8 + size > len(data):
            raise ValueError('Truncated breakup file')
        if tag == b'MOD0':
            if size < 16:
                raise ValueError('Truncated breakup mesh')
            n, m = unpack_from('<II', data, cursor+8)
            if size != 16 + 12*n + 112*m:
                raise ValueError('Unexpected breakup mesh')
            ids = []
            for j in range(m):
                base = cursor + 24 + 12*n + 112*j
                labels = set()
                for off in (30, 58, 86):
                    labels.add(unpack_from('<H', data, base+off)[0])
                    data[base+off:base+off+2] = bytes(2)
                if len(labels) != 1:
                    raise ValueError('Mixed fragment triangle')
                ids.append(labels.pop())
            groups.append(ids)
        cursor += 8 + size + (-size)%4
    return read(data)[lod], groups[lod]


def oriented(g, key):
    faces = defaultdict(list)
    for _, start in g.polygons:
        for r in range(3):
            ids = tuple(start+(r+k)%3 for k in range(3))
            faces[tuple(key(g.corners[j]) for j in ids)].append(ids)
    return faces


def correspondence(parent, child):
    """Estimate uniform rest transform, then verify each oriented triangle in 3D."""
    import numpy as np
    def signature(c):
        return tuple(round(x, 5) for x in (*c[1], *c[2]))
    refs = oriented(parent, signature)
    pairs = []
    for _, j in child.polygons:
        hits = refs.get(tuple(map(signature, child.corners[j:j+3])), ())
        if len(hits) == 1:
            pairs.extend((parent.points[parent.corners[i][0]], child.points[child.corners[j+k][0]])
                         for k, i in enumerate(hits[0]))
    if len(pairs) < 9:
        raise ValueError('Insufficient matching anchors')
    x, y = np.array(pairs).transpose(1, 0, 2)
    dx, dy = x-x.mean(0), y-y.mean(0)
    if not (dy*dy).sum():
        raise ValueError('Degenerate breakup geometry')
    scale = float((dx*dy).sum()/(dy*dy).sum())
    offset = x.mean(0)-scale*y.mean(0)
    eps = np.ptp(parent.points, axis=0).max()*1e-6
    if not (eps > 0 and 0 < scale < float('inf')):
        raise ValueError('Invalid breakup transform')
    def cell(pt):
        return tuple(int(v//eps) for v in pt)
    bins = defaultdict(set)
    for p in parent.points:
        bins[cell(p)].add(p)
    points = []
    for p in np.asarray(child.points)*scale+offset:
        near = set()
        for key in product(*(range(v-1,v+2) for v in cell(p))):
            for q in bins.get(key, ()):
                if max(abs(a-b) for a,b in zip(p,q)) <= eps:
                    near.add(q)
        points.append(near.pop() if len(near)==1 else None)
    refs = oriented(parent, lambda c: parent.points[c[0]])
    mapping = []
    for _, j in child.polygons:
        hits = refs.get(tuple(points[c[0]] for c in child.corners[j:j+3]), ())
        mapping.extend(hits[0] if len(hits)==1 else (-1,-1,-1))
    return scale, offset.tolist(), mapping


def cache_path(directory, source, lod, brk):
    return directory/(lib.digest(lib.encode(['break.1',source,lod,brk]))+'.break')


def prepare(directory, game, row, parent):
    path = game/row['path']
    brk = lib.safe(path.with_name(path.stem+'_brk.mod'))
    if not brk.is_file():
        return []
    raw = brk.read_bytes()
    target = lib.safe(cache_path(directory,row['source'],row['lod'],lib.digest(raw)))
    # A previous explicit build may already have verified this exact parent
    # and fragment source. Keep its alignment and warmed mesh together.
    try:
        with target.open('rb') as f:
            saved=f.read(32*1024**2+1)
        if len(saved)<=32*1024**2 and saved[:64]==lib.digest(saved[64:]).encode():
            cached=json.loads(saved[64:])
            if cached['key']==target.stem and cached.get('preload'):
                key=lib.checked(cached['preload'])
                path=lib.safe(directory/(key+'.brkmesh'))
                if path.stat().st_size<=64*1024**2 and lib.digest(path.read_bytes())==key:
                    return [(p['matched'],p['count']) for p in cached['pieces']]
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        pass
    child, ids = decode(raw, row['lod'])
    scale, offset, mapping = correspondence(parent, child)
    pieces = []
    first = 0
    for label, group in groupby(ids):
        count = sum(1 for _ in group)
        if label != len(pieces):
            raise ValueError('Noncontiguous fragment groups')
        sl = slice(first*3,(first+count)*3)
        indices = mapping[sl]
        matched = sum(i>=0 for i in indices)//3
        pieces.append(dict(first=first,count=count,matched=matched,indices=indices,
                           identity=fingerprint(child.points, child.corners[sl])))
        first += count
    import break_preload
    import struct
    preload=None
    try:
        compiled=break_preload.compile_mesh(raw,row['lod'],child,pieces)
        preload=lib.digest(compiled)
        lib.atomic(directory/(preload+'.brkmesh'),compiled)
    except (ArithmeticError,IndexError,KeyError,ValueError,struct.error):
        pass  # Keep verified correspondence for models with unknown materials.
    raw = lib.encode(dict(scale=scale,offset=offset,total=first,pieces=pieces,key=target.stem,preload=preload))
    lib.atomic(target,lib.digest(raw).encode()+raw)
    return [(p['matched'],p['count']) for p in pieces]


def stage(directory, game, binding, atlas):
    path = game/binding.model
    brk = lib.safe(path.with_name(path.stem+'_brk.mod'))
    if not brk.is_file():
        return
    target = lib.safe(cache_path(directory,binding.source,binding.lod,lib.digest(brk.read_bytes())))
    if not target.is_file() or target.stat().st_size > 32*1024**2:
        return
    raw = target.read_bytes()
    if raw[:64] != lib.digest(raw[64:]).encode():
        return
    data = json.loads(raw[64:])
    if data['key'] != target.stem:
        return
    for piece in data['pieces']:
        indices = piece.pop('indices')
        if len(indices)!=3*piece['count'] or any(i < -1 or i >= len(atlas.uv) for i in indices):
            raise ValueError('Invalid prepared corner index')
        piece['uv'] = [atlas.uv[i] if i>=0 else [-1.,-1.] for i in indices]
    atlas.breakup = data
    if data.get('preload'):
        key=lib.checked(data['preload'])
        path=lib.safe(directory/(key+'.brkmesh'))
        if path.is_file() and path.stat().st_size<=64*1024**2:
            raw=path.read_bytes()
            if lib.digest(raw)==key:
                atlas.preload=raw


def initial(asset, meta, parents):
    fragment = meta['fragment']
    index = fragment['index']
    if not 0 <= index < fragment['piece_count'] or fragment['owner_epoch'] != meta['owner_epoch']:
        return None
    identity = fingerprint(asset.positions, asset.corners)
    matches = []
    for revision, atlas in parents:
        data = getattr(atlas,'breakup',None)
        if not data or len(data['pieces'])!=fragment['piece_count'] or data['total']!=fragment['total']:
            continue
        piece = data['pieces'][index]
        if (piece['first']==fragment['first'] and piece['count']==fragment['count']
                and piece['identity']==identity and piece['matched']*2>=piece['count']):
            matches.append((revision, atlas, data, piece))
    if len(matches)!=1:
        return None
    revision, atlas, data, piece = matches[0]
    root = fragment['parent_owner_epoch']
    session = meta['session']
    frame = dict(schema='sfc.ue.damage-rest.v1', session=session, owner_epoch=meta['owner_epoch'],
                 revision=meta['asset']['revision'], root_owner_epoch=root, qualified=True,
                 parent_revision=revision, scale=data['scale'], offset=data['offset'],
                 reason='prepared oriented breakup faces',
                 seed=int.from_bytes(hashlib.sha256(f'{session}:{root}'.encode()).digest()[:4],'little'))
    body = dict(schema='sfc.ue.surface-damage.v1',source_geometry=meta['asset']['geometry_content'],
                uv=piece['uv'], regions=[0]*len(piece['uv']), stats=dict(accepted=1,matched=piece['matched']),
                **atlas.payload)
    body['geometry_key'] = lib.digest(lib.encode(body))
    return dict(ue_damage_projection=frame,ue_surface_damage=body)

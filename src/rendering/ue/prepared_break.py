"""Offline BRK correspondence. Only exact packet matches may use a prepared slice."""
from itertools import groupby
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


def transfer(parent, child):
    """Only explicit preparation imports the spatial solver."""
    from spatial_break import solve
    return solve(parent, child)


def piece_uv(piece, uv):
    """Apply the stored correspondence to the selected variant without a search."""
    import math
    indices = piece['indices']
    if len(indices)!=3*piece['count'] or any(type(i)!=int or i < -1 or i >= len(uv) for i in indices):
        raise ValueError('Invalid prepared corner index')
    result = [uv[i] if i>=0 else [-1.,-1.] for i in indices]
    seen = set()
    for start, rows in piece.get('weights', ()):
        if (type(start)!=int or start%3 or not 0<=start<len(indices) or start in seen or len(rows)!=3):
            raise ValueError('Invalid subface offset')
        seen.add(start)
        first = indices[start]
        if first<0 or first%3 or indices[start:start+3]!=[first,first+1,first+2]:
            raise ValueError('Subface crosses a chart boundary')
        corners = uv[first:first+3]
        for k,weights in enumerate(rows):
            if len(weights)!=3 or not all(0<=w<=1 for w in weights) or not math.isclose(sum(weights),1):
                raise ValueError('Invalid subface weights')
            if all(0<=value<1 for pt in corners for value in pt):
                result[start+k] = [sum(w*q[axis] for w,q in zip(weights,corners)) for axis in (0,1)]
            else:
                result[start+k] = [-1.,-1.]
    return result


def cache_path(directory, source, lod, brk, version='break.2'):
    return directory/(lib.digest(lib.encode([version,source,lod,brk]))+'.break')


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
    scale, offset, mapping, sparse = transfer(parent, child)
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
        weights = [[i-sl.start,sparse[i]] for i in range(sl.start,sl.stop,3) if i in sparse]
        if weights:
            pieces[-1]['weights'] = weights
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
    digest = lib.digest(brk.read_bytes())
    target = lib.safe(cache_path(directory,binding.source,binding.lod,digest))
    if not target.is_file():
        target = lib.safe(cache_path(directory,binding.source,binding.lod,digest,'break.1'))
    if not target.is_file() or target.stat().st_size > 32*1024**2:
        return
    raw = target.read_bytes()
    if raw[:64] != lib.digest(raw[64:]).encode():
        return
    data = json.loads(raw[64:])
    if data['key'] != target.stem:
        return
    for piece in data['pieces']:
        piece['uv'] = piece_uv(piece,atlas.uv)
        del piece['indices']
        piece.pop('weights',None)
    atlas.breakup = data
    if data.get('preload'):
        key=lib.checked(data['preload'])
        path=lib.safe(directory/(key+'.brkmesh'))
        if path.is_file() and path.stat().st_size<=64*1024**2:
            raw=path.read_bytes()
            if lib.digest(raw)==key:
                atlas.preload=raw
                # Cache only owner-independent data on this particular layout.
                # Matching the live piece, range and parent remains mandatory.
                compiled=json.loads(raw)
                if len(compiled['pieces'])==len(data['pieces']):
                    for piece,mesh in zip(data['pieces'],compiled['pieces']):
                        geometry=mesh['geometry']
                        if piece['matched'] and len(piece['uv'])==len(mesh['corners']):
                            piece['prepared_surface']=(geometry,lib.encode(surface_body(geometry,piece,atlas)))
                atlas.break_sources=(game,binding.model,directory,getattr(binding,'break_materials',''))


def initial(asset, meta, parents, *, encoded=False):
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
        # Fracture caps have no parent UVs. Their triangle count cannot veto a verified hull face.
        if (piece['first']==fragment['first'] and piece['count']==fragment['count']
                and piece['identity']==identity and piece['matched']>0):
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
    geometry=meta['asset']['geometry_content']
    cached=piece.get('prepared_surface')
    if encoded and cached and cached[0]==geometry:
        body=cached[1]
    else:
        body=surface_body(geometry,piece,atlas)
    return dict(ue_damage_projection=frame,ue_surface_damage=body)


def surface_body(geometry,piece,atlas):
    body = dict(schema='sfc.ue.surface-damage.v1',source_geometry=geometry,
                uv=piece['uv'], regions=[0]*len(piece['uv']), stats=dict(accepted=1,matched=piece['matched']),
                **atlas.payload)
    body['geometry_key'] = lib.digest(lib.encode(body))
    return body

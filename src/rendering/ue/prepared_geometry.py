"""Portable precomputed ship arrays. Session identities always come from SFC."""
from itertools import groupby
from pathlib import Path
import struct

import damage_mapping
import enhancement_store as store


def _addresses(name, source, levels):
    for lod, level in enumerate(levels):
        for part in level['parts']:
            yield store.recipe('piece' if part['index'] is not None else 'mesh', name, source,
                               lod=lod, part='' if part['index'] is None else str(part['index']))


def _bindings(path, raw, mesh, lod, count):
    from sfc_mod_materials import describe
    rows = describe(path, raw, mesh, lod, count)['materials']
    for row in rows:
        for role in ('diffuse','illumination'):
            texture = row[role]
            if texture and texture['path']:
                # Retain only a sibling name. Never serialize an installation path.
                texture['path'] = Path(texture['path']).name
    return rows


def _current_bindings(path, levels):
    # The model pins material names, not which files still exist beside it.
    # Recheck on build and inspection; live normally uses SFC's exact bindings.
    from sfc_mod_materials import texture_files,binding
    files=texture_files(path)
    for level in levels:
        for row in level['materials']:
            for role in ('diffuse','illumination'):
                link=row[role]
                if link:
                    row[role]=binding(files,link['name'],link['offset'],sibling=True)
    return levels


def _part(block, mesh, start, count, index):
    nv = len(mesh.points)
    corner = 3 * start
    end = 16 + nv * 12
    data = bytearray(block[16:end])
    height = [p[1] for p in mesh.points]
    factor = damage_mapping.scale(max(height), min(height))
    projected = bytearray()
    order = {}
    for j in range(count):
        offset = end + (start+j)*112 + 8
        data += block[offset:offset+20]
        data += struct.pack('<I', j*3)
        normal = struct.unpack_from('<3f', block, offset+8)
        material = mesh.polygons[start+j][0]
        order.setdefault(material, []).extend((j*3, j*3+1, j*3+2))
        for point, _, _ in mesh.corners[corner+j*3:corner+j*3+3]:
            uv = damage_mapping.projected_uv(mesh.points[point], normal, factor)
            projected += struct.pack('<2f', *uv)
    for point, normal, uv in mesh.corners[corner:corner+3*count]:
        data += struct.pack('<I5f', point, *normal, *uv)
    # Same exact float32 identity as mesh_decode, independent of process IDs.
    info = dict(index=index, first=start, faces=count, points=nv, shape=store.digest(data), factor=factor)
    return info, bytes(data + projected + store.encode(list(order.items())))


def _compile(path, raw, split):
    from break_preload import sections
    from sfc_mod_geometry import read
    from prepared_break import decode
    blocks = [b for tag,b in sections(raw) if tag == b'MOD0']
    if not blocks or len(blocks)>128:
        raise ValueError('Missing or excessive mesh levels')
    variants = None if split else read(raw)
    for lod, block in enumerate(blocks):
        if split:
            mesh, labels = decode(raw, lod)
            chunks = [(k, sum(1 for _ in rows)) for k,rows in groupby(labels)]
            if not 1 <= len(chunks) <= 256 or [k for k,_ in chunks] != list(range(len(chunks))):
                raise ValueError('Unsupported fragment ranges')
        else:
            mesh = variants[lod]
            chunks = [(None, len(mesh.polygons))]
        materials = _bindings(path, raw, mesh, lod, len(blocks))
        start = 0
        parts = []
        for index, count in chunks:
            info, payload = _part(block, mesh, start, count, index)
            parts.append(info)
            start += count
            yield lod, info, payload
        yield lod, None, dict(parts=parts, materials=materials, faces=start)


def prepare(build, game, name):
    """Resume verified pieces. A change to image bytes never recompiles the model."""
    name = store.relative(name)
    if not name.startswith('assets/models/') or not name.endswith('.mod'):
        raise ValueError('Expected an installed model')
    path = store.local(game, name)
    raw = store.read(path, store.OBJECT_MAX)
    source = store.digest(raw)
    materials = store.recipe('materials', name, source)
    if build.reuse(materials):
        levels = store.document(build.library.payload(build.entries[store.address(materials)]))['levels']
        if all(build.reuse(r) for r in _addresses(name, source, levels)):
            return _current_bindings(path,levels), True
    levels = []
    for lod, info, payload in _compile(path, raw, name.endswith('_brk.mod')):
        if info is None:
            levels.append(payload)
            continue
        index = info['index']
        r = store.recipe('mesh' if index is None else 'piece', name, source, lod=lod,
                         part='' if index is None else str(index))
        if store.address(r) not in build.entries and not build.reuse(r):
            build.put(r, payload, info)
    if store.address(materials) not in build.entries:
        build.put(materials, store.encode(dict(levels=levels)))
    return levels, False


def _unpack(raw, info):
    """Read stored arrays and check every index before exposing it to either renderer."""
    import json
    from math import isfinite
    nv, nf = info['points'], info['faces']
    if type(nv) is not int or type(nf) is not int or not 0<nv<=65536 or nf<1:
        raise ValueError('Invalid prepared counts')
    a = nv*12
    b = a+nf*24
    c = b+nf*72
    d = c+nf*24
    if d>=len(raw) or store.digest(raw[:c]) != info['shape']:
        raise ValueError('Invalid prepared geometry')
    points = list(struct.iter_unpack('<3f',raw[:a]))
    faces = list(struct.iter_unpack('<II3fI',raw[a:b]))
    corners = [(i,(x,y,z),(u,v)) for i,x,y,z,u,v in struct.iter_unpack('<I5f',raw[b:c])]
    projected = tuple(struct.iter_unpack('<2f',raw[c:d]))
    if (any(not all(map(isfinite, p)) for p in points)
            or any(i>=nv or not all(map(isfinite,n+uv)) for i,n,uv in corners)
            or any(not all(map(isfinite,uv)) for uv in projected)):
        raise ValueError('Invalid prepared coordinates')
    order = tuple((k,tuple(values)) for k,values in json.loads(raw[d:]))
    polys = []
    for k,(size,group,x,y,z,first) in enumerate(faces):
        if size!=3 or first!=3*k or not all(map(isfinite,(x,y,z))):
            raise ValueError('Invalid prepared triangle')
        polys.append((group,first))
    if (len(dict(order))!=len(order) or sum(len(ids) for _,ids in order)!=3*nf
            or any(i>=3*nf or i<0 or polys[i//3][0]!=k for k,ids in order for i in ids)
            or len({i for k,ids in order for i in ids})!=3*nf):
        raise ValueError('Invalid prepared index order')
    return dict(points=points, polygons=polys, corners=corners, prepared_uv=projected,
                indices_by_group=order, geometry_sha256=info['shape'])


def _catalogue(prepared, game, name):
    name = store.relative(name)
    key = store.recipe('materials', name, '0'*64)
    snap = prepared.snapshot
    if store.address(key) not in snap.entries:
        return None
    raw = store.read(store.local(game, name), store.OBJECT_MAX)
    source = store.digest(raw)
    hit = snap.get(dict(key, source=source))
    if hit:
        return source, store.document(hit[0])['levels']
    return None


def _load(prepared, name, source, lod, info):
    index = info['index']
    request = store.recipe('mesh' if index is None else 'piece',name,source,lod=lod,
                           part='' if index is None else str(index))
    hit = prepared.snapshot.get(request)
    if not hit or hit[1]!=info:
        raise ValueError('Unusable prepared part')
    return _unpack(hit[0], info)


def inspection(prepared, game, name, lod=0):
    """Inspector may inspect a loose file. Only installed intact matches use this path."""
    try:
        source, levels = _catalogue(prepared, game, name)
        level = _current_bindings(store.local(game,name),levels)[lod]
        info, = level['parts']
        if info['index'] is not None:
            return None
        arrays = _load(prepared, name, source, lod, info)
        model = store.local(game, name)
        for row in level['materials']:
            for role in ('diffuse','illumination'):
                link = row[role]
                if link and link['path']:
                    if '/' in store.relative(link['path']):
                        return None
                    file = store.local(model.parent, link['path'])
                    if not file.is_file():
                        return None
                    link['path'] = str(file)
        prepared.count('hit.mesh')
        return dict(model=str(model),lod=lod,levels=len(levels),materials=level['materials'],**arrays)
    except store.INVALID + (struct.error,):
        return None


def _wire_shape(packet, header):
    """Compare every rendered word, excluding native padding, pointers and fragment labels."""
    import numpy as np
    import hashlib
    nv,nf,nc = header[16:19]
    a = 256+nv*12
    digest = hashlib.sha256(packet[256:a])
    faces = np.frombuffer(packet,'<u4',nf*9,offset=a).reshape(nf,9)
    digest.update(faces[:,[0,1,2,3,4,6]].tobytes())
    corners = np.frombuffer(packet,'<u4',nc*7,offset=a+nf*36).reshape(nc,7)[:,:6].copy()
    corners[:,0] &= 65535
    digest.update(corners.tobytes())
    return digest.hexdigest()


def _matches(level, refs, groups, used, directory):
    resources = {r['id']:store.relative(r['filename']) for r in refs['resources']}
    if set(used) != {g['group'] for g in groups}:
        return False
    for g in groups:
        m = level['materials'][g['group']]
        if g['flags']!=m['flags']:
            return False
        for key, role in [('primary','diffuse'),('secondary','illumination')]:
            if key=='secondary' and not g['flags']&32:
                continue
            file = m[role]['path']
            if not file or resources.get(g[key]) != store.relative(directory+'/'+file):
                return False
    return True


def live(prepared, game, packet, header, refs, groups):
    """Called after transport bounds, checksum and current resource checks."""
    kind = 'piece' if header[13]==0x42ea92 else 'mesh'
    try:
        name = store.relative(refs['model_filename'])
        source, levels = _catalogue(prepared, game, name)
        shape = _wire_shape(packet, header)
        piece = refs['break_piece'] if kind=='piece' else None
        index = piece['index'] if piece else None
        hits = [(lod,level,part) for lod,level in enumerate(levels) for part in level['parts']
                if part['index']==index and part['shape']==shape and part['points']==header[16]
                and part['faces']==header[17]]
        if len(hits)!=1:
            raise ValueError('No unique prepared LOD')
        lod,level,info = hits[0]
        if piece and (piece['first']!=info['first'] or piece['count']!=info['faces']
                      or piece['piece_count']!=len(level['parts']) or piece['total']!=level['faces']):
            raise ValueError('Different fragment partition')
        if header[29]==1:
            upper,lower = struct.unpack_from('<2f',packet,27*4)
            if damage_mapping.scale(upper,lower)!=info['factor']:
                raise ValueError('Different projection scale')
        arrays = _load(prepared,name,source,lod,info)
        match=(refs,groups,dict(arrays['indices_by_group']),name.rsplit('/',1)[0])
        if not _matches(level,*match):
            _current_bindings(store.local(game,name),[level])
            if not _matches(level,*match):
                raise ValueError('Different source materials')
        if header[29]!=1:
            arrays['prepared_uv'] = ()
        arrays['prepared_model']=(name,source,lod)
        prepared.count('hit.'+kind)
        return arrays
    except store.INVALID + (struct.error, ImportError):
        prepared.count('miss.'+kind)
        return None

"""Compile BRK slices offline. Reuse parent and independently prepared fracture materials."""
import hashlib
import json
from pathlib import PurePosixPath
from struct import pack, unpack_from
import damage_library as lib
import damage_mapping


def sections(raw):
    offset = 44
    while offset < len(raw):
        tag, size = unpack_from('<4sI', raw, offset)
        offset += 8
        yield tag, memoryview(raw)[offset:offset+size]
        offset += size + (-size)%4


def materials(raw):
    chunks = dict(sections(raw))
    names = bytes(chunks[b'STRS'])
    table = chunks[b'MATS']
    def name(i):
        return names[i:names.index(b'\0',i)].decode('ascii').casefold()
    rows = []
    pos = 0
    while pos < len(table):
        flags, _, _, _, _, _, primary = unpack_from('<7I',table,pos)
        pos += 28
        if flags not in (3,5,35,37):
            raise ValueError('Unsupported breakup material flags')
        secondary = None
        if flags & 32:
            secondary = name(unpack_from('<I',table,pos+4)[0])
            pos += 8
        rows.append((flags,name(primary),secondary))
    return rows


def compile_mesh(raw, lod, child, pieces):
    """Reproduce mesh_decode and source_reader identities with the stored float32 bits."""
    block = [v for tag,v in sections(raw) if tag==b'MOD0'][lod]
    mats = materials(raw)
    heights = [p[1] for p in child.points]
    factor = damage_mapping.scale(max(heights),min(heights))
    end = 16+len(child.points)*12
    result = []
    for piece in pieces:
        start,count = piece['first'],piece['count']
        digest = hashlib.sha256(block[16:end])
        groups = {}
        uv = []
        corners = child.corners[3*start:3*(start+count)]
        for j in range(count):
            face = end+(j+start)*112+8
            digest.update(block[face:face+20])
            digest.update(pack('<I',3*j))
            normal = unpack_from('<3f',block,face+8)
            material = child.polygons[j+start][0]
            group = groups.setdefault(material,[])
            for k in range(3*j,3*j+3):
                group.append(k)
                uv.append(damage_mapping.projected_uv(child.points[corners[k][0]],normal,factor))
        for index,normal,tex in corners:
            digest.update(pack('<I5f',index,*normal,*tex))
        geometry = lib.digest(digest.digest()+b'sfc.damage-uv.v1'+b''.join(pack('<2f',*v) for v in uv))
        result.append(dict(geometry=geometry,corners=corners,damage_uv=uv,
                           materials=[(m,*mats[m],indices) for m,indices in groups.items()]))
    return lib.encode(dict(points=child.points,pieces=result))


def definitions(compiled, parent, asset, meta, *, partial=False):
    # BRK material IDs can be reordered. Match names, roles and original image hashes.
    by_name = {}
    for row in asset.groups:
        _,_,primary,_,secondary,_,_=row
        key = (PurePosixPath(primary).stem.casefold(),
               PurePosixPath(secondary).stem.casefold() if secondary else None)
        if key in by_name and by_name[key][2:]!=row[2:]:
            raise ValueError('Ambiguous breakup texture')
        by_name[key]=row
    source = {v['group']:v for v in parent['groups']}
    for piece in compiled['pieces']:
        if partial and any((p,s) not in by_name for _,_,p,s,_ in piece['materials']):
            continue
        groups, indices, binding = [],[],[]
        for m,flags,primary,secondary,order in piece['materials']:
            row = by_name[primary,secondary]
            binding.append((m,flags,*row[2:]))
            groups.append(dict(source[row[0]],group=m,flags=flags,
                               first_index=len(indices),index_count=len(order)))
            indices.extend(order)
        geometry = piece['geometry']
        content = lib.digest(bytes.fromhex(geometry)+lib.encode(binding))
        definition = dict(meta,positions=compiled['points'],corners=piece['corners'],indices=indices,
                          groups=groups,damage_uv=piece['damage_uv'],
                          damage_mapping_policy='sfc.polygon-normal-projection.v1',
                          asset=dict(meta['asset'],geometry_content=geometry,content=content))
        for k in ('images','ue_roughness','ue_emission','ue_emission_policy'):
            if k in parent:
                definition[k]=parent[k]
        if 'ue_image_pack' in parent:
            definition['ue_image_pack']=dict(parent['ue_image_pack'],parent_content=asset.content)
        yield content,definition


def publish(folder, stem, meta, asset, atlas, publisher=None):
    if not getattr(atlas,'preload',None):
        return []
    parent = json.loads((folder/(stem+'.json')).read_bytes())
    if 'asset_reference' in parent:
        path = folder/parent['asset_reference']
        if path.parent!=folder:
            raise ValueError('Unexpected parent reference')
        parent=json.loads(path.read_bytes())
    if parent['asset']['content']!=asset.content or parent['session']!=meta['session']:
        raise ValueError('Unexpected parent identity')
    compiled=json.loads(atlas.preload)
    if publisher and hasattr(atlas,'break_sources'):
        import break_materials
        try:
            parent,asset=break_materials.extend(folder,parent,asset,atlas,compiled,publisher)
        except break_materials.store.INVALID:
            pass  # The original parent still qualifies for independent pieces.
    result=[]
    for content,definition in definitions(compiled,parent,asset,meta,partial=True):
        path=folder/(content+'.warm')
        if not path.exists():
            lib.atomic(path,lib.encode(definition))
        result.append(content)
    return result

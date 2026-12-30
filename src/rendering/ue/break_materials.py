"""Prepare fracture artwork offline and bind verified pixels on the deferred worker."""
from pathlib import Path
from types import SimpleNamespace
import os
import shutil
import tempfile

import damage_library as lib
import enhancement_store as store
from asset_budget import DEFAULT_BUDGET
from prepared_materials import MaterialBuilder, PreparedMaterials
from sfc_mod_materials import texture_files


def _name(model, files, stem):
    hits = files.get(stem, ())
    if len(hits) != 1:
        raise ValueError('Missing or ambiguous fracture texture')
    return store.relative(model.rsplit('/',1)[0]+'/'+hits[0].name)


def prepare(directory, game, rows, profile, check, warn):
    """Damage-only preparation shares the normal blob store without selecting a generation."""
    from break_preload import materials
    from prepared_break import decode
    from sfc_mod_geometry import read
    library = store.Library(directory.parents[2])
    with library.build() as build:
        builder = MaterialBuilder(build,game,profile,warn)
        for row in rows:
            check()
            name, lod = row['path'], row['lod']
            child = store.local(game,name[:-4]+'_brk.mod')
            if not child.is_file():
                continue
            try:
                raw = store.read(child,store.OBJECT_MAX)
                parent = store.read(store.local(game,name),store.OBJECT_MAX,row['source'])
                def used(data,mesh):
                    table = materials(data)
                    return {table[m][1:] for m,_ in mesh.polygons}
                extra = used(raw,decode(raw,lod)[0])-used(parent,read(parent)[lod])
                if not extra:
                    continue
                files = texture_files(child)
                for pair in sorted(extra,key=str):
                    for i,stem in enumerate(pair):
                        if stem:
                            try:
                                builder.add(_name(name,files,stem),i==0)
                            except store.INVALID as exc:
                                warn(f'{name} / {stem}: {exc}')
            except store.INVALID as exc:
                warn(f'{name}: {exc}')
        if not build.entries:
            return None
        builder.verify()
        raw = store.encode(dict(schema=store.SCHEMA,mods=[],entries=build.entries))
        key = store.digest(raw)
        lib.atomic(directory/(key+'.brktex'),raw)
        return key


def _legacy(directory,key):
    raw = store.read(directory/(store.checked(key)+'.brktex'),store.INDEX_MAX,key)
    snapshot = store.Snapshot(store.Library(directory.parents[2]),key,store.document(raw))
    return PreparedMaterials(snapshot)


def _image(prepared,game,name):
    source = store.digest(store.read(store.local(game,name),DEFAULT_BUDGET.encoded_image_bytes))
    hit = prepared.image(name,source)
    if not hit:
        raise ValueError('Unprepared or changed fracture texture')
    raw,info = hit
    sha = store.digest(raw)
    desc = dict(file=sha+'.bgra',sha256=sha,original_sha256=source,
                width=info['width'],height=info['height'])
    return desc,raw


def _pack(folder,content,index,payloads):
    # UE accepts one pack per definition. Never append to the live parent file.
    offsets = dict(index['offsets'])
    extra = {k:v for k,v in payloads.items() if k not in offsets}
    if not extra:
        return content,index
    key = lib.digest(lib.encode([content,index,sorted(extra)]))
    dest = lib.safe(folder/(key+'.sfcimg'))
    with tempfile.NamedTemporaryFile(dir=folder,delete=False) as out:
        pending = Path(out.name)
    try:
        with lib.safe(folder/(lib.checked(content)+'.sfcimg')).open('rb') as src, pending.open('wb') as out:
            shutil.copyfileobj(src,out)
            if out.tell()!=index['bytes']:
                raise ValueError('Truncated parent pack')
            for name in sorted(extra):
                offsets[name]=out.tell()
                out.write(extra[name])
            size=out.tell()
        os.replace(pending,dest)
        return key,dict(version=1,bytes=size,offsets=offsets)
    finally:
        pending.unlink(missing_ok=True)


def extend(folder,parent,asset,atlas,compiled,publisher):
    """Build a private material table. Identity still uses original source hashes."""
    def stem(path):
        return Path(path).stem.casefold() if path else None
    known = {(stem(g[2]),stem(g[4])) for g in asset.groups}
    needed = {(p,s) for item in compiled['pieces'] for _,_,p,s,_ in item['materials']}-known
    if not needed or not asset.groups:
        return parent,asset
    game,model,directory,key = atlas.break_sources
    prepared = publisher.enhancements
    if not prepared:
        if not key:
            return parent,asset
        prepared = _legacy(directory,key)
    files = texture_files(store.local(game,model))
    groups = list(asset.groups)
    table = list(parent['groups'])
    images = dict(parent['images'])
    rough = dict(parent.get('ue_roughness',{}))
    emission = dict(parent.get('ue_emission',{}))
    payloads = {}
    role, = {g[6] for g in groups}
    for a,b in sorted(needed,key=str):
        try:
            first = _name(model,files,a)
            second = _name(model,files,b) if b else None
            desc,raw = _image(prepared,game,first)
            light = _image(prepared,game,second) if second else None
            derived = None
            if publisher.roughness.enabled:
                image = SimpleNamespace(filename=first,decoded_sha256=desc['sha256'],
                                        original_sha256=desc['original_sha256'],
                                        width=desc['width'],height=desc['height'])
                derived = prepared.roughness(image,publisher.roughness.values)
                if not derived or lib.digest(derived[1])!=derived[0]['sha256']:
                    continue
        except store.INVALID:
            continue
        # UE has its own pack. The bridge still needs the original identities
        # when it validates the incoming mesh on the first live frame.
        warm=getattr(publisher,'warm_break_image',None)
        if warm:
            warm(first)
            if light:
                warm(second)
        images[first] = desc
        payloads[desc['file']] = raw
        if derived:
            rough[first] = derived[0]
            payloads[derived[0]['file']] = derived[1]
        gid = max(g[0] for g in groups)+1
        sha = light[0]['original_sha256'] if light else None
        groups.append((gid,0,first,desc['original_sha256'],second,sha,role))
        entry = dict(group=gid,primary=dict(filename=first),secondary_filename=second,
                     secondary_sha256=sha,secondary_role_evidence=role)
        if light and publisher.emission:
            entry['ue_emission_image']=second
            emission[second]=light[0]
            payloads[light[0]['file']]=light[1]
        table.append(entry)
    if not payloads:
        return parent,asset
    result = dict(parent,groups=table,images=images)
    if rough:
        result['ue_roughness']=rough
    if emission:
        result.update(ue_emission=emission,ue_emission_policy='active-secondary-original.v1')
    content = asset.content
    if 'ue_image_pack' in parent:
        content,result['ue_image_pack'] = _pack(folder,content,parent['ue_image_pack'],payloads)
    else:
        for filename,raw in payloads.items():
            if filename not in (lib.digest(raw)+'.bgra','roughness-'+lib.digest(raw)+'.bgra'):
                raise ValueError('Invalid loose texture')
            if not (folder/filename).exists():
                lib.atomic(folder/filename,raw)
    return result,SimpleNamespace(content=content,groups=groups)

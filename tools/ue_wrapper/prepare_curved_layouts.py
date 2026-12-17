"""Prepare verified UE development layouts outside the game process."""
import argparse
import hashlib
import sys
import tempfile
from pathlib import Path
import json
import numpy as np
import compare_local_damage as m
import check_local_joints as j
from damage_projection_alignment import Mesh
from damage_surface import build
from damage_surface_preparation import SurfacePreparation
import curved_layout as cache

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/runtime'))
q = m.q
w = j.w


def prepare(record, name, root, seed, turn, options, footprint, atlas):
    packet = w.ROOT / record['packet']
    raw = packet.read_bytes()
    refs = packet.with_suffix('.json').read_bytes()
    decoded = w.decode_mesh(raw,refs)
    model = Mesh(decoded['points'], [[decoded['corners'][start+i][0] for i in range(3)]
                                     for _,start in decoded['polygons']])
    s,p = [json.loads((root/f'{name}.{kind}.json').read_bytes()) for kind in ('input','proxy')]
    if (w.digest(raw)!=record['packet_sha256'] or w.digest(refs)!=s['references_sha256']
        or w.digest(raw)!=s['packet_sha256'] or w.geometry_digest(s)!=p['input_sha256']
        or not p['valid'] or p['created_boundary_count']):
        raise ValueError('unverified joint')
    c = q.qualify(s,p)
    ids = np.asarray(s['original_face_ids'])
    np.testing.assert_array_equal(np.asarray(model.positions)[np.asarray(model.triangles)[ids]],
                                  c.source_positions[c.source_triangles])
    scale = s['metres_per_unit']
    surface = q.Surface(p['positions'],p['triangles'],scale)
    tile = options['tile']
    patch = m.chart(surface,seed,2,tile,q._basis(options['rotation']),footprint,turn=np.deg2rad(turn))
    source = m.transfer(c,*patch,2)
    metrics = m.measure(scale,c,surface,np.asarray(s['component_ids'])[c.source_face_ids],
                        c.proxy_positions*scale,atlas,2,tile,source,patch)
    if not metrics['both'] or max(metrics['max_masked_jump'])>.08 or max(metrics['distorted_m2'])>0:
        raise ValueError('joint no longer matches proof')
    baseline = build(model,**options,footprint=footprint)
    chart,active = source
    used = set(ids[active])
    uv = np.array(baseline.uv).reshape(-1,3,2)
    regions = np.array(baseline.regions).reshape(-1,3)
    removed = [mark for mark in baseline.placements if not used.isdisjoint(mark.faces)]
    for mark in removed:
        uv[list(mark.faces)] = 0
        regions[list(mark.faces)] = -1
    uv[ids[active]] = chart[active]
    regions[ids[active]] = 2
    key = cache.identity(model,options,footprint)
    stats = dict(curved=name,accepted=len(baseline.placements)-len(removed)+1,
                 replaced_stamps=len(removed),curved_faces=len(used),seed=seed,turn=turn,
                 layout_version=8,footprint_digest=footprint.digest)
    if name == 'fca-join':
        from fca_contacts import extend, add_coverage
        if key != '361f1d677013405fbaa1a40f1509b8b440de00ea6dadb5f61f59a6722bfcade6':
            raise ValueError('FCA contacts require the qualified packing proof layout')
        previous = uv.copy()
        before, after = extend(model, uv, regions, atlas, tile)
        stats.update(accepted=stats['accepted']-2, merged_pylon_stamps=2,
                     curved_faces=len(used.union(np.flatnonzero((previous!=uv).any((1,2))))),
                     contact_pairs=len(after), original_contact_pairs=len(before),
                     max_contact_jump=max(row['jump'] for row in after.values()))
        added = add_coverage(model, uv, regions, q._basis(options['rotation']), footprint, atlas)
        stats.update(accepted=stats['accepted']+added, extra_stamps=added)
    data = json.dumps(dict(key=key,uv=uv.reshape(-1,2).tolist(),regions=regions.ravel().tolist(),
                           stats=stats),allow_nan=False,separators=(',',':')).encode()
    return key, model, data


def publish(path, data):
    if not cache.contained(path):
        raise ValueError('Wrapper data path is redirected')
    path.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as handle:
        pending = Path(handle.name)
        try:
            handle.write(data)
            handle.close()
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)


def activate(directory, layouts):
    entries = {}
    for key,model,data in layouts:
        digest = hashlib.sha256(data).hexdigest()
        publish(directory/(digest+'.json'),data)
        if key in entries or cache.read_entry(directory,key,digest,model) is None:
            raise ValueError('Duplicate or invalid curved layout')
        entries[key] = digest
    if not entries:
        raise ValueError('No verified layouts')
    publish(directory/'enabled.json',json.dumps(dict(schema=cache.SCHEMA,layouts=entries)).encode())


def generate():
    atlas,cfg = q.textures()
    options = SurfacePreparation({'values':cfg}).options
    manifest = q.ROOT/'artifacts/ue-foundation/Shipping/density-correction-20261211/deferred-gpu/delayed/damage-source.json'
    fp = q.load(manifest,cfg['damage_feather_start_percent']/100,cfg['damage_feather_percent']/100)
    records = {w.Path(r['model']).stem:r for r in json.loads(w.AUDIT.read_text())['results']}
    for model,name,root,seed,turn in [('fca','fca-join',q.OUT,2712,0),('fbch','fbch-25-46',j.OUT,1904,270)]:
        print(f'Preparing {model.upper()}...',flush=True)
        yield prepare(records[model],name,root,seed,turn,options,fp,atlas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','status','disable'],nargs='?',default='status')
    action = parser.parse_args().action
    directory = cache.root()
    if not cache.contained(directory):
        raise ValueError('Wrapper data path is redirected')
    print(directory)
    if action == 'prepare':
        activate(directory,generate())
    elif action == 'disable':
        (directory/'enabled.json').unlink(missing_ok=True)
    entries = cache.selection(directory)
    if entries:
        print(f'Curved damage enabled for {len(entries)} prepared layouts. Other models use ordinary stamps.')
    else:
        print('Curved damage off. Ordinary mapping remains available.')


if __name__ == '__main__':
    main()

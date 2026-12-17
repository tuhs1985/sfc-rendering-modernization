"""Offline diagnostic only. Reuse the isolated WrapSkin commandlet on captured pairs."""
import json
from pathlib import Path
import numpy as np
import qualify_wrap_skin as w

OUT = w.OUT.parent / 'local-joints-20261212'
CASES = {'fca': [(18,26), (1,15), (1,21), (8,21), (0,11), (11,12), (0,4), (0,12), (4,15), (6,15), (15,35), (15,22), (4,6), (26,45), (26,29)], 'fbch': [(25,46), (13,25), (8,43), (26,31), (11,15), (8,22), (13,31), (8,26), (11,29), (26,43), (18,27), (26,28)],
         'fcv': [(1,3), (0,1), (1,8), (1,10), (3,8), (5,8), (1,6), (6,10), (0,10)], 'rln': [(0,3)]}


def prepare():
    OUT.mkdir(exist_ok=True)
    names = []
    for record in json.loads(w.AUDIT.read_text())['results']:
        model = Path(record['model']).stem
        if model not in CASES:
            continue
        packet = w.ROOT / record['packet']
        raw = packet.read_bytes()
        if w.digest(raw) != record['packet_sha256']:
            raise ValueError('packet hash mismatch')
        refs = packet.with_suffix('.json').read_bytes()
        mesh = w.decode_mesh(raw, refs)
        faces = [[mesh['corners'][start+i][0] for i in range(3)] for _,start in mesh['polygons']]
        points, faces, _ = w.split_fans(mesh['points'], faces)
        labels = w.topology(points, faces)['component_ids']
        for pair in CASES[model]:
            name = '%s-%d-%d' % (model, *pair)
            subset = np.flatnonzero(np.isin(labels, pair))
            ids, local = np.unique(np.asarray(faces)[subset], return_inverse=True)
            s = w.export(OUT, name, np.asarray(points)[ids].tolist(), local.reshape(-1,3).tolist(),
                         packet_sha256=w.digest(raw), geometry_sha256=mesh['geometry_sha256'],
                         original_face_ids=subset.tolist(), references_sha256=w.digest(refs),
                         full_extent=float(np.ptp(points, axis=0).max()))
            if len(s['components']) != 2:
                raise ValueError('component pair changed')
            names.append(name)
    return names

def check(name, atlas, axes, fp, tile):
    import compare_local_damage as m
    q = m.q
    s, p = [json.loads((OUT / f'{name}.{kind}.json').read_bytes()) for kind in ('input','proxy')]
    if any(s[k] != p[k] for k in ('input_sha256','packet_sha256','geometry_sha256')) or w.geometry_digest(s) != s['input_sha256']:
        raise ValueError('stale pair')
    if not p['valid'] or p['created_boundary_count']:
        return dict(result='cut rejected', error=p['error'], boundaries=p['created_boundary_count'])
    try:
        c = q.qualify(s,p)
    except ValueError as exc:
        return dict(result='correspondence rejected', error=str(exc))
    group = np.asarray(s['component_ids'])[c.source_face_ids]
    scale = s['metres_per_unit']
    xyz = c.proxy_positions * scale
    surface = q.Surface(p['positions'],p['triangles'],scale)
    seams = [fs for fs in surface.edges.values() if len(fs)==2 and group[fs[0]] != group[fs[1]]]
    if not seams:
        return dict(result='no joint')
    indexed = w.edges(p['triangles'])
    raw = {edge:[i for i,_ in uses] for edge,uses in indexed.items()
           if len(uses)==2 and group[uses[0][0]] != group[uses[1][0]]}
    created = {tuple(sorted(pair)) for pair in p['new_edges']}
    cut = [fs for e,fs in raw.items() if e in created]
    from collections import Counter
    rejects = Counter()
    def painted(edges, source, region):
        count = 0
        for edge,faces in edges.items():
            uv,mask = source
            sides = []
            for f in faces:
                parent = c.source_face_ids[f]
                local = [p['triangles'][f].index(i) for i in edge]
                corners = c.barycentric[f,local] @ uv[parent].astype(np.float32)
                alpha = q.sample(atlas[...,3::8],np.linspace(*corners,129),region if mask[parent] else -1)
                sides.append(alpha > 1/255)
            count += int(np.any(sides[0] & sides[1],axis=1).sum())
        return count
    alternatives = []
    best = None
    mass = 0.
    probes = np.random.default_rng(17).dirichlet([1,1,1],32)
    tri = xyz[c.proxy_triangles]
    areas = np.linalg.norm(np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0]), axis=1)/2
    for seed in sorted({i for fs in (cut or seams) for i in fs}, key=lambda i:(-areas[i],i))[:40]:
        trials = [(0,0), (2,0), (1,0)]
        # Diagnostic follow-up for the original region-2 discontinuity only.
        if name == 'fbch-25-46':
            trials.extend((2,angle) for angle in (90,180,270))
        for region,angle in trials:
            try:
                patch = m.chart(surface,seed,region,tile,axes,fp,turn=np.deg2rad(angle))
            except (ValueError,np.linalg.LinAlgError) as exc:
                rejects[str(exc)] += 1
                continue
            uv,active = patch
            if not any(active[fs].all() for fs in (cut or seams)):
                rejects['no crossing'] += 1
                continue
            alpha = q.sample(atlas[...,19:20],probes @ uv[active],region).mean((1,2))
            score = np.bincount(group[active], weights=areas[active]*alpha,minlength=2).min()
            if cut and score > 0:
                transfer = m.transfer(c,*patch,region)
                hits = painted({e:fs for e,fs in raw.items() if e in created},transfer,region)
                if hits:
                    stats = m.measure(scale,c,surface,group,xyz,atlas,region,tile,transfer,patch)
                    alternatives.append(dict(seed=seed, region=region, angle=angle, paired_cut=hits, area=score,
                        worst_jump=max(stats['max_masked_jump']), one_side=stats['one_side'],
                        scales=stats['scale_range'], max_texels=stats['max_paired_texels']))
            if not angle and score > mass:
                mass = score
                best = seed,region,patch
    result = dict(alternatives=alternatives, seams=len(seams), rejected=dict(rejects))
    if best is None:
        return dict(result, result='no two-sided stamp')
    seed,region,patch = best
    source = m.transfer(c,*patch,region)
    metrics = m.measure(scale,c,surface,group,xyz,atlas,region,tile,source,patch)
    result.update(indexed_edges=len(raw), indexed_both=painted(raw,source,region),
                  new_cut_both=painted({e:fs for e,fs in raw.items() if e in created},source,region))
    original = q.Surface(s['positions'],s['triangles'],scale)
    try:
        base = m.chart(original,c.source_face_ids[seed],region,tile,axes,fp,c.barycentric[seed].mean(0))
    except (ValueError,np.linalg.LinAlgError) as exc:
        result['baseline'] = dict(rejected=str(exc))
    else:
        result['baseline'] = m.measure(scale,c,surface,group,xyz,atlas,region,tile,base,patch)
    return dict(result, result='measured', seed=seed, region=region, **metrics)


def controls(q, atlas, axes, fp, tile):
    import compare_local_damage as m
    tests = {}
    for kind in ('gap','thin'):
        # Same stamp. Front face is wide enough to fit a scar. The second
        # surface is a millimetre away, either detached or joined at the rim.
        points, faces = w.box((0,0,0),(120,120,.001))
        if kind == 'gap':
            faces = faces[:4]
            faces[2:] = [face[::-1] for face in faces[2:]]
        surface = q.Surface(points,faces,1.)
        for seed,anchor in [(0,None),(1,None),(0,[.47,.47,.06]),(1,[.06,.47,.47])]:
            key = f'{kind}-{seed}-' + ('edge' if anchor else 'middle')
            try:
                uv,active = m.chart(surface,seed,2,tile,axes,fp,anchor=anchor)
            except ValueError as exc:
                tests[key] = str(exc)
                continue
            probes = np.random.default_rng(99).dirichlet([1,1,1],1024)
            samples = q.sample(atlas[...,3::8],probes @ uv,np.where(active[:,None],2,-1))
            if not samples[:2].any():
                raise ValueError('missing positive control')
            tests[key] = dict(reverse_active=bool(active[2:4].any()),
                              reverse_painted=int((samples[2:4].max(2)>1/255).sum()))
    return tests


def evaluate():
    import qualify_wrap_mapping as q
    atlas,cfg = q.textures()
    axes = q._basis(tuple(cfg['damage_projection_rotation_'+k] for k in 'xyz'))
    manifest = q.ROOT/'artifacts/ue-foundation/Shipping/density-correction-20261211/deferred-gpu/delayed/damage-source.json'
    fp = q.load(manifest,cfg['damage_feather_start_percent']/100,cfg['damage_feather_percent']/100)
    tile = cfg['damage_projection_tile']
    results = {}
    for model,pairs in CASES.items():
        for i,j in pairs:
            name = f'{model}-{i}-{j}'
            results[name] = check(name,atlas,axes,fp,tile)
    return dict(controls=controls(q,atlas,axes,fp,tile),tile=tile, atlas=w.digest(atlas.tobytes()), results=results)


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['--prepare']:
        print('+'.join(prepare()))
    elif not sys.argv[1:]:
        print(json.dumps(evaluate(),indent=2,allow_nan=False))
    else:
        raise SystemExit('Use --prepare before WrapSkin or no arguments after it.')

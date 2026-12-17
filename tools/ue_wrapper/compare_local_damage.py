"""Offline forced FCA seam comparison. No game, runtime bindings or profile writes."""
from hashlib import sha256
import json
from time import perf_counter

import numpy as np
import qualify_wrap_mapping as q
from damage_footprint import intersects, edge_intersections


def planar(surface, xyz, seed, frame, center, tile, hull):
    """One common tangent frame, reachable through painted, two-sided edges only."""
    tri = xyz[[surface.faces[i] for i in range(len(surface.faces))]]
    edges = tri[:, 1:] - tri[:, :1]
    normals = np.cross(edges[:, 0], edges[:, 1])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    tangent = edges[seed, 0] / np.linalg.norm(edges[seed, 0])
    basis = np.stack([tangent, np.cross(normals[seed], tangent)], axis=1)
    uv = (tri - tri[seed].mean(0)) @ basis @ frame / tile + center
    pixels = uv * 256 - .5
    eligible = intersects(pixels, hull) & (normals @ normals[seed] > 1e-7)
    crosses = edge_intersections(pixels, hull)
    reached = np.zeros(len(tri), dtype=bool)
    stack = [seed]
    while stack:
        face = stack.pop()
        if reached[face] or not eligible[face]:
            continue
        reached[face] = True
        ids = surface.faces[face]
        for j in np.flatnonzero(crosses[face]):
            adjacent = surface.edges[tuple(sorted((ids[j], ids[(j+1) % 3])))]
            if len(adjacent) == 2:
                stack.extend(adjacent)
    return uv, reached


def chart(surface, seed, region, tile, axes, footprint, anchor=None, turn=0):
    unfolded = q._shape_unfold(surface, seed, region, tile, axes, footprint, anchor=anchor, turn=turn)
    patch, reason = q._shape_fit(surface, unfolded, tile*q.SCARS[region][2]/256,
                                 region, tile, axes, set(), footprint, anchor=anchor, turn=turn)
    if reason:
        raise ValueError(reason)
    uv = np.zeros((len(surface.faces), 3, 2))
    active = np.zeros(len(surface.faces), dtype=bool)
    center = (np.asarray(q.SCARS[region][:2]) + .5) / 256
    frame = q._surface_frame(surface, seed, axes)
    for face, points in patch.items():
        uv[face] = points @ frame / tile + center
        active[face] = True
    return uv, active


def transfer(c, uv, active, region):
    regions = np.repeat(np.where(active, region, -1)[:, None], 3, axis=1)
    result = q.fit_corner_field(c, uv, regions)
    info = result['report']
    if info['multiple_stamp_faces'] or info['rank_failures']:
        raise ValueError('Unrepresentable source face')
    return (np.asarray(result['uv']).reshape(-1, 3, 2),
            np.asarray(result['regions']).reshape(-1, 3)[:, 0] >= 0)


def hidden_area(c, source, scale, atlas, region, probes):
    """Bounded sampling of source triangles excluded from the exterior."""
    uv, assigned = source
    total = np.zeros(9)
    mixed = 0
    for face in np.flatnonzero(assigned):
        ids = np.flatnonzero(c.source_face_ids == face)
        visible = ((probes @ c.inverse[ids]).min(axis=2) >= -1e-7).any(axis=0)
        if visible.all():
            continue
        points = c.source_positions[c.source_triangles[face]] * scale
        area = np.linalg.norm(np.cross(*(points[1:] - points[:1]))) / 2
        alpha = q.sample(atlas[..., 3::8], probes[~visible] @ uv[face].astype(np.float32), region)
        if visible.any() and alpha.max() > 1/255:
            exposed = q.sample(atlas[..., 3::8], probes[visible] @ uv[face].astype(np.float32), region)
            mixed += int(np.any((alpha.max(0) > 1/255) & (exposed.max(0) > 1/255)))
        total += alpha.sum(0) * area / len(probes)
    return dict(hidden_source_m2=total.tolist(), mixed_painted_faces=mixed)


def measure(scale, c, topology, group, xyz, atlas, region, tile, source, reference):
    # Evaluate float32 original corners back on every exterior cell, including
    # cells left blank by the candidate. Use the same samples for all methods.
    uv, assigned = source
    parent = c.source_face_ids
    actual = c.barycentric @ uv.astype(np.float32)[parent]
    enabled = assigned[parent]
    ref, wanted = reference
    cells = np.flatnonzero(enabled | wanted)
    tri = xyz[c.proxy_triangles]
    edges = tri[:, 1:] - tri[:, :1]
    areas = np.linalg.norm(np.cross(edges[:, 0], edges[:, 1]), axis=1) / 2
    probes = np.random.default_rng(99).dirichlet([1, 1, 1], 256)
    painted = np.zeros((len(tri), 9))
    extra = np.zeros(9)
    missed = np.zeros(9)
    for start in range(0, len(cells), 32):
        ids = cells[start:start+32]
        def mask(coords, flags):
            return q.sample(atlas[..., 3::8], probes @ coords[ids],
                            np.where(flags[ids, None], region, -1))
        a, b = mask(actual, enabled), mask(ref, wanted)
        painted[ids] = a.mean(1) * areas[ids, None]
        extra += areas[ids] @ np.maximum(a-b, 0).mean(1)
        missed += areas[ids] @ np.maximum(b-a, 0).mean(1)

    ids = np.flatnonzero(painted.max(1) > 0)
    gradient = np.linalg.pinv(edges[ids]) @ (actual[ids, 1:] - actual[ids, :1]) * tile
    scales = np.linalg.svd(gradient, compute_uv=False)
    distorted = (scales.min(1) < .5) | (scales.max(1) > 2)
    jump = np.zeros(8)
    paired = absent = sampled = 0
    texels = []
    for edge, faces in topology.edges.items():
        if len(faces) != 2 or group[faces[0]] == group[faces[1]]:
            continue
        samples, points = [], []
        for face in faces:
            corners = [topology.faces[face].index(v) for v in edge]
            points.append(np.linspace(*actual[face, corners], 129))
            samples.append(q.masked_channels(q.sample(atlas, points[-1],
                                                     region if enabled[face] else -1)))
        a, b = samples
        jump = np.maximum(jump, abs(a-b).max((0, 1)))
        left, right = [x[..., 3].max(1) > 1/255 for x in samples]
        sampled += len(left)
        paired += int((left & right).sum())
        absent += int((left ^ right).sum())
        texels.extend(np.linalg.norm(points[0]-points[1], axis=1)[left & right] * 256)
    return dict(**hidden_area(c, source, scale, atlas, region, probes),
                assigned_faces=int(assigned.sum()), seam_samples=sampled,
                both=paired, one_side=absent, max_paired_texels=max(texels, default=None),
                max_masked_jump=jump.tolist(), scale_range=[float(scales.min()), float(scales.max())],
                distorted_m2=painted[ids[distorted]].sum(0).tolist(),
                area_m2={str(k):painted[group == k].sum(0).tolist() for k in np.unique(group)},
                extra_vs_curved_m2=extra.tolist(), missing_vs_curved_m2=missed.tolist())


def run():
    hashes = {}
    def read(name):
        data = (q.OUT / (name + '.json')).read_bytes()
        hashes[name] = sha256(data).hexdigest()
        return json.loads(data)
    s, p, record = map(read, ['fca-join.input', 'fca-join.proxy', 'mapping-check'])
    saved = read('crossing-field')
    c = q.qualify(s, p)
    full = read('fca.input')
    np.testing.assert_array_equal(c.source_positions[c.source_triangles],
        np.asarray(full['positions'])[np.asarray(full['triangles'])[s['original_face_ids']]])
    np.testing.assert_array_equal(saved['original_face_ids'], s['original_face_ids'])
    seed, region, tile = (record[k] for k in ('seed', 'region', 'tile_metres'))
    atlas, cfg = q.textures()
    hashes['atlas'] = sha256(atlas.tobytes()).hexdigest()
    hashes['settings'] = sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()
    manifest = q.ROOT/'artifacts/ue-foundation/Shipping/density-correction-20261211/deferred-gpu/delayed/damage-source.json'
    fp = q.load(manifest, cfg['damage_feather_start_percent']/100, cfg['damage_feather_percent']/100)
    axes = q._basis(tuple(cfg['damage_projection_rotation_'+k] for k in 'xyz'))
    scale = s['metres_per_unit']
    original, exterior = [q.Surface(m['positions'], m['triangles'], scale) for m in (s, p)]
    xyz = c.proxy_positions * scale
    group = np.asarray(s['component_ids'])[c.source_face_ids]
    center = (np.asarray(q.SCARS[region][:2]) + .5) / 256
    frame = q._surface_frame(exterior, seed, axes)
    parent = c.source_face_ids[seed]
    anchor = c.barycentric[seed].mean(0)
    jobs = {
        'welded': lambda: chart(original, parent, region, tile, axes, fp, anchor),
        'planar': lambda: planar(exterior, xyz, seed, frame, center, tile, np.asarray(fp.hulls[region])),
        'curved': lambda: chart(exterior, seed, region, tile, axes, fp),
    }
    # Independent controls. A very close, disconnected receiver can occupy
    # the same projected pixels. A reversed sheet can even share an edge.
    gap = read('gap.input')
    def control(positions, faces, seed):
        surface = q.Surface(positions, faces, 1.)
        return planar(surface, np.asarray(positions, dtype=float), seed,
                      np.eye(2), center, tile, np.asarray(fp.hulls[region]))[1]
    # Seed the face facing the second box, so projected footprints overlap.
    gap_xyz = np.asarray(gap['positions'])
    gap_seed = int(np.flatnonzero((gap_xyz[np.asarray(gap['triangles']), 0] == 1).all(1))[0])
    gap_hits = control(gap['positions'], gap['triangles'], gap_seed)
    components = np.asarray(gap['component_ids'])
    if len(np.unique(components)) != 2 or not gap_hits[gap_seed] or np.any(gap_hits[components != components[gap_seed]]):
        raise ValueError('Projected across gap or missed seed')
    flat = [[0,0,0], [1,0,0], [0,1,0], [1,1,0]]
    faces = [[0,1,2], [2,1,3]]
    np.testing.assert_array_equal(control(flat, faces, 0), [True, True])
    np.testing.assert_array_equal(control(flat[:3]+[[0,0,-.001]], faces, 0), [True, False])
    results = {}
    reference = None
    for name, job in jobs.items():
        start = perf_counter()
        patch = job()
        if name == 'curved':
            reference = patch
        source = patch if name == 'welded' else transfer(c, *patch, region)
        elapsed = perf_counter() - start
        np.testing.assert_allclose(anchor @ source[0][parent], center, atol=1e-5)
        results[name] = (source, elapsed)
    patch = reference
    np.testing.assert_allclose(patch[0].reshape(-1, 2), saved['proxy_uv'], atol=1e-8)
    np.testing.assert_array_equal(patch[1], np.asarray(saved['proxy_regions'])[::3] >= 0)
    report = dict(controls=['planar flat', 'planar gap', 'planar reversed back'],
                  inputs=hashes, seed=seed, region=region, tile_m=tile,
                  scope='Forced FCA pair only. Unfiltered CPU samples. Fit excludes exterior construction.',
                  methods={})
    for name, (source, elapsed) in results.items():
        report['methods'][name] = dict(fit_ms=elapsed*1000,
            **measure(scale, c, exterior, group, xyz, atlas, region, tile, source, patch))
    return report


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, allow_nan=False))

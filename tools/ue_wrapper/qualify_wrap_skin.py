"""Prepare bounded fixtures for the isolated WrapSkin commandlet. Never builds or launches UE."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import shutil
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'artifacts/ue-foundation/wrap-proof-20261212'
AUDIT = ROOT / 'artifacts/ue-foundation/Shipping/surface-20261211/density-audit/models.json'
for directory in ('src/rendering/ue', 'src/assets'):
    sys.path.insert(0, str(ROOT / directory))
from damage_projection import METRES_PER_UNIT
from mesh_decode import decode_mesh


def edges(faces):
    owners = defaultdict(list)
    for i, (a, b, c) in enumerate(faces):
        for x, y in ((a, b), (b, c), (c, a)):
            owners[min(x, y), max(x, y)].append((i, x < y))
    return owners


def components(count, links):
    neighbors = [[] for _ in range(count)]
    for i, j in links:
        neighbors[i].append(j)
        neighbors[j].append(i)
    labels = [-1] * count
    index = 0
    for root in range(count):
        if labels[root] >= 0:
            continue
        labels[root] = index
        todo = [root]
        while todo:
            for j in neighbors[todo.pop()]:
                if labels[j] < 0:
                    labels[j] = index
                    todo.append(j)
        index += 1
    return labels


def topology(positions, triangles):
    owners = edges(triangles)
    links = [(uses[0][0], j) for uses in owners.values() for j, _ in uses[1:]]
    labels = components(len(triangles), links)
    points = np.array(positions, dtype=float)[triangles]
    a, b, c = points.transpose(1, 0, 2)
    volume = np.sum(a * np.cross(b, c), axis=1) / 6
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    summaries = []
    for label in range(max(labels) + 1):
        which = np.flatnonzero(np.asarray(labels) == label)
        summaries.append(dict(triangles=len(which), signed_volume=float(volume[which].sum()),
                              area=float(areas[which].sum()), minimum=points[which].min((0, 1)).tolist(),
                              maximum=points[which].max((0, 1)).tolist()))
    return dict(component_ids=labels, components=summaries,
                boundary_edges=sum(len(v) == 1 for v in owners.values()),
                nonmanifold_edges=[list(k) for k, v in owners.items() if len(v) > 2],
                winding_conflicts=sum(len(v) == 2 and v[0][1] == v[1][1] for v in owners.values()),
                degenerate_faces=int((areas == 0).sum()), unique_positions=len(set(map(tuple, positions))))


def split_fans(positions, triangles):
    """Keep connected corner fans over ordinary edges. Never link across a three-face edge."""
    links = []
    for edge, uses in edges(triangles).items():
        if len(uses) == 2:
            for v in edge:
                links.append(tuple(3*i + triangles[i].index(v) for i, _ in uses))
    labels = components(len(triangles)*3, links)
    source = [-1] * (max(labels) + 1)
    for i, label in enumerate(labels):
        source[label] = triangles[i//3][i%3]
    faces = [labels[i:i+3] for i in range(0, len(labels), 3)]
    return [positions[v] for v in source], faces, source


def box(lo, hi):
    # UE's outward convention gives negative signed volume.
    positions = [[(hi if i & (1 << axis) else lo)[axis] for axis in range(3)] for i in range(8)]
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return positions, [t for a, b, c, d in quads for t in ([a, b, c], [a, c, d])]


def controls():
    cube, faces = box((0, 0, 0), (1, 1, 1))
    for name, lo, hi in [('overlap', (.4, .3, .2), (1.4, 1.3, 1.2)),
                         ('gap', (1.0001, .1, .1), (1.0011, .9, .9))]:
        extra, more = box(lo, hi)
        yield name, cube + extra, faces + [[i + 8 for i in t] for t in more]
    # Square through-hole along Z. No end caps across the central corridor.
    ring = [(0, 0), (1, 0), (1, 1), (0, 1)]
    positions = [[a + s*x, a + s*y, z] for z in (0, 1) for a, s in ((0, 1), (.4, .2)) for x, y in ring]
    tris = []
    for i in range(4):
        j = (i + 1) % 4
        for a, b, c, d in ((i, j, j+4, i+4), (i+8, i+12, j+12, j+8),
                           (i, i+8, j+8, j), (i+4, j+4, j+12, i+12)):
            tris.extend(([a, b, c], [a, c, d]))
    yield 'hole', positions, tris
    yield 'open', cube, faces[2:]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def geometry_digest(mesh):
    geometry = {key: mesh[key] for key in ('positions', 'triangles')}
    return digest(json.dumps(geometry, separators=(',', ':'), sort_keys=True).encode())


def export(out, name, positions, triangles, **identity):
    geometry = dict(positions=positions, triangles=triangles)
    key = geometry_digest(geometry)
    data = dict(units='sfc-native', metres_per_unit=METRES_PER_UNIT, packet_sha256='',
                geometry_sha256=key, input_sha256=key, **geometry, **topology(positions, triangles))
    data.update(identity)
    (out / (name + '.input.json')).write_text(json.dumps(data, separators=(',', ':')), encoding='utf8')
    print(name, len(positions), len(triangles), len(data['components']), data['boundary_edges'],
          len(data['nonmanifold_edges']), data['winding_conflicts'], key)
    return data


def prepare(out):
    out.mkdir(exist_ok=True, parents=True)
    for fixture in controls():
        export(out, *fixture)
    record = json.loads(AUDIT.read_text())['results'][0]
    packet = ROOT / record['packet']
    raw, refs = packet.read_bytes(), packet.with_suffix('.json').read_bytes()
    if record['model'] != 'assets/models/fca/fca.mod' or digest(raw) != record['packet_sha256']:
        raise ValueError('saved FCA identity mismatch')
    mesh = decode_mesh(raw, refs)
    positions = mesh['points']
    triangles = [[mesh['corners'][start+i][0] for i in range(3)] for _, start in mesh['polygons']]
    identity = dict(packet_sha256=digest(raw), geometry_sha256=mesh['geometry_sha256'],
                    references_sha256=digest(refs), material_ids=[group for group, _ in mesh['polygons']])
    original = export(out, 'fca', positions, triangles, **identity)
    if original['unique_positions'] != len(positions):
        raise ValueError('unexpected coincident positions on saved FCA')
    points, faces, source = split_fans(positions, triangles)
    split = export(out, 'fca-split', points, faces, source_vertex_ids=source,
           original_input_sha256=original['input_sha256'], **identity)

    prepare_join(out, split)


def prepare_join(out, split):
    """Isolate complete saucer and bridge-base components without trimming any of their faces."""
    shutil.copyfile(out / 'fca-split.input.json', out / 'fca-census.input.json')
    subset = [i for i, label in enumerate(split['component_ids']) if label in (0, 3)]
    positions = np.asarray(split['positions'])
    ids, local = np.unique(np.asarray(split['triangles'])[subset].ravel(), return_inverse=True)
    export(out, 'fca-join', positions[ids].tolist(), local.reshape(-1, 3).tolist(),
           full_extent=float(np.ptp(positions, axis=0).max()), original_face_ids=subset,
           source_vertex_ids=[split['source_vertex_ids'][i] for i in ids],
           material_ids=[split['material_ids'][i] for i in subset],
           **{k: split[k] for k in ('packet_sha256', 'geometry_sha256', 'references_sha256', 'original_input_sha256')})

def points_of(mesh):
    return np.asarray(mesh['positions'], dtype=float)[mesh['triangles']]


def line_hits(points, axis, u, v):
    """Infinite axis-aligned ray through the other two coordinates, in XYZ order."""
    a, b, c = np.delete(points, axis, axis=2).transpose(1, 0, 2)
    def cross(x, y):
        return x[:, 0] * y[:, 1] - x[:, 1] * y[:, 0]
    determinant = cross(b-a, c-a)
    delta = np.array([u, v])-a
    with np.errstate(invalid='ignore', divide='ignore'):
        s, t = cross(delta, c-a)/determinant, cross(b-a, delta)/determinant
        return int(np.count_nonzero((s >= 0) & (t >= 0) & (s + t <= 1)))


PROBES = {
    # [axis, coordinate 1, coordinate 2, must hit]. Each void has solid neighbors.
    'gap': [(2, .99995, .51, True), (2, 1.00005, .51, False), (2, 1.0006, .51, True)],
    'hole': [(2, .39, .51, True), (2, .50, .51, False), (2, .61, .51, True)],
    'fca-split': [(1, -3.1, z, hit) for z, hit in
                  [(-2.6, True), (-1.5, False), (.03, True), (1.5, False), (2.6, True)]]
}


def raster(points, size):
    """Two-sided orthographic front depth in native units at pixel centers."""
    depth = np.full((size, size), -np.inf)
    lows = np.maximum(np.ceil(points[:, :, :2].min(1)).astype(int), 0)
    highs = np.minimum(np.floor(points[:, :, :2].max(1)).astype(int) + 1, size)
    for i in np.flatnonzero(np.all(highs > lows, axis=1)):
        a, b, c = points[i]
        dx, dy, dz = b-a
        ex, ey, ez = c-a
        det = dx*ey - ex*dy
        if abs(det) < 1e-14:
            continue
        x, y = lows[i]
        right, bottom = highs[i]
        u = np.arange(x, right) - a[0]
        v = np.arange(y, bottom)[:, None] - a[1]
        s, t = (u*ey - v*ex)/det, (v*dx - u*dy)/det
        patch = depth[y:bottom, x:right]
        np.maximum(patch, a[2] + dz*s + ez*t, out=patch, where=(s >= 0) & (t >= 0) & (s+t <= 1))
    return depth


def silhouettes(original, proxy, out, size=512, prefix=''):
    from PIL import Image
    results = {}
    for label, direction in [('above', (0, 1, 0)), ('below', (0, -1, 0)),
                             ('side', (0, 0, 1)), ('oblique', (1, 2, 3))]:
        normal = np.asarray(direction) / np.linalg.norm(direction)
        up = np.cross(normal, [1, 0, 0])
        up /= np.linalg.norm(up)
        basis = np.column_stack([np.cross(up, normal), -up, normal])
        a, b = original @ basis, proxy @ basis
        center = (a[:, :, :2].max((0, 1)) + a[:, :, :2].min((0, 1))) / 2
        scale = (size - 8) / np.ptp(a[:, :, :2], axis=(0, 1)).max()
        for xyz in (a, b):
            xyz[:, :, :2] = (xyz[:, :, :2] - center)*scale + (size-1)/2
        before, after = raster(a, size), raster(b, size)
        source, skin = np.isfinite(before), np.isfinite(after)
        common = source & skin
        delta = np.abs(before[common] - after[common])*METRES_PER_UNIT
        results[label] = dict(source_pixels=int(source.sum()), lost=int((source & ~skin).sum()),
                              filled=int((skin & ~source).sum()), max_depth_delta_m=float(delta.max(initial=0)),
                              depth_changes_over_1cm=int((delta > .01).sum()))
        rgb = np.zeros((size, size, 3), dtype=np.uint8)
        rgb[common] = (168, 182, 200)
        rgb[source & ~skin] = (255, 50, 40)
        rgb[skin & ~source] = (0, 210, 255)
        rgb[common & (np.abs(np.where(common, before, 0)-np.where(common, after, 0))*METRES_PER_UNIT > .01)] = (255, 200, 20)
        Image.fromarray(rgb).save(out / (prefix + 'silhouette-' + label + '.png'))
    return results


def missing_face_probes(source, proxy, original, skin):
    """Check removed source samples by solid angle against the *closed* joined exterior."""
    removed = sorted(set(range(len(original))) - set(proxy['source_face_ids']))
    def winding(point):
        a, b, c = (skin-point).transpose(1, 0, 2)
        la, lb, lc = (np.linalg.norm(v, axis=1) for v in (a, b, c))
        def dot(x, y):
            return np.sum(x*y, axis=1)
        denominator = la*lb*lc + dot(a, b)*lc + dot(b, c)*la + dot(c, a)*lb
        return float(-np.arctan2(dot(a, np.cross(b, c)), denominator).sum() / (2*np.pi))
    # Interior samples avoid convention-dependent winding exactly at shared vertices.
    weights = np.vstack([np.full(3, 1/3), .94*np.eye(3)+.02])
    return {source['original_face_ids'][i]: [winding(point) for point in weights @ original[i]]
            for i in removed}


def qualify(name, source, proxy, out):
    for key in ('units', 'metres_per_unit', 'packet_sha256', 'geometry_sha256', 'input_sha256'):
        if proxy[key] != source[key]:
            raise ValueError('stale proxy: ' + key)
    result = dict(valid=proxy['valid'], error=proxy['error'])
    if 'triangles' not in proxy:
        return dict(result, passed=False)
    info = topology(proxy['positions'], proxy['triangles'])
    result.update(triangles=len(proxy['triangles']), components=len(info['components']),
                  signed_volume=sum(c['signed_volume'] for c in info['components']),
                  boundary_edges=info['boundary_edges'], winding_conflicts=info['winding_conflicts'],
                  nonmanifold_edges=len(info['nonmanifold_edges']), degenerate_faces=info['degenerate_faces'],
                  elapsed_seconds=proxy['elapsed_seconds'], created_boundary_count=proxy['created_boundary_count'],
                  snap_metres=proxy['snap_tolerance']*METRES_PER_UNIT)
    original, skin = points_of(source), points_of(proxy)
    result['probes'] = probes = []
    for axis, u, v, hit in PROBES.get('fca-split' if name == 'fca-census' else name, []):
        before, after = (line_hits(p, axis, u, v) for p in (original, skin))
        probes.append(dict(axis=axis, u=u, v=v, expected_hit=hit, before=before, after=after,
                           passed=bool(before) == bool(after) == hit))
    labels = source['component_ids']
    groups = proxy['source_face_ids']
    if len(groups) != len(skin) or not all(0 <= g < len(labels) for g in groups):
        raise ValueError('invalid face correspondence')
    def pair(i, j):
        return '-'.join(map(str, sorted([labels[i], labels[j]])))
    segments = Counter(pair(i, j) for i, j, *_ in proxy['input_segments'])
    owners = edges(proxy['triangles'])
    def boundary_counts(edge_list):
        counts = Counter()
        for a, b in edge_list:
            uses = owners[min(a, b), max(a, b)]
            if len(uses) != 1:
                raise ValueError('reported boundary is not an open edge')
            counts[labels[groups[uses[0][0]]]] += 1
        return dict(counts)
    result['created_boundaries_by_source_component'] = boundary_counts(proxy['created_boundary_edges'])
    result['input_boundaries_by_component'] = dict(Counter(
        labels[uses[0][0]] for uses in edges(source['triangles']).values() if len(uses) == 1))
    # The engine's tracked-edge set is incomplete for an already cut loop.
    # Count actual cross-component adjacency; keep tracking as separate evidence.
    joins = defaultdict(list)
    tracked = defaultdict(list)
    tracked_edges = {tuple(sorted(edge)) for edge in proxy['new_edges']}
    for (x, y), uses in owners.items():
        if len(uses) != 2:
            continue
        i, j = [groups[k] for k, _ in uses]
        if labels[i] == labels[j]:
            continue
        row = [x, y, i, j]
        joins[pair(i, j)].append(row)
        if (x, y) in tracked_edges:
            tracked[pair(i, j)].append(row)
    result['engine_tracked_cross_joins'] = dict(tracked)
    result.update(segment_counts=dict(segments), new_joins=dict(joins),
                  coplanar_polygons=proxy['coplanar_polygons'] if proxy.get('coplanar_query') else None, point_hits=proxy['point_hits'],
                  missing_source_faces=len(labels)-len(set(groups)))
    passed = (proxy['valid'] and proxy['compute_ok'] and not proxy['created_boundary_count']
              and not info['nonmanifold_edges'] and not info['winding_conflicts']
              and not info['degenerate_faces'] and all(p['passed'] for p in probes))
    if name == 'overlap':
        passed &= (len(info['components']) == 1 and info['boundary_edges'] == 0 and bool(joins)
                   and abs(result['signed_volume'] + 2 - .6*.7*.8) < 1e-7)
    elif name in ('hole', 'gap', 'open'):
        passed &= (len(original) == len(skin) and sorted(groups) == list(range(len(original)))
                   and np.allclose(original[groups], skin, atol=1e-10, rtol=0)
                   and info['boundary_edges'] == source['boundary_edges'] and not joins)
    elif name in ('fca-split', 'fca-census', 'fca-join'):
        prefix = '' if name == 'fca-split' else name + '-'
        result['silhouettes'] = views = silhouettes(original, skin, out, prefix=prefix)
        passed &= bool(joins) and all(not (v['lost'] or v['filled'] or v['depth_changes_over_1cm']) for v in views.values())
    if name == 'fca-join':
        passed &= info['boundary_edges'] == 0 and len(info['components']) == 1
        if passed:
            result['removed_face_winding'] = samples = missing_face_probes(source, proxy, original, skin)
            passed &= all(abs(value-1) < 1e-6 for row in samples.values() for value in row)
    result['passed'] = bool(passed)
    return result

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--prepare', action='store_true', help='export and stage project, without building')
    mode.add_argument('--check', action='store_true', help='inspect already generated proxy outputs')
    mode.add_argument('--check-join', action='store_true', help='inspect join subset and coplanar census')
    args = cli.parse_args()
    if args.prepare:
        prepare(OUT)
        shutil.copytree(Path(__file__).with_name('wrap_proof'), OUT / 'project', dirs_exist_ok=True)
        return 0
    results = {}
    cases = ('fca-join', 'fca-census') if args.check_join else ('overlap', 'gap', 'hole', 'open', 'fca', 'fca-split')
    for name in cases:
        source, proxy = (json.loads((OUT / f'{name}.{kind}.json').read_text(encoding='utf-8-sig'))
                         for kind in ('input', 'proxy'))
        if geometry_digest(source) != source['input_sha256']:
            raise ValueError('modified input geometry: ' + name)
        if args.check_join:
            full = json.loads((OUT / 'fca-split.proxy.json').read_text())
            if not proxy['coplanar_query'] or any(
                    abs(full[key] - proxy[key]) > 1e-14 for key in ('snap_tolerance', 'normal_offset')):
                raise ValueError('coplanar census or numeric scale differs from plan')
        result = qualify(name, source, proxy, OUT)
        result['source_sha256'] = source['input_sha256']
        result['proxy_file_sha256'] = digest((OUT / f'{name}.proxy.json').read_bytes())
        if name == 'fca':
            result['expected_rejection'] = not result['valid'] and result['error'].startswith('AppendTriangle')
        results[name] = result
        print(name, result['passed'], result['error'])
    report = 'join-checks.json' if args.check_join else 'geometry-checks.json'
    (OUT / report).write_text(json.dumps(results, indent=2), encoding='utf8')
    return int(not all(r.get('expected_rejection', r['passed']) for r in results.values()))


if __name__ == '__main__':
    raise SystemExit(main())

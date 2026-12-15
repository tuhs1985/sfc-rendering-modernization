"""Prepare non-overlapping local damage charts in intact rest coordinates.

One UV per source corner. Material/UV splits have no bearing on adjacency.
Unassigned corners carry region -1. The shader must mask invalid regions and
atlas bounds, and use the original alpha and diagonal scar partition.
"""
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from heapq import heappop, heappush
from math import ceil, cos, dist, hypot, isfinite, radians, sin

import numpy as np

from damage_projection import METRES_PER_UNIT

# Pixel centres and conservative circular support of the original standard
# light/medium/heavy diffuse and SI sheets plus bilinear sampling margin.
SCARS = ((47, 52, 72), (122, 183, 98), (194, 131, 71))


# Standard heavy damage.bmp, max-channel 1-7% smoothstep, diagonal
# partition, rounded alpha sums converted to mÂ² at tile=100 m (see
# docs/runs/2026-12-11-codex-adaptive-damage-visual-review.md). A proxy,
# independent of shading/feather settings and local chart deformation.
INK = (309., 738., 720.)
# Hold the original FCA heavy coverage approximately fixed for comparison.
TARGET_FRACTION = .057


def _spread(seed, graph, pressure, reach, weight):
    """Linear kernel over local manifold paths, never through a thin hull."""
    queue = [(0., seed)]
    best = {seed: 0.}
    while queue:
        distance, face = heappop(queue)
        if distance > best[face]:
            continue
        pressure[face] += weight * (1 - distance / reach)
        for other, length in graph[face]:
            step = distance + length
            if step < best.get(other, reach):
                best[other] = step
                heappush(queue, (step, other))


@dataclass(frozen=True)
class Placement:
    seed: int
    region: int
    tile: float
    faces: tuple


@dataclass(frozen=True)
class Layout:
    uv: tuple
    regions: tuple
    stats: dict
    placements: tuple = ()
    candidates: tuple = ()


def _distance(a, b):
    """Shortest distance from origin to closed segment."""
    delta = b - a
    t = -(a * delta.conjugate()).real / abs(delta)**2
    return abs(a + min(1, max(0, t)) * delta)


class Surface:
    def __init__(self, positions, faces, meters_per_unit):
        if not isfinite(meters_per_unit) or meters_per_unit <= 0:
            raise ValueError('invalid metric scale')
        self.positions = positions
        weld = {}
        ids = [weld.setdefault(tuple(p), i) for i, p in enumerate(positions)]
        self.faces = {}
        self.edges = defaultdict(list)
        self.degenerate = set()
        self.local = {}
        for face, indices in enumerate(faces):
            a, b, c = tri = tuple(ids[i] for i in indices)
            # Compute projection and altitude in 3D to avoid cancellation
            # when the shared edge is long compared with the altitude.
            p, q, r = (positions[i] for i in tri)
            u = [y-x for x, y in zip(p, q)]
            v = [y-x for x, y in zip(p, r)]
            cross = [u[i-2]*v[i-1] - u[i-1]*v[i-2] for i in range(3)]
            area2 = hypot(*cross)
            if area2 == 0:
                self.degenerate.add(face)
                continue
            self.faces[face] = tri
            for i, x in enumerate(tri):
                y, z = tri[i-2], tri[i-1]
                edge = tuple(sorted((x, y)))
                self.edges[edge].append(face)
                p, q, r = (positions[j] for j in (*edge, z))
                length = dist(p, q)
                dot = sum((j-k)*(l-k) for k, j, l in zip(p, q, r))
                self.local[face, edge] = (z, length * meters_per_unit,
                                          complex(dot, area2) * (meters_per_unit / length))

    def unfold(self, seed, radius_m, occupied):
        if seed not in self.faces or not isfinite(radius_m) or radius_m <= 0:
            raise ValueError('invalid seed or radius')
        a, b, c = self.faces[seed]
        edge = tuple(sorted((a, b)))
        _, length, tip = self.local[seed, edge]
        # Keep seed U directed from first to second corner regardless of weld IDs.
        if a > b:
            tip = length - tip.conjugate()
        center = (length + tip) / 3
        charts = {seed: {a: -center, b: length-center, c: tip-center}}
        queue = deque([seed])


        while queue:
            face = queue.popleft()
            chart = charts[face]
            tri = self.faces[face]
            for i, x in enumerate(tri):
                a, b = edge = tuple(sorted((x, tri[i-2])))
                p, q = chart[a], chart[b]
                z, length, _ = self.local[face, edge]

                neighbours = self.edges[edge]
                if len(neighbours) == 2:
                    other = neighbours[1] if neighbours[0] == face else neighbours[0]
                    if other in charts:
                        continue
                if _distance(p, q) >= radius_m or len(neighbours) != 2:
                    continue
                if other in occupied:
                    return {}
                # Select the side opposite the old tip, even for reversed winding.
                vertex, _, offset = self.local[other, edge]
                direction = (q-p) / abs(q-p)
                if ((chart[z]-p)*direction.conjugate()).imag > 0:
                    offset = offset.conjugate()
                charts[other] = {a: p, b: q, vertex: p + direction*offset}
                queue.append(other)
        return charts


def _gradients(tri, gradient, count):
    """Solve for shared vertex coordinates closest to rigid face gradients.

    Pin one translation. Accumulate 3x3 contributions without constructing
    a large face Ãƒâ€” vertex matrix. Large patches use a matrix-free solve.
    """
    local = gradient.swapaxes(1, 2) @ gradient
    rows = np.broadcast_to(tri[:, :, None], local.shape).ravel()
    cols = np.broadcast_to(tri[:, None, :], local.shape).ravel()
    rhs = np.zeros((count, 2))
    np.add.at(rhs, tri, gradient.swapaxes(1, 2))
    if count <= 512:  # switch solvers only, never truncate a patch
        matrix = np.zeros((count, count))
        np.add.at(matrix, (rows, cols), local.ravel())
        return np.vstack(([0., 0.], np.linalg.solve(matrix[1:, 1:], rhs[1:])))

    diagonal = np.bincount(tri.ravel(), local.diagonal(axis1=1, axis2=2).ravel())
    result = np.zeros_like(rhs)
    for axis in range(2):
        residual = rhs[:, axis].copy()
        residual[0] = 0.
        direction = residual / diagonal
        energy = residual @ direction
        tolerance = energy * 1e-16
        for _ in range(count):
            if energy <= tolerance:
                break
            product = np.bincount(rows, local.ravel() * direction[cols])
            product[0] = 0
            step = energy / (direction @ product)
            result[:, axis] += step * direction
            residual -= step * product
            scaled = residual / diagonal
            updated = residual @ scaled
            direction = scaled + (updated / energy) * direction
            energy = updated
    return result


def _fit(surface, charts, radius):
    faces = list(charts)
    ids, indices = np.unique([surface.faces[f] for f in faces], return_inverse=True)
    tri = indices.reshape(-1, 3)
    rigid = np.array([[charts[f][v] for v in surface.faces[f]] for f in faces])
    before = np.stack((rigid.real, rigid.imag), axis=2)
    inverse = np.linalg.inv(before[:, 1:] - before[:, :1])
    gradient = np.concatenate((-inverse.sum(axis=2, keepdims=True), inverse), axis=2)
    points = _gradients(tri, gradient, len(ids))[tri]
    points -= points[0].mean(axis=0)
    if not np.isfinite(points).all():
        return {}, 'singular'
    # Keep faces intersecting support. The seed contains the origin. With
    # consistent winding any further face enters through a support edge.
    delta = np.roll(points, -1, axis=1) - points
    length2 = (delta*delta).sum(axis=2)
    t = np.clip(-(points*delta).sum(axis=2) / np.maximum(length2, 1e-30), 0, 1)
    crosses = ((points + t[:, :, None]*delta)**2).sum(axis=2) <= radius**2
    keep = crosses.any(axis=1)
    keep[0] = True
    transform = gradient[keep] @ points[keep]
    if (np.linalg.det(transform) <= 0).any():
        return {}, 'fold'
    scales = np.linalg.svd(transform, compute_uv=False)
    if scales.min() < .5 or scales.max() > 2:
        return {}, 'stretch'
    patch = {}
    for i in np.flatnonzero(keep):
        face = faces[i]
        vertices = surface.faces[face]
        for j in range(3):
            if crosses[i, j]:
                edge = tuple(sorted((vertices[j], vertices[j-2])))
                adjacent = surface.edges[edge]
                # The entire source support disk needs a continuous surface.
                # An open edge through it would slice the artwork.
                if len(adjacent) == 1:
                    return {}, 'boundary'
                if len(adjacent) > 2:
                    return {}, 'ambiguous'
                if any(f not in charts for f in adjacent):
                    return {}, 'frontier'
        patch[face] = points[i]
    return patch, None


def _basis(rotation):
    x, y, z = map(radians, rotation)
    rx = ((1,0,0), (0,cos(x),-sin(x)), (0,sin(x),cos(x)))
    ry = ((cos(y),0,sin(y)), (0,1,0), (-sin(y),0,cos(y)))
    rz = ((cos(z),-sin(z),0), (sin(z),cos(z),0), (0,0,1))
    return np.asarray(rz) @ ry @ rx


def build(mesh, *, tile=100, rotation=(0,0,0), offset=(0,0,0), variation=0,
          density=1, scar_scale=1, footprint=None):
    """Cache rest geometry and launch settings only, never material/owner IDs.

    Tile length (nominal full sheet) and offsets are metres, Euler angles
    degrees XYZ. A fitted tile scales the footprint and UVs together. Offset
    phases a rotated lattice of placement targets. Variation displaces that
    lattice using a deterministic, geometry-specific direction, in metres.
    Density targets visible painted area relative to the original layout.
    Scar_scale independently scales existing artwork. Qualified source-alpha
    footprints permit tighter packing; geometry can leave a reported shortfall.
    Both controls at one preserve the exact original UVs and statistics.
    """
    if (len(rotation) != 3 or len(offset) != 3 or tile <= 0 or variation < 0
            or density <= 0 or scar_scale <= 0
            or not all(map(isfinite, (tile, *rotation, *offset, variation, density, scar_scale)))):
        raise ValueError('invalid surface layout controls')
    return _layout(tuple(map(tuple, mesh.positions)), tuple(map(tuple, mesh.triangles)),
                   float(tile), tuple(rotation), tuple(offset), float(variation),
                   float(density), float(scar_scale),
                   footprint if density != 1 or scar_scale != 1 else None)


@lru_cache(maxsize=8)
def _layout(positions, triangles, tile, rotation, offset, variation, density, scar_scale, footprint=None):
    if density != 1 or scar_scale != 1:
        baseline = _layout(positions, triangles, tile, rotation, offset, variation, 1., 1.)
        return _adjust(positions, triangles, tile, rotation, density, scar_scale, baseline, footprint)
    surface = Surface(positions, triangles, METRES_PER_UNIT)
    placements = []
    order = ()
    uv = [(0., 0.)] * (3*len(triangles))
    regions = [-1] * len(uv)
    valid = list(surface.faces)
    reasons = Counter()
    fits = Counter()
    retries = 0
    placed = [0, 0, 0]
    occupied = set()
    target = paint = largest = 0.
    budget = 0
    if valid:
        vertices = np.asarray(positions, dtype=float)*METRES_PER_UNIT
        corners = vertices[[surface.faces[f] for f in valid]]
        edges = corners[:, 1:] - corners[:, :1]
        normals = np.cross(edges[:, 0], edges[:, 1])
        area = np.linalg.norm(normals, axis=1) / 2
        # Three distinct marks per sheet. A triangle can carry at most one.
        budget = min(len(valid), ceil(3*area.sum()/tile**2*density))
        axes = _basis(rotation)
        origin = np.asarray(offset, dtype=float).copy()
        if variation:
            digest = sha256(corners.astype('<f8').tobytes()).digest()
            origin += variation*(np.frombuffer(digest[:3], dtype='u1')/127.5 - 1)
        centroids = corners.mean(axis=1)
        cells = (centroids @ axes.T + origin) / (tile / (3*density)**.5)
        distance2 = ((cells - np.rint(cells))**2).sum(axis=1)
        # Prefer large, nearly centred faces. Allow six candidate positions
        # per budgeted mark, each tried at most once per motif and tier.
        # An exponential race weighted by area avoids concentrating all
        # attempts on densely tessellated faces near one lattice point.
        race = np.random.Generator(np.random.PCG64(0)).exponential(size=len(area))
        order = np.argsort(race * (.15 + distance2) / area, kind='stable')
        target = TARGET_FRACTION * float(area.sum()) * density * scar_scale**2
        cell_target = TARGET_FRACTION * tile**2 / 3 * scar_scale**2
        centers = dict(zip(valid, centroids))
        graph = defaultdict(list)
        for pair in surface.edges.values():
            if len(pair) == 2:
                left, right = pair
                length = dist(centers[left], centers[right])
                graph[left].append((right, length))
                graph[right].append((left, length))
        pressure = Counter()
        pending = list(enumerate(order[:6*budget]))
        # First try similar pigment masses, including the longer, lighter
        # slash at a larger physical scale. Alternate seeds and motifs
        # before taking a smaller tier. Never enlarge beyond nominal.
        tiers = [(1., .625, .625), (.75, .5625, .5625), (.5, .5, .5)]
        tiers.extend([(s,)*3 for s in (.375, .25, .1875, .125, .09375, .0625)])
        for tier in tiers:
            if not pending or sum(placed) == budget or paint >= target:
                break
            candidates, pending = pending, []
            candidates.sort(key=lambda item: pressure[valid[item[1]]])
            for rank, i in candidates:
                if sum(placed) == budget or paint >= target:
                    break
                seed = valid[i]
                if seed in occupied:
                    reasons['overlap'] += 1
                    continue
                # Rank each tier by nearby pigment, then recheck against
                # newly placed marks. For one cell's worth of paint the
                # cutoff excludes seeds within .85 * .35 tiles. Multiple
                # neighbours add, and lighter marks allow closer spacing.
                if pressure[seed] > .65:
                    reasons['spacing'] += 1
                    continue
                for k in range(3):
                    region = (rank+k) % 3
                    scale = tier[region]
                    retries += int(k > 0 or tier != tiers[0])
                    x, y, support = SCARS[region]
                    fitted_tile = tile * scale * scar_scale
                    radius = fitted_tile * support / 256
                    charts = surface.unfold(seed, radius*1.15, occupied)
                    reason = 'overlap'
                    if charts:
                        try:
                            patch, reason = _fit(surface, charts, radius)
                        except np.linalg.LinAlgError:
                            reason = 'singular'
                    if reason:
                        reasons[reason] += 1
                        continue
                    break
                else:
                    pending.append((rank, i))
                    continue
                tangent = edges[i, 0]/np.linalg.norm(edges[i, 0])
                bitangent = np.cross(normals[i]/(2*area[i]), tangent)
                # Project the rotated X axis, falling back to Y at its pole.
                a, b = axes[:2] @ np.stack((tangent, bitangent), axis=1)
                u, v = a if np.linalg.norm(a) > 1e-6 else b
                frame = np.array(((u, -v), (v, u))) / hypot(u, v)
                for face, coords in patch.items():
                    values = coords @ frame / fitted_tile + np.array((x+.5, y+.5))/256
                    uv[3*face:3*face+3] = list(map(tuple, values.tolist()))
                    regions[3*face:3*face+3] = [region]*3
                placements.append(Placement(seed, region, fitted_tile, tuple(patch)))
                occupied.update(patch)
                placed[region] += 1
                fits[str(scale)] += 1
                mass = INK[region] * (fitted_tile/100)**2
                paint += mass
                largest = max(largest, mass)
                _spread(seed, graph, pressure, tile*.85/density**.5, mass/cell_target)
    stats = dict(layout_version=3, target_m2=target, estimated_heavy_m2=paint,
                 largest_estimated_heavy_m2=largest, nominal_tile_m=tile,
                 fit_scales=dict(fits), retries=retries,
                 budget=budget, accepted=sum(placed), skipped=sum(reasons.values()),
                 reasons=dict(reasons), per_region=placed, faces=len(occupied),
                 degenerate=len(surface.degenerate))
    if density != 1 or scar_scale != 1:
        stats.update(layout_version=4, density=density, scar_scale=scar_scale,
                     nominal_scar_tile_m=tile*scar_scale)
    return Layout(tuple(uv), tuple(regions), stats, tuple(placements), tuple(int(i) for i in order))



def _surface_frame(surface,seed,axes):
    corners=np.asarray([surface.positions[v] for v in surface.faces[seed]])
    edge=corners[1]-corners[0]
    normal=np.cross(edge,corners[2]-corners[0])
    tangent=edge/np.linalg.norm(edge)
    bitangent=np.cross(normal/np.linalg.norm(normal),tangent)
    a,b=axes[:2]@np.stack((tangent,bitangent),axis=1)
    u,v=a if np.linalg.norm(a)>1e-6 else b
    return np.array(((u,-v),(v,u)))/np.hypot(u,v)

def _shape_fit(surface,charts,radius,region,physical_tile,axes,occupied,footprint,turn=0,anchor=None):
    from damage_footprint import intersects,edge_intersections
    HULLS=[np.asarray(h) for h in footprint.hulls]
    faces=list(charts)
    ids,indices=np.unique([surface.faces[f] for f in faces],return_inverse=True)
    tri=indices.reshape(-1,3)
    rigid=np.asarray([[charts[f][v] for v in surface.faces[f]] for f in faces])
    before=np.stack((rigid.real,rigid.imag),axis=2)
    inverse=np.linalg.inv(before[:,1:]-before[:,:1])
    gradient=np.concatenate((-inverse.sum(2,keepdims=True),inverse),axis=2)
    points=_gradients(tri,gradient,len(ids))[tri]
    points-=points[0].mean(0) if anchor is None else np.asarray(anchor)@points[0]
    if turn:
        c,s=cos(turn),sin(turn)
        points=points@np.array(((c,-s),(s,c)))
    if not np.isfinite(points).all():return {},'singular'
    seed=faces[0]
    xy=points@_surface_frame(surface,seed,axes)/physical_tile*256+np.array(SCARS[region][:2])
    keep=intersects(xy,HULLS[region])
    if not keep.any():return {},'empty'
    transform=gradient[keep]@points[keep]
    if (np.linalg.det(transform)<=0).any():return {},'fold'
    scales=np.linalg.svd(transform,compute_uv=False)
    if scales.min()<.5 or scales.max()>2:return {},'stretch'
    if any(faces[i] in occupied for i in np.flatnonzero(keep)):return {},'overlap'
    crosses=edge_intersections(xy,HULLS[region])
    patch={}
    kept_faces={faces[i] for i in np.flatnonzero(keep)}
    graph={}
    for i in np.flatnonzero(keep):
        face=faces[i];vertices=surface.faces[face]
        for j in range(3):
            if crosses[i,j]:
                edge=tuple(sorted((vertices[j],vertices[(j+1)%3])))
                adjacent=surface.edges[edge]
                if len(adjacent)==1:return {},'boundary'
                if len(adjacent)>2:return {},'ambiguous'
                if any(f not in kept_faces for f in adjacent):return {},'frontier'
                graph.setdefault(face,set()).update(adjacent)
        patch[face]=points[i]
    reached={seed};pending=[seed]
    while pending:
        face=pending.pop()
        for other in graph.get(face,()):
            if other not in reached:reached.add(other);pending.append(other)
    if set(patch)!=reached:return {},'disconnected'
    return patch,None

def _shape_unfold(surface,seed,region,physical_tile,axes,footprint,turn=0,anchor=None):
    from damage_footprint import cross
    HULLS=[np.asarray(h) for h in footprint.hulls]
    a,b,c=surface.faces[seed]
    edge=tuple(sorted((a,b)))
    _,length,tip=surface.local[seed,edge]
    if a>b:tip=length-tip.conjugate()
    center=(length+tip)/3 if anchor is None else length*anchor[1]+tip*anchor[2]
    charts={seed:{a:-center,b:length-center,c:tip-center}}
    queue=deque([seed])
    rotation=_surface_frame(surface,seed,axes)
    if turn:
        c,s=cos(turn),sin(turn)
        rotation=np.array(((c,-s),(s,c)))@rotation
    atlas_center=np.asarray(SCARS[region][:2])
    hull=(HULLS[region]-atlas_center)*1.15+atlas_center
    sides=np.roll(hull,-1,axis=0)-hull
    def touches(p,q):
        xy=np.asarray([[p.real,p.imag],[q.real,q.imag]])@rotation/physical_tile*256+atlas_center
        value=cross(sides,xy[0]-hull)
        delta=cross(sides,xy[1]-xy[0])
        parallel=abs(delta)<1e-12
        if (parallel & (value < -1e-8)).any():return False
        roots=-value/np.where(parallel,1.,delta)
        low=max(0,np.where(delta>1e-12,roots,-np.inf).max())
        high=min(1,np.where(delta<-1e-12,roots,np.inf).min())
        return low<=high+1e-9
    while queue:
        face=queue.popleft();chart=charts[face];tri=surface.faces[face]
        for i,x in enumerate(tri):
            a,b=edge=tuple(sorted((x,tri[i-2])))
            p,q=chart[a],chart[b]
            adjacent=surface.edges[edge]
            if len(adjacent)!=2 or not touches(p,q):continue
            other=adjacent[1] if adjacent[0]==face else adjacent[0]
            if other in charts:continue
            old_tip,_,_=surface.local[face,edge]
            vertex,_,offset=surface.local[other,edge]
            direction=(q-p)/abs(q-p)
            if ((chart[old_tip]-p)*direction.conjugate()).imag>0:offset=offset.conjugate()
            charts[other]={a:p,b:q,vertex:p+direction*offset}
            queue.append(other)
    return charts


def _trim_baseline(baseline,footprint):
    from damage_footprint import intersects
    HULLS=[np.asarray(h) for h in footprint.hulls]
    uv=list(baseline.uv);regions=list(baseline.regions);placements=[]
    for mark in baseline.placements:
        coords=np.asarray([uv[3*f:3*f+3] for f in mark.faces])*256-.5
        keep=intersects(coords,HULLS[mark.region])
        faces=tuple(f for f,yes in zip(mark.faces,keep) if yes)
        for f,yes in zip(mark.faces,keep):
            if not yes:uv[3*f:3*f+3]=[(0.,0.)]*3;regions[3*f:3*f+3]=[-1]*3
        placements.append(Placement(mark.seed,mark.region,mark.tile,faces))
    return Layout(tuple(uv),tuple(regions),baseline.stats,tuple(placements),baseline.candidates)


def _repack(surface, vertices, placements, occupied, blocked, candidates, sizes,
            needed, limit, fit, replace, append):
    """Try rigid poses only. Callers restore their checkpoint if no mark fits.

    A chart's unpainted corners still reserve entire triangles. First reduce
    that reservation, then reuse fully checked patches previously blocked by
    another mark. A final search can move one blocker, never a cascade.
    """
    trial_limit = min(360, limit+80)
    stats = dict(compacted=0, cache_hits=0, freed_added=0, alternate_added=0,
                 joint_moves=0, repack_trials=0, freed_trials=0, alternate_trials=0,
                 joint_trials=0, alternate_limit=trial_limit, rollback=False)
    original = set(occupied)
    area = {}

    def cost(faces):
        for face in faces:
            if face not in area:
                a, b, c = vertices[list(surface.faces[face])]
                area[face] = float(np.linalg.norm(np.cross(b-a, c-a))) / 2
        return sum(area[f] for f in sorted(faces))

    # Limit the optional pass even on a high-detail mesh. Try eight poses
    # around each of the 32 most expensive reservations. Positive barycentric
    # weights keep the artwork anchor strictly inside its seed face.
    turns = (90, -90, 180, 45, -45, 135, -135, 0)
    stats.update(compact_turns_deg=list(turns), compact_anchor_weight=.72,
                 compact_limit=8*min(32, len(placements)), freed_limit=32*len(sizes))
    order = sorted(range(len(placements)), key=lambda i: -cost(placements[i].faces))
    for idx in order[:32]:
        old = placements[idx]
        best = cost(old.faces)
        nearby = [old.seed] + sorted((f for f in old.faces if f != old.seed),
                                     key=lambda f: -area[f])[:3]
        forbidden = occupied.difference(old.faces)
        replacement = None
        for step, degrees in enumerate(turns):
            seed = nearby[step % len(nearby)]
            anchor = [.14]*3
            anchor[step % 3] = .72
            stats['repack_trials'] += 1
            trial = fit(seed, old.region, old.tile, forbidden, radians(degrees),
                        anchor if step > 1 else None)
            if trial is not None:
                score = cost(trial)
                if score < best*.99:
                    best = score
                    replacement = seed, trial
        if replacement is not None:
            replace(idx, *replacement)
            stats['compacted'] += 1

    for seed, region, size, patch in blocked:
        if occupied.isdisjoint(patch):
            append(seed, region, size, patch)
            stats['cache_hits'] += 1
            needed -= 1
            if not needed:
                return stats
    freed = original - occupied
    for seed in [s for s in candidates if s in freed][:32]:
        if seed in occupied:
            continue
        for region, size in sizes:
            stats['freed_trials'] += 1
            patch = fit(seed, region, size, occupied)
            if patch is not None:
                append(seed, region, size, patch)
                stats['freed_added'] += 1
                needed -= 1
                if not needed:
                    return stats
                break

    def variants(seed):
        # Prefer the corner least exposed to an already assigned neighbour.
        face = surface.faces[seed]
        def exposure(a):
            return sum(any(f in occupied for f in surface.edges[tuple(sorted((a,b)))])
                       for b in face if a != b)
        for index, angle in zip(sorted(range(3), key=lambda i: exposure(face[i])), angles):
            anchor = [.16]*3
            anchor[index] = .68
            yield radians(angle), anchor

    def move_blocker(patch):
        conflicts = occupied.intersection(patch)
        if not conflicts:
            return True
        first = min(conflicts)
        idx = next(i for i, mark in enumerate(placements) if first in mark.faces)
        old = placements[idx]
        if not conflicts.issubset(old.faces) or old.seed in patch:
            return False
        forbidden = occupied.difference(old.faces).union(patch)
        for turn, anchor in variants(old.seed):
            if stats['alternate_trials'] >= trial_limit:
                break
            stats['alternate_trials'] += 1
            stats['joint_trials'] += 1
            replacement = fit(old.seed, old.region, old.tile, forbidden, turn, anchor)
            if replacement is not None:
                replace(idx, old.seed, replacement)
                stats['joint_moves'] += 1
                return True
        return False

    angles = (135, -135, 180)
    stats.update(alternate_turns_deg=list(angles), alternate_anchor_weight=.68)
    free = [s for s in candidates if s not in occupied][:limit]
    for step in range(len(angles)):
        for rank, seed in enumerate(free):
            if stats['alternate_trials'] >= trial_limit:
                return stats
            if seed in occupied:
                continue
            region, size = sizes[(rank+step) % len(sizes)]
            turn, anchor = list(variants(seed))[step]
            stats['alternate_trials'] += 1
            patch = fit(seed, region, size, set(), turn, anchor)
            if patch is not None and move_blocker(patch):
                append(seed, region, size, patch)
                stats['alternate_added'] += 1
                needed -= 1
                if not needed:
                    return stats
    return stats



def _adjust(positions, triangles, tile, rotation, density, scar_scale, baseline, footprint):
    """Grow original mark intents, then add useful marks only for unmet area."""
    source_baseline=baseline
    ink=footprint.ink if footprint is not None else INK
    baseline_masses=[ink[m.region]*(m.tile/100)**2 for m in baseline.placements]
    baseline_paint=sum(baseline_masses)
    target=baseline_paint*density
    if footprint is not None:
        baseline=_trim_baseline(baseline,footprint)
    surface=Surface(positions,triangles,METRES_PER_UNIT)
    valid=list(surface.faces)
    vertices=np.asarray(positions,dtype=float)*METRES_PER_UNIT
    axes=_basis(rotation)
    selected=list(baseline.placements)
    if density<1 and selected:
        selected=[];expected=0.
        for mark,mass in zip(baseline.placements,baseline_masses):
            if expected>=target:break
            selected.append(mark)
            expected+=mass*scar_scale**2
    occupied={face for mark in selected for face in mark.faces}
    uv=list(baseline.uv);regions=list(baseline.regions)
    for face in range(len(triangles)):
        if face not in occupied:
            uv[3*face:3*face+3]=[(0.,0.)]*3
            regions[3*face:3*face+3]=[-1]*3
    attempts=resized=relocated=held=0
    reasons=Counter()
    limit=min(len(valid),6*max(1,ceil(baseline.stats['budget']*max(1,density/scar_scale**2))))

    def fit(seed,region,physical_tile,unavailable,turn=0,anchor=None):
        nonlocal attempts
        attempts+=1
        radius=physical_tile*SCARS[region][2]/256
        if footprint is not None:
            charts=_shape_unfold(surface,seed,region,physical_tile,axes,footprint,turn,anchor)
        else:
            charts=surface.unfold(seed,radius*1.15,unavailable)
        if not charts:
            reasons['overlap']+=1
            return None
        try:
            if footprint is not None:
                patch,reason=_shape_fit(surface,charts,radius,region,physical_tile,axes,unavailable,footprint,turn,anchor)
            else:
                patch,reason=_fit(surface,charts,radius)
        except np.linalg.LinAlgError:
            patch,reason={},'singular'
        if reason:
            reasons[reason]+=1
            return None
        return patch

    def apply(seed,region,physical_tile,patch):
        frame=_surface_frame(surface,seed,axes)
        x,y,_=SCARS[region]
        for face,coords in patch.items():
            values=coords@frame/physical_tile+np.array((x+.5,y+.5))/256
            uv[3*face:3*face+3]=list(map(tuple,values.tolist()))
            regions[3*face:3*face+3]=[region]*3
        occupied.update(patch)
        return Placement(seed,region,physical_tile,tuple(patch))

    placements=[]
    for mark in selected:
        if scar_scale==1:
            placements.append(mark)
            continue
        own=set(mark.faces);destination=mark.seed
        patch=fit(destination,mark.region,mark.tile*scar_scale,occupied-own)
        if patch is None and scar_scale>1:
            seeds=[valid[i] for i in baseline.candidates if valid[i] not in occupied][:limit]
            for seed in seeds:
                patch=fit(seed,mark.region,mark.tile*scar_scale,occupied-own)
                if patch is not None:
                    destination=seed
                    break
        if patch is None:
            held+=1
            placements.append(mark)
            continue
        occupied.difference_update(own)
        for face in own:
            uv[3*face:3*face+3]=[(0.,0.)]*3
            regions[3*face:3*face+3]=[-1]*3
        placements.append(apply(destination,mark.region,mark.tile*scar_scale,patch))
        resized+=1;relocated+=int(destination!=mark.seed)
    paint=sum(ink[m.region]*(m.tile/100)**2 for m in placements)
    median_mass=float(np.median(baseline_masses)) if baseline_masses else 0.
    minimum_mass=median_mass*scar_scale**2
    # No independent count target: size growth often already supplies the area.
    packing = None
    if paint < target and minimum_mass > 0:
        seeds = [valid[i] for i in baseline.candidates]
        candidates = [s for s in seeds if s not in occupied][:limit]
        motifs = sorted(range(3), key=lambda r: ink[r]/SCARS[r][2]**2, reverse=True)
        sizes = [(r, 100*(minimum_mass/ink[r])**.5) for r in motifs if ink[r] > 0]
        sizes = [(r, size) for r, size in sizes if size <= tile*scar_scale]
        blocked = []
        cached_faces = 0
        for seed in candidates:
            if paint >= target:
                break
            if seed in occupied:
                continue
            for region, size in sizes:
                # Finish the full chart proof before caching. Cache at most
                # one mesh worth of face mappings, scoped to this layout.
                cacheable = footprint is not None and cached_faces < len(valid)
                patch = fit(seed, region, size, set() if cacheable else occupied)
                if patch is None:
                    continue
                if not occupied.isdisjoint(patch):
                    reasons['overlap'] += 1
                    if cached_faces + len(patch) <= len(valid):
                        blocked.append((seed, region, size, patch))
                        cached_faces += len(patch)
                    continue
                placements.append(apply(seed, region, size, patch))
                paint += ink[region]*(size/100)**2
                break
        if footprint is not None and paint < target and sizes:
            checkpoint = placements.copy(), uv.copy(), regions.copy()
            start = attempts

            def replace(idx, seed, patch):
                old = placements[idx]
                occupied.difference_update(old.faces)
                for face in old.faces:
                    uv[3*face:3*face+3] = [(0., 0.)]*3
                    regions[3*face:3*face+3] = [-1]*3
                placements[idx] = apply(seed, old.region, old.tile, patch)

            def append(seed, region, size, patch):
                placements.append(apply(seed, region, size, patch))

            packing = _repack(surface, vertices, placements, occupied, blocked, seeds, sizes,
                              ceil((target-paint)/minimum_mass), limit, fit, replace, append)
            packing.update(trials=attempts-start, cached_faces=cached_faces,
                           added=len(placements)-len(checkpoint[0]))
            if not packing['added']:
                placements, uv, regions = checkpoint
                occupied = {f for mark in placements for f in mark.faces}
                packing['rollback'] = True
    masses=[ink[m.region]*(m.tile/100)**2 for m in placements]
    counts=Counter(m.region for m in placements)
    physical=[m.tile for m in placements]
    equivalent=[100*(mass/ink[0])**.5 for mass in masses] if ink[0]>0 else []
    paired=[m.tile/old.tile for m,old in zip(placements,selected)]
    stats=dict(layout_version=6,target_m2=target,baseline_estimated_heavy_m2=baseline_paint,
               estimated_heavy_m2=sum(masses),largest_estimated_heavy_m2=max(masses,default=0.),
               achieved_coverage_multiplier=sum(masses)/baseline_paint if baseline_paint else 0.,
               coverage_shortfall_m2=max(0.,target-sum(masses)),nominal_tile_m=tile,
               nominal_scar_tile_m=tile*scar_scale,density=density,scar_scale=scar_scale,
               footprint_qualified=footprint is not None,
               footprint_digest=footprint.digest if footprint is not None else None,
               fit_scales=dict(Counter(str(m.tile/tile) for m in placements)),
               retries=attempts,candidate_limit=limit,candidate_attempts=attempts,
               accepted=len(placements),baseline_count=len(source_baseline.placements),
               preserved_count=len(selected),resized_count=resized,relocated_count=relocated,
               retained_original_size_count=held,added_count=len(placements)-len(selected),
               minimum_added_paint_m2=minimum_mass,skipped=sum(reasons.values()),reasons=dict(reasons),
               per_region=[counts[i] for i in range(3)],faces=len(occupied),degenerate=len(surface.degenerate),
               paired_size_multiplier_quantiles=np.quantile(paired,[.25,.5,.75]).tolist() if paired else [],
               physical_tile_quantiles_m=np.quantile(physical,[.25,.5,.75]).tolist() if physical else [],
               pigment_equivalent_size_quantiles_m=np.quantile(equivalent,[.25,.5,.75]).tolist() if equivalent else [])
    if packing is not None:
        stats.update(layout_version=7, packing=packing)
    return Layout(tuple(uv),tuple(regions),stats,tuple(placements))

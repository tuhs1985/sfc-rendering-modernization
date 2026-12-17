"""Offline circular scar feasibility probe. No renderer or texture dependencies.

Coordinates are in metres until the final UV transform. Clip samples to the
open disk centred on (.5,.5) of radius .5. A crossing reports potential ink
assuming a fully opaque disk. Never repeat/clamp colour outside that disk.
"""
from collections import defaultdict, deque
from dataclasses import dataclass
from math import cos, dist, hypot, isfinite, radians, sin


@dataclass
class Stamp:
    uv: dict
    cuts: dict  # (face, neighbour, edge) -> largest endpoint disagreement, metres
    boundaries: set
    ambiguous: set
    max_length_error_m: float

    @property
    def continuous(self):
        return not (self.cuts or self.ambiguous)


def _distance(a, b):
    """Shortest distance from origin to closed segment."""
    delta = b - a
    t = -(a * delta.conjugate()).real / abs(delta)**2
    return abs(a + min(1, max(0, t)) * delta)


class Surface:
    def __init__(self, positions, faces, meters_per_unit):
        if not isfinite(meters_per_unit) or meters_per_unit <= 0:
            raise ValueError('invalid metric scale')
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

    @classmethod
    def from_scene(cls, scene, meters_per_unit):
        ids = [scene['corners'][i][0] for i in scene['indices']]
        if len(ids) % 3:
            raise ValueError('incomplete triangle')
        return cls(scene['positions'], zip(*[iter(ids)]*3), meters_per_unit)

    def unfold(self, seed, radius_m, rotation_deg=0):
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
        cuts, boundaries, ambiguous = {}, set(), set()
        error = 0.
        while queue:
            face = queue.popleft()
            chart = charts[face]
            tri = self.faces[face]
            for i, x in enumerate(tri):
                a, b = edge = tuple(sorted((x, tri[i-2])))
                p, q = chart[a], chart[b]
                z, length, _ = self.local[face, edge]
                error = max(error, abs(abs(q-p)-length))
                neighbours = self.edges[edge]
                if len(neighbours) == 2:
                    other = neighbours[1] if neighbours[0] == face else neighbours[0]
                    if other in charts:
                        alt = charts[other]
                        drift = max(abs(chart[v]-alt[v]) for v in edge)
                        if drift > 1e-8 and min(_distance(p, q), _distance(alt[a], alt[b])) < radius_m:
                            cuts[min(face, other), max(face, other), edge] = drift
                        continue
                if _distance(p, q) >= radius_m:
                    continue
                if len(neighbours) != 2:
                    (boundaries if len(neighbours) == 1 else ambiguous).add(edge)
                    continue
                # Select the side opposite the old tip, even for reversed winding.
                vertex, _, offset = self.local[other, edge]
                direction = (q-p) / abs(q-p)
                if ((chart[z]-p)*direction.conjugate()).imag > 0:
                    offset = offset.conjugate()
                charts[other] = {a: p, b: q, vertex: p + direction*offset}
                queue.append(other)
        theta = radians(rotation_deg)
        scale = complex(cos(theta), sin(theta)) / (2*radius_m)
        uv = {}
        for face, mapping in charts.items():
            points = [mapping[i]*scale for i in self.faces[face]]
            uv[face] = tuple((p.real+.5, p.imag+.5) for p in points)
        return Stamp(uv, cuts, boundaries, ambiguous, error)


def ink_crossings(surface, stamp, sample, resolution=256):
    """Probe potential cut edges at half-texel intervals including endpoints.

    sample(u,v) supplies masked ink strength (zero for empty pixels).
    Return peak sampled ink per edge and face. Includes continuous internal
    edges so a tester can verify that pigment actually straddles a seam.
    This is a sampling diagnostic, not a conservative raster coverage proof.
    """
    from math import ceil
    if resolution <= 0:
        raise ValueError('invalid resolution')
    peaks = {}
    for face, uv in stamp.uv.items():
        tri = surface.faces[face]
        for i, a in enumerate(tri):
            edge = tuple(sorted((a, tri[i-2])))
            p, q = uv[i], uv[i-2]
            count = max(1, ceil(2*resolution*dist(p, q)))
            peak = 0
            for j in range(count+1):
                u = p[0] + (q[0]-p[0])*j/count
                v = p[1] + (q[1]-p[1])*j/count
                if hypot(u-.5, v-.5) < .5:
                    peak = max(peak, sample(u, v))
            if peak:
                peaks[face, edge] = peak
    return peaks


@dataclass
class Reconciled:
    uv: dict
    edge_ratio: tuple
    area_ratio: tuple
    flipped_or_collapsed: set
    uncovered: set


def reconcile(surface, stamp, *, fit_gradients=False):
    """Average copies or fit triangle gradients. Inspect ratios before using.

    Baseline is each triangle's isometric UV. A moved frontier can open
    a new hole, so report edges now reaching the disk without a neighbour.
    """
    copies = defaultdict(list)
    for face, points in stamp.uv.items():
        for v, p in zip(surface.faces[face], points):
            copies[v].append(p)
    shared = {v: tuple(sum(axis)/len(points) for axis in zip(*points))
              for v, points in copies.items()}
    if fit_gradients:
        shared = _fit_gradients(surface, stamp, sorted(copies))
    uv, lengths, areas = {}, [], []
    flipped, uncovered = set(), set()

    def area(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])

    for face, before in stamp.uv.items():
        tri = surface.faces[face]
        after = uv[face] = tuple(shared[v] for v in tri)
        ratio = area(*after)/area(*before)
        areas.append(ratio)
        if ratio <= 0:
            flipped.add(face)
        for i, a in enumerate(tri):
            p, q = after[i], after[i-2]
            lengths.append(dist(p,q)/dist(before[i],before[i-2]))
            edge = tuple(sorted((a,tri[i-2])))
            adjacent = surface.edges[edge]
            if len(adjacent) == 2 and any(f not in stamp.uv for f in adjacent):
                x, y = complex(*p)-(.5+.5j), complex(*q)-(.5+.5j)
                if x == y or _distance(x,y) < .5:
                    uncovered.add(edge)
    return Reconciled(uv, (min(lengths),max(lengths)), (min(areas),max(areas)),
                      flipped, uncovered)



def _fit_gradients(surface, stamp, vertices):
    """Dense CPU comparison only. Penalise deviation from each rigid gradient.

    Equal weight per triangle protects tiny bevel faces. Fix one translation
    degree of freedom per axis and re-centre the seed after the solve.
    """
    import numpy as np

    index = {v: i for i, v in enumerate(vertices)}
    triangles = [[index[v] for v in surface.faces[f]] for f in stamp.uv]
    uv = np.array(list(stamp.uv.values()))
    inverse = np.linalg.inv(uv[:, 1:] - uv[:, :1])
    gradient = np.concatenate((-inverse.sum(axis=2, keepdims=True), inverse), axis=2)
    matrix = np.zeros((len(triangles), 2, len(vertices)))
    for i, row in enumerate(triangles):
        matrix[i][:, row] = gradient[i]
    matrix = matrix.reshape(-1, len(vertices))[:, 1:]
    target = np.tile(np.eye(2), (len(triangles), 1))
    solution = np.linalg.solve(matrix.T @ matrix, matrix.T @ target)
    points = np.vstack(([0., 0.], solution))
    points += .5 - points[triangles[0]].mean(axis=0)
    return dict(zip(vertices, map(tuple, points)))

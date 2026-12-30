"""Offline, axis-preserving BRK registration. No game, editor or file dependencies."""
from collections import Counter, defaultdict
from itertools import product
import numpy as np


def triangles(mesh):
    xyz = np.asarray(mesh.points, dtype=float)
    if not len(mesh.polygons) or not len(xyz) or not np.isfinite(xyz).all():
        raise ValueError('Missing or invalid breakup geometry')
    return xyz[[c[0] for c in mesh.corners]].reshape(-1, 3, 3)


def anchors(faces):
    """Canonical cyclic ordering by longest edge. Preserve winding and axis signs."""
    edges = np.roll(faces, -1, axis=1) - faces
    lengths = np.linalg.norm(edges, axis=2)
    rows = np.arange(len(faces))
    start = lengths.argmax(axis=1)
    span = lengths[rows, start]
    valid = span > span.max()*1e-5
    index = rows[valid]
    direction = edges[index[:,None], (start[valid,None]+[0,1])%3] / span[valid,None,None]
    signatures = (direction.reshape(-1,6)*1e4).round().astype(int)
    for row,key in zip(index,signatures):
        yield tuple(key), (span[row], faces[row,start[row]])


def register(parent, child, span):
    """Vote on uniform transforms using distinctive faces, then verify in position space."""
    refs = {}
    for key,anchor in anchors(parent):
        refs[key] = None if key in refs else anchor
    votes = defaultdict(list)
    for key,(length,origin) in anchors(child):
        ref = refs.get(key)
        if ref is None:
            continue
        scale = ref[0]/length
        offset = ref[1]-scale*origin
        # Quantization only clusters hypotheses. Final matches use mesh precision.
        vote = (round(float(np.log(scale)),3), *np.round(offset/span,3))
        votes[vote].append((scale,*offset))
    ranked = sorted(votes.values(),key=len,reverse=True)
    if ranked and len(ranked[0]) >= 3:
        if len(ranked)>1 and len(ranked[1])*2 >= len(ranked[0]):
            raise ValueError('Ambiguous breakup rest transform')
        estimate = np.median(ranked[0],axis=0)
        return float(estimate[0]), estimate[1:]
    # Symmetric meshes can lack distinctive anchors. Bounds are only a candidate.
    x,y = parent.reshape(-1,3),child.reshape(-1,3)
    width = np.ptp(y,axis=0).max()
    if width <= 0:
        raise ValueError('Degenerate breakup bounds')
    scale = span/width
    return float(scale), (x.min(0)+x.max(0)-scale*(y.min(0)+y.max(0)))/2


def contained(parent, child, pending, eps):
    """Find one containing oriented face, never interpolate across atlas islands."""
    lo,hi = parent.min(1)-eps,parent.max(1)+eps
    a,b,c = parent.transpose(1,0,2)
    e,f = b-a,c-a
    n = np.cross(e,f)
    length = np.linalg.norm(n,axis=1)
    # Bound scans for unusually dense or unrelated replacement models.
    if len(pending)*len(parent) > 32_000_000:
        return
    for i in pending:
        tri = child[i]
        possible = np.flatnonzero(((lo<=tri.min(0)) & (hi>=tri.max(0))).all(1) & (length>eps**2))
        if not len(possible) or len(possible)>128:
            continue
        normal = np.cross(tri[1]-tri[0],tri[2]-tri[0])
        area = np.linalg.norm(normal)
        if area <= eps**2:
            continue
        hits = []
        for j in possible:
            unit = n[j]/length[j]
            delta = tri-a[j]
            if normal@unit < area*(1-1e-6) or np.abs(delta@unit).max()>eps:
                continue
            u = delta@np.cross(f[j],unit)/length[j]
            v = delta@np.cross(unit,e[j])/length[j]
            w = np.column_stack((1-u-v,u,v))
            if w.min() < -1e-6:
                continue
            w = w.clip(0,1)
            w /= w.sum(axis=1,keepdims=True)
            if np.abs(w@parent[j]-tri).max()<=eps:
                hits.append((int(j),w.tolist()))
        if len(hits)==1:
            yield i,*hits[0]


def solve(body, fragment):
    parent, raw = triangles(body), triangles(fragment)
    span = np.ptp(parent.reshape(-1,3),axis=0).max()
    if span<=0:
        raise ValueError('Degenerate parent geometry')
    eps = span*1e-6
    scale, offset = register(parent,raw,span)
    child = raw*scale+offset
    # Use positions, not vertex IDs. UV seams can duplicate vertices.
    cells = defaultdict(set)
    def cell(p):
        return tuple(int(k//eps) for k in p)
    for point in body.points:
        cells[cell(point)].add(point)
    points = []
    for point in np.asarray(fragment.points)*scale+offset:
        nearby = set()
        for key in product(*(range(k-1,k+2) for k in cell(point))):
            for p in cells.get(key,()):
                if max(abs(x-y) for x,y in zip(p,point))<=eps:
                    nearby.add(p)
        points.append(next(iter(nearby)) if len(nearby)==1 else None)

    refs = defaultdict(list)
    for _,j in body.polygons:
        for k in range(3):
            ids = tuple(j+(k+t)%3 for t in range(3))
            refs[tuple(body.points[body.corners[q][0]] for q in ids)].append(ids)
    exact = {}
    pending = []
    for i,(_,j) in enumerate(fragment.polygons):
        key = tuple(points[c[0]] for c in fragment.corners[j:j+3])
        hits = refs.get(key,())
        if len(hits)==1:
            exact[i] = hits[0]
        elif not hits and not refs.get(key[::-1]):
            pending.append(i)
    counts = Counter(min(ids)//3 for ids in exact.values())
    # Distinct, verified faces must support the same transform. A lone matching
    # cap or incidental greeble cannot register an unrelated hull.
    if len(counts)<min(3,len(parent),len(raw)) or len(counts)*4<min(len(parent),len(raw)):
        raise ValueError('Insufficient verified breakup faces')
    indices = [-1]*(3*len(raw))
    for i,ids in exact.items():
        if counts[min(ids)//3]==1:
            indices[i*3:i*3+3] = ids
    sparse = {}
    for i,j,weights in contained(parent,child,pending,eps):
        if j in counts:
            continue
        indices[i*3:i*3+3] = range(j*3,j*3+3)
        sparse[i*3] = weights
    return scale,offset.tolist(),indices,sparse

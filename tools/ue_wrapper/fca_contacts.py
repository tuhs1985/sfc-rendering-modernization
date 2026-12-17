"""Offline continuation of existing FCA paint across measured shell contacts."""
from collections import defaultdict, deque
import json

import numpy as np
import qualify_wrap_skin as w
import qualify_wrap_mapping as q

# Source chart -> intersecting skin, in split-fan component numbering.
JOINS = ((26, 18), (27, 21), (15, 2), (15, 23), (0, 11), (0, 12), (0, 3), (18,43), (21,44), (18,2), (21,1))


def contacts(model):
    # Only the input intersection census is used. Never consume the failed
    # whole-hull boolean's output geometry or correspondence.
    raw = (w.OUT/'fca-census.proxy.json').read_bytes()
    if w.digest(raw) != '96a4a33ccf826d64876ecec713cb2db5e3b470a3a72eacba7175d5e46b0bcd17':
        raise ValueError('FCA intersection evidence changed')
    census = json.loads(raw)
    points, faces, _ = w.split_fans(model.positions, model.triangles)
    labels = np.asarray(w.topology(points, faces)['component_ids'])
    tri = np.asarray(faces)
    xyz = np.asarray(points)[tri]
    np.testing.assert_array_equal(xyz, np.asarray(model.positions)[np.asarray(model.triangles)])
    segments = np.asarray(census['input_segments'])
    ids = segments[:, :2].astype(int)
    lines = segments[:, 2:].reshape(-1, 2, 3)
    keep = (np.linalg.norm(lines[:, 1]-lines[:, 0], axis=1)>1e-7) & (labels[ids[:, 0]] != labels[ids[:, 1]])
    ids, lines = ids[keep], lines[keep]
    corners = xyz[ids]
    coords = (lines[:, None]-corners[:, :, :1]) @ np.linalg.pinv(corners[:, :, 1:]-corners[:, :, :1])
    weights = np.concatenate((1-coords.sum(-1,keepdims=True), coords), axis=-1)
    if weights.min() < -1e-4 or np.max(abs(weights @ corners-lines[:,None])) > 1e-5:
        raise ValueError('FCA contact lies outside original triangles')
    return tri, xyz*w.METRES_PER_UNIT, labels, ids, weights


def samples(uv, region, ids, weights, atlas):
    endpoints = weights @ uv.astype(np.float32)[ids]
    coords = np.linspace(endpoints[:,:,0], endpoints[:,:,1], 129, axis=2)
    return np.concatenate([q.sample(atlas[...,3::8], coords[i:i+64], region[ids[i:i+64],None])
                           for i in range(0,len(ids),64)])


def measure(labels, ids, values):
    result = {}
    pairs = np.sort(labels[ids],axis=1)
    for pair in np.unique(pairs,axis=0):
        left,right = values[(pairs==pair).all(1)].transpose(1,0,2,3)
        if max(left.max(),right.max()) <= .05:
            continue
        result['%d/%d'%tuple(pair)] = dict(
            jump=float(abs(left-right).max()),
            both=int((np.minimum(left,right).max((1,2))>.05).sum()),
            mismatched=int((abs(left-right).max((1,2))>.05).sum()))
    return result


def continue_chart(tri, xyz, targets, seeds, uv, region, motif, tile):
    # Transport the original chart's tangent frame around folds, then fit
    # shared vertex coordinates to the measured intersection lines.
    edges = w.edges(tri[targets].tolist())
    by_face = defaultdict(list)
    for face, weights, desired, gradient in seeds:
        by_face[face].append((weights,desired,gradient))
    queue = deque()
    for face, records in by_face.items():
        weights,desired,gradient = records[0]
        queue.append((face,(weights@xyz[face]).mean(0),desired.mean(0),gradient))
    center = (np.array(q.SCARS[motif][:2])+.5)/256
    prior = {}
    while queue:
        face, point, value, gradient = queue.popleft()
        if face in prior or region[face]>=0:
            continue
        b = xyz[face]
        # Closest isometric frame in this triangle's tangent plane.
        basis = np.linalg.qr((b[1:]-b[0]).T)[0]
        u,_,vh = np.linalg.svd(basis.T @ gradient)
        frame = basis @ u @ vh / tile
        chart = value + (b-point) @ frame
        prior[face] = chart
        for k in range(3):
            edge = [k,(k+1)%3]
            mid = chart[edge].mean(0)
            if np.linalg.norm(mid-center) > .38+np.linalg.norm(chart[edge[1]]-mid):
                continue
            for local,_ in edges[tuple(sorted(tri[face,edge]))]:
                other = targets[local]
                if other not in prior:
                    queue.append((other,b[edge].mean(0),mid,frame))
    faces = np.array(list(prior))
    vertices, index = np.unique(tri[faces],return_inverse=True)
    index = index.reshape(-1,3)
    lookup = {v:i for i,v in enumerate(vertices)}
    rows, values = [], []
    for face, corners in zip(faces,index):
        for k in range(3):
            row = np.zeros(len(vertices))
            row[corners[k]] = .025
            rows.append(row)
            values.append(.025*prior[face][k])
        gradient = np.linalg.pinv(xyz[face,1:]-xyz[face,0])
        for axis in gradient:
            row = np.zeros(len(vertices))
            row[corners] = [-axis.sum(),*axis]
            rows.append(row)
            values.append(axis@(prior[face][1:]-prior[face][0]))
    # Long pylon faces have no intermediate vertices. Guide free ends
    # perpendicular to the stamp trace across the foot to avoid streaks.
    if motif == 0:
        # FCA's lower strut uses the small scar. Continue toward negative U,
        # one tile per tile metres, with V following the strut width.
        base = np.vstack([weights@xyz[face] for face,weights,_,_ in seeds])
        foot = base[base[:,0].argmax()]
        upper = xyz[faces].reshape(-1,3)
        upper = upper[upper[:,1]>15]
        tip = upper[upper[:,0].argmax()]
        for face, corners in zip(faces,index):
            for col, (x,y,z) in zip(corners,xyz[face]):
                if y > 15:
                    row = np.zeros(len(vertices))
                    row[col] = 2
                    rows.append(row)
                    values.append(2*(center+np.array([-np.linalg.norm(tip-foot),x-tip[0]])/tile))
    for face, weights, desired, _ in seeds:
        for line, value in zip(weights,desired):
            row = np.zeros(len(vertices))
            row[[lookup[v] for v in tri[face]]] = line*1000
            rows.append(row)
            values.append(value*1000)
    solution = np.linalg.lstsq(rows,values,rcond=1e-9)[0]
    uv[faces] = solution[index]
    region[faces] = motif


def extend(model, uv, regions, atlas, tile):
    tri,xyz,labels,ids,weights = contacts(model)
    region = regions[:,0]
    values = samples(uv,region,ids,weights,atlas)
    before = measure(labels,ids,values)
    for donor, receiver in JOINS:
        if donor in (18,21):
            values = samples(uv,region,ids,weights,atlas)
            # A corner can reference only one stamp. Merge the previously
            # independent upper pylon marks into the two nacelle charts.
            if receiver in (1,2):
                region[(labels==receiver)&(region==2)] = -1
        seeds = defaultdict(list)
        for n in np.flatnonzero((np.sort(labels[ids],axis=1)==sorted((donor,receiver))).all(1)):
            side = int(labels[ids[n,0]]!=donor)
            src,dst = ids[n,[side,1-side]]
            if region[dst]>=0 or values[n,side].max()<=.05:
                continue
            gradient = np.linalg.pinv(xyz[src,1:]-xyz[src,0]) @ (uv[src,1:]-uv[src,0])
            seeds[region[src]].append((dst,weights[n,1-side],weights[n,side]@uv[src],gradient))
        reserved = {r[0]:motif for motif,records in seeds.items() for r in records}
        for motif, records in sorted(seeds.items(),key=lambda item:-len(item[1])):
            records = [r for r in records if region[r[0]]<0]
            if records:
                targets = np.array([i for i in np.flatnonzero((labels==receiver)&(region<0))
                                    if reserved.get(i,motif)==motif])
                continue_chart(tri,xyz,targets,records,uv,region,motif,tile)
    reconcile(tri, xyz, labels, ids, weights, uv, region, atlas)
    regions[:] = region[:,None]
    after = measure(labels,ids,samples(uv,region,ids,weights,atlas))
    if len(after) != 14 or not before.keys() <= after.keys() or any(
            row['jump'] > .08 or not row['both'] for row in after.values()):
        raise ValueError('FCA curved layout failed contact verification')
    return before, after


def reconcile(tri, xyz, labels, ids, weights, uv, region, atlas):
    # Multiple contact curves can meet on one triangle. Solve their equalities
    # together, preserving original chart gradients and shared edge corners.
    values = samples(uv,region,ids,weights,atlas)
    for parts in ((0,11,12),(3,0),(18,43,2),(21,44,1),(15,23)):
        selected = np.isin(labels[ids],parts).all(1) & (region[ids[:,0]]==region[ids[:,1]]) & ((values.max((1,2,3))>.005) | ((region[ids[:,0]]>=0) & (parts[0]==0) &
                    (np.linalg.norm(uv[ids[:,0]].mean(1)-uv[ids[:,1]].mean(1),axis=1)<.30)))
        pairs = ids[selected]
        if not len(pairs):
            continue
        def keys(face):
            return [(region[face],vertex) for vertex in tri[face]]
        vertices = {k for face in pairs.ravel() for k in keys(face)}
        mapping = {k:i for i,k in enumerate(sorted(vertices))}
        size = len(mapping)
        rows, rhs = [], []
        affected = []
        for face in np.flatnonzero(np.isin(labels,parts)&(region>=0)):
            cols = [mapping.get(k,size) for k in keys(face)]
            if min(cols)==size:
                continue
            affected.append((face,cols))
            for axis in np.linalg.pinv(xyz[face,1:]-xyz[face,0]):
                row = np.zeros(size+1)
                row[cols] = [-axis.sum(),*axis]
                rows.append(row[:-1])
                rhs.append(np.zeros(2))
        for (i,j), (wi,wj) in zip(pairs,weights[selected]):
            for left,right in zip(wi,wj):
                row = np.zeros(size)
                row[[mapping[k] for k in keys(i)]] += left
                row[[mapping[k] for k in keys(j)]] -= right
                rows.append(500*row)
                rhs.append(500*(right@uv[j]-left@uv[i]))
        delta = np.linalg.lstsq(np.vstack((rows,.15*np.eye(size))),
                                np.vstack((rhs,np.zeros((size,2)))),rcond=None)[0]
        delta = np.vstack((delta,np.zeros(2)))
        for face,cols in affected:
            uv[face] += delta[cols]


def inspect_contacts(model, entry, atlas):
    _, _, labels, ids, weights = contacts(model)
    uv = np.asarray(entry['uv']).reshape(-1,3,2)
    region = np.asarray(entry['regions'])[::3]
    return measure(labels,ids,samples(uv,region,ids,weights,atlas))


# Offline fit for the pinned 361f1d67 layout only. Seed face, artwork region,
# existing physical tile size in metres, first two barycentric weights, radians.
# Four saucer, three secondary hull and three nacelle additions. No search
# or extra layer is needed in the runtime.
EXTRA_STAMPS = (
    (4073, 1, 78.125, .098638, .3790119, -1.7551521),
    (4208, 2, 78.125, .1118629, .7680059, -1.992671),
    (3452, 0, 107.3, .5804234, .1230224, -2.1354047),
    (3892, 1, 69.41, .0058836, .7361299, -1.4486428),
    (6344, 2, 31.25, .6030153, .2859859, 1.2397248),
    (1590, 0, 31.25, .6838877, .0683041, .7489481),
    (1584, 2, 31.25, .0161846, .3466822, -2.764489),
    (2566, 2, 31.25, .0420933, .8794565, 1.4570747),
    (2664, 0, 31.25, .4386329, .4289349, 1.4593255),
    (4954, 0, 31.25, .1610074, .7197391, .416382),
)


def add_coverage(model, uv, regions, axes, footprint, atlas):
    import compare_local_damage as mapping
    surface = q.Surface(model.positions, model.triangles, w.METRES_PER_UNIT)
    occupied = regions[:,0] >= 0
    _, _, _, ids, weights = contacts(model)
    for seed, motif, size, x, y, turn in EXTRA_STAMPS:
        field, active = mapping.chart(surface, seed, motif, size, axes, footprint,
                                      anchor=(x, y, 1-x-y), turn=turn)
        if not active.any() or (occupied & active).any():
            raise ValueError('FCA extra scar overlaps existing damage')
        # A new mark must never introduce a one-sided painted intersection.
        lines, side = np.where(active[ids])
        if len(lines):
            ends = weights[lines,side] @ field[ids[lines,side]]
            path = np.linspace(ends[:,0], ends[:,1], 129)
            if q.sample(atlas[...,3::8], path, motif).max() > .01:
                raise ValueError('FCA extra scar crosses a component seam')
        uv[active] = field[active]
        regions[active] = motif
        occupied |= active
    return len(EXTRA_STAMPS)

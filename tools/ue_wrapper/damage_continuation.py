"""Offline continuation of custom card pigment beyond a stock chart's boundary."""
from collections import defaultdict, deque

import numpy as np


def neighbours(xyz):
    # Weld positions only. Never use material IDs, hull UVs or a proximity radius.
    xyz = np.asarray(xyz, dtype=float)
    edges = defaultdict(list)
    normals = np.cross(xyz[:,1]-xyz[:,0], xyz[:,2]-xyz[:,0])
    lengths = np.linalg.norm(normals,axis=1)
    normals /= np.maximum(lengths[:,None],1.e-12)
    for face,triangle in enumerate(xyz):
        if lengths[face] <= 1.e-10:
            continue
        p = list(map(tuple,triangle))
        for j in range(3):
            edges[p[j],p[(j+1)%3]].append((face,j))
    for (a,b),items in edges.items():
        reverse = edges.get((b,a),())
        if len(items)==len(reverse)==1:
            f,i = items[0]
            g,j = reverse[0]
            # Avoid back folds, ambiguous junctions and sharp returns onto a thin shell.
            if normals[f] @ normals[g] >= .5:
                yield f,i,g,j


def extend(xyz, mapped, support, density, dimensions=None, *, allowed=None):
    """Unfold a painted boundary through smooth neighbours in physical card space."""
    adj = defaultdict(list)
    for f,i,g,j in neighbours(xyz):
        if allowed is None or (f,g) in allowed:
            adj[f].append((i,g,j))
    identity = np.eye(3)
    # i and j identify the starting corners of oppositely wound shared edges.
    # An intersection solver can retain only a fraction of a face. Do not
    # override that decision by adding the complete triangle from another side.
    clipped = {f for chart in mapped['charts'] for f,b,_ in chart['rows']
               if not np.array_equal(b,identity)}
    for index,chart in enumerate(mapped['charts']):
        scale = dimensions[index] if dimensions is not None else np.ones(2)
        rows = chart['rows']
        seen = {f for f,_,_ in rows}
        queue = deque((f,uv) for f,_,uv in rows if f not in clipped)
        while queue:
            f,uv = queue.popleft()
            for i,g,j in adj[f]:
                if g in seen or g in clipped:
                    continue
                a,b,c = uv[i],uv[(i+1)%3],uv[(i+2)%3]
                p,q,r = xyz[g,[(j+1)%3,j,(j+2)%3]]
                edge = q-p
                length = np.linalg.norm(edge)
                # Probe at half an atlas texel, bounded for very long edges.
                t = np.linspace(0.,1.,min(512,2+int(length*density*2)))[:,None]
                if not np.any(support(a+t*(b-a),index)>-.5):
                    continue
                axis = (b-a)*scale
                side = np.array([-axis[1],axis[0]])
                sign = np.sign(side @ ((c-a)*scale))
                if not sign:
                    continue
                along = (r-p) @ edge / (length*length)
                height = np.linalg.norm(r-p-along*edge)
                # Reflect the next tip across the hinge, retaining both endpoints.
                tip = a + along*(b-a) - sign*height/length*side/scale
                coords = np.empty((3,2))
                coords[j],coords[(j+1)%3],coords[(j+2)%3] = b,a,tip
                rows.append((g,identity,coords))
                seen.add(g)
                queue.append((g,coords))


def cut_length(xyz, tex, corners, stamps, ages=None):
    """Metres of abrupt pigment loss across paired edges, before scar aging.

    Measure all three card levels. Hidden surfaces count too, so this is a
    preparation safeguard, not a prediction of screen-space quality.
    """
    from library_atlas import sample

    edges = defaultdict(list)
    for face,triangle in enumerate(xyz):
        points = list(map(tuple,triangle))
        for j,a in enumerate(points):
            b = points[(j+1)%3]
            if a != b:
                edges[min(a,b),max(a,b)].append((face,j,a<b))
    pairs = [pair for pair in edges.values()
             if len(pair)==2 and any(corners[f,0,0]>=0 for f,_,_ in pair)]
    count = 24
    t = (np.arange(count)+.5)/count

    def read(side):
        faces,j,forward = side.T
        w = np.where(forward[:,None],t,1-t)
        weights = np.zeros((len(j),count,3))
        weights[np.arange(len(j)),:,j] = 1-w
        weights[np.arange(len(j)),:,(j+1)%3] = w
        uv,tags = sample(tex,corners,faces.repeat(count),weights.reshape(-1,3),by_chart=True)
        alpha = np.zeros((len(tags),3))
        for tag in np.unique(tags):
            if tag < 0:
                continue
            stamp = stamps[tag]
            mask = tags==tag
            local = (uv[mask]-.5)*[stamp.width_m,stamp.height_m]
            age = ages[tag] if ages is not None else 0
            for level in range(age,3):
                alpha[mask,level] = stamp.sample(local,level-age)[:,3]
        return alpha.reshape(-1,count,3)

    total = 0.
    for start in range(0,len(pairs),1024):
        block = np.asarray(pairs[start:start+1024])
        a,b = read(block[:,0]),read(block[:,1])
        cuts = ((np.maximum(a,b)>.5)&(np.minimum(a,b)<.05)).any(-1)
        f,j,_ = block[:,0].T
        lengths = np.linalg.norm(xyz[f,j]-xyz[f,(j+1)%3],axis=1)
        total += lengths @ cuts.mean(1)
    return float(total)

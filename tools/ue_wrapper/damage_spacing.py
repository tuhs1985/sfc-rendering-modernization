"""Offline spacing comparison. Continuous charts within verified two-face edges only."""
from collections import Counter, defaultdict
from heapq import heappush, heappop
from math import dist, inf
from time import perf_counter

import numpy as np
import damage_benchmark as b
from damage_surface import _basis, _shape_unfold, _shape_fit, _surface_frame
from roster_census import w
import roster_census as rc


class Portals:
    """Upper bound on surface distance via five crossing points on each manifold edge."""
    def __init__(self,surface,scale,contacts=None):
        self.links = defaultdict(list)
        pts = np.asarray(surface.positions)*scale
        for (u,v),faces in surface.edges.items():
            if len(faces)!=2:
                continue
            a,c = faces
            for p in np.linspace(pts[u],pts[v],5):
                point = tuple(p)
                self.links[a].append((c,point))
                self.links[c].append((a,point))

        if contacts is not None:
            xyz,ids,weights = contacts
            for (i,j),(left,_) in zip(ids,weights):
                for p in np.linspace(*(left@xyz[i]),5):
                    self.links[i].append((j,tuple(p)))
                    self.links[j].append((i,tuple(p)))

    def distance(self,face,start,target,end,limit):
        queue = [(0.,face,tuple(start))]
        best = {}
        result = inf
        while queue:
            cost,f,p = heappop(queue)
            if cost>=best.get((f,p),inf) or cost+dist(p,end)>=min(limit,result):
                continue
            best[f,p] = cost
            if f==target:
                result = cost+dist(p,end)
                continue
            for g,q in self.links[f]:
                step = cost+dist(p,q)
                if step<best.get((g,q),inf) and step+dist(q,end)<min(limit,result):
                    heappush(queue,(step,g,q))
        return result


def budget(target,gain):
    if (gain<=0).any():
        return None
    return int(np.ceil(np.median(target/gain)))


def composite(layers,choices,count,channels=9):
    out = np.zeros((count,channels),dtype=np.float32)
    for i in choices:
        ids,a = layers[i]
        out[ids] += (1-out[ids])*a
    return out


def placement_seeds(layout):
    if type(layout) is not int or layout<0:
        raise ValueError('Expected a nonnegative layout index')
    return 733+2*layout,734+2*layout


def candidate_pool(mesh,xyz,surface,limit=128,tile=b.TILE,layout=0,turns=False):
    points,faces_seed = placement_seeds(layout)
    rng = np.random.default_rng(points)
    axes = _basis(rc.options['rotation'])
    angles = np.random.default_rng([layout,913]) if turns else None
    area = b.areas(xyz)
    weights = rng.dirichlet([1,1,1],limit*3)
    seeds = np.random.default_rng(faces_seed).choice(len(area),len(weights),p=area/area.sum())
    marks = []
    reasons = Counter()
    for attempt,(face,anchor) in enumerate(zip(seeds,weights)):
        if len(marks)>=limit:
            break
        face = int(face)
        region = attempt%3
        center = np.array(rc.q.SCARS[region][:2])+.5
        turn = angles.uniform(0,2*np.pi) if turns else 0.
        charts = _shape_unfold(surface,face,region,tile,axes,rc.footprint,turn=turn,anchor=anchor)
        try:
            patch,reason = _shape_fit(surface,charts,None,region,tile,axes,set(),rc.footprint,turn=turn,anchor=anchor)
        except np.linalg.LinAlgError:
            reason = 'singular'
        if reason:
            reasons[reason]+=1
            continue
        faces = list(patch)
        local = np.array(list(patch.values()))
        planar = local@_surface_frame(surface,face,axes)
        uv = planar/tile+center/256
        tri = xyz[faces]
        edges = tri[:,1:]-tri[:,:1]
        normals = np.cross(edges[:,0],edges[:,1])
        normals /= np.linalg.norm(normals,axis=1)[:,None]
        # Orthonormal coordinates on each facet for both singular values.
        tangent = edges[:,0]/np.linalg.norm(edges[:,0],axis=1)[:,None]
        frame = np.stack((tangent,np.cross(normals,tangent)),axis=2)
        scales = np.linalg.svd(np.linalg.solve(edges@frame,planar[:,1:]-planar[:,:1]),compute_uv=False)
        shared = {}
        jump = 0.
        for f,coords in zip(faces,planar):
            for vertex,p in zip(surface.faces[f],coords):
                jump = max(jump,dist(p,shared.setdefault(vertex,p)))
        marks.append(dict(turn_deg=float(np.degrees(turn)),seed=face,anchor=anchor,point=anchor@xyz[face],region=region,
                          curvature=float(1-(normals@normals[0]).min()),uv=dict(zip(faces,uv)),
                          jump=jump,stretch=float(max(scales.max(),1/scales.min()))))
    return marks,dict(reasons)


def layers_for_view(ids,weights,marks):
    order = np.argsort(ids)
    bounds = np.searchsorted(ids[order],np.arange(int(ids.max())+2))
    for mark in marks:
        indexes,coords = [],[]
        for face,uv in mark['uv'].items():
            if face+1>=len(bounds):
                continue
            subset = order[bounds[face]:bounds[face+1]]
            if len(subset):
                indexes.append(subset)
                coords.append(weights[subset]@uv)
        if not indexes:
            yield np.empty(0,int),np.empty((0,9))
            continue
        pigment = rc.q.sample(rc.masks,np.concatenate(coords),mark['region'])
        keep = pigment.max(1)>0
        yield np.concatenate(indexes)[keep],pigment[keep].astype(np.float32)


def spacing(marks,graph,method,limit):
    chosen = []
    points = np.array([m['point'] for m in marks])
    # Pair the motif order across strategies, including curvature preference.
    for slot in range(limit):
        candidates = [i for i,m in enumerate(marks) if m['region']==slot%3]
        if method=='curvature':
            candidates.sort(key=lambda i:marks[i]['curvature'])
        for i in candidates:
            if i in chosen:
                continue
            if chosen and method!='random':
                nearby = np.flatnonzero(np.linalg.norm(points[chosen]-points[i],axis=1)<38)
                if len(nearby) and method=='euclidean':
                    continue
                if any(graph.distance(marks[i]['seed'],points[i],marks[j]['seed'],points[j],38)<38
                       for j in (chosen[k] for k in nearby)):
                    continue
            chosen.append(i)
            break
        else:
            break
    return chosen


def compare(mesh):
    xyz = b.xyz_m(mesh)
    start = perf_counter()
    surface = b.Surface(mesh.positions,mesh.triangles,w.METRES_PER_UNIT)
    marks,failures = candidate_pool(mesh,xyz,surface)
    pool_s = perf_counter()-start
    t = perf_counter()
    from damage_contacts import detect
    _,_,_,ids,weights = detect(mesh)
    graph = Portals(surface,w.METRES_PER_UNIT,(xyz,ids,weights))
    graph_s = perf_counter()-t
    groups = w.components(len(xyz),[v for v in surface.edges.values() if len(v)==2])
    methods = {}
    for name in ('random','euclidean','geodesic','curvature'):
        t = perf_counter()
        chosen = spacing(marks,graph,name,48)
        methods[name] = dict(indices=chosen,seconds=perf_counter()-t)
    common = min(len(row['indices']) for row in methods.values())
    for row in methods.values():
        chosen = row['indices'][:common]
        row.update(components=len({groups[marks[i]['seed']] for i in chosen}),
                   jump_m=max((marks[i]['jump'] for i in chosen),default=0),
                   stretch=max((marks[i]['stretch'] for i in chosen),default=0),views=[])
    for view in [b.VIEWS[0],b.VIEWS[3]]:
        rows = defaultdict(list)
        total = np.zeros((len(marks),9))
        pixels = 0
        for ids,weights in b.samples(xyz,view):
            layers = list(layers_for_view(ids,weights,marks))
            pixels += len(ids)
            for i,(_,pigment) in enumerate(layers):
                total[i]+=pigment.sum(0,dtype=float)
            for name,row in methods.items():
                ink = composite(layers,row['indices'][:common],len(ids))
                rows[name].append([len(ids),*ink.sum(0,dtype=float)])
        for name,row in methods.items():
            row['views'].append(b.summary(rows[name]))
        if view==b.VIEWS[0]:
            pilot = 100*total/pixels
    return dict(pool_s=pool_s,graph_s=graph_s,accepted=len(marks),failures=failures,
                common=common,methods=methods,pilot_gain=pilot.tolist(),
                placements=[dict(face=m['seed'],anchor=m['anchor'].tolist(),region=m['region']) for m in marks])

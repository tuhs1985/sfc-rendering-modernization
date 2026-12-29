"""Offline coverage policy trial. No cache or launcher integration."""
from collections import defaultdict
from itertools import product
from math import dist
from time import perf_counter

import numpy as np
import layout_metrics as b
import damage_spacing as s
import layout_inputs as rc


def coarsen(ids,weights):
    a,c,d = np.eye(3)
    x,y,z = (a+c)/2,(c+d)/2,(d+a)/2
    children = np.array([[a,x,z],[x,c,y],[z,y,d],[x,y,z]])
    return ids//4,np.einsum('ij,ijk->ik',weights,children[ids%4])


def choose(layers,order,count,target):
    out = np.zeros((count,9),np.float32)
    total = np.zeros(9)
    chosen = []
    for i in order:
        ids,a = layers[i]
        delta = (1-out[ids])*a
        trial = total+delta.sum(0,dtype=float)*100/count
        if np.linalg.norm(trial-target)>=np.linalg.norm(total-target):
            continue
        chosen.append(i)
        total = trial
        out[ids] += delta
        if np.max(abs(total-target))<.15:
            break
    return chosen,total


def dart_order(marks,radius):
    cells = defaultdict(list)
    offsets = list(product((-1,0,1),repeat=3))
    for i,mark in enumerate(marks):
        point = mark['point']
        x,y,z = np.floor(point/radius).astype(int)
        if any(dist(point,q)<radius for a,c,d in offsets
               for q in cells.get((x+a,y+c,z+d),())):
            continue
        cells[x,y,z].append(point)
        yield i


def sparse(ids,bary,marks):
    # Cull by the actual all-family alpha bounds before bilinear filtering.
    y,x = np.nonzero(np.pad(rc.masks.max(-1)>0,1,mode='wrap'))
    x,y = x-1,y-1
    bounds = []
    # A bilinear tap can sit one pixel outside the selected region on either axis.
    for valid in (x+y<=137,(x+y>=133)&(x-y<=-11),(x+y>=133)&(x-y>=-15)):
        xx,yy = x[valid],y[valid]
        bounds.append(((xx.min()-1,yy.min()-1),(xx.max()+1,yy.max()+1))
                      if len(xx) else ((1,1),(0,0)))
    order = np.argsort(ids)
    starts = np.searchsorted(ids[order],np.arange(int(ids.max())+2))
    pairs = []
    for mark in marks:
        indexes,coords = [],[]
        lo,hi = bounds[mark['region']]
        for f,uv in mark['uv'].items():
            if f+1>=len(starts):
                continue
            ix = order[starts[f]:starts[f+1]]
            if not len(ix):
                continue
            tex = bary[ix]@uv
            pix = tex*256-.5
            keep = ((pix>=lo)&(pix<=hi)).all(1)
            if keep.any():
                indexes.append(ix[keep])
                coords.append(tex[keep])
        if not indexes:
            pairs.append((np.empty(0,int),np.empty((0,9))))
            continue
        a = rc.q.sample(rc.masks,np.concatenate(coords),mark['region'])
        keep = a.max(1)>0
        pairs.append((np.concatenate(indexes)[keep],a[keep].astype(np.float32)))
    return pairs


def batch(xyz,view,marks,levels=0,*,project=b.samples):
    ids,weights = zip(*project(xyz,view))
    lengths = list(map(len,ids))
    ids,weights = np.concatenate(ids),np.concatenate(weights)
    for _ in range(levels):
        ids,weights = coarsen(ids,weights)
    return sparse(ids,weights,marks),lengths


def run(mesh,factor=1.):
    tile = b.TILE*factor
    start = perf_counter()
    xyz = b.xyz_m(mesh)
    surface = b.Surface(mesh.positions,mesh.triangles,rc.w.METRES_PER_UNIT)
    targets = rc.masks.sum((0,1))*16.45/rc.masks[...,2].sum()
    targets[:3] = [3.92,7.8,16.45]
    pilot = s.candidate_pool(mesh,xyz,surface,tile=tile)[0]
    if not pilot:
        return dict(status='no rigid candidates',targets=targets.tolist())
    layers,lengths = batch(xyz,b.VIEWS[0],pilot)
    gain = np.mean([a.sum(0,dtype=float) for _,a in layers],0)*100/sum(lengths)
    estimate = [s.budget(targets[i:i+3],gain[i:i+3]) for i in range(0,9,3)]
    if None in estimate:
        return dict(status='insufficient pilot',gain=gain.tolist())
    limit = min(20000,max(192,3*max(estimate)))
    marks,rejects = s.candidate_pool(mesh,xyz,surface,limit,tile)
    prep = perf_counter()-start
    layers,lengths = batch(xyz,b.VIEWS[0],marks)
    rows = []
    for nominal in (38,30,24,21,18,15):
        radius = nominal*factor
        order = list(dart_order(marks,radius))
        chosen,training = choose(layers,order,sum(lengths),targets)
        rows.append(dict(radius=radius,capacity=len(order),marks=len(chosen),
                         chosen=chosen,training=training.tolist(),
                         error=float(abs(training-targets).max())))
        if rows[-1]['error']<=.75:
            break
    best = min(rows,key=lambda row:row['error'])
    chosen = [marks[i] for i in best['chosen']]
    fit = perf_counter()-start
    import damage_contacts
    contacts = damage_contacts.trial(mesh,chosen,tile)
    del layers
    # Freeze choices before evaluating unseen directions and child triangles.
    tests = []
    overlaps = []
    for level,angle in [(0,37),(0,113),(1,37)]:
        shape = b.xyz_m(b.refine(mesh)) if level else xyz
        layers,lengths = batch(shape,(24,420,angle),chosen,level)
        paint = s.composite(layers,range(len(chosen)),sum(lengths))
        totals = np.add.reduceat(paint,np.cumsum([0]+lengths[:-1]),axis=0,dtype=float)
        summary = b.summary(np.column_stack([lengths,totals]))
        gross = sum((a.sum(0,dtype=float) for _,a in layers),np.zeros(9))
        overlaps.append((100*(gross-totals.sum(0))/sum(lengths)).tolist())
        tests.append(dict(level=level,angle=angle,**summary))
        del paint,layers
    return dict(contacts=contacts,targets=targets.tolist(),gain=gain.tolist(),budget=estimate,
                candidates=len(marks),rejects=rejects,prep_s=prep,fit_s=fit,
                rows=rows,radius=best['radius'],tests=tests,overlap_pp=overlaps,
                placements=[dict(face=m['seed'],anchor=m['anchor'].tolist(),region=m['region'])
                            for m in chosen])

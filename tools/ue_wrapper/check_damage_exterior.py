"""Reproduce the frozen FCA scar comparison without writing an enabled layout."""
import argparse
import json
from pathlib import Path
from time import perf_counter
import numpy as np

import check_damage_benchmark as controls
import damage_benchmark as b
import damage_exterior as e
import damage_spacing as spacing
from PIL import Image


def replay(args):
    mesh = b.inputs(args,'fca')
    receipt = controls.load('policy-fca')
    pool,_ = spacing.candidate_pool(mesh,b.xyz_m(mesh),
        b.Surface(mesh.positions,mesh.triangles,b.rc.w.METRES_PER_UNIT),192)
    choices = min(receipt['rows'],key=lambda r:r['error'])['chosen']
    marks = [pool[i] for i in choices]
    sequence = [dict(face=m['seed'],anchor=m['anchor'].tolist(),region=m['region']) for m in marks]
    if b.rc.w.digest(json.dumps(sequence,sort_keys=True).encode())!=controls.FROZEN['fca']:
        raise ValueError('FCA placements changed')
    return mesh,marks,receipt['contacts']['marks']


def artwork(game):
    channels = [b.rc.masks]
    for pair in b.rc.PAIRS:
        for name in pair:
            with Image.open(game/'Assets/Textures'/name) as image:
                channels.append(np.asarray(image.convert('RGB'))/255.)
    return np.concatenate(channels,axis=2)


def contributions(samples):
    """72-channel replay includes unmasked roughness. Weight after filtering."""
    result = samples.copy()
    result[...,63:] *= result[...,:9]
    return result


def seams(s,uv,region,atlas,raw=None):
    peak = np.zeros(atlas.shape[2])
    lines = []
    for i in uv:
        for j,left,right,_ in s.graph[i]:
            if j>i and j in uv:
                lines.append([left@uv[i].astype(np.float32),right@uv[j].astype(np.float32)])
    for start in range(0,len(lines),32):
        batch = np.array(lines[start:start+32])
        coords = np.linspace(batch[:,:,0],batch[:,:,1],129,axis=2)
        ink = b.rc.q.sample(atlas,coords,region)
        if ink.shape[-1] == 72:
            if raw is not None:
                raw.append(float(abs(ink[:,0,:,63:]-ink[:,1,:,63:]).max()))
            ink = contributions(ink)
        peak = np.maximum(peak,abs(ink[:,0]-ink[:,1]).max((0,1)))
    return float(peak.max())


def coverage(s,charts,view,width):
    # Compare the same depth-tested samples before and after chart fitting.
    totals = np.zeros((len(charts),9))
    retained = np.zeros(len(charts))
    pixels = 0
    for ids,weights in b.samples(s.xyz,view):
        pixels += len(ids)
        source = np.zeros(len(ids),np.float32)
        for k,(idx,values) in enumerate(spacing.layers_for_view(ids,weights,charts)):
            totals[k] += values.sum(0,dtype=float)
            if k%width==0:
                source.fill(0)
                source[idx] = values[:,2]
            retained[k] += np.minimum(source[idx],values[:,2]).sum(dtype=float)
    return totals*100/pixels,retained.reshape(-1,width)/np.maximum(totals[::width,2:3],1e-15)


def run(args):
    start = perf_counter()
    mesh,marks,old = replay(args)
    atlas = artwork(args.game)
    s = e.skin(mesh,args.views)
    rows = {}
    charts = []
    for i,mark in enumerate(marks):
        if not old[i]['pairs']:
            continue
        baseline = {j:s.bary[j]@mark['uv'][k] for j,k in enumerate(s.parent) if k in mark['uv']}
        charts.append(dict(mark,uv=baseline))
        attempts = {}
        for method in ('rigid','bounded','pinned'):
            stats,uv = e.assess(s,mark,b.TILE,method=='bounded',method=='pinned')
            missing = sorted(set(map(tuple,old[i]['pairs']))-set(stats['pairs']))
            stats['missing'] = missing
            stats['graphics_jump'] = seams(s,uv,mark['region'],atlas)
            stats['eligible'] = stats['accept'] and not missing and stats['graphics_jump']<=.08
            attempts[method] = stats
            charts.append(dict(mark,uv=uv))
        rows[i] = dict(previous=old[i]['variants']['expanded']['accept'],attempts=attempts)
    scores,retained = coverage(s,charts,(24,420,37),4)
    for (i,row),values,keep in zip(rows.items(),scores.reshape(-1,4,9),retained):
        row['original'] = values[0].tolist()
        row['selected'] = None
        for (name,stats),value,overlap in zip(row['attempts'].items(),values[1:],keep[1:]):
            stats['original_heavy_overlap'] = float(overlap)
            stats['visible'] = value.tolist()
            if stats['eligible'] and overlap>=.90 and value[2]>0 and not row['selected']:
                row['selected'] = name
        print(i,row['selected'],np.round(values[:,2],4),flush=True)
    report = dict(views=args.views,marks=rows,faces=len(s.xyz),joins=len(s.joins),
                  open_edges=s.open_edges,cuts=s.cuts,seconds=perf_counter()-start,
                  peak_mib=b.rc.peak_mb(),placements=controls.FROZEN['fca'],pins=b.PINS)
    path = b.OUT/f'exterior-{args.views}.json'
    path.write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('game','reader','profile'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--views',type=int,choices=[24,96],default=24)
    run(parser.parse_args())

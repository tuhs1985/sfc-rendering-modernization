"""Quantify ship-interior detail against UE subpixel samples, separately from coverage."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from check_smaa import read_input
from check_internal_smaa import W, H, MODES, LARGE, KEYS
from sample_internal_reference import TICKS, block

OFFSETS = np.array([(1,-3),(-1,3),(5,1),(-3,-5),(-5,5),(-7,-1),(3,7),(7,-7)])
# Entire fixed features on the saved camera before the zoom. No selection by filter response.
REGIONS = {'letters': (1180,655,1295,698), 'bridge': (1050,640,1215,700),
           'rings': (886,666,1043,731), 'stripe': (908,899,1056,968),
           'nacelle': (483,731,724,830), 'strut': (546,801,878,895),
           'crossing': (1010,728,1177,809), 'deflector': (744,966,818,1027)}
BOW = {'letters': (1170,599,1345,699), 'digits': (1347,550,1430,656),
       'bridge': (1121,501,1298,589), 'rings': (970,513,1120,660),
       'nacelle': (504,340,693,454), 'strut': (882,274,971,478),
       'crossing': (744,432,978,545)}


def receipt(folder, paired_only=False):
    rows = [json.loads(l) for l in (folder/'verification.jsonl').read_text().splitlines()]
    entries = {(r['scale'], r['tick'], r['level'], r['command']): r for r in rows}
    cases = [(150, t, 'stress' if t in (64,69) else 'verify') for t in TICKS]
    cases += [(200, t, 'stress' if t in (64,69) else 'verify') for t in TICKS]
    if not paired_only:
        cases += [(s,t,'stress') for s in (100,125) for t in (64,69)]
    cases += [(200,t,'alone') for t in TICKS]
    if len(entries) != len(cases)*2 or len(entries) != len(rows):
        raise ValueError('Incomplete verification')
    out = {}
    for s,t,command in cases:
        a,b = [entries[s,t,fl,command] for fl in (101,110)]
        if (a['digest'],a['source']) != (b['digest'],b['source']):
            raise ValueError('Feature level disagreement')
        if s in (150, 200):
            out[t,'alone' if command=='alone' else 'internal' if s==150 else 'large'] = a
    return out


def load_frame(folder, tick, mode, metadata):
    keys = ('alone',) if mode=='alone' else MODES
    with np.load(folder/f'{mode}-{tick}.npz', allow_pickle=False) as archive:
        packed = archive['packed']
        layers = [archive[k] for k in keys]
    digest = hashlib.sha256()
    for arr in (packed, *layers):
        digest.update(arr.tobytes())
    if digest.hexdigest() != metadata[tick,mode]['digest']:
        raise ValueError('Unpaired native image')
    return packed, np.stack(layers, axis=1)


def timing(folder):
    runs = [json.loads(l) for l in (folder/'timings.jsonl').read_text().splitlines()]
    if len(runs) != 6*len(KEYS):
        raise ValueError('Missing or repeated timing cases')
    out = {}
    for key in KEYS:
        out[key] = {}
        for tick in (64,69):
            rows = [r for r in runs if r['mode']==key and r['tick']==tick]
            if sorted(r['repeat'] for r in rows) != [1,2,3]:
                raise ValueError('Missing timing run')
            r = dict(mib=max(t['peak_bytes'] for t in rows)/2**20)
            for name in ('filter_ms','return_ms'):
                times = np.array([t[name] for t in rows])
                if times.shape!=(3,48) or not np.isfinite(times).all():
                    raise ValueError('Unusable timing')
                r[name] = np.percentile(times, [50,95]).tolist()
            out[key][str(tick)] = r
    return out


def footprint(records, indices, scale):
    """Visibility at the actual D3D11 sample positions. Never interpolate an ID."""
    y,x = divmod(indices, W)
    u = (16*x[:,None]+8+OFFSETS[None,:,0])*scale//1600
    v = (16*y[:,None]+8+OFFSETS[None,:,1])*scale//1600
    requests = u+v*(W*scale//100)
    idx = records[:,0]&0xffffff
    where = np.full(W*H*scale**2//10000, -1, 'i4')
    where[idx] = np.arange(len(idx), dtype='i4')
    samples = where[requests]
    ids = records[samples,0] >> 24
    z = records[samples,2].view('<f4')
    same = (samples.min(1)>=0) & (ids.max(1)==ids.min(1))
    smooth = 2015.3*(z.max(1)-z.min(1)) <= 4*z.min(1)
    return ids[:,0], same & smooth


def interiors(lab, folder, reference, tick, meta, candidate=None):
    tri, first = load_frame(folder,tick,'internal',meta)
    protected = {}
    if candidate is not None:
        path, rows = candidate
        identity = meta[tick,'internal']
        both = [rows[tick,level] for level in (101,110)]
        if (any(r['source'] != identity['source'] or r['scale'] != 150 or
                r['command'] != identity['command'] for r in both)
                or both[0]['digest'] != both[1]['digest']):
            raise ValueError('Unpaired area replay')
        packed, trial = load_frame(path,tick,'internal',{(tick,'internal'):both[0]})
        if not np.array_equal(packed,tri):
            raise ValueError('Coverage or depth classification changed')
        guard = ((tri>>24)!=8)
        if not np.array_equal(first[guard],trial[guard]):
            raise ValueError('Changed partial coverage or depth break')
        protected = dict(protected=int(guard.sum()), changed=int(np.any(first[:,0]!=trial[:,0],1).sum()))
        first = trial
    comparison, second = load_frame(folder,tick,'alone',meta)
    large, third = load_frame(folder,tick,'large',meta)
    if meta[tick,'alone']['source'] != meta[tick,'large']['source']:
        raise ValueError('Different 200% controls')
    # Track full-image differences before restricting the reference mask.
    changed = np.abs(first.astype('i2')-first[:,:1,:]).max(2)>0
    boundaries = dict(partial=((tri>>24 & 15)<8), split=(tri>>31)>0)
    stats = {k:dict(pixels=int(v.sum()), touched=changed[v].sum(0).tolist()) for k,v in boundaries.items()}
    stats['all'] = dict(pixels=len(tri), touched=changed.sum(0).tolist())
    stats.update(protected)
    with np.load(reference/f'ref-{tick}.npz', allow_pickle=False) as ref:
        idx, who, total, span = (ref[name] for name in ('idx','owner','total','span'))
    valid = span<=4
    poses = []
    for s,packed in [(150,tri),(200,comparison)]:
        records = read_input(lab,s,tick)
        if hashlib.sha256(records.tobytes()).hexdigest()!=meta[tick,'alone' if s==200 else 'internal']['source']:
            raise ValueError('Source fingerprint changed')
        if s == 200:
            # A 4x4 grid spans .75 of a pixel instead of .5. Confirm the
            # projection really moved using independent depth on sloped faces.
            pi, _, _, lo, hi = block(records)
            _, j, k = np.intersect1d(idx,pi,assume_unique=True,return_indices=True)
            span2 = 2015.3*(hi[k]-lo[k])/lo[k]
            slope = (span2>.35) & (span2<2)
            ratio = float(np.median(span[j][slope]/span2[slope]))
            if slope.sum()<500 or not 1.47 < ratio < 1.53:
                raise ValueError(f'Unconfirmed subpixel shifts at {tick}')
            stats['depth_ratio'] = ratio
        ids, keep = footprint(records,idx,s)
        pi = packed&0xffffff
        loc = np.searchsorted(pi,idx).clip(max=len(pi)-1)
        valid &= keep & (ids==who) & (pi[loc]==idx) & ((packed[loc]>>24)==8)
        poses.append(loc)
    pi = large&0xffffff
    loc = np.searchsorted(pi,idx).clip(max=len(pi)-1)
    valid &= (pi[loc]==idx) & ((large[loc]>>24)==8)
    a,b = [m[valid] for m in poses]
    selected = third[loc[valid]][:,[MODES.index(key) for key in LARGE]]
    values = np.concatenate((first[a],second[b],selected),axis=1).astype('f4')
    return idx[valid], who[valid], values, total[valid].astype('f4')/16, stats


def neighbours(idx):
    lookup = np.full(W*H,-1,'i4')
    lookup[idx] = np.arange(len(idx), dtype='i4')
    neighbours = idx[:,None].astype('i4')+np.array([1,W],dtype='i4')
    y,x = divmod(idx, W)
    neighbours[y==H-1,1] = -1
    neighbours[x==W-1,0] = -1
    return np.where(neighbours>=0,lookup[neighbours],-1)


def accumulate(target, key, block):
    if not len(block):
        return
    v = block.astype('f8').reshape(len(block),len(KEYS),-1)
    squares = (v*v).sum((0,2))
    count = len(v)*v.shape[2]
    sums,total = target.get(key,(0,0))
    target[key] = (sums+squares,total+count)


def reduce(target):
    return {key:dict(count=total, rms=dict(zip(KEYS,np.sqrt(sums/total).tolist())))
            for key,(sums,total) in target.items()}


def scores(lab, folder, reference, area=None):
    alternate = not (lab/'scale100').exists()
    meta = receipt(folder,alternate)
    candidate = None
    if area is not None:
        rows = [json.loads(s) for s in (area/'verification.jsonl').read_text().splitlines()]
        if len(rows)!=2*len(TICKS):
            raise ValueError('Incomplete area replay')
        candidate = area, {(r['tick'],r['level']):r for r in rows}
    offsets = [json.loads(l) for l in (reference/'projections.jsonl').read_text().splitlines()]
    if (len(offsets)!=5 or len({row['digest'] for row in offsets})!=5 or
            {tuple(row['offset']) for row in offsets} != {(0,0), *[(x,y) for x in (-.125,.125) for y in (-.125,.125)]}):
        raise ValueError('Missing subpixel references')
    for k,file in [('scene',lab/'fca/scene.json'), ('profile',lab/'sample16.json')]:
        if {r[k] for r in offsets}!={hashlib.sha256(file.read_bytes()).hexdigest()}:
            raise ValueError('Different scene or illumination')
    total, prev, frames = {}, None, {}
    for tick in TICKS:
        idx, ids, pixels, ref, stats = interiors(lab, folder, reference, tick, meta,candidate)
        if len(idx)<30000:
            raise ValueError('Insufficient matched pixels')
        error = pixels-ref[:,None,:]
        group = 'solo' if tick<=68 else 'fleet'
        if tick in (68,69,74,76,78):
            prev = None
        y,x = divmod(idx,W)
        areas = {'all': np.ones(len(idx),bool), group: np.ones(len(idx),bool)}
        if tick<=67:
            for name,(l,t,r,b) in (BOW if alternate else REGIONS).items():
                areas[name] = (x>=l)&(x<r)&(y>=t)&(y<b)
        # Mark high-frequency features using only the 16-sample reference.
        near = neighbours(idx)
        i,j = np.nonzero(near>=0)
        other = near[i,j]
        valid = ids[i]==ids[other]
        i,other = i[valid],other[valid]
        delta = ref[other]-ref[i]
        contrast = np.abs(delta).max(1)
        detail = np.zeros(len(idx),bool)
        detail[i[contrast>=8]] = True
        detail[other[contrast>=8]] = True
        per = {}
        for name,mask in areas.items():
            edge = mask & detail
            gradient = mask[i]&mask[other]&(contrast>=8)
            if not edge.any() or not gradient.any():
                continue
            p,q = i[gradient],other[gradient]
            g = pixels[q]-pixels[p]
            ref_grad = delta[gradient,None,:]
            for metric, block in [('pixels',error[mask]), ('detail',error[edge]), ('grad_error',g-ref_grad),
                                  ('contrast',g), ('reference',np.broadcast_to(ref_grad,g.shape))]:
                accumulate(total,name+'.'+metric,block)
                if name=='all':
                    accumulate(per,metric,block)
            if prev is not None:
                old,old_ids,old_error,old_edge = prev
                _,a,b = np.intersect1d(idx,old,assume_unique=True,return_indices=True)
                select = mask[a]&(detail[a]|old_edge[b])&(ids[a]==old_ids[b])
                # Subtract actual reference motion, including fractional pan. No cut joins.
                residual = error[a[select]]-old_error[b[select]]
                accumulate(total,name+'.motion',residual)
                if name=='all':
                    accumulate(per,'motion',residual)
        prev = (idx,ids,error,detail)
        frames[tick] = dict(full=stats, eligible=len(idx),detail=int(detail.sum()),scores=reduce(per))
    return dict(summary=reduce(total), frames=frames, gpu=timing(folder) if area is None else {})


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('lab','folder','reference'):
        p.add_argument(arg,type=Path)
    opts = p.parse_args()
    result = scores(opts.lab,opts.folder,opts.reference)
    with (opts.folder/'quality.json').open('x', encoding='utf-8') as out:
        json.dump(result,out,indent=2,allow_nan=False)
    for key,info in result['summary'].items():
        if key.startswith(('all.', 'fleet.', 'solo.')) or key.endswith('.detail'):
            print(key,info['count']//3,np.round(list(info['rms'].values()),3))

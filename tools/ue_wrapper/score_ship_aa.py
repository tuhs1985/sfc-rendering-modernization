"""Score native composites against independent surface coverage and pan deltas."""
from pathlib import Path
import argparse
import json

import numpy as np
from PIL import Image

import probe_fractional_coverage as rasterizer
from check_smaa import MODES as VIEWS, geometry, native
W, H = 1920, 1080


def truth(lab, tick, factor):
    clip, faces, poses = geometry(lab, None, tick)
    triangles = []
    for pose in poses:
        v = clip + pose[5:]
        xy = v[:, :2]/v[:, 3:] * [W/2, -H/2] + [W/2, H/2]
        triangles.append(xy[faces].reshape(-1, 3, 2))
    x, y = rasterizer.W, rasterizer.H
    try:
        rasterizer.W, rasterizer.H = W, H
        fine = rasterizer.raster(np.concatenate(triangles), factor, 0.)
        return fine.reshape(H, factor, W, factor).mean((1,3), dtype='f4')
    finally:
        rasterizer.W, rasterizer.H = x, y


def measure(lab, factor):
    dest = lab/'smaa-results'
    rows = [s.split(',') for s in (dest/'measurements.csv').read_text().splitlines()]
    bad = [s for s in rows if s[0]=='indexed' and int(s[-1])]
    if bad or sum(s[0]=='indexed' for s in rows)!=32:
        raise ValueError(f'Invalid indexed results {bad}')
    previous = None
    results = {}
    lookup = np.array([i.bit_count() for i in range(256)], 'f4') / 8
    for tick in range(64,80):
        ref = truth(lab, tick, factor)
        masks, rgb = [], []
        for name in VIEWS:
            prefix, suffix = name.split('-')
            mask, frame = native(dest/f'{prefix}-{tick}-{suffix}.bin')
            coverage = lookup[mask] if suffix in ('off','smaa') else mask.astype('f4')/8
            masks.append(coverage)
            rgb.append(frame)
            Image.fromarray(frame).save(dest/f'{tick}-{name}.png')
        masks = np.stack(masks)
        if not np.array_equal(masks[0], masks[1]) or not np.array_equal(masks[3], masks[4]):
            raise ValueError('Surface filter changed coverage')
        edge = ((ref>0)&(ref<1)) | (masks!=ref).any(0)
        errors = masks - ref
        # Use the same pixels for all methods. Whole-frame zeroes hide thin detail.
        scores = 100*np.sqrt(np.mean(errors[:,edge]**2,axis=1))
        if max(scores[3],scores[5]) >= scores[2] or max(scores[3],scores[5]) > 9:
            raise ValueError(f'Indexed coverage failed at {tick}: {scores}')
        change = np.zeros(len(VIEWS))
        if tick in (65,66,67,70,71,72,73):
            last, border = previous
            change = 100*np.sqrt(np.mean((errors[:,border|edge]-last[:,border|edge])**2,axis=1))
        previous = errors,edge
        interior = (masks==1).all(0)&(ref==1)
        diffs = np.array([np.mean(abs(frame[interior].astype(float)-rgb[2][interior])) for frame in rgb])
        results[tick] = dict(edge_pixels=int(edge.sum()), rms=scores.tolist(), step=change.tolist(),
                             detail_mae_to_200=diffs.tolist())
        print(tick, edge.sum(), 'edge',np.round(scores,2),'pan',np.round(change,2),flush=True)
    for group in ('ms','meshms','guardms'):
        times = np.array([list(map(float,s[1:])) for s in rows if s[0]==group])
        for t in (64,69):
            for pct,on in [(150,0),(150,1),(200,0)]:
                case = times[(times[:,1]==pct)&(times[:,2]==t)&(times[:,3]==on)]
                if len(case):
                    print(group,t,pct,on,np.round(np.percentile(case[:,5],[50,95]),4))
    for k in ('rms','step','detail_mae_to_200'):
        print(k,np.round(np.mean([r[k] for r in results.values() if any(r[k])],axis=0),3))
    (dest/'metrics.json').write_text(json.dumps(dict(methods=VIEWS,grid=factor,frames=results),indent=2))
    gallery(dest)


def gallery(dest):
    template = Path(__file__).with_name('compare_ship_aa.html').read_text(encoding='utf-8')
    data = (dest/'metrics.json').read_text()
    (dest/'compare.html').write_text(template.replace('__MEASUREMENTS__', data),encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lab',type=Path)
    parser.add_argument('--grid',type=int,default=16,choices=[8,16])
    args = parser.parse_args()
    measure(args.lab,args.grid)

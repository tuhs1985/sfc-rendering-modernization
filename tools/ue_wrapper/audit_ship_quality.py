"""Offline FCA comparison. A centred 2x projection at 200% gives 4x sampling at tick 64 only."""
from pathlib import Path
import argparse
import json
import shutil
import tempfile
import numpy as np

from sample_internal_reference import capture, BASE, W, H
from score_internal_smaa import receipt, interiors, BOW, REGIONS, KEYS, read_input

LAB = BASE.parent / 'ue-interior-lab'


def reference(source, engine, out):
    # ProbePan keeps the only ship stationary at tick 64. Later ticks move in
    # projection-dependent units and must not be compared to the original.
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        root = Path(tmp)
        shutil.copytree(BASE/'fca', root/'fca')
        scene = root/'fca/scene.json'
        data = json.loads((source/'fca/scene.json').read_bytes())
        for frame in data['frames']:
            p = frame['projection']
            if p[0][2] or p[1][2]:
                raise ValueError('Expected centred projection')
            p[0][0] *= 2
            p[1][1] *= 2
            # Right half for the bow lettering. Reduce later fleet occupancy.
            if source != BASE:
                p[0][2] = 1.0
        scene.write_text(json.dumps(data), encoding='utf8')
        capture(engine, scene, source/'sample16.json', root, out/'capture.log')
        raw = read_input(root, 200, 64)
        np.save(out/'reference.npy', raw)


def integrate(records, idx, scale, right=False):
    """Linear area overlap in stored RGB code values. Exclude incomplete footprints."""
    y, x = divmod(idx.astype('i8'), W)
    n = 4 if scale == 4 else 2
    def axis(v, extent):
        pos = v*scale - (extent if scale == 4 else 0)
        taps = np.floor(pos).astype('i8')[:, None]+np.arange(n)
        w = np.minimum(taps+1, pos[:, None]+scale)-np.maximum(taps, pos[:, None])
        return taps, w/scale
    u, wx = axis(x, W*2 if right else W)
    v, wy = axis(y, H)
    width = int(W*min(2, scale))
    height = int(H*min(2, scale))
    valid = (u[:, 0]>=0)&(v[:, 0]>=0)&(u[:, -1]<width)&(v[:, -1]<height)
    locations = np.full(width*height, -1, dtype='i4')
    locations[records[:, 0]&0xffffff] = np.arange(len(records))
    lookup = locations[(v[:, :, None]*width+u[:, None, :]).clip(0, len(locations)-1)]
    valid &= (lookup>=0).all((1,2))
    samples = records[lookup]
    valid &= ((samples[..., 0]>>24)==1).all((1,2))
    depth = samples[..., 2].copy().view('<f4')
    lo, hi = depth.min((1,2)), depth.max((1,2))
    valid &= (lo>0)&(2015.3*(hi-lo)<=4*lo)
    rgb = samples[..., 1].copy().view('u1').reshape(-1,n,n,4)[..., 2::-1]
    return np.einsum('nijc,ni,nj->nc', rgb, wy, wx), np.einsum('nij,ni,nj->n', depth, wy, wx), valid


def score(source, folder, ref, regions, out):
    meta = receipt(folder, source != BASE)
    idx, owner, images, fixed, _ = interiors(source, folder, ref, 64, meta)
    target, z, ok = integrate(np.load(out/'reference.npy'), idx, 4, source != BASE)
    ok &= owner==1
    modes = {'fixed_lod':fixed}
    for s in (150,200):
        raw, depth, full = integrate(read_input(source,s,64), idx, s/100)
        # At 150% the fractional box centroid differs by 1/18 pixel.
        ok &= full & (2015.3*np.abs(depth-z)<=(1 if s==150 else .1)*z)
        modes[f'area{s}'] = raw
    for m in ('base','adaptive','alone','200-base','200-adaptive'):
        modes[m] = images[:,KEYS.index(m)]
    if ok.sum()<10000:
        raise ValueError('Insufficient aligned pixels')
    y,x = divmod(idx, W)
    result = {}
    for name,(l,t,r,b) in dict(all=(0,0,W,H), **regions).items():
        keep = ok & (x>=l)&(x<r)&(y>=t)&(y<b)
        if keep.sum()<100: continue
        row = {'pixels':int(keep.sum())}
        for key,val in modes.items():
            row[key] = round(float(np.mean((val[keep]-target[keep])**2)**.5),3)
        result[name] = row
        print(name, *row.values())
    print('columns', *result['all'])
    (out/'audit.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--capture', type=Path)
    args = parser.parse_args()
    for name, source, folder, ref, regions in (
            ('aft', BASE, LAB/'aft', LAB/'ref16', REGIONS),
            ('bow', LAB/'bow', LAB/'forward', LAB/'bow-ref', BOW)):
        out = args.out.resolve()/name
        if args.capture:
            out.mkdir(parents=True)
            reference(source, args.capture, out)
        else:
            score(source, folder, ref, regions, out)


if __name__ == '__main__':
    main()

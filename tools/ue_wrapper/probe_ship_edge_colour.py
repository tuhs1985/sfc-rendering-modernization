"""Compare edge colour selection against eight independently shaded FCA views.

This is an offline reference. Geometry supplies the requested sample's owner
and depth. Only the single unshifted frame can supply colour. Background,
owner and depth come together from the old path if no candidate qualifies.
"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from check_coverage_mesh import inputs
from probe_fractional_coverage import H, W, SAMPLES, compose, planes


def choose(source, reference, projection, limit, radius=4, second_bias=.002):
    pixels, z, ids = source
    owners, depth = reference[:2]
    src = pixels.view('u1').reshape(H,W,4)
    hit = owners != 0
    bgra = np.zeros((*owners.shape,4),'u1')
    out_ids, out_z = owners.copy(), depth.copy()
    # Express separation along the view direction in approximate pixel widths.
    # This scales with projected size and distance rather than a fixed Z delta.
    # In the two-owner fixture the copied second ship also has a synthetic Z bias.
    infinity = -projection[2][2]
    pitch = min(abs(projection[0][0])*W, abs(projection[1][1])*H)/2
    scale = (infinity + (ids==2)*second_bias - z)/pitch
    if np.any(scale[ids!=0] <= 0):
        raise ValueError('Nonpositive projected pixel footprint')
    centre = hit & (ids==owners) & (abs(z-depth) <= limit*np.maximum(scale,0))
    bgra[centre] = np.broadcast_to(src,bgra.shape)[centre]
    n,y,x = np.nonzero(hit & ~centre)
    sx,sy = (SAMPLES[n]/16-.5).T
    best = np.full(len(x),np.inf)
    xi,yi = x.copy(),y.copy()
    # Nearest compatible source centre. Never use the reference colour to choose it.
    for dy in range(-radius,radius+1):
        for dx in range(-radius,radius+1):
            if dx == dy == 0:
                continue
            u,v = x+dx,y+dy
            inside = (u>=0)&(u<W)&(v>=0)&(v<H)
            u,v = u.clip(0,W-1),v.clip(0,H-1)
            d = (dx-sx)**2+(dy-sy)**2
            take = (inside & (d<best) & (ids[v,u]==owners[n,y,x]) &
                    (abs(z[v,u]-depth[n,y,x])<=limit*scale[v,u]))
            best[take] = d[take]
            xi[take],yi[take] = u[take],v[take]
    bgra[n,y,x] = src[yi,xi]
    failed = ~np.isfinite(best)
    ix = n[failed],y[failed],x[failed]
    out_ids[ix],out_z[ix] = ids[y[failed],x[failed]],z[y[failed],x[failed]]
    if not np.array_equal(ids[yi,xi],out_ids[n,y,x]):
        raise ValueError('Unrelated owner')
    bgra[out_ids==0] = 0
    return out_ids,out_z,bgra,len(x),len(x[failed])


def measure(source,reference,projection):
    pixels,z,ids = source
    owner,depth,colour = reference
    valid = owner!=0
    # Fixed population for every policy, including fallbacks at missing texels.
    edge = valid & ((ids!=owner)|(abs(z-depth)>.001))
    same = edge & (ids==owner)
    print('samples/at risk/same owner',valid.sum(),edge.sum(),same.sum())
    rows = []
    for limit in (1e6,8,6,4,3,2,1):
        out,zout,result,tried,missing = choose(source,reference,projection,limit)
        error = abs(result[...,:3].astype('i2')-colour[...,:3].astype('i2'))
        row = dict(limit=limit, candidates=tried, fallback=missing,
                   unmatched=int((out!=owner).sum()),
                   changed_depth=int(np.sum(valid & (zout!=depth))),
                   area_mae=float(abs((out!=0).mean(0)-(owner!=0).mean(0)).sum()),
                   risk_mae=float(error[edge].mean()),
                   same_mae=float(error[same].mean()),
                   full_mae=float(error[valid].mean()))
        print(*[round(v,4) for v in row.values()])
        rows.append(row)
    return rows


def compare_gpu(exe, scene, blob, source, truth=None):
    """Recheck the CPU choice with GPU sample positions and interpolated depth."""
    projection = scene['frames'][0]['projection']
    controls = [projection[0][0],projection[1][1],-projection[2][2],4]
    with tempfile.TemporaryDirectory(dir=exe.resolve().parent) as tmp:
        work = Path(tmp)
        with (work/'scene.bin').open('wb') as f:
            f.write(blob)
            for plane in source:
                plane.tofile(f)
        def replay():
            sub = subprocess.run([str(exe.resolve())],cwd=work,capture_output=True,text=True,timeout=60)
            if sub.returncode:
                raise ValueError(sub.stdout[-500:]+sub.stderr[-500:])
            a,b = [np.fromfile(work/name,'<u4') for name in ('fl101.bin','fl110.bin')]
            if not np.array_equal(a,b):
                raise ValueError('Feature level disagreement')
            return a.reshape(H,2,W,4,3).transpose(1,3,0,2,4).reshape(8,H,W,3)
        base = replay()
        np.array(controls,'<f4').tofile(work/'guard.bin')
        gpu = replay()
        tag = gpu[...,0]
        ids = base[...,0] & 255
        z = base[...,1].view('<f4')
        expected = choose(source,(ids,z),projection,4,second_bias=.002 if truth is not None else 0)
        if not np.array_equal(tag & 255,expected[0]) or not np.array_equal(gpu[...,1],expected[1].view('<u4')):
            raise ValueError('Guard or fallback changed sample ownership or depth')
        unmatched = (tag>>31).astype(bool)
        if unmatched.sum()!=expected[-1]:
            raise ValueError(f'GPU failed {unmatched.sum()} instead of {expected[-1]}')
        rgba = gpu[...,2].copy().view('u1').reshape(*ids.shape,4)
        valid = (ids>0)&~unmatched
        bad = (rgba!=expected[2]).any(axis=-1)
        if bad.any():
            for n,y,x in np.argwhere(bad)[:4]:
                print(n,y,x,hex(int(tag[n,y,x])),rgba[n,y,x],expected[2][n,y,x],z[n,y,x],source[1][y,x])
            raise ValueError(f'Wrong surface match at {bad.sum()} samples')
        if not np.array_equal((gpu[...,1].view('<f4')<.91),expected[1]<.91):
            raise ValueError('Changed visibility behind foreground')
        counts = [int(unmatched.sum()),int(np.count_nonzero(unmatched & (expected[0]==0))),
                  int(np.count_nonzero(ids!=expected[0])),int(np.count_nonzero(ids))]
        if truth is None:
            return counts
        print('fallback, clear, changed owner, samples',counts)
        edge = valid & (truth[0]==ids) & ((ids!=source[2]) | (abs(source[1]-z)>.001))
        for name, image in [('off',base),('guard',gpu)]:
            value = image[...,2].copy().view('u1').reshape(*ids.shape,4)
            error = abs(value[edge,:3].astype(float)-truth[2][edge,:3]).mean()
            print(name,'GPU eligible',edge.sum(),'mean',round(error,3),'rejected',unmatched.sum())


def moving(lab,exe):
    import check_motion_aa as motion
    scene = json.loads((lab/'fca/scene.json').read_text())
    owner, depth = motion.planes(lab/'two-off')
    rgb = motion.unpack(lab/'two-off')
    summary = []
    for i,tick in enumerate(motion.TICKS):
        blob,source = motion.packet(scene,tick,owner[i],depth[i],rgb[i])
        counts = compare_gpu(exe,scene,blob,source)
        summary.append(counts)
        print('tick',tick,counts,flush=True)
    print('Fallback samples, clear centres, changed owners, total visible',np.sum(summary,axis=0))


def run(lab,exe=None):
    scene = json.loads((lab/'fca/scene.json').read_text())
    projection = scene['frames'][0]['projection']
    for i in range(2):
        blob,source = inputs(scene,lab/'paired',i*.375,2)
        reference = compose(*planes(lab/'paired',64+i*8),projection)
        print('shift',i*.375,'limit tries fallback owner_changes depth_changes area_error risk_MAE same_MAE all_MAE')
        measure(source,reference,projection)
        if exe:
            compare_gpu(exe,scene,blob,source,reference)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lab',type=Path)
    parser.add_argument('--gpu',type=Path)
    parser.add_argument('--motion',type=Path)
    args = parser.parse_args()
    run(args.lab,args.gpu)
    if args.motion:
        if not args.gpu:
            parser.error('--motion needs --gpu')
        moving(args.motion,args.gpu)

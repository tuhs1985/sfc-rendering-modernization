"""Offline two-owner, camera cut, UE velocity and insertion regression."""
import argparse
from pathlib import Path
import json
import subprocess
import tempfile

import numpy as np
from PIL import Image

from check_coverage_mesh import W, H

TICKS = range(64, 80)


def motion(scene, tick):
    f = scene['frames'][0]
    proj = np.array(f['projection'])
    mvp = proj @ f['view'] @ f['model']
    distance = mvp[3, 3]
    pitch = 2*distance/(W*proj[0,0])
    pan = (tick-64)*.375 if tick < 72 else 20
    move = min(tick-64, 7)*2
    return np.array([[2*distance*(move-55-pan)/W, 0, 0, 0],
                     [2*distance*(68-move-pan)/W, 0, -proj[2,2]*12*pitch, 12*pitch]])


def unpack(folder, label='still'):
    def rgb(i):
        with Image.open(folder/f'{label}-{i}00000.bmp') as image:
            return np.asarray(image.convert('RGB'))
    return np.stack([rgb(i) for i in TICKS])


def planes(folder):
    def read(k):
        return np.stack([np.fromfile(folder/f'{k}-{i}.raw', '<f4').reshape(H, W) for i in TICKS])
    return read('id'), read('z')


def check_velocity(folder, owner, depth, scene):
    receipts = [json.loads((folder/f'history-{t}.json').read_text(encoding='utf-8-sig')) for t in TICKS]
    if not all(a['taa_rt'] for a in receipts) or len({(a['jx'], a['jy']) for a in receipts}) != 8:
        raise ValueError('TAA history or phases absent')
    if [t for t, a in zip(TICKS, receipts) if a['actual_cut']] != [72]:
        raise ValueError('Unexpected cut')
    f = scene['frames'][0]
    origin = (np.array(f['projection']) @ f['view'] @ f['model'])[3, 3]
    for ship, delta in [(1, 1.625), (2, -2.375)]:
        errors, speeds = [], []
        for i in range(1, 8):
            if receipts[i]['velocity_bytes'] != 8 or receipts[i]['velocity_format'] != 19:
                raise ValueError('Unexpected UE 5.8 velocity packing')
            velocity = np.fromfile(folder/f'velocity-{i+7}.bin', '<u2').reshape(H, W, 4)
            # Common.ush DecodeVelocityFromTexture with SM6 gamma encoding.
            v = (velocity[..., 0].astype(float)-32767.)/(65535*.2495)
            vx = v*abs(v)*W/4
            interior = ~boundary(owner[i], 2) & (owner[i] == ship)
            predicted = delta * origin * (30500/15.897722721099854)/depth[i][interior]
            errors.extend(abs(vx[interior] - predicted))
            speeds.extend(vx[interior])
        print('ship', ship, 'velocity median px', round(np.median(speeds), 4),
              'absolute error p99', round(np.percentile(errors, 99), 4), 'count', len(errors))
        if len(errors) < 1000 or np.percentile(errors, 99) > .02:
            raise ValueError('Object motion missing or inaccurate')


def boundary(owner, radius=1):
    result = np.zeros_like(owner, bool)
    for offset in range(-radius, radius+1):
        for axis in (-1, -2):
            result |= owner != np.roll(owner, offset, axis)
    return result


def selected(owner, depth, base, filtered):
    # Reference policy. No temporal colour at edges, cuts or changed owners.
    edge = boundary(owner, 1)
    keep = ~boundary(owner, 2) & (owner != 0)
    keep[1:] &= (owner[1:] == owner[:-1]) & ~boundary(owner[:-1], 2)
    keep[1:] &= abs(depth[1:] - depth[:-1]) < .01 * depth[1:]
    keep[[0,8]] = False
    guarded = np.where(keep[..., None], filtered, base)
    valid = edge & (owner != 0)
    for name, pixels in [('off',base), ('unrestricted',filtered), ('guarded',guarded)]:
        print(name, 'inside edge RGB mean', round(pixels[valid].mean(), 3),
              'outer mean', round(pixels[edge & (owner == 0)].mean(), 3))
    print('TAA retained at % of visible centres', round(100*keep.sum()/np.count_nonzero(owner), 2))
    if np.any(guarded[valid] != base[valid]) or not np.any(guarded != base):
        raise ValueError('No safe bypass or no visible AA contribution')
    return guarded


def packet(scene,tick,owner,depth,rgb):
    projection = scene['frames'][0]['projection']
    p22,p23 = projection[2][2:]
    positions = np.array(scene['positions'])
    f = scene['frames'][0]
    clip = np.c_[positions, np.ones(len(positions))] @ (np.array(projection) @ f['view'] @ f['model']).T
    indices = np.array([c[0] for c in scene['corners']], '<u4')[scene['indices']]
    ids = owner.astype('<u4')
    z = np.ones_like(ids,'<f4')
    z[ids > 0] = -p22 + p23*(30500/15.897722721099854)/depth[ids > 0]
    colour = np.full((H,W,4),255,'u1')
    colour[..., :3] = np.where((ids != 0)[..., None],rgb[..., ::-1],[255,0,255])
    transforms = [[1,1,0,0,0,*offset] for offset in motion(scene,tick)]
    blob = b''.join(a.tobytes() for a in [np.array([W,H,len(clip),len(indices),2], '<u4'),
                                          clip.astype('<f4'),indices,np.array(transforms,'<f4')])
    return blob,(colour.view('<u4')[...,0],z,ids)


def insert(exe, lab, scene, owner, depth, rgb):
    hashes = []
    ranges = []
    with tempfile.TemporaryDirectory(dir=lab) as work:
        root = Path(work)
        for i, tick in enumerate(TICKS):
            blob, (pixels,z,ids) = packet(scene,tick,owner[i],depth[i],rgb[i])
            colour = pixels[...,None]
            with (root/'scene.bin').open('wb') as out:
                out.write(blob)
                for a in (pixels,z,ids):
                    a.tofile(out)
            for file in root.glob('fl*.bin'):
                file.unlink()
            proc = subprocess.run([str(exe.resolve())], cwd=root, timeout=45, capture_output=True)
            if proc.returncode:
                raise ValueError(f'Tick {tick}: {proc.stdout.decode()}')
            a = np.fromfile(root/'fl101.bin', '<u4').reshape(H, 2, W, 4, 3)
            b = np.fromfile(root/'fl110.bin', '<u4').reshape(a.shape)
            if not np.array_equal(a, b):
                raise ValueError('Feature level or draw order disagreement')
            samples = a.transpose(1,3,0,2,4).reshape(8,H,W,3)
            tag = samples[...,0].copy()
            samples[...,0] &= 255
            n, y, x = np.where(tag > 255)
            dx = ((tag[n,y,x] >> 8) & 255).astype(int)-5
            dy = ((tag[n,y,x] >> 16) & 255).astype(int)-5
            radius = np.maximum(abs(dx), abs(dy))
            source_depth = z[y+dy,x+dx]
            target_depth = samples[n,y,x,1].view('<f4')
            if not np.array_equal(samples[n,y,x,0], ids[y+dy,x+dx]):
                raise ValueError('Wrong donor ID')
            if not np.array_equal(samples[n,y,x,2],colour.view('<u4')[y+dy,x+dx,0]):
                raise ValueError('Wrong donor colour')
            ranges.extend(zip(radius,abs(source_depth-target_depth)))
            interior = ~boundary(ids, 1)
            if np.count_nonzero(samples[..., 0][:,interior] != ids[interior]) > 32:
                raise ValueError('Stale owner placement')
            visible = interior & (ids != 0) & (samples[...,0] == ids).all(0)
            expected = colour.view('<u4')[...,0]
            if not np.all(samples[...,2][:,visible] == expected[visible]):
                raise ValueError('Stale or changed colour')
            if np.any(samples[...,2] == 0xffff00ff):
                raise ValueError('Missing donor')
            hashes.append(samples[...,0].tobytes())
    ranges = np.array(ranges)
    for r in np.unique(ranges[:,0]):
        values = ranges[ranges[:,0]==r,1]
        print('radius',r,'samples',len(values),'depth delta median/max',np.median(values),np.max(values))
    if len(set(hashes)) != 9:
        raise ValueError('Expected eight moving placements, then one stationary placement')
    print('16 insertions on both devices, matching owner, depth and colour between draw orders')


def run(lab, exe):
    scene = json.loads((lab/'fca/scene.json').read_text())
    owner, depth = planes(lab/'two-off')
    if set(np.unique(owner)) != {0,1,2} or not np.isfinite(depth).all():
        raise ValueError('Capture inputs')
    for name in ['fleet-reset','two-history','dual-reset']:
        ids, z = planes(lab/name)
        if not np.array_equal(ids.view('u4'),owner.view('u4')) or not np.array_equal(z.view('u4'),depth.view('u4')):
            raise ValueError('Numerical plane affected by AA')
    check_velocity(lab/'fleet-reset',owner,depth,scene)
    filtered = unpack(lab/'dual-reset')
    base = unpack(lab/'dual-reset','base')
    ref = unpack(lab/'two-off')
    print('base vs separate Off mean error', abs(base.astype(float)-ref)[owner != 0].mean())
    guarded = selected(owner,depth,base,filtered)
    if exe:
        insert(exe,lab,scene,owner,depth,guarded)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lab', type=Path)
    parser.add_argument('--gpu', type=Path)
    args = parser.parse_args()
    run(args.lab, args.gpu)

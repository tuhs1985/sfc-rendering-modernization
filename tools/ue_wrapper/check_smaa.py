"""Offline SMAA 1x qualification using the retained captured triplets.

Inputs are read-only. Generate only temporary standalone fixture inputs.
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image


PINS = {
    'Shaders/SweetFX/SMAA.fxh': 'ee18b0f376585338cdb477a0900757cebac86d3c476ef99955348b55818c8310',
    'Textures/SweetFX/AreaTex.png': '0044e6b420a8d98a9dc6a60bedbd43f75cd15ac6052fdedfb2f2f55d3077beed',
    'Textures/SweetFX/SearchTex.png': '55a97853ab64174245701accf315ab63d41776c9cb2aa14c675e653684fd96f3',
}


def setup(source, directory):
    shutil.copyfile(Path(__file__).resolve().parents[1]/'remix_runtime/ship_interior_aa.hlsl',
                    directory/'ship_interior_aa.hlsl')
    for relative, expected in PINS.items():
        path = source/relative
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f'Unqualified SMAA input {relative}')
        if path.suffix == '.fxh':
            shutil.copyfile(path, directory/'SMAA.fxh')
        else:
            area = path.stem == 'AreaTex'
            with Image.open(path) as image:
                if image.size != ((160, 560) if area else (64, 16)):
                    raise ValueError('Lookup extent')
                pixels = np.asarray(image.convert('RGB'))[..., :2 if area else 1]
            pixels.tofile(directory/(path.stem+'.bin'))


def read_input(lab, scale, tick):
    path = lab/f'scale{scale}'/f'frame-{tick}.bin'
    records = np.fromfile(path, '<u4').reshape(-1, 3)
    index, ids = records[:, 0] & 0xffffff, records[:, 0] >> 24
    expected = list(range(1, 7)) if tick >= 69 else [1]
    if (list(np.unique(ids)) != expected or index[-1] >= 1920*1080*scale**2//10000
            or (index[1:] <= index[:-1]).any()):
        raise ValueError(f'Invalid captured owners or sample locations at {scale} / {tick}')
    z = records[:, 2].view('<f4')
    if not (np.isfinite(z) & (z > 0)).all():
        raise ValueError('Invalid captured depth')
    return records


def geometry(lab, work, tick):
    import json
    scene = json.loads((lab/'fca/scene.json').read_text())
    f = scene['frames'][0]
    matrix = np.array(f['projection']) @ f['view'] @ f['model']
    vertices = np.array(scene['positions'])
    clip = np.c_[vertices, np.ones(len(vertices))] @ matrix.T
    faces = np.array([c[0] for c in scene['corners']], '<u4')[scene['indices']]
    k = tick-64
    fleet = k >= 5
    zoom = (2.25 if k<10 else 3.5 if k<12 else 2.5 if k<14 else 1.85) if fleet else (1.4 if k==4 else 1.)
    poses = []
    for i in range(6 if fleet else 1):
        x = ((i%3-1)*590 if fleet else 0)-.375*(k%5)
        y = (230 if i<3 else -230) if fleet else 0
        mult = zoom+.025*i
        z = matrix[3,3]
        delta = z*(mult-1)
        # The proof offsets both axes in world space using the horizontal pitch.
        # SFC's saved projection has a different vertical pitch from a 16:9 camera.
        dy = 2*z*mult*y/1920 * f['projection'][1][1]/f['projection'][0][0]
        poses.append([1,1,0,0,0,2*z*mult*x/1920,dy,-f['projection'][2][2]*delta,delta])
    if work:
        p = f['projection']
        np.array([p[0][0],p[1][1],-p[2][2],4], '<f4').tofile(work/'projection.bin')
        with (work/f'pose-{tick}.bin').open('wb') as out:
            np.array([1920,1080,len(clip),len(faces),len(poses)],'<u4').tofile(out)
            clip.astype('<f4').tofile(out)
            faces.tofile(out)
            np.array(poses,'<f4').tofile(out)
    return clip, faces, poses


MODES = ('150-off','150-smaa','200-off','150-mesh','150-combined','150-depth')


def residency(lab, source, exe):
    # One fresh device/process per case. Keep staging resources and debug MRTs out.
    with tempfile.TemporaryDirectory(dir=lab) as tmp:
        work = Path(tmp)
        setup(source, work)
        for tick in (64, 69):
            geometry(lab, work, tick)
        rows = []
        for repeat in range(3):
            for i in range(len(MODES)):
                mode = (i + repeat) % len(MODES)
                result = subprocess.run([str(exe.resolve()), str(lab.resolve()), 'memory', str(mode)],
                                        cwd=work, capture_output=True, text=True, timeout=60, check=True)
                pair = [list(map(int, line.split(','))) for line in result.stdout.splitlines()]
                if [(row[0], row[1]) for row in pair] != [(mode, 64), (mode, 69)]:
                    raise ValueError('Incomplete residency probe')
                rows.extend([[repeat, *row] for row in pair])
        dest = lab/'smaa-results'
        dest.mkdir(exist_ok=True)
        data = np.array(rows, dtype=np.int64)
        np.savetxt(dest/'residency.csv', data, delimiter=',', fmt='%d',
                   header='repeat,mode,tick,device_bytes,targets_bytes,sampled_peak_bytes')
        for mode, name in enumerate(MODES):
            samples = data[data[:,1] == mode]
            print(name, 'sampled peak MiB total, above targets',
                  np.round([samples[:,5].max()/2**20, (samples[:,5]-samples[:,4]).max()/2**20], 1))


def run(lab, source, exe, quick):
    with tempfile.TemporaryDirectory(dir=lab) as tmp:
        work = Path(tmp)
        setup(source, work)
        for tick in range(64,80):
            geometry(lab,work,tick)
        for scale in (150,) if quick else (100, 125, 150, 200):
            for tick in (64, 69) if quick else range(64, 80):
                read_input(lab, scale, tick)
        result = subprocess.run([str(exe.resolve()), str(lab.resolve()), 'quick' if quick else 'full'],
                                cwd=work, capture_output=True, text=True, timeout=240)
        if result.returncode:
            raise ValueError(result.stdout[-500:] + result.stderr[-500:])
        if quick:
            print(result.stdout)
            return
        dest = lab/'smaa-results'
        dest.mkdir(exist_ok=True)
        (dest/'measurements.csv').write_text(result.stdout)
        for path in work.glob('*-*-*.bin'):
            if path.name.endswith(('-smaa.bin', '-off.bin', '-mesh.bin', '-combined.bin', '-depth.bin')):
                shutil.copyfile(path, dest/path.name)
        verify(dest)


def native(path):
    result = np.fromfile(path,'<u4').reshape(-1,2)
    index = result[:,0] & 0xffffff
    mask = np.zeros(1920*1080,'u1')
    mask[index] = result[:,0]>>24
    pixels = np.full(1920*1080,0xff15213d,'<u4')
    pixels[index] = result[:,1]
    return mask.reshape(1080,1920), pixels.view('u1').reshape(1080,1920,4)[...,:3][...,::-1]


def verify(dest):
    rows = [s.split(',') for s in (dest/'measurements.csv').read_text().splitlines()]
    checks = {(s[1], int(s[2]), int(s[3])): int(s[4]) for s in rows if s[0]=='verified'}
    for pct in (100,125,150,200):
        for t in (64,69):
            if checks['a100',pct,t] != checks['b000',pct,t]:
                raise ValueError('Feature level mismatch')
    if len(checks) != 44 or any(changed <= 0 for changed in checks.values()):
        raise ValueError('Missing FX verification or a silently disabled filter')
    layers = {(s[1], int(s[2]), int(s[3])): tuple(map(int, s[4:])) for s in rows if s[0]=='layers'}
    for pct in (100,125,150,200):
        counts = [layers[level,pct,on] for level in ('a100','b000') for on in (0,1)]
        if (len(set(counts)) != 1 or min(counts[0][:3]) <= 0
                or (pct > 100 and counts[0][-1] == 0)):
            raise ValueError(f'Incomplete or inconsistent layer verification at {pct}')
    guarded = [s for s in rows if s[0]=='guarded']
    if len(guarded)!=16 or {int(s[2]) for s in guarded}!=set(range(64,80)) or any(int(s[3]) for s in guarded):
        raise ValueError('Missing or unsafe guarded sample check')
    # A rejected sample at clear depth can fail the hardware depth test before
    # the diagnostic target is written. Check counters against actual pixels.
    for row in guarded:
        t, fallback, empty, changes, samples = map(int, (row[2],*row[4:]))
        base,_ = native(dest/f'150-{t}-mesh.bin')
        tested,_ = native(dest/f'150-{t}-depth.bin')
        if (np.any(tested>base) or samples!=int(base.sum()) or empty!=int((base-tested).sum())
                or not (empty<=changes<=fallback<=samples)):
            raise ValueError(f'Fallback accounting disagrees with coverage at {t}')
    stats = np.sum([[int(v) for v in s[4:]] for s in guarded],axis=0)
    print('depth guard fallback/clear/changed ID/samples',stats)
    print('verified triplets',len(checks), 'layer tests',len(layers))
    timings = np.array([list(map(float,s[1:])) for s in rows if s[0]=='ms'])
    for tick in [64,69]:
        for scale, on in [(150,0),(150,1),(200,0)]:
            values = timings[(timings[:,1]==scale)&(timings[:,2]==tick)&(timings[:,3]==on)]
            if (len(values)!=72 or not np.isfinite(values).all() or (values[:,5]<=0).any()
                    or [np.count_nonzero(values[:,0]==i) for i in range(3)] != [24]*3):
                raise ValueError('Missing GPU timing')
            print('tick/scale/SMAA',tick,scale,on,'filter and total med/p95',
                  np.round(np.percentile(values[:,4:], [50,95],axis=0).T.ravel(),4))
    for tick in range(64,80):
        a,x = native(dest/f'150-{tick}-off.bin')
        b,y = native(dest/f'150-{tick}-smaa.bin')
        c,z = native(dest/f'200-{tick}-off.bin')
        if not np.array_equal(a,b) or np.any(x[a==0] != y[a==0]):
            raise ValueError('SMAA changed coverage or background')
        if tick in (64,69,74):
            visible = a!=0
            mixed = visible & (a!=255)
            diff = abs(x.astype(int)-y).max(2)
            print('tick',tick,'changed/partial changed',np.sum(diff>0),np.sum(diff[mixed]>0),
                  '150 vs 200 mask differences',np.sum(a!=c))
            for label,image in [('150-off',x),('150-smaa',y),('200-off',z)]:
                Image.fromarray(image).save(dest/f'{tick}-{label}.png')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lab', type=Path)
    parser.add_argument('source', type=Path, help='Local reshade-shaders directory')
    parser.add_argument('exe', type=Path)
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--quick', action='store_true')
    options.add_argument('--memory', action='store_true')
    args = parser.parse_args()
    if args.memory:
        residency(args.lab, args.source, args.exe)
    else:
        run(args.lab, args.source, args.exe, args.quick)

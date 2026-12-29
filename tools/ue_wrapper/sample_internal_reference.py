"""Integrate 16 independent UE samples per native pixel at fixed 200% texture LOD.

Use the already-built neutral surface sandbox and disposable projections. Keep
only complete, single-owner footprints and verify the centre replay separately.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np

from check_smaa import read_input
from qualify_ship_surfaces import BASE, PROJECT, verify_log

W, H = 1920, 1080
TICKS = range(64, 80)


def block(records):
    """Keep only complete 2x2 blocks of the same owner. Never fill gaps."""
    idx = records[:, 0] & 0xffffff
    y, x = divmod(idx, W*2)
    corner = (x % 2 == 0) & (y % 2 == 0)
    want = idx[corner, None] + np.array([0, 1, 2*W, 2*W+1], 'u4')
    where = np.searchsorted(idx, want).clip(max=len(idx)-1)
    owner = records[where, 0] >> 24
    keep = (idx[where] == want).all(1) & (owner[:, :1] == owner).all(1)
    pixels = (x[corner]//2 + W*(y[corner]//2))[keep]
    where = where[keep]
    rgb = records[where, 1].copy().view('u1').reshape(-1, 4, 4)[..., 2::-1]
    z = records[where, 2].view('<f4')
    return pixels, owner[keep, 0], rgb.sum(1, dtype='u2'), z.min(1), z.max(1)


def capture(engine, scene, profile, root, log, scale=200):
    exe = engine/'Binaries/Win64/UnrealEditor.exe'
    raw = root/f'scale{scale}'
    raw.mkdir()
    args = [exe, PROJECT, '-game', '-unattended', '-NoSplash', '-nosound', '-RenderOffscreen',
            '-NoP4', '-NoCrashDialog', '-NoSaveConfig', '-NoLiveCoding', '-ResX=640', '-ResY=360',
            f'-UserDir={root/"user"}', f'-abslog={log}', '-SFCDiagnostics', '-SFCStillLightingProbe',
            '-SFCStillLightingPasses=both', '-SFCStillLightingTiming', '-SFCStillLightingSamples=16',
            f'-SFCScene={scene}', f'-SFCAppearance={profile}', f'-SFCOutput={raw}',
            '-SFCPanProof', '-SFCSharedOwner', f'-SFCProofScale={scale}', '-SFCLabQuarterMip=0']
    # A detached UE helper can inherit the console handle past editor exit.
    # Keep the engine log outside the disposable directory and no console file.
    subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW, timeout=200)
    verify_log(log.read_text(encoding='utf-8', errors='replace'), 0, -1)
    if not (raw/'still-lighting.json').exists():
        raise ValueError('Missing UE capture receipt')


def merge(old, new):
    if old is None:
        return new
    idx, a, b = np.intersect1d(old[0], new[0], assume_unique=True, return_indices=True)
    match = old[1][a] == new[1][b]
    a, b = a[match], b[match]
    return (idx[match], old[1][a], old[2][a]+new[2][b],
            np.minimum(old[3][a], new[3][b]), np.maximum(old[4][a], new[4][b]))


def bow_views(engine, folder):
    """Independent forward three-quarter pose. Keep the real lighting and asset."""
    folder.mkdir()
    (folder/'fca').mkdir()
    asset = json.loads((BASE/'fca/scene.json').read_bytes())
    a, e = np.deg2rad([42, 32])
    right = np.array([np.sin(a), 0., -np.cos(a)])
    backward = np.array([np.cos(e)*np.cos(a), np.sin(e), np.cos(e)*np.sin(a)])
    viewmodel = np.eye(4)
    viewmodel[:3,:3] = [right, np.cross(backward, right), backward]
    viewmodel[:3,3] = [0., 0., -27.]
    for frame in asset['frames']:
        frame['view'] = (viewmodel @ np.linalg.inv(frame['model'])).tolist()
    (folder/'fca/scene.json').write_text(json.dumps(asset,separators=(',',':')),encoding='utf-8')
    shutil.copyfile(BASE/'sample16.json', folder/'sample16.json')
    for scale in (150, 200):
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            root = Path(tmp)
            shutil.copytree(BASE/'fca',root/'fca')
            shutil.copyfile(folder/'fca/scene.json',root/'fca/scene.json')
            capture(engine,root/'fca/scene.json',folder/'sample16.json',root,folder/f'ue-{scale}.log',scale)
            path = folder/f'scale{scale}'
            path.mkdir()
            for tick in TICKS:
                records = read_input(root,scale,tick)
                records.tofile(path/f'frame-{tick}.bin')
            print('Forward view', scale, flush=True)
    return folder


def reference(engine, output, source=BASE):
    output.mkdir()
    scene = source/'fca/scene.json'
    profile = source/'sample16.json'
    inputs = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in (scene, profile)}
    blocks = {}
    recorded = set()
    with (output/'projections.jsonl').open('x', encoding='utf-8') as file:
        for n, (dx, dy) in enumerate([(0, 0), *itertools.product((-.125, .125), repeat=2)]):
            with tempfile.TemporaryDirectory(dir=output) as tmp:
                root = Path(tmp)
                shutil.copytree(BASE/'fca', root/'fca')
                obj = json.loads(scene.read_bytes())
                for frame in obj['frames']:
                    frame['projection'][0][2] += 2*dx/W
                    frame['projection'][1][2] -= 2*dy/H
                changed = root/'fca/scene.json'
                changed.write_text(json.dumps(obj, separators=(',', ':')), encoding='utf-8')
                capture(engine, changed, profile, root, output/f'ue-{n}.log')
                digest = hashlib.sha256()
                checks = []
                for tick in TICKS:
                    r = read_input(root, 200, tick)
                    digest.update(r.tobytes())
                    if not n:
                        base = read_input(source, 200, tick)
                        if not np.array_equal(r[:, ::2], base[:, ::2]):
                            raise ValueError(f'Centre replay geometry mismatch at {tick}')
                        diff = (r[:, 1].copy().view('u1').astype('f4')-base[:, 1].copy().view('u1'))
                        checks.append(float(np.sqrt(np.mean(diff.reshape(-1, 4)[:, :3]**2))))
                    else:
                        blocks[tick] = merge(blocks.get(tick), block(r))
                if digest.hexdigest() in recorded:
                    raise ValueError('Repeated sample positions')
                recorded.add(digest.hexdigest())
                if checks and max(checks) > 1:
                    raise ValueError(f'Colour control mismatch {checks}')
                row = dict(offset=[dx, dy], digest=digest.hexdigest(), profile=inputs[profile],
                           scene=inputs[scene], control_rgb_rms=checks)
                print(json.dumps(row), file=file, flush=True)
                print(n, dx, dy, digest.hexdigest()[:12], max(checks, default=0), flush=True)
    for path, sha in inputs.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise ValueError('Source changed')
    for tick, (idx, owner, colour, low, high) in blocks.items():
        if len(idx) < 50000 or (colour > 4080).any():
            raise ValueError('Incomplete reference')
        np.savez_compressed(output/f'ref-{tick}.npz', idx=idx, owner=owner.astype('u1'),
                            total=colour, span=(2015.3*(high-low)/low).astype('f2'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('engine', 'output'):
        parser.add_argument(arg, type=lambda s: Path(s).resolve())
    parser.add_argument('--bow', type=lambda s: Path(s).resolve(), help='New directory for alternate camera inputs')
    args = parser.parse_args()
    source = bow_views(args.engine,args.bow) if args.bow else BASE
    reference(args.engine, args.output, source)

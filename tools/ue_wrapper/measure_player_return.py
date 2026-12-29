"""Time real per-owner native insertion on the saved UE triplets, without SFC."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from types import SimpleNamespace
import uuid

import numpy as np
from check_smaa import geometry

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'src/transport'), str(ROOT/'src/rendering/ue')]
from triangle_geometry import GeometryPool


def packet(lab, scene, tick):
    # Invert only the known camera displacement from the independent clip-space proof.
    # The player recomputes clip coordinates from native per-owner poses.
    _, _, poses = geometry(lab, None, tick)
    f = scene['frames'][0]
    p, view, model = (np.array(f[k]) for k in ('projection', 'view', 'model'))
    result = [view, p]
    for pose in poses:
        moved = model.copy()
        moved[:, 3] += np.linalg.solve(p @ view, pose[5:])
        if not np.isclose(moved[3,3], 1):
            raise ValueError('Unexpected perspective position')
        result.append(moved)
    return np.array(result, dtype='<f4').tobytes()


def silhouette(lab, tick, counts, previous):
    from check_smaa import native, MODES
    from score_ship_aa import truth

    actual = np.frombuffer(counts, 'u1').reshape(1080,1920)
    if actual.max() != 8 or not np.any((actual>0)&(actual<8)):
        raise ValueError('Missing sample counts')
    lookup = np.array([i.bit_count() for i in range(256)], 'u1')
    masks = []
    for name in MODES:
        scale, suffix = name.split('-')
        m, _ = native(lab/'smaa-results'/f'{scale}-{tick}-{suffix}.bin')
        masks.append(lookup[m] if suffix in ('off','smaa') else m)
    delta = abs(masks[-1].astype('i2')-actual)
    ref = truth(lab,tick,16)
    masks = np.array([*masks, actual],dtype='f4')/8
    edge = ((ref>0)&(ref<1)) | (masks!=ref).any(0)
    error = masks-ref
    scores = 100*np.sqrt(np.mean(error[:,edge]**2,axis=1))
    if not scores[-1] < min(scores[0], scores[2]):
        raise ValueError(f'Coverage regression at {tick}: {scores}')
    change = None
    if tick in (65,66,67,70,71,72,73):
        last, border = previous
        change = (100*np.sqrt(np.mean((error[:,border|edge]-last[:,border|edge])**2,axis=1))).tolist()
    return dict(edge_count=int(edge.sum()), coverage_delta_pixels=int(np.count_nonzero(delta)),
                max_sample_delta=int(delta.max()), rms=scores.tolist(), step=change), (error,edge)


def measure(args, header, scene):
    frames = {tick: packet(args.lab, scene, tick) for tick in range(64, 80)}
    variants = [(100, False), (100, True), (150, False), (150, True),
                (200, False), (200, True), (125, False), (125, True)]
    if args.quick:
        variants = [(150, True), (150, False)]
    if args.pan:
        variants = [(150, True)]
    previous = None
    with args.output.open('x', encoding='utf-8') as out:
        for n in range(1 if args.quick or args.pan else args.rounds):
            for j in range(len(variants)):
                scale, active = variants[(j+n*3) % len(variants)]
                ticks = range(64,80) if args.pan else (64, 69)
                for tick in ticks:
                    run = subprocess.run([args.exe, args.lab, str(scale), str(tick), str(int(active)),
                                          str(args.feature), *(['mask'] if args.pan else [])], input=header+frames[tick],
                                         stdout=subprocess.PIPE, timeout=60)
                    if args.pan and not run.returncode:
                        text, counts = run.stdout[:-1920*1080], run.stdout[-1920*1080:]
                    else:
                        text = run.stdout
                    lines = text.decode('ascii', 'replace').splitlines()
                    if run.returncode or len(lines) != 50 or not lines[-1].startswith('pixels '):
                        raise RuntimeError((tick, scale, active, run.returncode, lines[-3:]))
                    count, compared, errors, rounding = map(int, lines[-1].split()[1:])
                    times = list(map(float, lines[1:-1]))
                    peak = int(lines[0].split()[1])
                    if not peak or min(times) <= 0 or not np.isfinite(times).all():
                        raise ValueError('Invalid GPU sample')
                    row = dict(feature=args.feature, scale=scale, aa=active, tick=tick, repeat=n+1,
                               peak_bytes=peak, painted=count, compared=bool(compared),
                               over_one=errors if compared else None, return_ms=times)
                    if args.pan:
                        metrics, previous = silhouette(args.lab, tick, counts, previous)
                        row.update(metrics, max_resolve_rounding=rounding/8)
                    print(json.dumps(row), file=out, flush=True)
                    print(n+1, tick, scale, active, count, row['over_one'], round(np.median(times), 4),
                          round(peak/1048576, 1), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('lab', 'exe', 'output'):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    parser.add_argument('--feature', choices=(101,110), type=int, default=101)
    parser.add_argument('--quick', action='store_true')
    parser.add_argument('--pan', action='store_true')
    parser.add_argument('--rounds', type=int, default=3, choices=range(1,6))
    args = parser.parse_args()
    with shared_geometry(args.lab) as (header, scene):
        measure(args, header, scene)


@contextmanager
def shared_geometry(lab):
    source = (lab/'fca/scene.json').read_bytes()
    scene = json.loads(source)
    asset = SimpleNamespace(positions=scene['positions'], corners=scene['corners'],
                            indices_by_group={0:scene['indices']}, groups=[(0,)])
    identity = uuid.uuid4().hex
    digest = hashlib.sha256(source).digest()
    header = struct.pack('<5I32s', *(int(identity[i:i+8],16) for i in range(0,32,8)), os.getpid(), digest)
    pool = GeometryPool('Local\\SFCBridge_'+identity, os.getpid())
    try:
        pool.submit(digest.hex(), asset)
        pool.drain()
        if pool.ready != 1:
            raise RuntimeError('Geometry unavailable')
        yield header, scene
    finally:
        pool.close()


if __name__ == '__main__':
    main()

"""Replay SMAA before the exact x86 player triangle resolve. No SFC process or profile."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from check_smaa import setup, read_input
from measure_player_return import packet, shared_geometry

MODES = ('base', 'high', 'ultra', 'colour', 'half', 'selective', 'adaptive', 'creases')
LARGE = ('base', 'high', 'half', 'adaptive', 'creases')
KEYS = (*MODES, 'alone', *('200-'+m for m in LARGE))
W, H = 1920, 1080


def unpack(file):
    records = np.fromfile(file, '<u4').reshape(-1, 2)
    packed = records[:, 0]
    idx = packed & 0xffffff
    count = (packed >> 24) & 15
    if (not len(idx) or idx[-1] >= W*H or (idx[1:] <= idx[:-1]).any()
            or (count < 1).any() or (count > 8).any() or (packed & 0x70000000).any()
            or (((packed >> 31) != 0) & (count != 8)).any()
            or (((records[:, 1] >> 24)*8+127)//255 != count).any()):
        raise ValueError('Bad sample array')
    rgb = records[:, 1].copy().view('u1').reshape(-1, 4)[:, 2::-1]
    return packed, rgb


def run(args, temp, data, scale, tick, level, command):
    for key in (*MODES, 'alone'):
        (temp/f'{key}.bin').unlink(missing_ok=True)
    result = subprocess.run([args.exe, args.lab, str(scale), str(tick), str(level), command],
                            cwd=temp, input=data, capture_output=True, timeout=90)
    lines = result.stdout.decode('ascii', 'replace').splitlines()
    if result.returncode:
        raise RuntimeError((tick, scale, level, command, result.returncode, lines[-6:], result.stderr[-300:]))
    return lines


def check(args, temp, data, scale, tick, level, alone):
    stress = tick in (64, 69)
    command = 'alone' if alone else 'stress' if stress else 'verify'
    lines = run(args, temp, data, scale, tick, level, command)
    samples = [s.split()[1:] for s in lines if s.startswith('samples ')]
    if not alone:
        labels = ['base'] + [k for mode in MODES[1:]
                             for k in (['off', mode, 'foreground'] if stress else ['off', mode])]
        if [s[0] for s in samples] != labels:
            raise ValueError('Missing sample comparison')
        if stress and sum(s.startswith('layers,') for s in lines) != 2*(len(MODES)-1):
            raise ValueError('Missing native layer cases')
    elif [s[0] for s in samples] != ['alone']:
        raise ValueError('Missing scale control')
    keys = ('alone',) if alone else MODES
    arrays = {}
    for key in keys:
        packed, rgb = unpack(temp/f'{key}.bin')
        if not np.array_equal(arrays.setdefault('packed', packed), packed):
            raise ValueError('SMAA altered native visibility or depth classification')
        arrays[key] = rgb
        if key not in ('base', 'alone') and np.array_equal(rgb, arrays['base']):
            raise ValueError('Filter had no effect')
    stamp = hashlib.sha256()
    for buf in arrays.values():
        stamp.update(buf.tobytes())
    return dict(level=level, scale=scale, tick=tick, command=command,
                digest=stamp.hexdigest(), lines=lines), arrays


def verify(args, temp, header, scene):
    cases = [(s, t, False) for s in (150, 200) for t in range(64, 80)]
    if not args.paired_only:
        cases.extend((s, t, False) for s in (100, 125) for t in (64, 69))
    cases.extend((200, t, True) for t in range(64, 80))
    if args.area_only:
        cases = [c for c in cases if c[0] == 150]
    with (args.output/'verification.jsonl').open('x', encoding='utf-8') as log:
        for scale, tick, alone in cases:
            data = header+packet(args.lab, scene, tick)
            source = hashlib.sha256(read_input(args.lab, scale, tick).tobytes()).hexdigest()
            first = None
            for level in (101, 110):
                row, arrays = check(args, temp, data, scale, tick, level, alone)
                if first is not None and row['digest'] != first:
                    raise ValueError(f'Feature level mismatch at {scale} / {tick} / {alone}')
                first = row['digest']
                print(json.dumps(dict(row, source=source)), file=log, flush=True)
                print(scale, tick, level, row['command'], first[:12], flush=True)
            if scale in (150, 200):
                name = 'alone' if alone else 'internal' if scale == 150 else 'large'
                with (args.output/f'{name}-{tick}.npz').open('xb') as out:
                    np.savez_compressed(out, **arrays)


def benchmark(args, temp, header, scene):
    modes = KEYS
    if args.area_only:
        modes = ('base', 'adaptive', 'creases', '200-adaptive')
    with (args.output/'timings.jsonl').open('x', encoding='utf-8') as log:
        for repeat in range(3):
            for j in range(len(modes)):
                name = modes[(j+3*repeat) % len(modes)]
                scale = 200 if name == 'alone' or name.startswith('200-') else 150
                mode = KEYS.index(name.removeprefix('200-'))
                for tick in ((64, 69) if (j+repeat) % 2 else (69, 64)):
                    data = header+packet(args.lab, scene, tick)
                    lines = run(args, temp, data, scale, tick, 101, f'time{mode}')
                    if len(lines) != 49+(0 < mode < len(MODES)) or not lines[0].startswith('bytes '):
                        raise ValueError('Incomplete GPU timing probe')
                    times = np.array([s.split() for s in lines[1:49]], dtype=float)
                    peak = int(lines[0].split()[1])
                    if (not peak or times.shape != (48, 2) or not np.isfinite(times).all()
                            or (times[:, 1] <= 0).any() or (times[:, 1] < times[:, 0]).any()):
                        raise ValueError('Invalid GPU timing data')
                    if 0 < mode < len(MODES) and not lines[-1].startswith('source '):
                        raise ValueError('Bypassed SMAA')
                    row = dict(mode=name, scale=scale, tick=tick, repeat=repeat+1, peak_bytes=peak,
                               filter_ms=times[:, 0].tolist(), return_ms=times[:, 1].tolist())
                    print(json.dumps(row), file=log, flush=True)
                    print(repeat+1, name, tick, np.round(np.median(times, 0), 4),
                          round(peak/1048576, 1), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('lab', 'source', 'exe', 'output'):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    parser.add_argument('--timing', action='store_true')
    parser.add_argument('--area-only', action='store_true', help='Only changed 150% frames or focused return timings')
    parser.add_argument('--paired-only', action='store_true', help='Additional angle with only 150 and 200 inputs')
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True)
    with shared_geometry(args.lab) as (header, scene), tempfile.TemporaryDirectory(dir=args.output) as tmp:
        temp = Path(tmp)
        setup(args.source, temp)
        if args.timing:
            benchmark(args, temp, header, scene)
        else:
            verify(args, temp, header, scene)


if __name__ == '__main__':
    main()

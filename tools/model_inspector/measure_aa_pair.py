"""Offscreen inspector qualification. Each case owns a fresh consumer and UE process."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

import check_aa_pair

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'ue_wrapper'))
from sample_ue_vram import DedicatedMemory


MODES = [
    (100, 'Original', False), (100, 'Original', True),
    (150, 'Original', False), (150, 'Anisotropic 16x', False),
    (150, 'Anisotropic 16x', True), (200, 'Anisotropic 16x', False),
    (200, 'Anisotropic 16x', True),
]


def case(args):
    scale, sampling, aa = MODES[args.index]
    entry = dict(scale=scale, sampling=sampling, aa=aa)
    snapshots = []
    stop = threading.Event()

    def poll(counter):
        while not stop.is_set():
            snapshots.append(counter.sample())
            stop.wait(.05)

    with DedicatedMemory() as counter:
        worker = threading.Thread(target=poll, args=(counter,))
        worker.start()
        try:
            check_aa_pair.run(args.dll, args.model, args.profile, entry)
        finally:
            stop.set()
            worker.join()
    producer = entry.pop('producer')
    peers = [(s[producer], s[os.getpid()]) for s in snapshots if s.get(producer) and s.get(os.getpid())]
    if not peers:
        raise RuntimeError('No overlapping inspector and UE dedicated memory samples')
    entry.update(ue_peak_bytes=max(x for x, y in peers), reader_peak_bytes=max(y for x, y in peers),
                 simultaneous_peak_bytes=max(x+y for x, y in peers), memory_samples=len(peers))
    return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('dll', 'model', 'profile', 'output'):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    parser.add_argument('--index', type=int, choices=range(len(MODES)))
    parser.add_argument('--rounds', type=int, default=3, choices=range(1, 6))
    args = parser.parse_args()
    if args.index is not None:
        print(json.dumps(case(args)), flush=True)
        return
    digest = lambda: hashlib.sha256(args.profile.read_bytes()).hexdigest()
    original = digest()
    with args.output.open('x', encoding='utf-8') as out:
        for repeat in range(args.rounds):
            for i in range(len(MODES)):
                k = (i+2*repeat) % len(MODES)
                start = time.monotonic()
                p = subprocess.run([sys.executable, '-B', __file__, args.dll, args.model, args.profile,
                                    args.output, '--index', str(k)], text=True, check=True,
                                   stdout=subprocess.PIPE, timeout=145)
                record = json.loads(p.stdout.splitlines()[-1])
                if digest() != original:
                    raise RuntimeError('The source profile changed during qualification')
                record.update(repeat=repeat+1, profile_sha256=original)
                print(json.dumps(record), file=out, flush=True)
                print(repeat+1, k, record['memory_samples'], round(time.monotonic()-start, 2), flush=True)


if __name__ == '__main__':
    main()

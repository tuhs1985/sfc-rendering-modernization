"""Windows-only idle-priority layout probes. Affinity is confined to disposable children."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import ctypes as ct
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare_damage_library as prep

k = ct.WinDLL('kernel32', use_last_error=True) if os.name == 'nt' else None


def topology():
    buf = ct.create_string_buffer(65536)
    n = ct.c_ulong()
    if not k.GetSystemCpuSetInformation(buf, len(buf), ct.byref(n), None, 0):
        raise ct.WinError(ct.get_last_error())
    offset = 0
    rows = {}
    while offset < n.value:
        length, kind, _, group, cpu, core, _, _, grade, flags = struct.unpack_from('<IIIH6B', buf, offset)
        if length < 20 or group:
            raise ValueError('Use a single processor group for this probe')
        if not kind:
            rows[cpu] = [core, grade, flags & 1]
        offset += length
    return rows


def reuse_geometry(layout):
    # One disposable process for a single geometry, LOD, family, artwork and
    # profile. Only the layout seed can change. No cache survives that scope.
    cache, hits = {}, Counter()

    def memo(module, method, key, freeze=False):
        original = getattr(module, method)

        def wrapped(*a):
            token = (method, key(*a))
            if token in cache:
                hits[method] += 1
            else:
                result = original(*a)
                cache[token] = tuple(result) if freeze else result
            return cache[token]
        setattr(module, method, wrapped)

    def digest(x):
        return (x.shape, x.dtype.str, prep.lib.digest(x.tobytes()))

    memo(layout.exterior, 'skin', lambda mesh, views: views)
    memo(layout.rotation.pack.retry, 'Samples', lambda skin, view, family: (view, family))
    memo(layout.b, 'samples', lambda xyz, view: (digest(xyz), view), True)
    memo(layout.roster, 'normal_distances', lambda *a: tuple(map(digest, a)))
    return hits


def probe(game, settings, model, variant, cpu, reuse):
    if cpu is not None:
        if not k.SetThreadAffinityMask(ct.c_void_p(-2), ct.c_size_t(1 << cpu)):
            raise ct.WinError(ct.get_last_error())
    import library_layout as layout
    path = f'assets/models/{model}/{model}.mod'
    raw = prep.source(game, path)
    g = prep.mod.read(raw)[0]
    images = prep.artwork(game)
    key = prep.lib.layout_key(g, 0, prep.METRES_PER_UNIT, 0, images, variant, settings)
    request = dict(path=path, source=prep.lib.digest(raw), lod=0, family=0,
                   images=images, variant=variant, profile=settings, key=key)
    times = Counter()
    loc = Counter()

    def wrap(module, method, sample=False):
        original = getattr(module, method)

        def call(*args, **kwargs):
            loc[k.GetCurrentProcessorNumber()] += 1
            if sample:
                return original(*args, **kwargs)
            start = time.thread_time()
            try:
                return original(*args, **kwargs)
            finally:
                times[method] += time.thread_time()-start
        setattr(module, method, call)

    for module, name in [(layout.exterior, 'skin'), (layout.rotation.pack.retry.Samples, '__init__'),
                         (layout.roster, 'initial'), (layout.rotation.pack, 'repack'),
                         (layout.adaptive, 'local'), (layout.rotation, 'diversify'),
                         (layout.roster, 'validate'), (layout.roster, 'normal_distances')]:
        wrap(module, name)
    wrap(layout.exterior, 'assess', True)
    wrap(layout.rotation.pack.retry.Samples, 'measure', True)
    if reuse:
        hits = reuse_geometry(layout)
        first = prep.worker(game, Path.cwd(), request)
        first_stats = dict(phases=dict(times), elapsed=first['seconds'], peak=first['peak_bytes'])
        variant = 1
        request.update(variant=variant, key=prep.lib.layout_key(
            g, 0, prep.METRES_PER_UNIT, 0, images, variant, settings))
        times.clear()
        loc.clear()
    begin = time.perf_counter()
    start_cpu = time.thread_time()
    result = prep.worker(game, Path.cwd(), request)
    if reuse:
        result.update(first=first['sha'], hits=hits, initial=first_stats)
    return dict(model=model, variant=variant, pin=cpu, elapsed=time.perf_counter()-begin,
                thread_cpu=time.thread_time()-start_cpu, stages=times, cores=loc, **result)


def child(game, profile, model, variant, cpu, reuse):
    with tempfile.TemporaryDirectory() as temp:
        env = dict(os.environ, TMP=temp, TEMP=temp, OMP_NUM_THREADS='1',
                   MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
        p = subprocess.run([sys.executable, '-I', '-B', str(Path(__file__).resolve()), '--child'],
                           env=env, cwd=temp, creationflags=subprocess.IDLE_PRIORITY_CLASS |
                           subprocess.CREATE_NO_WINDOW, capture_output=True, timeout=650,
                           input=json.dumps([str(game), profile, model, variant, cpu, reuse]).encode())
        if p.returncode:
            raise RuntimeError(p.stderr.decode(errors='replace')[-800:])
        return json.loads(p.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', type=Path)
    parser.add_argument('profile', type=Path)
    parser.add_argument('--model', choices=('lpft', 'fca'), default='lpft')
    parser.add_argument('--cases', nargs='+', default=['auto', 'auto,auto'])
    parser.add_argument('--reuse', action='store_true')
    parser.add_argument('--paired', action='store_true', help='Compare cold and reused second variant on two cores')
    args = parser.parse_args()
    settings = json.loads(args.profile.read_bytes())
    rows = topology()
    print(json.dumps(dict(topology=rows)), flush=True)
    baseline = None
    for case in args.cases:
        cpus = [None if x == 'auto' else int(x) for x in case.split(',')]
        if len(cpus) > 2 or any(x not in rows for x in cpus if x is not None):
            raise ValueError('Choose one or two available processors')
        with ThreadPoolExecutor(len(cpus)) as pool:
            if args.paired and (len(cpus) != 2 or args.reuse):
                raise ValueError('Paired needs two cores and no --reuse')
            futures = [pool.submit(child, args.game.resolve(), settings, args.model,
                                   int(args.paired and i == 1), c, args.reuse or (args.paired and i == 0))
                       for i, c in enumerate(cpus)]
            results = [f.result() for f in futures]
        for row in results:
            baseline = baseline or row['sha']
            if baseline != row['sha']:
                raise ValueError('Placement changed')
        print(json.dumps(dict(case=case, results=results)), flush=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['--child']:
        game, *rest = json.load(sys.stdin)
        print(json.dumps(probe(Path(game), *rest)))
    else:
        main()

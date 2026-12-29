"""Cold damage worker comparison. No activation, checkpoint sharing or gameplay."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare_damage_library as prep

HULLS = ('fca', 'lpft')


def child():
    game, request = json.load(sys.stdin)
    start = time.process_time()
    result = prep.worker(Path(game), Path.cwd(), request)
    result.update(peak_bytes=prep.peak_memory(), cpu_s=time.process_time()-start)
    print(json.dumps(result))


def job(game, request, scratch):
    with tempfile.TemporaryDirectory(dir=scratch) as temp:
        env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                   MKL_NUM_THREADS='1', TMP=temp, TEMP=temp)
        result = {}
        for stage, field in [('layout', 'sha'), ('atlas', 'atlas')]:
            begin = time.perf_counter()
            proc = subprocess.run([sys.executable, '-I', '-B', str(Path(__file__).resolve()), '--child'],
                                  cwd=temp, env=env, input=json.dumps([str(game), request]).encode(),
                                  creationflags=subprocess.IDLE_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW,
                                  capture_output=True, timeout=900)
            if proc.returncode:
                raise RuntimeError(proc.stderr.decode(errors='replace')[-1200:])
            row = json.loads(proc.stdout)
            row['elapsed_s'] = time.perf_counter()-begin
            suffix = '.json' if stage == 'layout' else '.atlas'
            raw = (Path(temp)/(row[field]+suffix)).read_bytes()
            if prep.lib.digest(raw) != row[field]:
                raise ValueError('Invalid generated file')
            result[stage] = row
            request = dict(request, layout=result['layout']['sha'])
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', type=Path)
    parser.add_argument('profile', type=Path)
    parser.add_argument('--copies', type=int, choices=(1, 2), default=1)
    args = parser.parse_args()
    game = args.game.resolve()
    profile = args.profile.read_bytes()
    settings = json.loads(profile)
    inputs = prep.artwork(game)
    requests = []
    for name in HULLS:
        path = f'assets/models/{name}/{name}.mod'
        raw = prep.source(game, path)
        g = prep.mod.read(raw)[0]
        for variant in range(args.copies):
            key = prep.lib.layout_key(g, 0, prep.METRES_PER_UNIT, 0, inputs, variant, settings)
            requests.append(dict(path=path, source=prep.lib.digest(raw), lod=0, family=0,
                                 images=inputs, variant=variant, profile=settings, key=key))
    expected = None
    for n in (1, 2):
        memory = (ctypes.c_uint64*8)()
        memory[0] = ctypes.sizeof(memory)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)) or memory[2] < 6*2**30:
            raise RuntimeError('Less than 6 GiB available or unknown memory')
        with tempfile.TemporaryDirectory() as temp, ThreadPoolExecutor(n) as pool:
            prep.reserve(temp, 512*2**20)
            start = time.perf_counter()
            jobs = [pool.submit(job, game, req, temp) for req in requests]
            rows = [future.result() for future in jobs]
            elapsed = time.perf_counter()-start
        hashes = [(row['layout']['sha'], row['atlas']['atlas']) for row in rows]
        if expected is not None and expected != hashes:
            raise ValueError('Worker count changed generated content')
        expected = hashes
        if (args.profile.read_bytes() != profile or prep.artwork(game) != inputs
                or any(prep.lib.digest(prep.source(game,r['path'])) != r['source'] for r in requests)):
            raise ValueError('Inputs changed')
        print(json.dumps(dict(workers=n, elapsed_s=elapsed, jobs=rows)), flush=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['--child']:
        child()
    else:
        main()

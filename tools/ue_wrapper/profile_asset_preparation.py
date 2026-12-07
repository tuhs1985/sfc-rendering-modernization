"""Replay saved transfers through real UE preparation/publication, without IPC/GPU.

Diagnostics only. All selected packets start available together: queue times are
fixture measurements, not a reconstruction of historical live arrival times.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
from threading import local
import time
from types import SimpleNamespace as NS
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
for part in ('src/rendering/ue', 'src/runtime', 'src/session', 'src/assets', 'src/transport'):
    sys.path.insert(0, str(ROOT / part))
import source_reader
import live_scene
from runtime_files import TEST
from scene_definition import DefinitionPublisher


def run(run_folder, output, assets, workers=4):
    run_folder = run_folder.resolve(); output = output.resolve()
    run_folder.relative_to(ROOT / 'artifacts')
    output.relative_to(ROOT / 'artifacts')
    if output.exists():
        raise ValueError('Use a fresh diagnostic output directory')
    manifest = json.loads((run_folder / 'manifest.json').read_text())
    session = manifest['source_session']; pid = manifest.get('target_pid')
    if not pid:
        pid = json.loads((run_folder / 'result.json').read_text())['target_pid']
    definitions = {}
    for file in (run_folder / 'ue-source/definitions').glob('*.json'):
        data = json.loads(file.read_text())
        definitions[(data['owner_epoch'], data['asset']['revision'])] = data
    jobs = []
    for revision in assets:
        file = run_folder / 'gate' / f'LIVE-SCENE-001-asset-{revision}.bin'
        mesh = file.read_bytes(); refs = file.with_suffix('.json').read_bytes()
        owner = json.loads(refs)['owner_epoch']
        jobs.append((revision, owner, mesh, refs, definitions[(owner, revision)]))
    output.mkdir(parents=True)
    reader = source_reader.SourceReader(NS(retain_assets=False, name=session, break_models=False), TEST, pid)
    publisher = DefinitionPublisher(output / 'definitions')
    context = local(); records = []
    resolve = source_reader.resolve_image; texture = source_reader.texture
    decode = live_scene.decode_mesh; path_open = Path.open
    image = reader._image; load = reader._load_image

    def measure(label, fn, *args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            record = getattr(context, 'record', None)
            if record is not None:
                record[label] = record.get(label, 0.0) + (time.perf_counter() - start) * 1000

    class ReadStream:
        def __init__(self, stream): self.stream = stream
        def __enter__(self): self.stream.__enter__(); return self
        def __exit__(self, *args): return self.stream.__exit__(*args)
        def __getattr__(self, name): return getattr(self.stream, name)
        def read(self, size=-1):
            record = getattr(context, 'record', None)
            if record is not None:
                record['read_requests'] = record.get('read_requests', 0) + 1
                record['largest_read_request'] = max(record.get('largest_read_request', 0), size)
            return measure('file_read_ms', self.stream.read, size)

    def traced_open(path, *args, **kwargs):
        stream = path_open(path, *args, **kwargs)
        mode = args[0] if args else kwargs.get('mode', 'r')
        return ReadStream(stream) if mode == 'rb' else stream

    def prepare(job, record):
        context.record = record
        record['queue_ms'] = (time.perf_counter() - begin) * 1000
        start = time.perf_counter()
        try:
            value = reader._prepare_transfer(job[1], job[2], job[3])
            record['prepare_ms'] = (time.perf_counter() - start) * 1000
            record['prepared_at_ms'] = (time.perf_counter() - begin) * 1000
            record['image_cache_wait_ms'] = max(0., record.get('image_lookup_ms', 0) - record.get('image_load_ms', 0))
            return value
        finally:
            context.record = None

    def publish(job, record, eligible):
        record['publication_queue_ms'] = (time.perf_counter() - eligible) * 1000
        data = job[4]; frame = data['frames'][0]
        instance = dict(session=session, owner_epoch=job[1], revision=job[0],
                        asset=reader.revisions[job[0]][0], model=frame['model'])
        snapshot = dict(session=session, source_pid=pid, instances=[instance],
                        camera=(frame['view'], frame['projection'], frame['viewport']),
                        frame=frame['source_frame'], sequence=frame['source_sequence'])
        start = time.perf_counter()
        publisher.publish(reader, snapshot, instance)
        record['publication_ms'] = (time.perf_counter() - start) * 1000
        record['published_at_ms'] = (time.perf_counter() - begin) * 1000

    # Instrument actual calls; do not replace decoding, loading or publication.
    with patch.object(source_reader, 'resolve_image', lambda *a: measure('path_ms', resolve, *a)), \
         patch.object(source_reader, 'texture', lambda *a: measure('texture_decode_ms', texture, *a)), \
         patch.object(live_scene, 'decode_mesh', lambda *a: measure('geometry_ms', decode, *a)), \
         patch.object(reader, '_image', lambda *a: measure('image_lookup_ms', image, *a)), \
         patch.object(reader, '_load_image', lambda *a: measure('image_load_ms', load, *a)), \
         patch.object(Path, 'open', traced_open), \
         ThreadPoolExecutor(max_workers=workers) as preparation, \
         ThreadPoolExecutor(max_workers=1) as publication:
        begin = time.perf_counter(); pending = {}; writing = None; waiting = []; index = 0
        while index < len(jobs) or pending or waiting or writing is not None:
            while index < len(jobs) and len(pending) < workers:
                job = jobs[index]; index += 1
                record = dict(revision=job[0], owner=job[1], model=job[4]['asset']['model'])
                records.append(record); pending[preparation.submit(prepare, job, record)] = (job, record)
            for future, (job, record) in list(pending.items()):
                if not future.done(): continue
                _, mesh, asset = future.result()
                record['collection_ms'] = (time.perf_counter() - begin) * 1000 - record['prepared_at_ms']
                reader._admit_prepared(job[0], mesh, asset)
                if job[0] in reader.revisions:
                    waiting.append((job, record, time.perf_counter()))
                else:
                    record['unavailable'] = reader.unavailable_assets.get(job[0])
                del pending[future]
            if writing is not None and writing.done(): writing.result(); writing = None
            if writing is None and waiting:
                writing = publication.submit(publish, *waiting.pop(0))
            time.sleep(.001)  # Standalone supervisor only, not live/runtime cadence.
        elapsed = (time.perf_counter() - begin) * 1000
    files = {str(p.relative_to(output)): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in (output / 'definitions').iterdir() if p.is_file()}
    report = dict(scope='Saved packet replay; all inputs available at t0; no SFC/IPC/GPU; OS cache not reset',
                  run=str(run_folder.relative_to(ROOT)), workers=workers, elapsed_ms=elapsed,
                  assets=len(reader.assets), images=len(reader.images), records=records, files=files)
    report['source_files'] = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in (
        'src/rendering/ue/source_reader.py', 'src/rendering/ue/scene_definition.py',
        'src/rendering/ue/background_preparation.py', 'src/assets/mesh_decode.py',
        'src/assets/scene_bundle.py', 'tools/ue_wrapper/profile_asset_preparation.py')}
    (output / 'timing.json').write_text(json.dumps(report, indent=2))
    print(json.dumps({k:v for k,v in report.items() if k != 'files'}, indent=2))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path); parser.add_argument('output', type=Path)
    parser.add_argument('--assets', default='10', help='Comma-separated saved transfer revisions')
    parser.add_argument('--workers', type=int, choices=(1, 2, 4), default=4)
    args = parser.parse_args()
    selected = [int(value) for value in args.assets.split(',')]
    if not selected or len(selected) > 70 or len(set(selected)) != len(selected):
        parser.error('Select 1..70 distinct transfer revisions')
    run(args.run, args.output, selected, args.workers)

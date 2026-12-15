"""Development-only prewarmed model loading comparison. Actual native gate, no game."""
import argparse
from contextlib import contextmanager, ExitStack
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import time
from unittest.mock import patch

import qualify_native_gate as gate
import native_gate
import source_reader
from scene_definition import DefinitionPublisher
from source_reader import SourceReader
from source_service import SourceService

FOUNDATION = gate.ROOT/'artifacts/ue-foundation'
SHIPPING = FOUNDATION/'Shipping'
BACKUP = SHIPPING/'surface-deferred-20261211/load-backup/src/rendering/ue/source_service.py'
BACKUP_SHA = 'f86768ccd85bc1a0bbe63911a86a1c6c2df3749dea3d18ccc6b1db134fdf58b8'
PRIMARY = FOUNDATION/'source-reader/fca-input/scene.json'
SECONDARY = gate.ROOT/'artifacts/ue5-proof/first-captured-scene/input/scene.json'
EXE = SHIPPING/'package/Windows/SFCUEWrapper.exe'
CONSUMER = FOUNDATION/'gpu-exchange/ue_output_receiver.exe'
FIXTURE = FOUNDATION/'gpu-exchange/ue_native_gate_fixture.exe'
MODES = ('legacy', 'checksums-only', 'optimized')
PASSIVE_MS = 3000


def previous_poll():
    # Only the frozen Python scheduler changes. Both readers still expose the
    # validated frame anchor and omit the unused identity tuple.
    if hashlib.sha256(BACKUP.read_bytes()).hexdigest() != BACKUP_SHA:
        raise ValueError('Saved pre-optimization scheduler has changed')
    spec = importlib.util.spec_from_file_location('_saved_model_load_service', BACKUP)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.SourceService.poll


class CalibrationClock:
    """Change only the qualifier's poll sleep. Never patch the time module."""
    def __getattr__(self, name):
        return getattr(time, name)

    @staticmethod
    def sleep(seconds):
        time.sleep(.005 if seconds == .001 else seconds)


@contextmanager
def observe(mode, order, old_poll):
    poll = SourceService.poll if mode == 'optimized' else old_poll
    snapshot = SourceReader.snapshot
    transfer = SourceReader._prepare_transfer
    admit = SourceReader._admit_prepared
    publish = SourceService._publish_catalogue
    publish_base = DefinitionPublisher.publish
    notify = gate.wire.notify_definition
    sealed = source_reader.frame_snapshot
    feed = gate.FixtureFeed.__call__
    timeline = []
    origin = None
    result = dict(events=timeline, first_any_commit_observed_ms=None,
                  first_ue_admission_ms=None, first_snapshot=None, first_full_source_ms=None,
                  first_full_prepared_snapshot_ms=None, polls=0)

    def stamp(stage, **fields):
        ms = round((time.perf_counter()-origin)*1000, 3)
        if len(timeline) < 96:
            timeline.append(dict(stage=stage, ms=ms, **fields))
        return ms

    def offered(*args, **kwargs):
        value = sealed(*args, **kwargs)
        if value and result['first_full_source_ms'] is None:
            frame, _, raw = value
            if struct.unpack_from('<I', raw, 28)[0] == 6:
                result['first_full_source_ms'] = stamp('sealed-six-source-rows', frame=frame)
        return value

    def supplied(sender):
        first = sender.release is None
        feed(sender)
        if first and sender.release:
            stamp('late-first-chunk-posted', **sender.release)

    def written(publisher, reader, snapshot, instance):
        stamp('base-worker-start', revision=instance['revision'])
        path = publish_base(publisher, reader, snapshot, instance)
        stamp('base-worker-end', revision=instance['revision'])
        return path

    def notified(channel, revision, packet):
        notify(channel, revision, packet)
        stamp('surface-notified', revision=revision)

    def ordered(reader, *args, **kwargs):
        frame = snapshot(reader, *args, **kwargs)
        if frame is None:
            return None
        anchor = frame['anchor'], frame['anchor_revision']
        instances = sorted(frame['instances'],
                           key=lambda i: (i['owner_epoch'], i['revision']) == anchor,
                           reverse=order == 'anchor-first')
        if result['first_snapshot'] is None and instances:
            result['first_snapshot'] = dict(ms=stamp('snapshot'), anchor=anchor,
                                            revisions=[i['revision'] for i in instances])
        if len(instances) == 6 and result['first_full_prepared_snapshot_ms'] is None:
            result['first_full_prepared_snapshot_ms'] = stamp('six-prepared-instances', frame=frame['frame'])
        return dict(frame, instances=instances)

    def prepare(reader, owner, mesh, refs):
        stamp('transfer-worker-start', owner=owner, mesh_bytes=len(mesh))
        value = transfer(reader, owner, mesh, refs)
        stamp('transfer-worker-end', owner=owner)
        return value

    def admitted(reader, revision, mesh, asset):
        value = admit(reader, revision, mesh, asset)
        if revision in reader.revisions:
            stamp('source-admitted', revision=revision, owner=reader.revisions[revision][1])
        return value

    def published(service, revision):
        value = publish(service, revision)
        stamp('catalogue', revision=revision)
        return value

    def observed(service):
        nonlocal origin
        if origin is None:
            origin = time.perf_counter()
        result['polls'] += 1
        # Read only. The fixture owns the gate, including its trace ring.
        if result['first_any_commit_observed_ms'] is None:
            raw = service.receiver.channel.read(native_gate.OFFSET, 256)
            if any(raw[:4]):
                state = native_gate.header(raw)
                if state['commits'] > 0:
                    result['first_any_commit_observed_ms'] = stamp(
                        'commit-observed', count=state['commits'], frame=state['frame'])
        return poll(service)

    with ExitStack() as stack:
        if mode == 'legacy':
            stack.enter_context(patch.object(SourceReader, 'enable_native_checksums', lambda reader: None))
        for owner, name, value in (
            (gate.FixtureFeed, '__call__', supplied), (source_reader, 'frame_snapshot', offered),
            (DefinitionPublisher, 'publish', written), (gate.wire, 'notify_definition', notified),
            (gate, 'time', CalibrationClock()), (SourceService, 'poll', observed),
            (SourceReader, 'snapshot', ordered), (SourceReader, '_prepare_transfer', prepare),
            (SourceReader, '_admit_prepared', admitted), (SourceService, '_publish_catalogue', published),
        ):
            stack.enter_context(patch.object(owner, name, value))
        yield result


def verify_bindings(output, report, registry, late_member=False):
    release = report.get('late_member_release')
    if late_member and (not release or release.get('commits_before_release', 0) < 20):
        raise ValueError('Missing or premature late member release')
    service = report['service']
    if (service.get('ue_exit') != 0 or registry['admissions'] != 6 or registry['rejected'] != 0 or
            service['definitions'] != 6 or service['surface_notifications'] != 6 or
            service['surface_failures'] or service['surface_unqualified'] or service['unavailable_assets'] or
            report['seen_owners'] != 6 or report['invalid'] or report['partial'] or report['commits'] != 60):
        raise ValueError('Incomplete base or surface admissions, rejected assets or invalid native output')
    rows = struct.iter_unpack('<96I', (output/'rows.bin').read_bytes())
    expected = {(row[1], row[7]) for row in rows}
    applied = {}
    for line in (output/'applied-damage.jsonl').read_text(encoding='utf-8-sig').splitlines():
        row = json.loads(line)
        applied[row['owner'], row['revision']] = row
    if len(expected) != 6 or set(applied) != expected:
        raise ValueError('Applied damage identity mismatch')
    folder = output/'service/definitions'
    bindings = []
    for owner, revision in sorted(expected):
        row = applied[owner, revision]
        patch_path, = folder.glob(f'*-{owner}-{revision}.surface.json')
        patch = json.loads(patch_path.read_bytes())
        surface = patch['ue_surface_damage']
        if (not row['qualified'] or not row['surface_bound'] or not row['surface_layout_key'] or
                row['surface_layout_key'] != surface['geometry_key'] or
                not patch['ue_damage_projection']['qualified']):
            raise ValueError(f'Wrong applied surface for {owner}/{revision}')
        base = json.loads((folder/patch['asset_reference']).read_bytes())
        if base['owner_epoch'] != owner or base['asset']['revision'] != revision:
            raise ValueError('Surface references wrong base binding')
        if 'asset_reference' in base:
            base = json.loads((folder/base['asset_reference']).read_bytes())
        count = len(base['corners'])
        if not count or len(base.get('damage_uv', ())) != count or len(surface['uv']) != count:
            raise ValueError(f'Incomplete damage mapping for {owner}/{revision}')
        bindings.append(dict(owner=owner, revision=revision, mapped_corners=count, layout=surface['geometry_key']))
    return bindings


def measure(folder, profile, old_poll, trial, content, order, mode, late_member, exe):
    case = f'{trial}-{content}-{order}-{mode}'
    output = folder/case
    print(f'Running {case}', flush=True)
    with observe(mode, order, old_poll) as sample:
        gate.run(exe, PRIMARY, CONSUMER, FIXTURE, output, cohort=True, replacement=True,
                 owners=6, secondary_scene=SECONDARY if content == 'mixed' else None,
                 appearance_profile=profile, passive_ms=PASSIVE_MS, break_models=True,
                 mapped_fixture=True, late_member=late_member)
    report = json.loads((output/'qualified.json').read_text(encoding='utf-8-sig'))
    registry = json.loads((output/'registry-admission.json').read_text(encoding='utf-8-sig'))
    service = report['service']
    events = sorted(sample.pop('events'), key=lambda row: row['ms'])
    catalogue = [row for row in events if row['stage'] == 'catalogue']
    sample.update(case=case, trial=trial, content=content, order=order, mode=mode,
                  first_catalogue_ms=catalogue[0]['ms'] if catalogue else None,
                  catalogue_revisions=[row['revision'] for row in catalogue],
                  full_fleet_from_fixture_start_ms=report['first_commit_ms'],
                  native={k: report[k] for k in ('commits','invalid','partial','seen_owners','misses_after_first')},
                  source={k: v for k,v in service.items() if k.endswith('_seconds')
                          or k in ('assets','original_images','surface_notifications','definitions')},
                  late_member_release=report['late_member_release'], ue_registry=registry)
    sample['bindings'] = verify_bindings(output, report, registry, late_member)
    (output/'model-load.json').write_text(json.dumps(dict(sample, events=events), indent=2), encoding='utf-8')
    return sample


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, default=EXE)
    parser.add_argument('--profile', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--trials', type=int, choices=(1, 2), default=1)
    parser.add_argument('--content', choices=('shared', 'mixed'))
    parser.add_argument('--order', choices=('anchor-first', 'anchor-last'))
    parser.add_argument('--modes', nargs='+', choices=MODES, default=MODES)
    parser.add_argument('--late-member', action='store_true')
    args = parser.parse_args()
    if len(set(args.modes)) != len(args.modes):
        parser.error('Duplicate mode')
    profile = args.profile.resolve(strict=True)
    exe = args.exe.resolve(strict=True)
    runtime = gate.runtime_exe(exe)
    with runtime.open('rb') as binary:
        runtime_sha = hashlib.file_digest(binary, 'sha256').hexdigest()
    output = args.output.resolve()
    output.relative_to(gate.ROOT/'artifacts')
    old_poll = previous_poll()
    digest = hashlib.sha256(profile.read_bytes()).hexdigest()
    output.mkdir(parents=True, exist_ok=False)
    summary = dict(profile_sha256=digest, old_scheduler_sha256=BACKUP_SHA,
                   exe=str(exe), exe_sha256=runtime_sha if exe == runtime else hashlib.sha256(exe.read_bytes()).hexdigest(),
                   runtime_exe=str(runtime), runtime_sha256=runtime_sha,
                   passive_ms=PASSIVE_MS, poll_sleep_ms=5, owners=6,
                   primary=str(PRIMARY), secondary=str(SECONDARY), late_member=args.late_member,
                   scope=[
                       'Synthetic diagnostic Shipping runs, not gameplay. Prewarm does not eliminate first-use GPU work.',
                       'Shared uses one asset; mixed alternates two assets. Only the parent scheduling view is reordered.',
                       'Legacy uses the saved poll with Python checksums; checksums-only uses saved poll with native checksums.',
                       'Parent times start at first service poll. Gate observations include polling delay.',
                       'First gate commit counts owner insertions. It does not establish visible pixels or all members.',
                       'Archived FCA bounds derived in memory from X extrema. All six applied surface bindings required.',
                       'Full fleet uses the native fixture clock including startup and passive delay. Do not subtract parent times.',
                       'UE registry preparation and admission are duration aggregates, not timestamps. First UE admission unavailable.',
                   ], cases=[])
    for trial in range(1, args.trials+1):
        for content in ([args.content] if args.content else ('shared', 'mixed')):
            for order in ([args.order] if args.order else ('anchor-first', 'anchor-last')):
                for mode in (args.modes if trial == 1 else args.modes[::-1]):
                    if hashlib.sha256(profile.read_bytes()).hexdigest() != digest:
                        raise ValueError('Profile changed during comparison')
                    sample = measure(output, profile, old_poll, trial, content, order, mode, args.late_member, exe)
                    summary['cases'].append(sample)
                    (output/'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
                    print(sample['case'], sample['first_any_commit_observed_ms'],
                          sample['full_fleet_from_fixture_start_ms'], flush=True)


if __name__ == '__main__':
    main()

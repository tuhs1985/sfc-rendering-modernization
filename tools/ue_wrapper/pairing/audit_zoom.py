"""Verify captured A and paired-owner standalone evidence. No writes or live session."""
import argparse
import csv
from itertools import groupby
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'tools/remix_runtime'), str(ROOT/'tools/ue_wrapper')]
from native_gate import record, stats
from zoom_timing import read_poses


def ordered(rows, fields):
    index = {}
    previous = None
    for row in rows:
        if previous and any(int(row[k]) <= int(previous[k]) for k in fields):
            raise ValueError(f"Stale or repeated {fields} at {row['frame']}")
        previous = row
        index[int(row['frame'])] = row
    return index


def single_mission(offers, frequency):
    """Never infer a second mission from a pause. Window starts at first counted offer."""
    ordered(offers, ('frame', 'sequence', 'start', 'offered', 'presented'))
    end = offers[0]['offered'] + frequency
    result = []
    for row in offers:
        startup = row['offered'] < end
        if row['adaptive_budget_us'] != (50000 if startup else 33333):
            raise ValueError(f"Unexpected budget at {row['frame']}")
        result.append(startup)
    return result


def join(row, poses):
    frame = int(row['frame'])
    pose = poses.get(frame)
    if pose and any(pose[field] != int(row[key]) for field, key in
                    [('sequence', 'sequence'), ('cohort_hash', 'hash'), ('offered', 'offered')]):
        raise ValueError(f'stale pose at {frame}')
    return pose


def match(expected, actual):
    def models(pose):
        return sorted(pose['instances'], key=lambda x: x['owner_epoch'])
    if not actual or expected['camera'] != actual['camera'] or models(expected) != models(actual):
        raise ValueError('Camera or owner transform mismatch')


def rows(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def read_trace(folder):
    trace = json.loads((folder/'zoom-poses.json').read_bytes())
    poses = ordered(read_poses(folder/'zoom-poses.bin'), ('frame', 'sequence', 'offered'))
    if trace['errors'] or trace['dropped'] or len(poses) != trace['records']:
        raise ValueError('Incomplete pose evidence')
    return poses


def native(folder):
    meta = json.loads((folder/'NATIVE-GATE-001.json').read_bytes())
    raw = (folder/'NATIVE-GATE-001.bin').read_bytes()
    if meta['header']['dropped'] or len(raw) != meta['raw_records'] * 128:
        raise ValueError('Incomplete gate evidence')
    poses = read_trace(folder)
    records = (record(raw[n:n+128]) for n in range(0, len(raw), 128))
    offers = [r for r in records if r['offered']]
    hz = meta['header']['frequency']
    startup = single_mission(offers, hz)
    near, missing, early_miss, steady_miss = {}, [], [], []
    for row, early in zip(offers, startup):
        frame = row['frame']
        if row['outcome'] != 2:
            (early_miss if early else steady_miss).append(frame)
        pose = join(row, poses)
        if not pose:
            missing.append(frame)
            continue
        owners = {i['owner_epoch']: i for i in pose['instances']}
        if 2 not in owners:
            continue
        depth = -sum(c*w[3] for c, w in zip(pose['camera'][0][2], owners[2]['model']))
        if abs(depth - 10) <= .001:
            if len(pose['instances']) != 2 or set(owners) != {1, 2} or early:
                raise ValueError(f'Invalid reference cohort at {frame}')
            near[frame] = pose
    streak = max((list(v for _, v in g) for _, g in groupby(
        enumerate(steady_miss), lambda t: t[1]-t[0])), key=len, default=[])
    intervals = [(b['presented']-a['presented'])*1000/hz for a, b in zip(offers, offers[1:])]
    return near, dict(offers=len(offers), startup=sum(startup), startup_misses=early_miss,
                      steady_start=offers[sum(startup)]['frame'], steady_misses=len(steady_miss),
                      max_zoom=len(near), zoom_misses=len(near.keys() & set(steady_miss)),
                      worst_streak=[len(streak), *streak[:1], *streak[-1:]], missing_poses=missing,
                      pre_effects_intervals_ms=stats(intervals))


def standalone(pair, reference):
    covered, misses, requests = set(), [], 0
    for result in sorted(pair.glob('*_motion/summary.json')):
        run = result.parent
        first, last = map(int, run.name.split('_')[:2])
        summary = json.loads(result.read_bytes())
        case = summary['case']
        report = json.loads((run/'2/report.json').read_bytes())
        measured = [r for r in rows(run/'2/frames.csv') if float(r['elapsed_ms']) >= 0]
        ordered(measured, ('frame', 'sequence', 'start', 'offered', 'presented'))
        if (not report['verified'] or report['seen_owners'] != 2 or not summary['unchanged']
                or case['frames'] != len(measured) or case['skipped'] or case['steady_aa_bypass']):
            raise ValueError(f'Unqualified trial {run.name}')
        poses = read_trace(run)
        decisions = ordered(rows(run/'receiver-decisions.csv'), ('frame', 'output'))
        for row in measured:
            frame = first + int(row['pose'])
            if not first <= frame <= last:
                raise ValueError(f'Invalid pose index {frame}')
            match(reference[frame], join(row, poses))
            out = decisions[int(row['frame'])]
            if (out['mask'].split() != ['3', '0', '0', '0'] or out['result'] != 'published'
                    or any(row[k] != out[k] for k in ('sequence', 'hash'))):
                raise ValueError(f'Stale or incomplete publication at {frame}')
            requests += 1
            covered.add(frame)
            if row['outcome'] != '2':
                misses.append(frame)
    if covered != set(reference):
        raise ValueError('Incomplete paired coverage')
    return dict(poses=len(covered), requests=requests, extra_samples=requests-len(covered), misses=misses)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('pair', type=Path)
    args = parser.parse_args()
    reference, live = native(args.capture)
    print(json.dumps(dict(captured=live, standalone=standalone(args.pair, reference)), indent=2))


if __name__ == '__main__':
    main()

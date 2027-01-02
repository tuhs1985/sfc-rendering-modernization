"""Read-only replay of stored inputs against an isolated x86 producer.

Actual game submissions, image effects and GPU timing remain unobserved.
Build tests/exclusive_boundary.cpp before invoking this reader.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import zlib

import observation
import draw_visibility as dv
import fleet_storage
import operation_trace as op
import source_delta as delta
from source_records import ROW, PIECE
from operation_trace import demand

ROOT = Path(__file__).resolve().parents[3]
RUNS = ROOT/'artifacts/remix-runtime/runs'
LAB = ROOT/'artifacts/ue-exclusive/operations'
PROGRAM = LAB/'source/boundary/boundary.exe'
WORK = RUNS/'20270101-181415-254161-in-game'
ITEM = struct.Struct('<4I')


def checked(data, meta):
    demand(hashlib.sha256(data).hexdigest() == meta['sha256'], 'Changed recording')
    return data


def placement(run):
    meta = json.loads((run/'outer-scenes.json').read_bytes())
    scene = checked(fleet_storage.load(run, 'outer-scenes'), meta)
    draws = checked(fleet_storage.load(run, 'owner-draws'), meta['draws'])
    wire = bytearray()
    repeats = eligible = requests = 0
    for h, _, cams, entries, _, _ in dv.journal(scene, draws):
        if not h.frame or h.faults or not cams['end'] or not h.primary or not cams['draw']:
            continue
        n = 0
        seen = set()
        for e in entries:
            if e.kind != dv.PRIMARY or e.flags or not e.revision or not dv.model(e.pose):
                continue
            wire.extend(ITEM.pack(h.seq, e.ordinal, e.owner, e.revision))
            key = e.owner, e.revision
            repeats += key in seen
            seen.add(key)
            n += 1
        eligible += n
        requests += (n+70)//71
    raw = struct.pack('<I', eligible) + wire
    actual = subprocess.check_output([str(PROGRAM), 'placements'], input=raw, timeout=60)
    demand(tuple(map(int, actual.split())) == (eligible, requests), 'Lost placement or drain')
    return dict(run=run.name, placements=eligible, repeats=repeats, simulated_drains=requests)


class Projection:
    """Sensitivity only. Split translated lengths into fresh synthetic lists.

    Every list changes effective state and drains. Add a recorded CPU writer
    example and a branch record per interval. No missing native action is
    inferred from this projection. It cannot prove a capture duration safe.
    """
    def __init__(self, example):
        self.example = example
        self.codec = delta.Encoder()
        self.archive = zlib.compressobj(3)
        self.physical = self.size = self.logical = self.draws = 0
        self.first_limit = None

    def add(self, seq, events):
        block = bytearray()
        def emit(tag, *fields):
            block.extend(ROW.pack(seq,tag,*fields,*([0]*(8-len(fields)))))
        for e in self.example:
            emit(e[1],*e[2:])
        emit(24, 0, 0, 0)
        emit(1, 1, 20, 2)
        offset = calls = 0
        for e in events:
            if e.op != 2:
                continue
            demand(0 < e.f <= 65536 and e.f%3 == 0, 'Bad indexed length')
            for start in range(0,e.f,213):
                n = min(e.f-start,213)
                calls += 1
                self.draws += 1
                # IDs are explicitly artificial. Carry translated slot variability.
                emit(18, self.draws, 1, calls%2, 1, 1, self.draws, e.d, e.e)
                emit(17, calls, 0, 1, 1, 0, self.draws, 0, n//3)
                emit(2, calls, 1, 1, n//3, offset, 0, 0, calls)
                emit(4, 0, calls, offset)
                emit(5, 1, calls, offset, n//3, n, n)
                emit(3, 1, calls, offset, n//3, n, n, 1)
                emit(8, calls, 1, calls, 4, n, n, 1, offset)
                emit(9, calls, 1, 1, 0, n, 1, e.d, e.e)
                offset += n
                emit(10, calls, 0, offset, calls, n)
        emit(11, offset, offset, calls, 0, offset//3, 0, 0, calls)
        self.logical += len(block)//ROW.size
        if self.first_limit:
            return
        if self.logical > delta.MAX_ROWS:
            self.first_limit = seq
            return
        packet = self.codec.feed(block)
        self.physical += len(packet)
        self.size += len(self.archive.compress(packet))
        if self.physical >= delta.MAX_BYTES or self.size > 32*1024**2:
            self.first_limit = seq

    def finish(self):
        if not self.first_limit:
            tail = bytes(ROW.size-self.physical%ROW.size)
            self.physical += len(tail)
            self.size += len(self.archive.compress(tail)) + len(self.archive.flush())
            if self.size > 32*1024**2:
                self.first_limit = 'archive'
        return dict(simulated_only=True, draws=self.draws, rows=self.logical,
                    bytes_through_stop=self.physical, compressed_through_stop=self.size,
                    exceeded=self.first_limit)


def preparation(example):
    meta = json.loads((WORK/'graphics-ops.json').read_bytes())
    data = checked(op.unpack((WORK/'graphics-ops.z').read_bytes(), meta['bytes']), meta)
    demand(meta['sha256']=='a5bfa7d180b2ffd7ca4bf5cded3e8a286100491cd99fd4b1ffac2de566c6bc9f',
           'Unexpected WORK input')
    projection = Projection(example)
    report = json.loads((LAB/'routes/work-001-0dfa073f4c70.json').read_bytes())
    targets = {t['target']:t for t in report['textures']['targets']}
    demand(len(targets) == 116 and report['run'] == WORK.name, 'Wrong control')
    uses = Counter()
    made = {}
    survived = set()
    peak = Counter()
    removals = set()
    draws = 0
    for frame, events in enumerate(op.frames(memoryview(data)[:meta['closed']]), 1):
        projection.add(frame,events)
        waiting = None
        for e in events:
            kind = op.OPS[e.op]
            if kind == 'destroy' and e.a in made:
                removals.add(e.a)
            if kind not in ('draw','indexed'):
                continue
            draws += 1
            if waiting is not None:
                demand(kind == 'indexed' and e.d == waiting, 'Lost first-use dependency')
                waiting = None
            if e.a in targets:
                demand(e.a not in made and frame == targets[e.a]['produced'][0], 'Wrong production')
                made[e.a] = frame
                peak[frame] += 1
                waiting = e.a
            if e.d in targets:
                demand(e.d in made and e.d not in removals, 'Stale or missing preparation')
                uses[e.d] += 1
                if made[e.d] != frame:
                    survived.add(e.d)
        demand(waiting is None, 'Missing consumer')
    demand(uses == Counter({k:t['bindings'] for k,t in targets.items()}), 'Changed bindings')
    demand(len(survived) == 114 and sum(uses.values()) == 550198, 'Wrong control counts')
    return dict(projection=projection.finish(), prepared=len(made), later=len(survived), bindings=sum(uses.values()),
                busiest=max(peak.values()), draws=draws, closure_qualified=False)


def measure():
    trial = subprocess.run([str(PROGRAM)], capture_output=True, check=True, timeout=60)
    results = []
    offset = 0
    for line in trial.stderr.splitlines():
        mode, rows, slots, *times = line.split()
        rows, slots = int(rows), int(slots)
        split = offset + rows*ROW.size
        full = trial.stdout[offset:split]
        offset = split + slots*ROW.size
        packed = trial.stdout[split:offset]
        demand(delta.encode([full]) == packed and delta.decode(packed) == full, 'Lossy transport')
        parts = [e for e in ROW.iter_unpack(full) if e[1] == PIECE]
        demand([p[2] for p in parts] == list(range(1, 1251)), 'Merged ordinal')
        demand(len(times) == 4, 'Missing timing')
        results.append(dict(churn=bool(int(mode)), rows=rows, full_bytes=len(full),
                            compact_bytes=len(packed), archive_bytes=len(zlib.compress(packed,3)),
                            full_median_p95_us=list(map(float,times[:2])),
                            compact_median_p95_us=list(map(float,times[2:])),
                            logical_intervals=delta.MAX_ROWS//rows, physical_intervals=delta.SLOTS//slots))
    demand([r['churn'] for r in results] == [False,True] and offset == len(trial.stdout),
           'Incomplete measurement')
    return results, [row for row in ROW.iter_unpack(full) if row[1] in (16,22,23)]


if __name__ == '__main__':
    timings, sample = measure()
    print(json.dumps(timings), flush=True)
    total = Counter()
    for file in sorted(RUNS.glob('20270101-*/outer-scenes.json')):
        if any(file.parent.glob('owner-draws.bin*')):
            result = placement(file.parent)
            print(json.dumps(result), flush=True)
            total.update(repeats=result['repeats'], eligible=result['placements'], journals=1)
    demand(total == dict(repeats=741496, eligible=1416161, journals=5), str(total))
    print(json.dumps(preparation(sample)))

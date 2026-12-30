"""Join bounded native and receiver evidence with optional read-only export samples."""
from array import array
from bisect import bisect_left, bisect_right
import csv
from collections import defaultdict
import json
from pathlib import Path
import sys

from export_watch import bounds


def rows(path):
    with path.open() as f:
        for row in csv.reader(f):
            yield tuple(map(int,row))


def requests(folder):
    if (folder/'native/hold.csv').is_file():
        stage = {x[0]:x for x in rows(folder/'native/stages.csv')}
        for t,frame,start,ready,insert,present,outcome,budget,*_ in rows(folder/'native/hold.csv'):
            ident = stage[frame]
            yield t/1000,ident[:3],ident[3],outcome,budget,start or ident[3]
        return
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'remix_runtime'))
    from native_gate import record
    start = None
    with (folder/'NATIVE-GATE-001.bin').open('rb') as f:
        for data in iter(lambda:f.read(128),b''):
            r=record(data)
            if start is None:
                start=r['start']
            if r['offered']:
                key=(r['frame'],r['sequence'],r['hash'])
                yield (r['offered']-start)/1e7,key,r['offered'],r['outcome'],r['adaptive_budget_us'],r['start']


def report(folder):
    source=rows(folder/'receiver-timing.csv')
    if next(source)!=(10000000,):
        raise ValueError('Unexpected QPC frequency')
    received={}
    for row in source:
        if row[:3] in received:
            raise ValueError('Duplicate receiver identity')
        received[row[:3]]=row
    by_output=defaultdict(list)
    if (folder/'export.csv').is_file():
        for row in rows(folder/'export.csv'):
            by_output[row[3:]].append(row)
    by_request=defaultdict(list)
    for identity in by_output:
        by_request[identity[:3]].append(identity)
    heartbeat=array('Q')
    if (folder/'export-qpc.bin').is_file():
        heartbeat.frombytes((folder/'export-qpc.bin').read_bytes())
        if any(b<a for a,b in zip(heartbeat,heartbeat[1:])):
            raise ValueError('Observer clock went backwards')
    matches=0
    sampled=0
    misses=[]
    for t,key,offer,outcome,budget,frame_start in requests(folder):
        r=received.get(key)
        event=dict(frame=key[0],seconds=round(t,3),budget_us=budget)
        if r is not None:
            if (r[3] and offer!=r[3]) or not offer<=r[4]<=r[7]:
                raise ValueError('Mismatched clocks or offer')
            matches+=1
            identity=key+(r[8],)
            phases=bounds(by_output.get(identity,()),identity,offer,r[7])
            sampled+=bool(phases)
            event.update(output=r[8],receive_ms=round((r[4]-offer)/1e4,3),
                         pool_ms=round((r[7]-offer)/1e4,3),
                         gate_to_pool_ms=round((r[7]-frame_start)/1e4,3),
                         observed_ms={k:[round((v-offer)/1e4,3) for v in pair]
                                      for k,pair in phases.items()})
        if outcome!=2:
            # The native clock precedes publication. Recover the two-frame
            # duration before rounding at the verified 10 MHz QPC frequency.
            cutoff=frame_start+(333334 if budget==33333 else budget*10)
            if heartbeat:
                event['deadline_polls']=bisect_right(heartbeat,cutoff)-bisect_left(heartbeat,offer)
            if r is None and by_output:
                # Observations are not a receipt. Do not infer publication
                # or suppression from an export slot without a pool record.
                event['sampled_outputs']=[identity[3] for identity in by_request[key]
                    if bounds(by_output[identity],identity,offer,cutoff)]
            misses.append(event)
    return dict(joined=matches,sampled=sampled,misses=misses)


if __name__=='__main__':
    print(json.dumps(report(Path(sys.argv[1])),indent=2))

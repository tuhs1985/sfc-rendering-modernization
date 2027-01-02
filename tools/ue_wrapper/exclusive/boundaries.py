"""Verify the existing outer native scene interval independently of ship and RGB data."""
import csv
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
ORDER=('scene_begin','scene_end','engine_present','surface_present')
CALLERS=(0x4012F8,0x401313,0x40132B,0x69EBDC)
PINS={
    '20260904-100033':('84fb7e16bb05214306153527b6250a9c632611e441c5da3959221e6816549a84',4000),
    '20260904-100901':('90a805e18a0dc4c53c6175bc218d4bd7036d30ec1391f2dcf807c0dde4cb79b1',3190),
}


def review(rows):
    count=phase=last=elapsed=0
    context=None
    for row in rows:
        if row['kind']!='SAMPLE' or row['event_or_detail'] not in ORDER:
            continue
        def value(field):
            return int(row[field],0)
        seq=value('sequence_or_event')
        stamp=value('elapsed_ms')
        if (row['event_or_detail']!=ORDER[phase] or value('return_or_stack0')!=CALLERS[phase] or
                value('hit')!=count+1 or seq<=last or stamp<elapsed):
            raise ValueError(f'Unmatched event at {seq}, expected {ORDER[phase]}')
        if phase<3:
            actual=tuple(map(value,('thread','ecx','data1','data2')))
            if not all(actual) or value('data3')!=int(phase==1) or (context and actual!=context):
                raise ValueError(f'Outer depth, thread, manager, device or wrapper changed at {seq}')
            context=actual
        elif (value('thread'),value('ecx'),value('data5'))!=(context[0],context[3],context[2]):
            raise ValueError(f'Wrong presentation surface chain at {seq}')
        last,elapsed=seq,stamp
        phase=(phase+1)%4
        if not phase:
            count+=1
    if not count or phase:
        raise ValueError('No complete terminal outer interval')
    return dict(outer_intervals=count,ordered_events=count*4,constant_context=True,
                camera_proven=False,visibility_proven=False)


def audit():
    results={}
    for name,(digest,count) in PINS.items():
        path=ROOT/'artifacts/pre-m0/runs'/name/'M0-RT-001.csv'
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError(f'Historical capture changed: {name}')
        with path.open(newline='') as stream:
            result=review(csv.DictReader(stream))
        if result['outer_intervals']!=count:
            raise ValueError(f'Incomplete historical capture: {name}')
        results[name]=result
    return results


if __name__=='__main__':
    print(json.dumps(audit(),indent=2))

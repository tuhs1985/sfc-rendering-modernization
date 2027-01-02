"""Measure submission overhead at recorded call counts, with constant synthetic geometry."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import operation_trace as op
from operation_trace import demand
import hardware_operations as hal
import recorded_operations as ships
from operation_cost import summary,elapsed
import verify_operations as proof
from stage_operations import sha,freeze,preflight,ROOT

BIN=ships.BIN.parent/'overhead'
REC=struct.Struct('<4I6Q6I13Q')
FLEET=ships.RUN.parent/'20270101-054951-183832-in-game'


def tails(calls):
    demand(calls and all(type(n) is int and 2<n<=2050 for n in calls),'Unqualified call count')
    ordered=sorted(calls)
    return [ordered[math.ceil(len(ordered)*p)-1] for p in (.5,.95)]


def levels():
    counts=[]
    for folder in (ships.RUN,FLEET):
        meta=json.loads((folder/'layer-route.json').read_bytes())
        raw=(folder/'layer-route.bin').read_bytes()
        demand(not meta['discarded'] and not meta['other_thread_events'] and
               meta['sha256']==hashlib.sha256(raw).hexdigest(),'Incomplete recording')
        rows=[op.layers.Packet(*v) for v in op.layers.ROW.iter_unpack(raw)]
        counts.extend(tails([r.draws for r in rows if op.layers.paired(r)]))
    return counts


def sequence():
    for repeat in range(84):
        for slot in range(4):
            group=(slot+repeat)%4
            for trial in range(2):
                yield group,1+(repeat+group+trial)%2


def review(raw,events,work):
    demand(len(raw)==8+672*REC.size and raw[:8]==b'SFCBLD01','Incomplete workload test')
    result=[defaultdict(list) for i in work]
    hardware=set()
    for i,(row,(group,mode)) in enumerate(zip(REC.iter_unpack(raw[8:]),sequence(),strict=True)):
        n=work[group]-2
        demand(row[:4]==(group,n,i//8,mode) and row[10:13]==(0,0,1) and row[15]==n and row[7]>0
               and row[18]<=row[16]<row[19],'Invalid submission group '+str((i,row[:16],n)))
        hardware.add(row[13:15])
        wall=elapsed(row[17:])
        wall['submit']=(row[19]-row[16])*1000/row[17]
        actual=n*6
        if mode==2:
            batch=next(events,[])
            actual=sum(e.f for e in batch if e.op==2 and e.g==1)
            demand(sum(e.op==2 for e in batch)==n and sum(e.op==1 for e in batch)==2,
                   'Wrong translation density')
        demand(not hal.divergences(n*6,actual,row[4],row[5],row[8],True),'Different hardware work')
        if i%2==0:
            prior=(row[4:10],wall)
        else:
            demand(prior[0]==row[4:10],'GPU work changed between paired draws')
            if i>=32:
                observed,baseline=(wall,prior[1]) if mode==2 else (prior[1],wall)
                for key in ('submit','elapsed','prefix','total','lock'):
                    result[group][key+'_base'].append(baseline[key])
                    result[group][key+'_logged'].append(observed[key])
                    result[group][key+'_delta'].append(observed[key]-baseline[key])
    demand(not next(events,[]) and len(hardware)==1 and
           all(len(v['submit_base'])==80 for v in result),'Wrong count or driver')
    return dict(device=list(hardware.pop()),trials=672,pairs_each=80,
                groups=[dict(calls=n,ms=summary(v)) for n,v in zip(work,result)])


def validate(folder):
    demand(folder.parent==BIN and folder.resolve()==folder,'Unexpected fixture')
    for name in ('Split.addon32','translated.exe'):
        demand(sha(folder/name)==sha(BIN/name),'Unexpected binary')
    route=json.loads((folder/'route.json').read_bytes())
    graph=op.read(folder,route)
    demand(graph['frames']==graph['routes']==336 and not graph['different_target_draws'] and
           not graph['unsupported'] and not graph['flags'] and route['fixture'],'Unexpected dependency')
    meta=json.loads((folder/'graphics-ops.json').read_bytes())
    raw=op.unpack((folder/'graphics-ops.z').read_bytes(),meta['bytes'])
    events=op.frames(memoryview(raw)[:meta['closed']])
    info=review((folder/'load.bin').read_bytes(),events,levels())
    return dict(info,events=graph['events'],peak_pending=meta['peak_pending'],
                compressed=meta['compressed'],graphics_sha256=graph['sha256'])


def run():
    name='Split.addon32'
    demand(sha(BIN/name)==sha(ships.BIN/name),'Use only the qualified observer')
    folder=hal.fixture(BIN,{},struct.pack('<4I',*levels()),timed=True)
    result=validate(folder)
    freeze(folder/'metrics.json',result)
    for g in result['groups']:
        print(g['calls'],g['ms']['submit_delta'],g['ms']['elapsed_delta'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=('stage','run','review'))
    parser.add_argument('folder',nargs='?',type=Path)
    args=parser.parse_args()
    proof.verify()
    if args.action=='stage':
        preflight(96*1024**2)
        demand(BIN.resolve()==BIN,'Unexpected staging path')
        BIN.mkdir(exist_ok=True)
        binary=ships.BIN/'Split.addon32'
        if not (BIN/binary.name).exists():
            shutil.copyfile(binary,BIN/binary.name)
        demand(sha(BIN/binary.name)==sha(binary),'Staged add-on changed')
    elif args.action=='run':
        run()
    else:
        case=args.folder.resolve()
        demand(validate(case)==json.loads((case/'metrics.json').read_bytes()),'Different saved assessment')
        print('Submission test rechecked')

"""Bounded, offline-only comparison at the existing owner boundary."""
import argparse
import json
import os
from hashlib import sha256
from pathlib import Path
import re
import struct
import subprocess
from collections import Counter

import review_vertex_ships as ships
import layer_receipt
from stage_present import sha
from stage_layers import ROOT,HERE,LAB,freeze

MODES=('absent','scope','entry','target','bracket','stale','repeat','barrier','queue','replay',
       'reused','frozen','overflow','missing','absent_again','ranges')
LIMIT=1920*1080*8


ARRANGEMENTS=('twins','depth','recorded')


def arrange(payload,setting):
    """Hold X/Y and input order fixed for the depth-only control."""
    if setting not in ARRANGEMENTS or len(payload)<4:
        raise ValueError('Unknown arrangement or missing header')
    pos=4
    result=[]
    frame=offset=prior=0
    for _ in range(struct.unpack_from('<I',payload)[0]):
        if pos+20>len(payload):
            raise ValueError('Missing submitted command')
        f,owner,rev,first,count=struct.unpack_from('<5I',payload,pos)
        if f!=frame:
            prior=offset=0
        if (not f or f<frame or first!=prior or count%3 or not 0<count<=216 or
                not owner or not rev or pos+20+32*count>len(payload)):
            raise ValueError('Invalid submitted command')
        frame=f
        prior+=count
        part=bytearray(payload[pos+20:pos+20+32*count])
        pos+=20+32*count
        if owner>2:
            if setting=='recorded':
                continue
            if setting=='depth':
                for i in range(8,len(part),32):
                    z=struct.unpack_from('<f',part,i)[0]+.012*(owner-2)
                    if not 0<z<1:
                        raise ValueError('Depth control would clip')
                    struct.pack_into('<f',part,i,z)
        result.append(struct.pack('<5I',f,owner,rev,offset,count)+part)
        offset+=count
    if pos!=len(payload) or not result:
        raise ValueError('Bad payload length')
    return struct.pack('<I',len(result))+b''.join(result)


def measure(rows,counts,setting='twins',per_owner=False):
    layout=[(f,i) for f in counts for i in range(1,len(MODES)+1)]
    if not counts or [tuple(r[:2]) for r in rows]!=layout:
        raise ValueError('Missing, duplicate or displaced reference')
    methods=(*MODES[1:5],'queue','replay','frozen','ranges')
    matches=Counter(dict.fromkeys(methods,0))
    changes=Counter()
    depth_diff=0
    for r in rows:
        if len(r)!=21 or any(type(x)!=int or x<0 or x>LIMIT for x in r):
            raise ValueError('Invalid comparison')
        f,i,c,z,sc,sz,total,seen,reject,calls,other,moved,lost,source,extra,elapsed=r[:16]
        if (i==16 and not per_owner)!=(r[20]>0) or r[20]>4:
            raise ValueError('Missing or unexpected shared packet count')
        if max(r[16:20])>255 or bool(c)!=any(r[16:18]) or bool(sc)!=any(r[18:20]):
            raise ValueError('Missing or contradictory colour delta')
        if moved or lost or not source or elapsed<source+extra:
            raise ValueError('Replay changed the actual original or invalid timer')
        if (i==1 and (c or z)) or not calls or (i in (4,10,11,12,16))!=(other>0):
            raise ValueError('Native mismatch or missing render target')
        if not total or total%3 or total!=counts[f] or seen%3 or reject!=int(i in (6,13,14)):
            raise ValueError('Broken owner or rejection accounting')
        if (reject or i==7) and (sc or sz or seen):
            raise ValueError('Recovery or repeat changed')
        if i==11 and (not sc or sz or seen):
            raise ValueError('Mutable texture control failed')
        if c or z:
            changes[MODES[i-1]]+=1
        if i==1:
            depth_diff+=bool(sz)
            if not sc or seen:
                raise ValueError('No independent colour and depth difference')
        elif MODES[i-1] in methods and not (c or z or sc or sz) and seen==(0 if i in (4,10,12) else total):
            matches[MODES[i-1]]+=1
    coincident=next(iter(counts)) if setting=='twins' else None
    if depth_diff!=len(counts)-int(coincident is not None) or any(
            bool(r[5])!=(r[0]!=coincident) for r in rows if r[1]==1):
        raise ValueError('Coincident control or distinct depth check failed')
    return dict(views=len(counts),absent_changed=sum(r[1]==15 and any(r[4:6]) for r in rows),matched=dict(matches),native_changes=dict(changes),
                fallbacks_verified=sum(r[8] and not any(r[2:6]) for r in rows),samples_per_output=LIMIT,can_replace=False)


def series(rows,counts,repeats=6,setting='twins',per_owner=False):
    size=len(counts)*len(MODES)
    if not size or repeats<1 or len(rows)!=size*repeats:
        raise ValueError('Missing or surplus repeat')
    totals=Counter()
    changed=Counter()
    fallbacks=again=0
    for first in range(0,len(rows),size):
        sample=measure(rows[first:first+size],counts,setting,per_owner)
        again+=sample['absent_changed']
        totals.update(sample['matched'])
        changed.update(sample['native_changes'])
        fallbacks+=sample['fallbacks_verified']
    return dict(views=len(counts),absent_changed=again,arrangement=setting,repeats=repeats,
                matched=dict(totals),native_changes=dict(changed),shared_packets=sum(r[20] for r in rows),
                replay_raw_side=sum(r[1]==10 and not any(r[4:6]) for r in rows),
                frozen_raw_side=sum(r[1]==12 and not any(r[4:6]) for r in rows),
                fallbacks_verified=fallbacks,samples_per_output=LIMIT,can_replace=False)


def both_orders(trace,counts,repeats,setting):
    """Require two complete sweeps. Labels cannot be inferred from the result."""
    n=len(counts)*len(MODES)*repeats
    if len(trace)!=2*n or not n or any(
            len(row)!=22 or row[-1]!=i//n for i,row in enumerate(trace)):
        raise ValueError('Missing or misplaced owner-order sweep')
    report=series([r[:-1] for r in trace[:n]],counts,repeats,setting)
    report['per_owner']=series([r[:-1] for r in trace[n:]],counts,repeats,setting,True)
    return report


def verify(path):
    if path.parent!=LAB or not re.fullmatch(r'gatepair-\d{8}-\d{6}-\d{6}',path.name):
        raise ValueError('Expected private gatepair lab')
    parent=layer_receipt.verify()['offscreen']
    ref=json.loads((LAB/parent/'result.json').read_bytes())['inputs']
    files=['DDraw.dll','D3DImm.dll','dgVoodoo.conf','dxgi.dll']
    pins=json.loads((path/'inputs.json').read_text(encoding='utf-8-sig'))
    for f in files:
        if sha(path/f)!=ref[f].lower():
            raise ValueError('Modified fixture dependency')
    for f in [ROOT/'tests/paired_source_intervals.h',ROOT/'tests/paired_source_tests.cpp',
              path/'intervals.exe',ROOT/'tests/paired_gate_split.cpp',HERE/'verify_gate_pair.ps1',Path(__file__),
              ROOT/'tools/native_insertion/gate_contract.h',HERE/'review_vertex_ships.py',
              path/'GatePair.addon32',path/'gatepair.exe',path/'ReShade.before.ini']:
        if sha(f)!=pins[f.name].lower():
            raise ValueError('Stale fixture '+f.name)
    if {f.name for f in path.glob('*.addon32')}!={'GatePair.addon32'}:
        raise ValueError('Unexpected observer')
    return dict(parent=parent,pins=pins)


def review(path,run,execute=False,setting=None):
    if setting is None:
        setting='twins' if execute else json.loads((path/'result.json').read_bytes())['arrangement']
    inputs=verify(path)
    frames,_,payload,tags=ships.source(run)
    payload=arrange(payload,setting)
    counts={f:2*sum(n for frame,owner,rev,_,n in tags if frame==f and owner==2 and rev==2)
            for f in frames}
    if len(frames)!=4 or min(counts.values())<=0:
        raise ValueError('Expected four known views and the FCA ticket')
    if execute:
        if sha(path/'ReShade.ini')!=sha(path/'ReShade.before.ini'):
            raise ValueError('Trial configuration changed')
        env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
        with (path/'trace.txt').open('xb') as out,(path/'errors.txt').open('xb') as err:
            p=subprocess.run([str(path/'gatepair.exe')],input=payload,cwd=path,stdout=out,
                             stderr=err,env=env,creationflags=subprocess.CREATE_NO_WINDOW,timeout=65)
        if p.returncode:
            raise ValueError((path/'errors.txt').read_text(errors='replace')[-500:])
    trace=[list(map(int,s.split())) for s in (path/'trace.txt').read_text().splitlines()]
    data=both_orders(trace,counts,6,setting)
    rows=[r[:-1] for r in trace]
    data['per_owner']['rows']=rows[len(rows)//2:]
    rows=rows[:len(rows)//2]
    data.update(inputs=inputs,source=run.name,submitted=sha256(payload).hexdigest(),
                trace=sha(path/'trace.txt'),rows=rows)
    if execute:
        freeze(path/'result.json',data)
    if data!=json.loads((path/'result.json').read_bytes()):
        raise ValueError('Evidence changed')
    return data


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('capture',type=Path)
    p.add_argument('--run',action='store_true')
    p.add_argument('--arrangement',choices=ARRANGEMENTS)
    a=p.parse_args()
    result=review(a.path.resolve(),a.capture.resolve(),a.run,a.arrangement)
    print(json.dumps({k:v for k,v in result.items() if k not in ('inputs','rows','per_owner')}))
    print(json.dumps({'per_owner':{k:v for k,v in result['per_owner'].items() if k!='rows'}}))

"""Test loss on an isolated software device and replay mission clock controls.

Only recorder timestamps and first submitted epochs are measured. The gate
fixture models one accepted request per publication with a one-tick lead.
It cannot report an enhanced live request, a GPU completion time or FPS.
"""
import argparse
import hashlib
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path

import observation as outer
import draw_visibility as dv
from review_observation import audit
from verify_replay import (LAB,ROOT,expect,fnv,matrix,run_host,verify,preflight,
                           FRAME_BYTES,KEY,PREFIX)

OUT=LAB/'operations'
EXPECTED='visible missing identity identity stale empty visible late visible stale asset visible'.split()


def check_device(lines):
    expect(lines==['software=1 signal=1','removed=887A0005','recreated=1 signal=1'],
           'Expected verified software device removal and a working replacement queue')
    return '887A0005'


def unpack(data):
    cursor=0
    answers=[]
    for n,status in enumerate(EXPECTED,1):
        expect(len(data)-cursor>=PREFIX.size,'Truncated request')
        header=PREFIX.unpack_from(data,cursor)
        cursor+=PREFIX.size
        k=header[:-2]
        mission=1 if n<9 or n==10 else 2
        device=1 if n in (1,2,5) else 2
        start=30000000+1000000*n
        offer=10000000 if mission==1 else 39000020
        expect(k==(1,2,3,4,42,mission,device,n,n,10000000,start,offer,start+20),
               'Unexpected request ordering or first offer')
        revision,size=header[-2:]
        expect(size==(0 if n==2 else FRAME_BYTES) and len(data)-cursor>=size,
               'Wrong packet size')
        packet=data[cursor:cursor+size]
        cursor+=size
        line=f'{n} {status}'
        if size:
            expect(packet[:4]==b'SXS1' and fnv(packet[:-8])==struct.unpack_from('<Q',packet,size-8)[0],
                   'Broken recovery packet')
            pk=KEY.unpack_from(packet,16)
            closed,deadline=struct.unpack_from('<QQ',packet,88)
            origin,flags,missing,faults,width,height,count,_=struct.unpack_from('<8I',packet,112)
            allowance=500000 if pk[-1]-pk[-2]<pk[-4] else 333334
            expect(pk[7]==(1 if n in (3,5) else n) and (pk!=k)==(n in (3,5))
                   and deadline==pk[-3]+allowance and (closed>deadline)==(n==8)
                   and faults==int(n==4) and (origin,width,height)==(3,1920,1080)
                   and flags==(15 if n==6 else 7) and missing==47 and count==int(n!=6),
                   'Stale key, bad reset, unexpected pause or renewed budget')
            if status in ('visible','empty'):
                expect(pk==k and not faults and closed<=deadline,'Invalid delivery')
                vp=struct.unpack_from('<4f',packet,280)
                expect(vp==((0,30,1920,1020) if n==6 else (200,30,1720,1020)) and
                       struct.unpack_from('<f',packet,156)[0]==n,'Reused view')
                line+=f' {n} {n} {count} {matrix(packet,144)} {matrix(packet,212)} {fnv(struct.pack("<4d",*vp))}'
                if count:
                    owner,generation,asset,rev=struct.unpack_from('<4I',packet,304)
                    expect((owner,generation,asset,rev)==(mission,mission,1,mission+2*device)
                           and revision==rev and struct.unpack_from('<f',packet,340)[0]==10+n,
                           'Stale asset or pose')
                    line+=f' {owner}/{rev}/{matrix(packet,328)}'
        answers.append(line)
    expect(cursor==len(data),'Unexpected trailing requests')
    return answers


def clock_check(rows,issued,hz,starts):
    expect(issued and len(rows)==len(issued) and hz>0 and starts and starts[0]==issued[0][0],
           'Missing mission requests')
    active=prev=0
    observed=[]
    for (frame,tick,budget,duration),expected in zip(rows,issued):
        expect((frame,tick)==expected and tick>prev,'Missing or reordered gate request')
        prev=tick
        if frame in starts:
            active=tick
            observed.append(frame)
        early=tick-active<hz
        expect(budget==(50000 if early else 33333) and
               duration==((hz+19)//20 if early else (hz+29)//30),'Wrong native gate duration')
    expect(observed==starts,'Missing clock reset')
    return observed


def restart_cases(starts,drained,first_highest,next_owner,last_retired):
    """Return independent predictions for the roster and offer-only views."""
    expect(len(starts)==2 and 0<first_highest<=last_retired<0x80000000 and
           0<next_owner<0x80000000,'Inconsistent primary controls')
    roster=starts if drained and next_owner>last_retired else starts[:1]
    observed=starts if drained and next_owner>first_highest else starts[:1]
    return roster,observed


def clock(folder):
    report=audit(folder)
    display=report['display']
    expect(len(display.get('missions',[]))==2,'Need two independently observed missions')
    hz=report['outer']['hz']
    cut=display['boundary']['retired_frame']
    boundary=display['boundary']['last_epoch']
    trials={k:[] for k in ('drained','no_retirement','old_anchor','last_retired')}
    highest=0
    next_owner=None
    offered=[]
    starts=[]
    gap=0
    previous=0
    first=[m['first_offer'] for m in display['missions']]
    journal=dv.journal(outer.storage.load(folder,'outer-scenes'),
                       outer.storage.load(folder,'owner-draws'))
    for f,ids,_,_,staged,end in journal:
        if not f.frame:
            continue
        second=f.frame>cut
        if end.outcome==dv.PUBLISHED:
            expect(end.owner in staged and (end.owner>boundary)==second,'Crossed an owner epoch')
            offered.append((f.frame,end.tick))
            if end.tick in first:
                starts.append(f.frame)
            if not second:
                highest=max(highest,end.owner)
            elif next_owner is None:
                next_owner=end.owner
            for name,trial in trials.items():
                owner=end.owner
                if name in ('old_anchor','last_retired') and second:
                    owner=boundary if name=='last_retired' else highest
                trial.append((end.tick,f.frame,owner,0))
        else:
            drained=second and f.seq<display['missions'][1]['first_scene'] and not ids and not staged
            for name,trial in trials.items():
                trial.append((f.start,0,0,int(drained and name!='no_retirement')))
        if previous and f.frame<=display['missions'][1]['first_frame'] and f.frame>cut:
            gap=max(gap,f.start-previous)
        previous=f.start
    expect(len(starts)==2 and len(offered)==report['outer']['draws']['published']
           and gap>=hz,'Recording does not contain two eligible clock starts')
    results={}
    for name,trial in trials.items():
        data=str(hz)+'\n'+''.join('%d %d %d %d\n'%r for r in trial)
        z=subprocess.run([OUT/'mission-window-32.exe'],input=data,text=True,check=True,
                         capture_output=True,timeout=12)
        rows=[tuple(map(int,line.split())) for line in z.stdout.splitlines()]
        following={'old_anchor':highest,'last_retired':boundary}.get(name,next_owner)
        qualified,expected=restart_cases(starts,name!='no_retirement',highest,following,boundary)
        active=clock_check(rows,offered,hz,expected)
        results[name]=dict(starts=active,eligible_by_roster=qualified,
                           anchor=following,agrees=active==qualified,
                           startup=sum(r[2]==50000 for r in rows),
                           checked=len(rows),sha256=hashlib.sha256(z.stdout.encode()).hexdigest())
    expect(results['drained']['agrees'] and results['drained']['starts']==starts,
           'Observed replay disagrees with the full roster')
    return dict(run=folder.name,source_gap_ms=gap*1000/hz,highest_offered=highest,
                last_retired=boundary,results=results,live_gate=False)


def run(folder,packaged):
    preflight(12*1024**2)
    baseline=verify() if packaged else None
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        file=Path(tmp)/'device.bin'
        z=subprocess.run([OUT/'recovery-32.exe',file],text=True,capture_output=True,
                         check=True,timeout=15)
        reason=check_device(z.stdout.splitlines())
        raw=file.read_bytes()
        answers=unpack(raw)
    if packaged:
        run_host(raw,answers,'operations/ue-device.txt')
        expect(baseline==verify(),'Packaged reader changed during device replay')
    report=dict(device='D3D12 WARP, private process',removed=reason,packaged=packaged,
                responses=EXPECTED,packets_sha256=hashlib.sha256(raw).hexdigest(),
                clock=clock(folder),live_device_loss=False,suppression_allowed=False)
    output=OUT/(folder.name+('-recovery-packaged.json' if packaged else '-recovery-x86.json'))
    output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps(report))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('run')
    p.add_argument('--packaged',action='store_true')
    args=p.parse_args()
    expect(re.fullmatch(r'\d{8}-\d{6}-\d{6}-in-game',args.run),'Invalid capture name')
    run(ROOT/'artifacts/remix-runtime/runs'/args.run,args.packaged)

"""Replay archived two-battle pose samples and timing controls in the private reader.

The old pose feed contains admitted owners only. No original draw order, actual
frame start, GPU work, visibility proof or live deadline is attributed to it.
"""
import argparse
import hashlib
import io
import json
import re
import struct

import verify_instances as vi
from audit_missions import boundaries,intact
from verify_replay import expect,LAB,ROOT,preflight,verify


def pose_catalog(poses,cut):
    catalog=[0]*1024
    for p in poses:
        second=p['frame']>cut['retired_frame']
        expect(0<len(p['instances'])<=vi.LIMIT,'Unsupported historical pose')
        for i in p['instances']:
            owner,revision=i['owner_epoch'],i['revision']
            expect(intact(owner) and (owner>cut['last_epoch'])==second and
                   0<revision<=len(catalog) and catalog[revision-1] in (0,owner),
                   'Stale owner or aliased asset')
            catalog[revision-1]=owner
    return catalog


def matrix(m):
    return struct.pack('<16fI',*(k for row in m for k in row),0)


def append(stream,key,pose,delay,status):
    view,projection,viewport=pose['camera']
    camera=matrix(view)+matrix(projection)+struct.pack('<6f',*viewport)
    n=len(pose['instances'])
    stream.write(vi.SOURCE_HEADER.pack(*key,n,n,key[-1]+delay,camera))
    for slot,i in enumerate(pose['instances'],1):
        stream.write(vi.ROW.pack(i['owner_epoch'],i['revision'],slot,matrix(i['model'])))
    stream.write(bytes([vi.STATUS.index(status)]))


def controls(catalog,first,second):
    # Artificial 40 ms workload on each side of the one-second edge, plus
    # reset attempts after a pause and a device change. No game clock changes.
    cases=[
        (1,1,1,10000,10000,'visible'),(1,1,2,10999,10000,'visible'),
        (1,1,3,11000,10000,'late'),(1,1,4,18000,18000,'stale'),
        (1,2,5,19000,19000,'stale'),(1,2,6,20000,10000,'late'),
        (2,2,21,30000,30000,'visible'),(2,2,22,30999,30000,'visible'),
        (2,2,23,31000,30000,'late'),(1,2,24,32000,10000,'stale'),
        (2,1,25,33000,30000,'stale'),(2,2,26,34000,30000,'visible')]
    source=io.BytesIO()
    source.write(vi.CATALOG.pack(*catalog)+struct.pack('<I',len(cases)))
    for seq,(mission,device,frame,tick,anchor,status) in enumerate(cases,1):
        key=(1,2,3,4,42,mission,device,frame,seq,1000,tick,anchor,tick)
        append(source,key,first if mission==1 else second,0 if seq==len(cases) else 40,status)
    return source,cases


def replay(folder,packaged):
    info=json.loads((folder/'zoom-poses.json').read_bytes())
    result=json.loads((folder/'result.json').read_bytes())
    path=folder/'zoom-poses.bin'
    hz=result['final']['qpcFrequency']
    poses=list(vi.outer.read_poses(path))
    refs={p['frame']:p for p in poses}
    expect(hz>0 and result['normal_game_exit'] and not info['errors'] and not info['dropped']
           and len(poses)==len(refs)==info['records'] and info['bytes']==path.stat().st_size,
           'Incomplete historical roster or poses')
    cut=boundaries(refs,info,hz)
    catalog=pose_catalog(poses,cut)
    starts=[refs[n] for n in cut['first_intact_frames']]
    digest=hashlib.sha256(path.read_bytes()).digest()
    session=struct.unpack('<4I',digest[:16])
    source=io.BytesIO()
    source.write(vi.CATALOG.pack(*catalog)+struct.pack('<I',len(poses)))
    startup=[0,0]
    for p in poses:
        j=int(p['frame']>cut['retired_frame'])
        first,tick=starts[j]['offered'],p['offered']
        expect(tick>=first,'Offer before mission start')
        startup[j]+=tick-first<hz
        key=(*session,result['target_pid'],j+1,1,p['frame'],p['sequence'],hz,tick,first,tick)
        append(source,key,p,0,'visible')
    expect(min(startup)>0 and all(any(p['offered']>=s['offered']+hz and
           (p['frame']>cut['retired_frame'])==bool(j) for p in poses)
           for j,s in enumerate(starts)),'Both mission phases are required')
    sweep=vi.Sweep() if packaged else None
    _,_,_,total=vi.execute(source,set(),sweep)
    expect(total==sum(len(p['instances']) for p in poses),'Missing position')
    report=dict(run=folder.name,pose_sha256=digest.hex(),boundary=cut,frames=len(poses),
                positions=total,startup=startup,packaged=packaged,
                scope='Historical poses with synthetic scheduling. No live admission result.')
    if sweep:
        report['sweep']=sweep.finish(len(poses),total)
    trial,cases=controls(catalog,*starts)
    data,expected,_,_=vi.execute(trial,{c[2] for c in cases})
    expect(len(expected)==len(cases),'Missing timing controls')
    report['synthetic_outcomes']=[c[-1] for c in cases]
    if packaged:
        vi.run_host(bytes(data),[f'{n} {v}' for n,v in enumerate(expected,1)],
                    'turnover/'+folder.name+'-controls.txt',instances=True)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('runs',nargs='+')
    parser.add_argument('--packaged',action='store_true')
    args=parser.parse_args()
    preflight(160*1024**2)
    target=LAB/'turnover'
    target.mkdir(exist_ok=True)
    baseline=verify() if args.packaged else None
    for name in args.runs:
        expect(re.fullmatch(r'\d{8}-\d{6}-\d{6}-in-game',name),'Invalid run folder')
        report=replay(ROOT/'artifacts/remix-runtime/runs'/name,args.packaged)
        if args.packaged:
            expect(baseline==verify(),'Packaged reader changed')
        suffix='-packaged' if args.packaged else '-x86'
        (target/(name+suffix+'.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
        print({k:v for k,v in report.items() if k!='sweep'},flush=True)

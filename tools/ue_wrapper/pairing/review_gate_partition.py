"""Test draw partition sensitivity with zero-area triangles in a private fixture."""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess

import review_gate_order as audit
import review_gate_pair as gp

RING=4095
QUADS=30  # five six-index markers
COPIES=('DDraw.dll','D3DImm.dll','dgVoodoo.conf','dxgi.dll','gatepair.exe','GatePair.addon32')


def pad(payload,extra):
    """Keep the two original vertex sequences, then extend each with points."""
    if extra not in (0,3):
        raise ValueError('Expected one triangle or none')
    groups={}
    pos=4
    for _ in range(struct.unpack_from('<I',payload)[0]):
        frame,owner,rev,start,n=struct.unpack_from('<5I',payload,pos)
        pos+=20
        if not n or n%3 or n>216 or owner not in (1,2) or pos+32*n>len(payload):
            raise ValueError('Unexpected packet')
        group=groups.setdefault((frame,owner,rev),bytearray())
        group.extend(payload[pos:pos+32*n])
        pos+=32*n
    if pos!=len(payload):
        raise ValueError('Trailing bytes')
    parts=[]
    counts={}
    sizes={}
    for (frame,owner,rev),data in groups.items():
        # Full and alternate both use a multiple of the observed 4095 indices.
        # Adding one degenerate triangle to each FCA pass breaks that alignment.
        target=RING-QUADS//2 if owner==1 else 3*RING+extra
        size=len(data)//32
        if size>target or size%3:
            raise ValueError('Unexpected owner size')
        data.extend(data[:32]*(target-size))
        start=sizes.setdefault(frame,0)
        for i in range(0,target,216):
            n=min(216,target-i)
            parts.append(struct.pack('<5I',frame,owner,rev,start+i,n)+data[32*i:32*(i+n)])
        sizes[frame]+=target
        if owner==2:
            counts[frame]=2*target
    pairs=[(2*n+QUADS,2*n+QUADS-counts[f]) for f,n in sizes.items()]
    if not pairs or any(x!=8*RING+2*extra or y!=2*RING for x,y in pairs):
        raise ValueError('Not a two-owner input')
    return struct.pack('<I',len(parts))+b''.join(parts),counts,pairs


def run(folder,base,parent,capture,execute=False):
    if folder.parent!=gp.LAB or not re.fullmatch(r'partition-[0-9]{8}-[0-9]{6}-[0-9]{6}',folder.name):
        raise ValueError('Expected isolated partition lab')
    if not parent.name.startswith('gateorder-'):
        raise ValueError('No order witness')
    audit.review(parent,base,capture)
    _,_,raw,_=gp.ships.source(capture)
    payload=gp.arrange(raw,'recorded')
    files=(*COPIES,'Order.addon32')
    if execute:
        folder.mkdir()
        for name in files:
            shutil.copyfile(parent/name,folder/name)
    if any(gp.sha(folder/name)!=gp.sha(parent/name) for name in files) or {
            f.name for f in folder.glob('*.addon32')}!={'Order.addon32','GatePair.addon32'}:
        raise ValueError('Unverified copy')
    report={'parent':parent.name,'base':base.name,'script':gp.sha(Path(__file__)),
            'inputs':{f:gp.sha(folder/f) for f in files}}
    for key,extra in [('aligned',0),('shifted',3)]:
        data,counts,pairs=pad(payload,extra)
        trace=folder/(key+'.trace')
        ordered=folder/(key+'.cuts')
        if execute:
            shutil.copyfile(base/'ReShade.before.ini',folder/'ReShade.ini')
            env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
            env['SFC_OFFLINE_GATE_ORDER']='1'
            with trace.open('xb') as out,(folder/(key+'.txt')).open('xb') as err:
                p=subprocess.run([str(folder/'gatepair.exe')],input=data,cwd=folder,
                                 env=env,stdout=out,stderr=err,
                                 creationflags=subprocess.CREATE_NO_WINDOW,timeout=75)
            if p.returncode:
                raise ValueError('Partition test failed '+key)
            (folder/'ordered.txt').rename(ordered)
        rows=audit.read_rows(trace)
        result=gp.both_orders(rows,counts,6,'recorded')
        cuts=audit.read_rows(ordered)
        compare=audit.compare(cuts,pairs*12)
        report[key]=dict(trace=gp.sha(trace),submitted=gp.sha256(data).hexdigest(),
                         order=gp.sha(ordered),result=result,vertices=compare)
        for sweep in (0,1):
            for mode,part in [(7,2),(16,4),(16,5)]:
                images=[r for r in rows if r[1]==mode and r[-1]==sweep]
                markers=[r for r in cuts if r[1]==part and (r[0]-1)//24==sweep]
                i=4 if part==5 else 2
                if len(images)!=24 or len(markers)!=24:
                    raise ValueError('Truncated comparison')
                print(key,sweep,part,'partition matches',sum(r[4] for r in markers),
                      'image matches',sum(not any(r[i:i+2]) for r in images),
                      'worst samples',max(r[i] for r in images),flush=True)
    if execute:
        gp.freeze(folder/'result.json',report)
    if json.loads((folder/'result.json').read_bytes())!=report:
        raise ValueError('Stale partition report')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('base','parent','capture'):
        p.add_argument(arg,type=Path)
    action=p.add_mutually_exclusive_group(required=True)
    action.add_argument('--run',action='store_true')
    action.add_argument('--review',type=Path)
    a=p.parse_args()
    if a.run:
        import sys
        sys.path.insert(0,str(gp.ROOT/'tools/remix_runtime'))
        from evidence_budget import require_artifact_space
        require_artifact_space(gp.ROOT/'artifacts',32*1024*1024)
        dest=gp.LAB/('partition-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
    else:
        dest=a.review.resolve()
    print(dest,flush=True)
    run(dest,a.base.resolve(),a.parent.resolve(),a.capture.resolve(),a.run)

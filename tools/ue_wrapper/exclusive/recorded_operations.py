"""Full resolution Device3 trial with witnessed poses. No live suppression."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

import observation as outer
import hardware_operations as hal
from operation_trace import Survey,read,demand,unpack,frames,OPS
from stage_operations import BUILD,ROOT,preflight,sha,layer_receipt,stage_present,freeze
from review_observation import audit
from review_vertex_ships import expand

BIN=BUILD.parent/'ships'
MODES=('full','plain','selective','stale','after')
OBSERVED=(0,1,2,4,9)
MAGIC=b'SFCBSHP1'
VIEW=struct.Struct('<7I')
RECORD=struct.Struct('<12I6Q14I')
PINNED='20270101-062330-635729-in-game'
RUN=ROOT/'artifacts/remix-runtime/runs'/PINNED


def selection(batch,cut,retired):
    demand(all(0<row[0] and len(row[1])==len(set(row[1])) and
               all(0<i<0x80000000 and (i<=retired)==(row[0]<=cut) for i in row[1]) for row in batch)
           and all(a[0]<b[0] for a,b in zip(batch,batch[1:])),'Invalid intact pose or retirement')
    selected=[]
    for prior in (True,False):
        group=[x for x in batch if (x[0]<=cut)==prior]
        demand(len(group)>=4 and len(group[0][1])==1 and len(group[-1][1])==2,'Need two separate intervals')
        second=next(i for i,x in enumerate(group) if len(x[1])==2)
        middle=max(len(group)//2,second+1)
        demand(middle<len(group)-1 and len(group[middle][1])==2 and
               all(set(group[i][1])==set(group[second][1]) for i in (middle,-1)),
               'No distinct mid-battle and terminal views')
        selected.extend(group[i] for i in (0,second,middle,-1))
    return selected


def serialize(vertices):
    demand(0<len(vertices)<=131072 and len(vertices)%3==0,'Bad triangle list')
    for v in vertices:
        demand(len(v)==32,'Wrong vertex size')
        x,y,z,rhw,_,_,u,w=struct.unpack('<4fII2f',v)
        demand(all(math.isfinite(t) for t in (x,y,z,rhw,u,w)) and 0<=x<=1920 and
               0<=y<=1080 and 0<=z<=1 and rhw>0,'Invalid projected vertex')
    return b''.join(vertices)


def recorded():
    report=audit(RUN)
    b=report['display']['boundary']
    poses={p['frame']:p for p in outer.read_poses(RUN/'zoom-poses.bin')}
    demand(sha(RUN/'zoom-poses.bin')==report['display']['hashes']['zoom-poses.bin'],'Pose identity changed')
    batch=[(fr,[v['owner_epoch'] for v in p['instances']]) for fr,p in poses.items()]
    picked=selection(batch,b['retired_frame'],b['last_epoch'])
    data=bytearray(MAGIC)
    views=[]
    for fr,ids in picked:
        mission=1+int(fr>b['retired_frame'])
        pose=poses[fr]
        x,y,w,h=pose['camera'][2][:4]
        demand(all(float(i).is_integer() for i in (x,y,w,h)) and 0<=x<x+w<=1920 and
               0<=y<y+h<=1080,'Unexpected recorded bounds')
        data.extend(VIEW.pack(fr,mission,len(ids),int(x),int(y),int(w),int(h)))
        items=[]
        for ship in pose['instances']:
            a,r=ship['owner_epoch'],ship['revision']
            part=expand(RUN,pose,ship,report['outer']['thread'])
            data.extend(struct.pack('<3I',a,r,len(part)))
            data.extend(serialize(part))
            items.append(dict(owner=a,revision=r,vertices=len(part)))
        views.append(dict(frame=fr,mission=mission,owners=items))
    return bytes(data),views


def compare(mode,prior,after):
    for a,b,c,d in (prior,after):
        if mode=='full':
            ok=not any((a,b,c,d))
        elif mode in ('plain','selective'):
            ok=a>0 and b>0 and c==d==0
        else:
            ok=mode in ('stale','after') and a==b==0 and c>0 and d>0
        demand(ok,'Colour or depth divergence for '+mode+' '+str((a,b,c,d)))


def includes():
    original=hal.includes()
    original['hal_setup.inc']=original['hal_setup.inc'].replace('64,48','1920,1080').replace('=64;','=1920;').replace('=48;','=1080;')
    # Reuse only the unmodified texture allocation, shader and exact eight-sample
    # comparison. Leave the original private logging and dual submission out.
    src=(ROOT/'tests/paired_gate_split.cpp').read_text(encoding='utf8')
    code=src[src.index('using Image='):src.index('    void observe(ID3D11DeviceContext*')]
    start=code.index('                if(!peak||')
    code=code[:start]+code[code.index('\n            }',start):]
    original['hal_diff.inc']=code.replace('U shown=0;','(void)peak;')+'};\n'
    return original


def stage():
    layer_receipt.verify()
    demand(BIN.resolve()==BIN,'Unexpected recorded fixture directory')
    BIN.mkdir(exist_ok=True,parents=True)
    for name,data in includes().items():
        (BIN/name).write_text(data,encoding='utf8')


def review(folder,source,views):
    route=json.loads((folder/'route.json').read_bytes())
    callbacks=read(folder,route)
    meta=json.loads((folder/'graphics-ops.json').read_bytes())
    native=list(frames(unpack((folder/'graphics-ops.z').read_bytes(),meta['bytes'])[:meta['closed']]))
    demand(route['fixture'] and callbacks['routes']==len(native)==route['paired_route']==40 and
           not callbacks['to_display'] and not callbacks['unsupported'] and not callbacks['flags']
           and not callbacks['different_target_draws'] and not callbacks['no_depth_draws']
           and not callbacks['extra_written_dependencies'],'Unknown recorded HAL route')
    proof=(folder/'proof.bin').read_bytes()
    demand(len(proof)==8+len(native)*RECORD.size and proof[:8]==MAGIC and
           (folder/'ships.bin').read_bytes()==source,'Changed inputs or incomplete hardware evidence')
    output=[]
    expected={}
    totals={name:Counter() for name in MODES}
    for i,commands in enumerate(native):
        group,role=divmod(i,len(MODES))
        v=views[group]
        name=MODES[role]
        r=RECORD.unpack_from(proof,8+i*RECORD.size)
        frame,mission,mode,epoch,visited,traversal,calls,indices,omitted,mixed,admitted,edited=r[:12]
        demand((frame,mission,mode,epoch)==(v['frame'],v['mission'],OBSERVED[role],i+1),
               'Frame or role does not match capture')
        count=24+sum(s['vertices'] for s in v['owners'])
        lists=3+sum((s['vertices']+215)//216 for s in v['owners'])
        if not role:
            expected=dict(traversal=traversal)
        if name!='plain':
            demand(visited==lists and traversal==expected['traversal'],'Incomplete CPU traversal')
        filtered=name=='selective'
        remaining=name in ('plain','selective')
        demand(admitted==int(filtered) and mixed==int(filtered) and edited==4760 and
               calls==(3 if remaining else lists) and indices==(18 if remaining else count)
               and omitted==(count-18 if filtered else 0),'Range mismatch '+name)
        vertices,prims,vs,ps,clip_in,clip_out,copies,leaks,witnesses,feature,vendor,driver=r[12:24]
        demand(not copies and not leaks and witnesses==1 and vendor!=0x1414 and vendor and
               feature>=0xa100 and vs and ps,'Hardware counters missing')
        draws=[e for e in commands if OPS[e.op]=='indexed']
        demand(driver==len(draws) and all(e.g==1 and e.a and e.b and e.f%3==0 for e in draws),
               'Unverified draw at '+str(i))
        issues=hal.divergences(indices,sum(e.f for e in draws),vertices,prims,clip_in,True)
        demand(not issues,'Unreconciled geometry '+str((i,issues,indices,vertices,prims)))
        compare(name,r[24:28],r[28:32])
        totals[name].update(source_indices=indices,hardware_primitives=prims,pixel_calls=ps,
                            submitted=driver,omitted=omitted)
        output.append(dict(frame=frame,role=name,indexed=driver,source_indices=indices,omitted=omitted,
                           pipeline=[vertices,prims,vs,ps,clip_in,clip_out],difference=list(r[24:])))
    return dict(values=output,totals=totals,models=views,verified=8,restored=8,refused=8,
                controls=40,matched_color_depth_samples=8*1920*1080*8*2,callbacks=callbacks,
                source=PINNED,projected_sha256=hashlib.sha256(source).hexdigest(),
                proof_sha256=hashlib.sha256(proof).hexdigest(),suppression_allowed=False,
                scope='Recorded prepared positions, geometry and camera. Synthetic colour, shield and UI. No native game calls.')


def run():
    source,views=recorded()
    folder=hal.fixture(BIN,includes(),source)
    result=review(folder,source,views)
    freeze(folder/'result.json',result)
    print(json.dumps(result['totals']))
    return folder


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['source','run'])
    args=p.parse_args()
    if args.action=='source':
        stage()
    else:
        run()

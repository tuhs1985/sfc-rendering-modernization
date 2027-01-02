"""Offline Device3 reconstruction from local poses. Not a native flush capture."""
import argparse
from hashlib import sha256
from itertools import accumulate
import json
import os
from pathlib import Path
import struct
import subprocess

import numpy as np

import review_ink
import review_ship_spans as spans
from review_vertices import HEADER,VERTEX,compare,verify_fixture,lab,sha


def match(draws,segments):
    expected=[v for part in segments for v in part]
    compare(draws,expected)
    boundaries=set(accumulate(map(len,segments)))
    cuts=set(accumulate(map(len,draws)))
    return dict(indices=len(expected),calls=len(draws),segments=len(segments),
        joined_boundaries=len(boundaries-cuts),split_spans=len(cuts-boundaries),
        repeated_spans=len(segments)-len({tuple(group) for group in segments}),
        ownership_proven=False,can_replace=False)


def route(draws,expected,receipts):
    """Intersect accepted source ranges with independently bounded destination calls."""
    if not expected or len(receipts)!=len(expected):
        raise ValueError('Missing or extra accepted submission')
    call=used=offset=prior=0
    intervals=[]
    for i,receipt in enumerate(receipts):
        frame,owner,revision,first,count,end=receipt
        if (tuple(receipt[:5])!=expected[i] or min(frame,owner,revision,count)<=0 or
                first!=offset or count%3 or frame<prior):
            raise ValueError('Bad source identity, frame or index span')
        prior=frame
        offset+=count
        while count:
            if call>=len(draws) or not draws[call] or len(draws[call])%3:
                raise ValueError('Missing or fractional indexed triangle')
            take=min(count,len(draws[call])-used)
            intervals.append((call,used,take,frame,owner,revision))
            used+=take
            count-=take
            if used==len(draws[call]):
                used=0
                call+=1
        if i+1==len(expected) or frame!=expected[i+1][0]:
            if not end or used or end!=call:
                raise ValueError('No complete matching translated frame')
            offset=0
        elif end:
            raise ValueError('Premature translated frame')
    if call!=len(draws):
        raise ValueError('Unaccounted translated tail')
    return intervals


def expand(root,pose,inst,thread):
    v,p,(x,y,w,h,*_)=pose['camera']
    source=root/'gate'/f"LIVE-SCENE-001-asset-{inst['revision']}.bin"
    raw=source.read_bytes()
    mesh=spans.decode_mesh(raw,source.with_suffix('.json').read_bytes())
    spans.check_source(mesh,inst['owner_epoch'],thread,pose['frame'])
    vm=np.asarray(v)@inst['model']
    eye=np.linalg.solve(vm,[0.,0.,0.,1.])[:3]
    anchors,normals,layers=spans.geometry(mesh,raw)
    visible=np.einsum('ij,ij->i',normals,eye-anchors)>0
    points=np.asarray(mesh['points'])
    clip=np.column_stack((points,np.ones(len(points))))@(p@vm).T
    if np.any(clip[:,3]<=0) or not np.isfinite(clip).all():
        raise ValueError('Requires unclipped perspective')
    predicted=spans.predict((anchors,normals,layers),vm)
    indices=[c[0] for c in mesh['corners']]
    # Synthetic colour and specular, actual UVs. No file or runtime texture lookup.
    scaled=clip[:,:3]/clip[:,3,None]
    if np.any(np.abs(scaled)>1):
        raise ValueError('Requires wholly on-screen meshes')
    result=[]
    for j in np.flatnonzero(np.repeat(visible,3)):
        idx=indices[j]
        a,b,z=scaled[idx]
        result.append(VERTEX.pack(x+(1+a)*w/2,y+(1-b)*h/2,z,1/clip[idx,3],
                                  0xffc82020,0x00112233,*mesh['corners'][j][2]))
    if not result or len(result)!=predicted.count:
        raise ValueError('Face selection changed')
    return result


def source(root):
    result=review_ink.review(root,segments=True)
    thread=json.loads((root/'layer-route.json').read_bytes())['thread']
    poses={p['frame']:p for p in spans.review_layers.read_poses(root/'zoom-poses.bin')}
    if sha(root/'zoom-poses.bin')!=result['hashes']['zoom-poses.bin']:
        raise ValueError('Changed camera stream')
    frames=[run['first_frame'] for window in result['segments'] for run in window['mirror']['located_runs']]
    if len(frames)!=4:
        raise ValueError('Requires the four-view recording')
    labeled=[]
    for i,frame in enumerate(frames):
        pose=poses[frame]
        owners=pose['instances']
        if len(owners)!=2:
            raise ValueError('Requires two posed owners')
        pair=[(frame,m['owner_epoch'],m['revision'],expand(root,pose,m,thread)) for m in owners]
        if i==0:
            _,_,revision,hull=max(pair,key=lambda part:len(part[-1]))
            shifted=[struct.pack('<f',struct.unpack_from('<f',vertex)[0]+8)+vertex[4:] for vertex in hull]
            # Equal-count twins with different coordinates, then an exactly
            # coincident pair, indistinguishable without producer-side tags.
            first_fake=1+max(m['owner_epoch'] for m in owners)
            labeled.extend((frame,first_fake+j,revision,part)
                           for j,part in enumerate((hull,shifted,shifted)))
        labeled.extend(reversed(pair) if i%2 else pair)
    segments=[s for *_,s in labeled]
    if sum(map(len,segments))>131072:
        raise ValueError('Too many fixture vertices')
    chunks=[]
    tags=[]
    for frame,owner,revision,part in labeled:
        if not tags or tags[-1][0]!=frame:
            offset=0
        for i in range(0,len(part),216):
            chunk=part[i:i+216]
            tags.append((frame,owner,revision,offset,len(chunk)))
            chunks.append(struct.pack('<5I',*tags[-1])+b''.join(chunk))
            offset+=len(chunk)
    payload=struct.pack('<I',len(chunks))+b''.join(chunks)
    return frames,segments,payload,tags


def collect(folder,payload):
    parent,inputs=verify_fixture(folder,ships=True)
    env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
    env['SFC_VERTEX_LAB']='1'
    with (folder/'trace.txt').open('xb') as out,(folder/'error.txt').open('xb') as err:
        run=subprocess.run([str(folder/'ships.exe')],input=payload,stdout=out,stderr=err,cwd=folder,
                           env=env,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
    if run.returncode:
        raise ValueError((folder/'error.txt').read_text(errors='replace')[-500:])
    lab.freeze(folder/'source.json',dict(parent=parent,inputs=inputs,submitted=sha256(payload).hexdigest(),
                                        vertices=sha(folder/'vertices.bin'),receipts=sha(folder/'submitted.bin'),
                                        can_replace=False))


def review(folder,root,run=False):
    frames,segments,payload,tags=source(root)
    if run:
        collect(folder,payload)
    info=json.loads((folder/'source.json').read_bytes())
    if info['submitted']!=sha256(payload).hexdigest() or info['vertices']!=sha(folder/'vertices.bin'):
        raise ValueError('Geometry stream changed')
    draws=[]
    with (folder/'vertices.bin').open('rb') as stream:
        while raw:=stream.read(HEADER.size):
            index,count,stride,width,*_=HEADER.unpack(raw)
            if (index!=len(draws)+1 or not 0<count<=32768 or count%3 or
                    stride!=VERTEX.size or width not in (2,4)):
                raise ValueError('Unexpected draw layout')
            draws.append([stream.read(stride) for _ in range(count)])
    if info['receipts']!=sha(folder/'submitted.bin'):
        raise ValueError('Changed submission records')
    records=list(struct.iter_unpack('<6I',(folder/'submitted.bin').read_bytes()))
    proof=match(draws,segments)
    intervals=route(draws,tags,records)
    proof['tagged_ranges']=len(intervals)
    proof['mixed_calls']=sum(len({s[4] for s in intervals if s[0]==i})>1 for i in range(len(draws)))
    if not proof['mixed_calls']:
        raise ValueError('Missing mixed-owner draw')
    # Keep the expanded vertex stream identical. Swap the assigned IDs of the
    # coincident pair only in the accepted-submission tape, not the source plan.
    left=tags[0][1]+1
    bad=[(f,left+(1-(k-left)) if f==frames[0] and k in (left,left+1) else k,*rest)
         for f,k,*rest in records]
    try:
        route(draws,tags,bad)
    except ValueError:
        proof['changed_receipt_rejected']=True
    else:
        raise ValueError('Changed source labels escaped detection')
    if not proof['joined_boundaries'] or not proof['split_spans']:
        raise ValueError('Test did not exercise both joining and splitting')
    try:
        match(draws,[segments[1],segments[0],*segments[2:]])
    except ValueError:
        proof['offset_swap_detected']=True
    else:
        raise ValueError('Equal-count displaced twin did not fail')
    match(draws,[segments[0],segments[2],segments[1],*segments[3:]])
    return dict(proof,frames=frames,same_position_swap_detected=False,
                submissions=struct.unpack_from('<I',payload)[0],stream=info['vertices'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('capture',type=Path)
    parser.add_argument('--run',action='store_true')
    args=parser.parse_args()
    print(json.dumps(review(args.folder.resolve(),args.capture.resolve(),args.run)))

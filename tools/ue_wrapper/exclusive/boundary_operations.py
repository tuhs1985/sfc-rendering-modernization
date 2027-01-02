"""Offline only. Can a translated draw range locate the HUD inside a mixed list?

Preserve the qualified game observer and all earlier tests. Change only the
order of the six icon indices inside one source packet per projected view.
Independently expand indexed payloads through the existing slow vertex reader.
"""
import argparse
import json
import re
import shutil
import struct

import recorded_operations as ships
import review_vertices as vertices
import operation_trace as op
import verify_operations as proof
from operation_trace import demand
from stage_operations import ROOT, preflight, sha, freeze

LAB=ships.BIN.parent/'boundaries'
TESTS=ROOT/'tests'
ORIGINAL=LAB/'original'
SWAPPED=LAB/'swapped'


def insert(owners,front,flipped):
    counts=[item['vertices'] for item in owners]
    demand(counts and all(v>0 and v%3==0 for v in counts),'Unknown mesh extent')
    width=min(counts[0],216) if front else (counts[-1]-1)%216+1
    return (0 if front else sum(counts)-width)+(width if front==flipped else 0)


def spans(parts,calls):
    """Slice accepted runs at actual translated boundaries, ignoring buffer wrap."""
    demand(parts and calls and all(type(n) is int and n>0 and n%3==0 for n in
           [*(n for _,n in parts),*calls]) and sum(n for _,n in parts)==sum(calls),
           'Missing or fractional component')
    pos=rem=0
    result=[]
    for call in calls:
        names=[]
        while call:
            name,n=parts[pos]
            names.append(name)
            taken=min(n-rem,call)
            rem+=taken
            call-=taken
            if rem==n:
                pos+=1
                rem=0
        result.append(tuple(names))
    return result


def expanded(blob):
    at=n=0
    h=vertices.HEADER
    demand(0<len(blob)<=5*1024**2,'Unknown expansion length')
    while at<len(blob):
        demand(len(blob)-at>=h.size,'Missing vertex header')
        ordinal,count,stride,width,vo,io,start,base,least=h.unpack_from(blob,at)
        at+=h.size
        n+=1
        end=at+count*stride
        demand(ordinal==n and 0<count<=32768 and count%3==0 and stride==32 and width in (2,4)
               and vo%4==io%width==0 and least+base>=0 and end<=len(blob),
               'Wrong vertex reader boundary')
        yield count,start,base,blob[at:end]
        at=end


def verify_cut(body,hull,icon,at):
    start=at*32
    demand(0<=start<=len(hull) and start%96==0 and len(icon)==192 and
           body[start:start+len(icon)]==icon and body[:start]+body[start+len(icon):]==hull,
           'Submission count matched, vertex ownership did not')
    return body[:start]+body[start+len(icon):]


def generate():
    """Use the existing offline callback without its registration or any game hook."""
    src=(TESTS/'paired_vertex_probe.cpp').read_text(encoding='utf8')
    oracle=src[src.index('using Microsoft::WRL::ComPtr;'):src.index('bool indexed(')]
    oracle=oracle.replace('bool failed=false;','')
    base=(TESTS/'exclusive_hal_observer.cpp').read_text(encoding='utf8')
    hook='if(gpu.active&&!probe.monitor)gpu.watch();'
    demand(base.count(hook)==1 and base.count('namespace {')==1,'Hardware observer changed')
    block="""
        if(gpu.active&&!probe.monitor){
            gpu.watch();
            if((gpu.mode==Full || gpu.mode==Plain || gpu.mode==Selective) &&
               !witness::capture(gpu.ctx.Get(),n,start,base))throw 1;
        }"""
    observed=base.replace('namespace {','#define SFC_SHIP_VERTEX_LAB\nnamespace witness {\n'+oracle+'\n}\nnamespace {')
    observed=observed.replace(hook,block)
    app=(TESTS/'exclusive_recorded.cpp').read_text(encoding='utf8')
    first=app.index('        if(j%2){')
    last=app.index('        whole(world,quad(660',first)
    change="""        // Exchange order only within the original mixed packet.
        if(j%2) append(world.front(),icon.data(),6,input.frame,Interface);
        else {
            Packet& mixed=world.back();
            auto old=mixed.vertices;
            mixed={};
            append(mixed,icon.data(),6,input.frame,Interface);
            append(mixed,old.data(),U(old.size()),input.frame,World);
        }
"""
    return {'observer.cpp':observed,'twin.cpp':app[:first]+change+app[last:]}


def stage():
    proof.verify()
    preflight(128*1024**2)
    for folder in (LAB,ORIGINAL,SWAPPED):
        demand(folder.resolve()==folder,'Wrong stage')
        folder.mkdir(exist_ok=True)
    for name,content in generate().items():
        f=LAB/name
        demand(f.resolve()==f,'Wrong generated input')
        if not f.exists():
            f.write_text(content,encoding='utf8')
        demand(f.read_text(encoding='utf8')==content,'Retain prior build and use a fresh location')
    src=ships.BIN/'translated.exe'
    if not (ORIGINAL/src.name).exists():
        shutil.copyfile(src,ORIGINAL/src.name)
    demand(sha(ORIGINAL/src.name)==sha(src),'Changed control')


def check():
    current=proof.verify()
    demand(sha(ORIGINAL/'translated.exe')==sha(ships.BIN/'translated.exe')!=sha(SWAPPED/'translated.exe')
           and sha(ORIGINAL/'Split.addon32')==sha(SWAPPED/'Split.addon32')!=sha(ships.BIN/'Split.addon32')
           and all((LAB/k).read_text(encoding='utf8')==v for k,v in generate().items()),
           'Not an isolated comparison')
    return current['receipt']


def payloads(raw,models):
    at=8
    for m in models:
        view=ships.VIEW.unpack_from(raw,at)
        at+=ships.VIEW.size
        demand(view[:3]==(m['frame'],m['mission'],len(m['owners'])),'Unexpected view')
        hull=[]
        for owner in m['owners']:
            key=struct.unpack_from('<3I',raw,at)
            demand(key==(owner['owner'],owner['revision'],owner['vertices']),'Wrong owner')
            start=at+12
            at=start+32*key[2]
            hull.append(raw[start:at])
        yield b''.join(hull)
    demand(at==len(raw),'Trailing projection')


def tail():
    return [b''.join(vertices.quad(*args)) for args in [
        (660,580,820,23,.04,0x7072c0ff),(245,70,53,61,.03,0xff172a47),(247,109,40,14,.01,0x90d4b011)]]


def cases(folder,source,views,*,accepted=False):
    directory=LAB.parent/'accepted' if accepted else LAB
    demand(folder.parent in (directory/ORIGINAL.name,directory/SWAPPED.name) and folder.resolve()==folder and
           re.fullmatch(r'test-[a-z_0-9]{8}',folder.name),'Not a private fixture')
    parent=ships.BIN/proof.identity(json.loads(proof.CURRENT.read_bytes()))['names'][2]
    for name in ('Split.addon32','translated.exe','DDraw.dll','D3DImm.dll','dgVoodoo.conf','dxgi.dll'):
        expected=folder.parent if name in ('Split.addon32','translated.exe') else parent
        demand(sha(folder/name)==sha(expected/name),'Different comparison input')
    report=ships.review(folder,source,views)
    meta=json.loads((folder/'graphics-ops.json').read_bytes())
    data=op.unpack((folder/'graphics-ops.z').read_bytes(),meta['bytes'])
    observed=iter(expanded((folder/'vertices.bin').read_bytes()))
    frames=list(op.frames(memoryview(data)[:meta['closed']]))
    flipped=folder.parent.name==SWAPPED.name
    allrows=[]
    for j,hull in enumerate(payloads(source,views)):
        front=bool(j%2)
        owners=views[j]['owners']
        icon=b''.join(vertices.quad(940+j*4,519,97,68,.01,0xff20d881))
        at=insert(owners,front,flipped)
        t=tail()
        labels=[('hull',at),('icon',6),('hull',len(hull)//32-at),
                ('shield',6),('control',6),('bar',6)]
        for role in range(3):
            frame=frames[5*j+role]
            counts=[]
            body=bytearray()
            for i,event in enumerate(frame):
                if event.op!=2:
                    continue
                count,start,base,chunk=next(observed,(0,0,0,b''))
                demand(i and frame[i-1].op==29 and event.f==count and event.g==1 and
                       frame[i-1][3:6]==(start,base&0xffffffff,0),'Independent range disagreement')
                counts.append(count)
                body.extend(chunk)
            if role==0:
                demand(body[-576:]==b''.join(t),'Shield or control lost')
                body=body[:-576]
                verify_cut(body,hull,icon,at)
                opposite=insert(owners,front,not flipped)
                try:
                    verify_cut(body,hull,icon,opposite)
                except ValueError:
                    pass
                else:
                    raise ValueError('Order swap not detectable')
                cuts=spans([(a,b) for a,b in labels if b],counts)
                mixed=[i for i,s in enumerate(cuts) if 'hull' in s and 'icon' in s]
            else:
                demand(body==icon+t[1]+t[2],'UI changed after separation')
            allrows.append(dict(view=views[j]['frame'],role=ships.MODES[role],indices=sum(counts),
                         starts=at if role==0 else 0,draws=counts,mixed=mixed if role==0 else []))
    demand(next(observed,None) is None,'Extra oracle row')
    return frames,allrows,report


def compare(a,b):
    pin=check()
    raw,views=ships.recorded()
    demand(a.parent==ORIGINAL and b.parent==SWAPPED,'Fixture pair reversed')
    x,base,r=cases(a,raw,views)
    y,flip,s=cases(b,raw,views)
    full=[]
    exact=0
    for i,(one,two) in enumerate(zip(x,y,strict=True)):
        exact+=[e[1:] for e in one]==[e[1:] for e in two]
        if i%5:
            continue
        j=i//5
        key=3*j
        def draws(stream):
            return [e[2:] for e in stream if op.OPS[e.op] in ('range','draw','indexed','ps','viewport')]
        left,right=base[key],flip[key]
        full.append(dict(frame=left['view'],same_payloads=draws(one)==draws(two),
                         same_calls=left['draws']==right['draws'],starts=[left['starts'],right['starts']],
                         mixed=[left['mixed'],right['mixed']],counts=left['draws']))
    demand(check()==pin and all(v['starts'][0]!=v['starts'][1] for v in full),'Changing input')
    return dict(receipt=pin,comparisons=full,total_payload_matches=int(exact),
                same_draw_descriptors=sum(row['same_payloads'] for row in full),
                mixed_views=sum(bool(row['mixed'][0] and row['mixed'][1]) for row in full),
                compared_indices=sum(x['indices'] for x in base+flip),incorrect_cuts_rejected=16,
                matched_samples=r['matched_color_depth_samples']+s['matched_color_depth_samples'],
                source=ships.PINNED,full_trace_frames=len(x),order_swapped_within_one_packet=True,
                files={path.relative_to(LAB).as_posix():sha(path) for folder in (a,b)
                       for path in folder.iterdir() if path.is_file() and path.suffix!='.json'},
                conclusion='Counts and time are not authoritative. Bytes inspected only in this offline application.',
                suppression_allowed=False)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['stage','run','review'])
    p.add_argument('cases',nargs='*')
    args=p.parse_args()
    if args.action=='stage':
        stage()
    else:
        if args.action=='run':
            check()
            raw,_=ships.recorded()
            a,b=[ships.hal.fixture(folder,{},raw) for folder in (ORIGINAL,SWAPPED)]
        else:
            demand(len(args.cases)==2 and all(re.fullmatch('test-[a-z_0-9]{8}',n)
                   for n in args.cases),'Need two comparison runs')
            a,b=ORIGINAL/args.cases[0],SWAPPED/args.cases[1]
        result=compare(a,b)
        output=LAB/(a.name+'-'+b.name+'.json')
        if not output.exists():
            freeze(output,result)
        demand(json.loads(output.read_bytes())==result,'Report changed')
        print(output.name,result['same_draw_descriptors'],result['mixed_views'],
              result['total_payload_matches'],result['compared_indices'])

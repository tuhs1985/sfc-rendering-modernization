"""Matched source diagnostics. Synthetic 1080p GPU work only, never SFC."""
import argparse
import hashlib
import json
import random
import source_delta as delta
import re
import struct
import subprocess
import uuid
import zlib

import operation_load as load
import stage_source_hal as lab
from stage_source_hal import hal,op,demand,once,sha,freeze
from source_records import ROW,packet,START,ENTER,SELECT,SELECTED,EXIT,REQUEST,PIECE,RETURN,END,SURFACE

BUILD=lab.BUILD.parent/'load'
OFFSET=65536
LIMIT=1<<23
MAX=LIMIT*ROW.size
PACKED=32*1024**2
HEADER=struct.Struct('<14IQ')


class Source(op.outer.Channel):
    version=70
    size=OFFSET+MAX
    name_pattern=re.compile(r'Local\\SFCSource_[a-f0-9]{32}\Z')

    def __init__(self):
        super().__init__('Local\\SFCSource_'+uuid.uuid4().hex,create=True)

    def key(self):
        return self.read(16,16)

    def header(self):
        demand(not self.validate(),'Modified header')
        return HEADER.unpack(self.read(0,HEADER.size))[8:]

    def sealed(self,pid,thread,hz):
        p,t,n,lost,wrong,end,freq=self.header()
        demand(p==pid>0 and t==thread>0 and freq==hz>0 and 0<n<=LIMIT and
               not lost and not wrong and end==1,'Lost rows or unbound emitter')
        return self.read(OFFSET,n*ROW.size)


def sources(compact=False):
    app=(lab.ROOT/'tests/exclusive_load.cpp').read_text('utf8')
    app=once(app,'#include "hal_helpers.inc"',
             '#include "hal_helpers.inc"\n#include "exclusive_source_load.h"')
    app=once(app,'    if(argc!=1&&!cost)return 2;',
             '    if(argc==2&&!cost)return load_source::negative(argv[1]);\n    if(!cost)return 2;')
    app=once(app,'    U draws[4]{};','    U draws[4]{},ids[4]{};\n    load_source::Audit source;')
    app=once(app,'||stream.peek()!=EOF)return 3;',
             '||!stream.read(reinterpret_cast<char*>(ids),sizeof(ids))||stream.peek()!=EOF||!source.channel.open(ids))return 3;')
    app=once(app,'        test.monitor=1+((rep+id+pass)%2);',
             '        const U mode=1+((rep+id+pass)%2);\n        const bool enabled=mode==2;\n        test.monitor=2;')
    app=once(app,'        auto mark=now();','        auto mark=now();\n        if(enabled)source.begin(rep*4+slot+1);')
    app=once(app,'            check(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,',
             '            U ticket=enabled?source.before(i,ix):0;\n'
             '            auto hr=dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,')
    app=once(app,'                vertices.data(),6,ix,6,0),"quad");',
             '                vertices.data(),6,ix,6,0);\n            if(enabled)source.after(ticket,hr);\n'
             '            check(hr,"quad");')
    app=once(app,'        check(dev->EndScene(),"end");',
             '        check(dev->EndScene(),"end");\n        if(enabled)source.end();')
    app=once(app,'        check(image->Lock(nullptr,&m,DDLOCK_WAIT,nullptr),"lock");',
             '        const auto locked=image->Lock(nullptr,&m,DDLOCK_WAIT,nullptr);\n'
             '        if(enabled)source.acquire(locked,U(m.lPitch));\n        check(locked,"lock");')
    app=once(app,'        check(image->Unlock(nullptr),"unlock");',
             '        const auto unlocked=image->Unlock(nullptr);\n'
             '        if(enabled)source.release(unlocked);\n        check(unlocked,"unlock");')
    app=once(app,'        U prefix[4]{id,n,rep,test.monitor};','        U prefix[4]{id,n,rep,mode};')
    app=once(app,'    test.close();','    test.close();\n    if(!source.image.close()||!source.channel.finish())return 7;')
    if compact:
        app='#define SFC_SOURCE_COMPACT\n'+once(app,'source.channel.open(ids)','source.open(ids)')
    return {'hardware.cpp':app,**{p:(load.ships.BIN/p).read_text('utf8')
                                 for p in ('hal_setup.inc','hal_helpers.inc')}}


class Packed(Source):
    version=71


COMPACT=BUILD.parent/'compact'


def binary_control():
    rng=random.Random(3103)
    raw=b''.join(ROW.pack(*([i+1,1+i%31]+[rng.getrandbits(32) for _ in range(8)])) for i in range(8192))
    raw+=ROW.pack(*packet(8192,1,0x80000000,0xffffffff))*512
    encoded=subprocess.check_output([str(COMPACT/'delta.exe')],cwd=COMPACT,input=raw,
                                    creationflags=subprocess.CREATE_NO_WINDOW,timeout=12)
    demand(encoded==delta.encode([raw]) and delta.decode(encoded)==raw,'Codec disagreement')
    return {'original':len(raw),'compact':len(encoded),'rows':len(raw)//ROW.size}


def negative(*,compact=False):
    build=COMPACT if compact else BUILD
    passes={}
    for case in ('reuse','late','wrong-version','other-thread','full','incomplete'):
        channel=Packed() if compact else Source()
        try:
            args=[str(build/'translated.exe'),'--'+case]
            if case=='wrong-version':
                channel.write(4,struct.pack('<I',69))
            with subprocess.Popen(args,cwd=build,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW) as child:
                try:
                    out=child.communicate(channel.key(),timeout=12)[0]
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=5)
                    raise
                demand(child.returncode==0,f'Lost process control {case} ({child.returncode}) {out[-120:]}')
                values=HEADER.unpack(channel.read(0,HEADER.size))[8:]
                pid,tid,n,lost,wrong,end,hz=values
                if case=='wrong-version':
                    demand(not any(values),'Writer touched incompatible header')
                else:
                    expected={'reuse':(2,0,0,1),'late':(2,0,1,1),'other-thread':(1,0,1,0),
                              'full':(LIMIT,1,0,0),'incomplete':(1,0,0,0)}
                    demand((n,lost,wrong,end)==expected[case] and pid==child.pid and tid and hz,
                           f'Unexpected {case} result {values}')
                try:
                    data=channel.sealed(child.pid,tid,hz)
                except ValueError:
                    demand(case!='reuse','Good stream was lost')
                else:
                    demand(case=='reuse' and data==ROW.pack(*packet(1,START,1,1,1))+ROW.pack(*packet(1,END)),
                           'Admitted corrupt stream')
                passes[case]=[n,lost,wrong,end]
        finally:
            channel.close()
    if compact:
        passes['cross_read']=binary_control()
    return passes



def pack(data):
    demand(0<len(data)<=MAX and len(data)%ROW.size==0,'Invalid source length')
    blob=zlib.compress(data,level=3)
    demand(0<len(blob)<=PACKED,'Source storage exceeded')
    return blob


def expand(blob,size):
    demand(0<len(blob)<=PACKED and type(size) is int and 0<size<=MAX and size%ROW.size==0,
           'Incorrect source extent')
    codec=zlib.decompressobj()
    data=codec.decompress(blob,size+1)
    demand(len(data)==size and codec.eof and not codec.unused_data and not codec.unconsumed_tail,
           'Truncated or trailing source')
    return data


def verify_rows(data,levels):
    # Independent expected stream for the benchmark only. The observer never
    # gets the expected order from translated command counts.
    at=0
    def expect(kind,*args):
        nonlocal at
        demand(at<len(data) and ROW.unpack_from(data,at)==packet(seq,kind,*args),
               f'Incorrect observer output at record {at//ROW.size}')
        at+=ROW.size
    def physical(phase,depth,flag,clip=(0,0,0,0),writer=0):
        expect(SURFACE,1,1,phase,writer,0,0,depth,seq if phase else 0)
        expect(16,pitch if phase else 0,*clip,flag)
    seq=total=0
    for group,mode in load.sequence():
        if mode==1:
            continue
        seq+=1
        count=levels[group]-2
        expect(START,1,1,1)
        for i in range(count):
            done=6*i
            ident=i+1
            expect(ENTER,ident,1,1,2,done,0,0,ident)
            expect(SELECT,0,ident,done)
            expect(SELECTED,1,ident,done,2,6,6)
            expect(EXIT,1,ident,done,2,6,6,1)
            expect(REQUEST,ident,1,ident,4,6,6,1,done)
            expect(PIECE,ident,1,1,0,6,1,1+i%2)
            expect(RETURN,ident,0,done+6,ident,6)
        expect(END,6*count,6*count,count,0,count*2,0,0,count)
        total+=count
        if seq==1:
            physical(0,0,565,(0,0,1920,1080))
        demand(at+ROW.size*2<=len(data),'Missing physical lock')
        pitch=ROW.unpack_from(data,at+ROW.size)[2]
        demand(3840<=pitch<=131072 and not pitch%2,'Bad 1080p stride')
        physical(1,1,1)
        physical(2,1,0,(0,0,1,1),5)
        physical(3,0,1)
    physical(7,0,0)
    demand(at==len(data),'Excess source operations')
    return dict(records=at//ROW.size,draws=total,epochs=seq)


def matched(graphics):
    # Unlike the older load test both halves have the same observer on the
    # translation side. Supply every second side to its frozen timing reader.
    frames=iter(op.frames(graphics))
    for i,(group,mode) in enumerate(load.sequence()):
        packet_list=next(frames,[])
        signatures=[tuple(e[2:]) for e in packet_list if e.op in (1,2)]
        demand(signatures,'Missing translation')
        if not i%2:
            first=signatures
        else:
            demand(first==signatures,'Different translated draws in a pair')
        if mode==2:
            yield packet_list
    demand(not next(frames,[]),'Unpaired sample')


def validate(folder,*,paired_build=None):
    packed=folder.parent==COMPACT or paired_build is not None
    build=paired_build or (COMPACT if packed else BUILD)
    witness=paired_build or load.ships.BIN
    demand(folder.parent==build and folder.resolve()==folder and folder.name.startswith('test-') and
           sha(folder/'translated.exe')==sha(build/'translated.exe') and
           sha(folder/'Split.addon32')==sha(witness/'Split.addon32'),'Different load fixture')
    route=json.loads((folder/'route.json').read_bytes())
    graph=op.read(folder,route)
    demand(route['fixture'] and graph['frames']==graph['routes']==672 and
           not graph['different_target_draws'] and not graph['unsupported'] and not graph['flags'],
           'Unqualified workload')
    meta=json.loads((folder/'graphics-ops.json').read_bytes())
    raw=op.unpack((folder/'graphics-ops.z').read_bytes(),meta['bytes'])
    events=matched(memoryview(raw)[:meta['closed']])
    work=load.levels()
    clocks=load.review((folder/'load.bin').read_bytes(),events,work)
    identity=json.loads((folder/'source.json').read_bytes())
    path=folder/'source.z'
    demand(identity['version']==(Packed if packed else Source).version and identity['compressed']==path.stat().st_size<=PACKED and
           all(identity[k] and identity[k]==route[k]==meta[k] for k in ('pid','thread','hz')) and
           identity['closed']==1 and not(identity['lost'] or identity['other']),'Detached workload source')
    data=expand(path.read_bytes(),identity['bytes'])
    demand(hashlib.sha256(data).hexdigest()==identity['sha256'],'Source modified')
    if packed:
        data=delta.decode(data)
    stats=verify_rows(data,work)
    return dict(clocks,source=dict(stats,**identity),graphics_bytes=len(raw),graphics_events=graph['events'],
                game=False,suppression_allowed=False)


def run(*,compact=False,experiment=None):
    load.proof.verify()
    build=experiment.BUILD if experiment else (COMPACT if compact else BUILD)
    src=experiment.sources() if experiment else sources(compact)
    channel=Packed() if compact else Source()
    try:
        payload=struct.pack('<4I',*load.levels())+channel.key()
        folder=hal.fixture(build,src,payload,timed=True)
        route=json.loads((folder/'route.json').read_bytes())
        data=channel.sealed(route['pid'],route['thread'],route['hz'])
        blob=pack(data)
        with (folder/'source.z').open('xb') as out:
            out.write(blob)
        p,t,_,lost,wrong,closed,hz=channel.header()
        freeze(folder/'source.json',dict(pid=p,thread=t,hz=hz,version=channel.version,lost=lost,
               other=wrong,closed=closed,bytes=len(data),compressed=len(blob),
               sha256=hashlib.sha256(data).hexdigest()))
    finally:
        channel.close()
    metrics=experiment.check(folder) if experiment else validate(folder)
    freeze(folder/'metrics.json',metrics)
    print(metrics['source'])
    for group in metrics['groups']:
        print(group['calls'],group['ms']['submit_delta'],group['ms']['elapsed_delta'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','negative','run'))
    parser.add_argument('--compact',action='store_true')
    args=parser.parse_args()
    if args.action=='prepare':
        lab.prepare(COMPACT if args.compact else BUILD,lambda:sources(args.compact),
                    parent=load.ships.BIN/'Split.addon32')
    elif args.action=='negative':
        print(json.dumps(negative(compact=args.compact)))
    else:
        run(compact=args.compact)

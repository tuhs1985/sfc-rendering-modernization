"""Ordered, private D3D11 callback observations. No draw is classified from pixels.

Work in a process-specific resource namespace. A reported callback establishes
an attempt, never execution. Reconcile counts independently against v52.
"""
from collections import Counter, namedtuple
import ctypes
import hashlib
import json
from pathlib import Path
import re
import struct
import zlib
import threading

import observation as outer
import layer_survey as layers

OPS=('none draw indexed clear zclear copy resolve map unmap buffer_map buffer_unmap '
     'region buffer_copy upload buffer_upload create destroy query_start query_end '
     'query_read query_copy dispatch indirect uav mips secondary present ps viewport range').split()
EVENT=struct.Struct('<Q10I')
Event=namedtuple('Event','tick frame op a b c d e f g flags')
LIMIT=1<<18
MAX_EVENTS=1<<23
SIZE=MAX_EVENTS*EVENT.size
PACKED=64*1024**2
RESERVATION=PACKED+65536
UNSUPPORTED=set('query_copy indirect dispatch uav mips secondary'.split())


def demand(cond,why):
    if not cond:
        raise ValueError(why)


def compress(data):
    demand(0<len(data)<=SIZE and len(data)%EVENT.size==0,'Bad event count')
    return zlib.compress(data,level=3)


def unpack(blob,n):
    demand(type(n) is int and 0<n<=SIZE and not n%EVENT.size and
           0<len(blob)<=PACKED,'Bad compressed extent')
    z=zlib.decompressobj()
    try:
        data=z.decompress(blob,n+1)
    except zlib.error as exc:
        raise ValueError('Corrupt operations') from exc
    demand(z.eof and not z.unused_data and not z.unconsumed_tail and len(data)==n,
           'Incomplete or trailing operation data')
    return data


def chain(tail,displayed):
    """Check the 565 packing path by *resource*, even for identical planes."""
    with_output=bool(displayed)
    pattern=['resolve','draw','copy','map','unmap','map','unmap','copy','draw']
    if with_output:
        pattern.append('resolve')
    if len(tail)!=len(pattern) or [OPS[e.op] for e in tail]!=pattern:
        return 'sequence'
    start,pack,get,read,rend,write,wend,put,finish=tail[:9]
    scene,single=start.a,start.b
    first,other=pack.a,pack.c
    staging=get.b
    keys=[scene,single,first,other,staging]+([displayed] if with_output else [])
    if not all(keys) or len(set(keys))!=len(keys):
        return 'alias'
    if any(e.flags for e in tail):
        return 'untracked_state'
    if (start.c or start.d or start.e!=28 or pack.b or pack.d!=single or pack.e
            or pack.f!=4 or pack.g!=1 or get.a!=first):
        return 'pack'
    if any(e.a!=staging for e in (read,rend,write,wend,put)) or put.b!=first:
        return 'cpu_target'
    if ((read.b,write.b)!=(1,2) or read.c or write.c or rend.b or wend.b
            or read.d or write.d):
        return 'map_mode'
    if finish[3:10]!=(scene,0,0,first,other,4,1):
        return 'unpack'
    if with_output and tail[-1][3:8]!=(scene,displayed,0,0,28):
        return 'backbuffer'
    return ''


def frames(data):
    demand(0<len(data)<=SIZE and not len(data)%EVENT.size,'Bad event extent')
    ordinal=1
    prior=0
    events=[]
    for fields in EVENT.iter_unpack(data):
        e=Event(*fields)
        demand(e.frame==ordinal and e.tick>=prior and e.tick>0 and 0<e.op<len(OPS),
               'Invalid operation, clock or display identity')
        prior=e.tick
        events.append(e)
        if OPS[e.op]=='present':
            yield events
            ordinal+=1
            events=[]
    demand(not events,'Missing event boundary')


def analyze(data,rows,*,ranges=False):
    counts=Counter()
    reasons=Counter()
    target_counts=Counter()
    map_counts=Counter()
    flags=Counter()
    total=routes=displayed=different=draws=no_depth=unrouted=unsupported=0
    examples=[]
    slots={}
    seen=set()
    produced=set()
    extended=written=offsets=nonzero=0
    for events in frames(data):
        demand(total<len(rows),'Unknown display boundary')
        p=rows[total]
        total+=1
        demand(p.ordinal==total,'Different layer ordinals')
        demand((len(events)==1 or events[-2].tick<=p.end) and p.end<=events[-1].tick,
               'Presentation clocks disagree')
        n=Counter(OPS[e.op] for e in events)
        counts.update(n)
        unsupported+=sum(n[k] for k in UNSUPPORTED)
        # Non-empty Draw* only in the original v52 witness.
        empty=Counter(OPS[e.op] for e in events if e.op in (1,2) and not (e.f and e.g))
        demand((n['draw']-empty['draw'],n['indexed']-empty['indexed'],n['copy'],n['resolve'],n['map'])==
               (p.draws-p.indexed,p.indexed,p.copies,p.resolves,p.maps),
               'Callback counts differ at display '+str(total))
        ops=[]
        for j,e in enumerate(events[:-1]):
            k=OPS[e.op]
            if k=='range':
                demand(ranges and events[j+1].op in (1,2) and
                       (events[j+1].op==2 or not e.b) and not any(e[6:]),
                       'Missing command after draw range')
                offsets+=1
                nonzero+=bool(e.a or e.b or e.c)
                continue
            if ranges and k in ('draw','indexed'):
                demand(j>0 and OPS[events[j-1].op]=='range','Missing draw offset')
            if k=='ps':
                demand(e.a in range(2,128,6) and not e.flags,'Unknown shader slot group')
                for j,resource in enumerate(e[4:10],e.a):
                    if resource:
                        slots[j]=resource
                        seen.add(j)
                    else:
                        slots.pop(j,None)
                continue
            if k=='viewport':
                continue
            if k in ('draw','indexed'):
                extended+=bool(slots)
                written+=any(s in produced for s in slots.values())
                produced.update(x for x in (e.a,e.b,e.c) if x)
            elif k in ('clear','zclear','upload','mips','uav'):
                produced.add(e.a)
            elif k in ('copy','resolve','region'):
                produced.add(e.b)
            elif k=='map' and e.b!=1:
                produced.add(e.a)
            elif k=='destroy':
                produced.discard(e.a)
            if e.flags:
                flags[str(e.flags)]+=1
            if e.op==7:
                map_counts[str(e.b)]+=1
            if OPS[e.op] not in ('create','destroy','buffer_map','buffer_unmap','buffer_upload',
                                'query_start','query_end','query_read'):
                ops.append(e)
        index=next((i for i,e in enumerate(ops) if e.op==6),len(ops))
        back=events[-1].a
        why=chain(ops[index:],back)
        if not why and (p.errors or bool(p.matched)!=bool(back)):
            why='layer'
        if why:
            unrouted+=p.draws
            reasons[why]+=1
            if len(examples)<6:
                examples.append(dict(frame=total,reason=why,
                                     tail=[list(e[2:]) for e in ops[-12:]]))
            continue
        routes+=1
        displayed+=int(bool(back))
        source=ops[index].a
        for e in ops[:index]:
            if e.op not in (1,2):
                continue
            target_counts[str(e.a)]+=1
            different+=e.a!=source
            no_depth+=not e.b
            draws+=1
    demand(total and total==len(rows),'Missing callback interval')
    return dict(frames=total,events=len(data)//EVENT.size,counts=dict(counts),
                routes=routes,to_display=displayed,route_failures=dict(reasons),
                submitted_scene_draws=draws,unclassified_scene_draws=draws,
                unrouted_draws=unrouted,different_target_draws=different,no_depth_draws=no_depth,
                target_count=len(target_counts),map_access=dict(map_counts),
                flags=dict(flags),unsupported=unsupported,examples=examples,
                additional_ps_slots=sorted(seen),draws_with_additional_ps=extended,
                extra_written_dependencies=written,draw_ranges=offsets,nonzero_offsets=nonzero,
                sha256=hashlib.sha256(data).hexdigest(),verified_gpu_execution=False,
                suppression_allowed=False,
                scope='Ordered translated attempts. Resource dependencies only. No world or UI labels.')

def review_tail(closed,tail,frames_count,fixture):
    """After the last Present, preserve retirement and the fixture's known audit read."""
    last=Event(*EVENT.unpack_from(closed,len(closed)-EVENT.size))
    demand(last.frame==frames_count and OPS[last.op]=='present' and not len(tail)%EVENT.size,
           'Missing last display')
    records=[]
    counts=Counter()
    tick=last.tick
    for fields in EVENT.iter_unpack(tail):
        e=Event(*fields)
        demand(e.frame==frames_count+1 and tick<=e.tick and 0<e.op<len(OPS),
               'Misordered shutdown')
        counts[OPS[e.op]]+=1
        tick=e.tick
        if OPS[e.op]!='destroy':
            records.append(e)
    if fixture and last.a:
        demand([OPS[e.op] for e in records]==['copy','map','unmap'],'Unexpected fixture audit')
        copy,mapped,release=records
        demand(copy.a==last.a and copy.b and copy.b!=last.a and
               mapped[3:]==(copy.b,1,0,0,0,0,0,0) and release[3:]==(copy.b,0,0,0,0,0,0,0),
               'Readback did not audit the displayed resource')
    else:
        demand(not records,'Unbound work after last display')
    return dict(counts)


class Drain:
    """Release memory only after copying a whole prefix into a bounded stream."""

    def __init__(self,read,capacity,*,limit=PACKED):
        self.read=read
        self.capacity=capacity
        self.limit=limit
        self.copied=self.peak=0
        self.digest=hashlib.sha256()
        self.encoder=zlib.compressobj(level=1)
        self.buffer=bytearray()

    def _add(self,data):
        demand(len(self.buffer)+len(data)<=self.limit,'Compressed work limit reached')
        self.buffer.extend(data)

    def take(self,count):
        demand(self.encoder and type(count) is int and self.copied<=count<=MAX_EVENTS and
               count-self.copied<=self.capacity,'Invalid work watermark')
        pending=count-self.copied
        self.peak=max(self.peak,pending)
        while self.copied<count:
            pos=self.copied%self.capacity
            n=min(count-self.copied,self.capacity-pos)
            data=self.read(pos,n)
            demand(len(data)==n*EVENT.size,'Incomplete ring read')
            self._add(self.encoder.compress(data))
            self.digest.update(data)
            self.copied+=n
        return self.copied

    def finish(self):
        demand(self.encoder and self.copied>0,'Incomplete operation data')
        self._add(self.encoder.flush())
        self.encoder=None
        return self.buffer


class Work(outer.Channel):
    name_pattern=re.compile(r'Local\\SFCWorkA_[a-f0-9]{32}\Z')
    size=64+LIMIT*EVENT.size
    version=68

    def __init__(self,layer_name):
        demand(layers.Survey.name_pattern.fullmatch(layer_name),'Unknown layer channel')
        super().__init__('Local\\SFCWorkA_'+layer_name[-32:],create=True)

        self.done=threading.Event()
        self.fault=None
        self.drain=Drain(lambda i,n:self.read(64+i*EVENT.size,n*EVENT.size),LIMIT)
        self.worker=threading.Thread(name='SFC work collector',target=self._run,daemon=True)
        try:
            self.worker.start()
        except BaseException:
            super().close()
            raise

    def _run(self):
        try:
            # This Windows x64 reader uses aligned 32-bit acquire/release loads
            # and stores. Only x86 publishes, only this thread acknowledges.
            demand(ctypes.sizeof(ctypes.c_void_p)==8 and self.view%4==0,'Use the x64 reader')
            written=ctypes.c_uint32.from_address(self.view+40)
            consumed=ctypes.c_uint32.from_address(self.view+12)
            while not self.done.wait(.1):
                count=written.value
                if count!=self.drain.copied:
                    demand(self.validate()==self.drain.copied,'Unexpected reader watermark')
                    consumed.value=self.drain.take(count)
        except Exception as exc:
            self.fault=str(exc)

    def stop(self):
        self.done.set()
        self.worker.join()

    def close(self):
        if getattr(self,'worker',None) and self.worker.is_alive():
            self.stop()
        super().close()

    def save(self,folder,pid,route):
        self.stop()
        demand(not self.fault and self.validate()==self.drain.copied,
               self.fault or 'Unexpected collector position')
        producer,thread,count,lost,other,total,hz=struct.unpack('<6IQ',self.read(32,32))
        demand(pid==producer==route['pid'] and thread and thread==route['thread'] and
               hz and hz==route['hz'] and 0<count<=total<=MAX_EVENTS and
               self.drain.copied<=count,'Unbound operation channel')
        self.drain.take(total)
        packed=self.drain.finish()
        length=total*EVENT.size
        path=folder/'graphics-ops.z'
        with path.open('xb') as f:
            f.write(packed)
        demand(hashlib.sha256(unpack(path.read_bytes(),length)).digest()==self.drain.digest.digest(),
               'Operation archive mismatch')
        details=dict(pid=producer,thread=thread,hz=hz,discarded=lost,other=other,
                     closed=count*EVENT.size,bytes=length,compressed=len(packed),
                     peak_pending=self.drain.peak,capacity=LIMIT,
                     sha256=self.drain.digest.hexdigest(),version=self.version)
        with (folder/'graphics-ops.json').open('x',encoding='utf8') as f:
            json.dump(details,f,indent=2)
        return details


class Survey(layers.Survey):
    def __init__(self):
        super().__init__()
        try:
            self.work=Work(self.name)
        except BaseException:
            super().close()
            raise
        self.capture=None

    def collect(self,folder,pid,offers,*,fixture=False):
        route=super().collect(folder,pid,offers,fixture=fixture)
        self.capture=self.work.save(Path(folder),pid,route)
        return route

    def close(self):
        if getattr(self,'work',None):
            self.work.close()
        super().close()


def read(folder,route):
    meta=json.loads((folder/'graphics-ops.json').read_bytes())
    demand(meta['version'] in (67,Work.version) and all(meta[k] and meta[k]==route[k]
           for k in ('pid','thread','hz')),'Different clock or producer')
    demand(not any(meta[k] for k in ('discarded','other')) and
           not route['discarded'] and not route['other_thread_events'],'Incomplete callback coverage')
    packed=folder/'graphics-ops.z'
    demand(0<packed.stat().st_size==meta['compressed']<=PACKED,'Compressed extent changed')
    data=unpack(packed.read_bytes(),meta['bytes'])
    demand(hashlib.sha256(data).hexdigest()==meta['sha256'],'Changed operations')
    raw=(folder/'layer-route.bin').read_bytes()
    demand(0<len(raw)==route['records']*layers.ROW.size and
           hashlib.sha256(raw).hexdigest()==route['sha256'],'Changed route')
    rows=[layers.Packet(*r) for r in layers.ROW.iter_unpack(raw)]
    end=meta['closed']
    demand(type(end) is int and 0<end<=len(data) and not end%EVENT.size,'Invalid display extent')
    result=analyze(memoryview(data)[:end],rows,ranges=meta['version']==Work.version)
    result['after_present']=review_tail(memoryview(data)[:end],data[end:],len(rows),route['fixture'])
    return result

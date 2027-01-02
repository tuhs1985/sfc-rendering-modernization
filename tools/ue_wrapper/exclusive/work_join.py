"""Join independent observer clocks, never assign ownership from time or counts."""
from bisect import bisect_left
from collections import Counter,namedtuple
import hashlib
import json
import struct
import math

import operation_trace as op
from operation_trace import demand,OPS


Scene=namedtuple('Scene','seq start finish primary ticks')


def correlate(rows,entries):
    ends=[r.end for r in rows]
    by_frame={}
    for f,_,_,calls,_,_ in entries:
        i=bisect_left(ends,f.finish)
        demand(i<len(rows) and i not in by_frame and (not i or f.start>ends[i-1]),
               'Unassigned scene or multiple scopes')
        by_frame[i]=Scene(f.seq,f.start,f.finish,f.draw,tuple(c.tick for c in calls))
    return by_frame


def stage(kind,s):
    if not s:
        return 'no_scene'
    if not s.ticks:
        return 'no_wrapper'
    if kind.tick<s.start:
        return 'before_scene'
    if kind.tick>s.finish:
        return 'after_scene'
    if kind.tick<s.ticks[0]:
        return 'before_wrappers'
    return 'within_scene'


def check_pair(events,r):
    """The v52 callback must precede its independent v68 witness."""
    actions=[e for e in events if OPS[e.op] not in
             ('range','viewport','ps','create','destroy','buffer_map','buffer_unmap',
              'buffer_upload','query_start','query_end','query_read','present')]
    index=next((i for i,e in enumerate(actions) if e.op==6),len(actions))
    tail=actions[index:]
    if op.chain(tail,events[-1].a) or r.errors or bool(r.matched)!=bool(events[-1].a):
        return set()
    first=next((e for e in actions if e.op in (1,2) and e.f and e.g),None)
    demand(first and 0<r.first<=first.tick and
           (not index or actions[index-1].tick<=r.resolve) and
           0<r.resolve<=tail[0].tick and tail[2].tick<=r.read<=tail[3].tick and
           tail[4].tick<=r.write<=tail[5].tick and tail[7].tick<=r.unpack<=tail[8].tick and
           tail[-1].tick<=r.end<=events[-1].tick,'Independent conversion clocks disagree')
    return {id(tail[1]),id(tail[8])}


class Dependencies:
    """Record conservative prior-writer relationships, including cross-frame reads.

    The public observer sees possible writes and bindings. Shader consumption,
    successful execution and CPU edit intent still require independent evidence.
    """
    def __init__(self):
        self.writers={}
        self.ps={}
        self.edges=Counter()
        self.cross=Counter()
        self.count=0

    def update(self,e,role):
        kind=OPS[e.op]
        def use(target,why):
            if target:
                writer,at=self.writers.get(target,('initial',0))
                label=writer+' -> '+why
                self.edges[label]+=1
                if at and at<e.frame:
                    self.cross[label]+=1
        def write(target,label):
            if target:
                self.writers[target]=label,e.frame
                self.count+=1
        if kind=='ps':
            for k,i in enumerate(e[4:10],e.a):
                if i:
                    self.ps[k]=i
                else:
                    self.ps.pop(k,None)
        elif kind in ('draw','indexed'):
            for i in (e.d,e.e,*self.ps.values()):
                use(i,'shader')
            for target in (e.a,e.c):
                use(target,'destination')
            use(e.b,'depth')
            for target in (e.a,e.b,e.c):
                write(target,role)
        elif kind in ('copy','resolve','region','buffer_copy'):
            use(e.a,kind)
            if kind in ('region','buffer_copy'):
                use(e.b,'partial')
            write(e.b,kind)
        elif kind in ('map','buffer_map'):
            if e.b in (1,3):
                use(e.a,'cpu_read')
            if e.b!=1:
                use(e.a,'possible_edit')
                write(e.a,'cpu_write')
        elif kind in ('clear','zclear','uav','upload','buffer_upload','create','mips'):
            if kind!='create':
                use(e.a,'prior_target')
            write(e.a,kind)
        elif kind=='destroy':
            self.writers.pop(e.a,None)
        elif kind=='present':
            use(e.a,'display')


def join(rows,data,scenes):
    draws=Counter()
    graph=Dependencies()
    view=None
    views=Counter()
    nonempty=Counter()
    examples=[]
    pairs=ranges=links=n=0
    for i,events in enumerate(op.frames(data)):
        demand(i<len(rows) and rows[i].ordinal==i+1,'Missing display for work')
        n+=1
        r=rows[i]
        s=scenes.get(i)
        paired=check_pair(events,r)
        pairs+=bool(paired)
        if s:
            demand(0<s.start<=s.finish<=r.end and
                   (not i or s.start>rows[i-1].end) and
                   tuple(sorted(s.ticks))==s.ticks and
                   all(s.start<=t<=s.finish for t in s.ticks) and
                   (not s.primary or s.ticks and s.start<=s.primary<=s.finish),
                   'Invalid model interval')
            if s.ticks:
                demand(s.start<=r.first<=s.finish<=r.resolve,'Mismatched scene clock')
                links+=1
        unlabelled=0
        for j,e in enumerate(events):
            kind=OPS[e.op]
            role=kind
            if kind=='viewport':
                dims=struct.unpack('<6f',struct.pack('<6I',*e[4:10]))
                view=repr(dims) if e.a==1 and all(map(math.isfinite,dims)) else 'unknown'
            if e.op in (1,2):
                demand(j>0 and OPS[events[j-1].op]=='range','Missing original draw offset')
                ranges+=1
                role='conversion' if id(e) in paired else stage(e,s)
                draws[role]+=1
                views[view or 'unknown']+=1
                if e.f and e.g:
                    nonempty[role]+=1
                if role!='conversion':
                    unlabelled+=1
            graph.update(e,role)
        if s and s.ticks and unlabelled!=len(s.ticks) and len(examples)<12:
            examples.append([s.seq,r.ordinal,len(s.ticks),unlabelled])
    demand(n==len(rows) and all(0<=i<n for i in scenes) and
           sum(nonempty.values())==sum(r.draws for r in rows),'Unmatched view or submission')
    return dict(frames=n,scenes=len(scenes),with_wrappers=links,draws=dict(draws),
                ranges=ranges,conversions=pairs,unattributed=ranges-draws['conversion'],
                example_mismatches=examples,viewports=dict(views),dependencies=dict(graph.edges),
                prior_display_dependencies=dict(graph.cross),possible_writes=graph.count,
                verified_owner_spans=0,verified_gpu_execution=False,suppression_allowed=False)


def read(folder,scenes=None):
    meta=json.loads((folder/'graphics-ops.json').read_bytes())
    demand(meta['version']==op.Work.version and meta['capacity']==op.LIMIT and
           0<meta['peak_pending']<=op.LIMIT and not meta['discarded'] and not meta['other'],
           'Missing offset coverage or reader pressure information')
    path=folder/'graphics-ops.z'
    demand(path.stat().st_size==meta['compressed']<=op.PACKED,'Bad compressed stream extent')
    raw=op.unpack(path.read_bytes(),meta['bytes'])
    demand(hashlib.sha256(raw).hexdigest()==meta['sha256'],'Stale graphics evidence')
    rows=[op.layers.Packet(*r) for r in op.layers.ROW.iter_unpack((folder/'layer-route.bin').read_bytes())]
    return join(rows,memoryview(raw)[:meta['closed']],scenes or {})

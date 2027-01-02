"""Evidence only. Never turn a material pattern or resource binding into ownership.

The original WORK audit requires a fresh texture and one write. The native
contact replay can explicitly require a separate history of boxed rewrites.
An unfamiliar route is a reason to investigate, never a discard instruction.
"""
from collections import Counter
from itertools import accumulate
import math
import struct

import operation_trace as op
from operation_trace import demand


def matches(draws, runs):
    """All possible whole-draw fits of ordered (source material, index count).

    Allow extra translator cuts inside a run. Never cross a non-indexed draw,
    merge an incomplete boundary, infer a missing revision or pick among ties.
    Pass only one target and continuous stream. An exact fit is still just a
    prediction. Two different source lists can give the same stream.
    """
    if not runs:
        return []
    cuts=list(accumulate(n for _,n in runs))
    offsets=[0,*accumulate(e.f for e in draws)]
    lookup={at:i for i,at in enumerate(offsets)}
    demand(all(n>0 and n%3==0 for _,n in runs) and len(lookup)==len(offsets),
           'Malformed run or empty draw')
    fits=[]
    for i,base in enumerate(offsets[:-1]):
        end=lookup.get(base+cuts[-1])
        if end is None or end-i<len(runs) or draws[i].f>cuts[0]:
            continue
        j=i
        bindings={}
        for (material,_),cut in zip(runs,cuts):
            stop=lookup.get(base+cut)
            if stop is None:
                break
            texture=bindings.setdefault(material,draws[j].d)
            if any(e.op!=2 or e.d!=texture or e.f%3 or e.g!=1 for e in draws[j:stop]):
                break
            j=stop
        else:
            fits.append((i,end,bindings))
    return fits


def continuous(events,first,last):
    """Ignore independent preparations only while the main attachments are intact."""
    protected={first.a,first.b}
    inside=False
    for e in events:
        if e is last:
            return
        if e is first:
            inside=True
        elif inside:
            kind=op.OPS[e.op]
            if kind in ('draw','indexed') and e.a!=first.a:
                demand(protected.isdisjoint((e.a,e.b,e.c)),'Overlapping targets')
            elif kind in ('clear','zclear','create','destroy','map','unmap','upload'):
                demand(e.a not in protected,'Unaccounted attachment access')
            elif kind in ('copy','region','resolve'):
                demand(protected.isdisjoint((e.a,e.b)),'Unaccounted transfer')
    raise ValueError('Missing main boundary')


def view(e):
    values=struct.unpack('<6f',struct.pack('<6I',*e[4:10]))
    demand(e.a==1 and not e.flags and all(map(math.isfinite,values))
           and values[:2]==(0,0) and values[4:]==(0,1) and
           all(x.is_integer() and x>0 for x in values[2:4]),'Unexpected viewport')
    return list(map(int,values[2:4]))


class Targets:
    """One sealed recording, one device. Keep bindings and versions over Present.

    A write is a potential modification, never proof of full replacement. For
    each source retain the predecessor of the boxed upload. Inspect *all* PS
    slots on each draw. Ignore numbers in non-resource fields (e.g. offsets).
    """
    def __init__(self,*,versioned=False):
        self.versioned=versioned
        self.history=[]
        self.viewport=None
        self.high={}
        self.live={}
        self.dead=set()
        self.created={}
        self.uploads={}
        self.outputs={}
        self.pending=None

    def _write(self,key,kind,where):
        if key:
            demand(key not in self.dead and key not in self.outputs,
                   'Retired or re-written offscreen resource')
            self.live[key]=(kind,where)

    def _produce(self,e,where,inputs):
        born=self.created.get(e.a)
        upload=self.uploads.get(e.d)
        demand(e.op==1 and (e.b,e.c,e.f,e.g,e.flags)==(0,0,4,1,0)
               and self.viewport and e.a and e.d and e.a not in inputs.values()
               and born and upload and upload['at'][0]==e.frame and upload['at']<where
               and self.live.get(e.d)==('upload',upload['at']) and e.a not in self.dead,
               'Unknown offscreen writer or missing upload')
        previous=self.outputs.get(e.a)
        if self.versioned:
            demand(upload['boxed'] and e.d in self.created and self.created[e.d]<upload['at']
                   and not upload.get('consumed'),'Missing fresh boxed upload')
            upload['consumed']=True
        if previous is None:
            demand(born[0]==e.frame and upload['at']<born<where and
                   self.live[e.a]==('create',born),'Expected a new offscreen target')
        else:
            demand(self.versioned and previous['first'] and previous['last']<upload['at']
                   and not previous['retired'] and previous['created']==born and
                   previous['viewport']==self.viewport and
                   self.live[e.a]==('texture',previous['produced']),
                   'Unverified offscreen rewrite')
            # An upload may change only part of a texture. Preserve the
            # preceding contents as a dependency until proven otherwise.
            previous['superseded']=where
        bound=[]
        for slot,key in sorted(inputs.items()):
            if key:
                kind,at=self.live.get(key,('external',None))
                bound.append(dict(slot=slot,resource=key,last=kind,at=at))
        self.outputs[e.a]=dict(target=e.a,produced=where,created=born,
            viewport=self.viewport,inputs=bound,boxed_upload=upload['boxed'],
            input_created=self.created.get(e.d),prior=upload['prior'],
            bindings=0,later=0,slots=Counter(),positions=Counter(),
            first=None,last=None,retired=None)
        if self.versioned:
            row=self.outputs[e.a]
            row.update(version=1 if previous is None else previous['version']+1,
                       previous=previous['produced'] if previous else None,
                       superseded=None)
            self.history.append(row)
            self.live[e.a]=('texture',where)
        self.pending=e.a

    def _draw(self,e,kind,where,role):
        if self.pending:
            demand((role=='main' if self.versioned else role not in ('texture','exception','conversion')) and
                   e.op==2 and e.d==self.pending and e.b and
                   e.frame==self.outputs[self.pending]['produced'][0],
                   'Missing immediate scene consumer')
            self.pending=None
        inputs={0:e.d,1:e.e,**self.high}
        for slot,key in inputs.items():
            demand(key not in self.dead,'Retired input still bound')
            row=self.outputs.get(key)
            if row is not None:
                row['bindings']+=1
                row['later']+=int(e.frame>row['produced'][0])
                row['slots'][slot]+=1
                row['positions'][role]+=1
                row['first']=row['first'] or where
                row['last']=where
        if role=='texture':
            self._produce(e,where,inputs)
        else:
            for key in (e.a,e.b,e.c):
                self._write(key,kind,where)

    def observe(self,e,index,role):
        kind=op.OPS[e.op]
        if kind in ('range','buffer_unmap','query_start','query_end','query_read'):
            return
        where=[e.frame,index]
        if kind=='ps':
            demand(e.a in range(2,128,6) and not e.flags,'Bad slot group')
            for slot,key in enumerate(e[4:10],e.a):
                if key:
                    self.high[slot]=key
                else:
                    self.high.pop(slot,None)
        elif kind=='viewport':
            self.viewport=view(e)
        elif kind=='create':
            demand(e.a and e.a not in self.live,'Recreated resource')
            self.created[e.a]=where
            self._write(e.a,kind,where)
        elif kind=='destroy':
            demand(e.a and e.a not in self.dead and self.pending!=e.a,'Premature or repeated retirement')
            self.dead.add(e.a)
            if e.a in self.outputs:
                self.outputs[e.a]['retired']=where
        elif kind=='upload':
            self.uploads[e.a]=dict(at=where,boxed=bool(e.c),
                prior=self.live.get(e.a,('external',None)))
            self._write(e.a,kind,where)
        elif kind in ('buffer_upload','clear','zclear'):
            self._write(e.a,kind,where)
        elif kind in ('map','buffer_map','unmap'):
            demand(e.a not in self.outputs,'Unaccounted CPU access')
            if kind!='unmap' and e.b!=1:
                self._write(e.a,kind,where)
        elif kind in ('copy','resolve','region','buffer_copy'):
            demand(e.a not in self.outputs,'Unaccounted offscreen transfer')
            self._write(e.b,kind,where)
        elif kind in ('draw','indexed'):
            self._draw(e,kind,where,role)
        elif kind=='present':
            demand(not self.pending and e.a not in self.outputs,'Unclosed texture preparation')
        else:
            raise ValueError('Unaccounted operation '+kind)

    def report(self):
        rows=list(self.outputs.values())
        demand(not self.pending and all(r['first'] and r['retired'] and
               r['produced']<r['first']<=r['last']<r['retired'] for r in rows),
               'Texture lifetime incomplete')
        if self.versioned:
            rows=self.history
            for r in rows:
                end=r['superseded'] or r['retired']
                demand(bool(r['superseded'])!=bool(r['retired']) and r['first'] and
                       r['produced']<r['first']<=r['last']<end,'Unclosed offscreen version')
            return dict(count=len(rows),resources=len(self.outputs),rewrites=len(rows)-len(self.outputs),
                        bindings=sum(r['bindings'] for r in rows),later=sum(r['later'] for r in rows),
                        observed_later=sum(bool(r['later']) for r in rows),versions=rows,
                        safe_to_suppress=False)
        return dict(count=len(rows),bindings=sum(r['bindings'] for r in rows),
                    reused=sum(bool(r['later']) for r in rows),
                    later=sum(r['later'] for r in rows),targets=rows,safe_to_suppress=False)

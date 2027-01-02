"""Storage sensitivity only. Unlabelled data is never a qualified source trace."""
import hashlib
import source_delta as delta
import json
import zlib
from collections import Counter

import stage_source_load as lab
from source_records import START,END,ENTER,EXIT,SELECT,SELECTED,REQUEST,RETURN,PIECE,ROW
from stage_source import RUNS
from operation_trace import demand,frames,unpack

CONTROL=RUNS/'20270101-181415-254161-in-game'
REFERENCE='a5bfa7d180b2ffd7ca4bf5cded3e8a286100491cd99fd4b1ffac2de566c6bc9f'


def sizes():
    meta=json.loads((CONTROL/'result.json').read_bytes())['work_trace']
    raw=unpack((CONTROL/'graphics-ops.z').read_bytes(),meta['bytes'])
    demand(hashlib.sha256(raw).hexdigest()==REFERENCE==meta['sha256'],'Changed WORK-001')
    return [[e.f for e in events if e.op==2] for events in frames(memoryview(raw)[:meta['closed']])]


def model(inputs,maximum,*,each=False):
    """Deliberately artificial regrouping. Only the observed lengths are real.

    Treat each indexed translated command as an isolated triangle-list run.
    The role field remains zero. This cannot be consumed as identified work.
    Compare list reuse to a separate new list for each segment. Do not
    include non-indexed, surface or revision events in either projection.
    """
    demand(3<=maximum<=213 and not maximum%3,'Bad synthetic chunk')
    codec=zlib.compressobj(3)
    dictionary=delta.Encoder()
    digest=hashlib.sha256()
    packed=bytearray()
    size=records=draws=total=0
    small=bytearray()
    over=None
    for seq,block in enumerate(inputs,1):
        if not block:
            continue
        def row(kind,a=0,b=0,c=0,d=0,e=0,f=0,g=0,h=0):
            small.extend(ROW.pack(seq,kind,a,b,c,d,e,f,g,h))
        row(START,1,1,1)
        cursor=pieces=lists=0
        if not each:
            lists=1
            row(ENTER,1,0,1,sum(block)//3,0,0,0,1)
            row(SELECT,0,1)
        for length in block:
            demand(0<length<=65536 and not length%3,'Unexpected indexed primitive')
            for first in range(0,length,maximum):
                n=min(maximum,length-first)
                pieces+=1
                if each:
                    lists+=1
                    row(ENTER,lists,0,1,n//3,cursor,0,0,lists)
                    row(SELECT,0,lists,cursor)
                    row(SELECTED,1,lists,cursor,n//3,n,n)
                    row(EXIT,1,lists,cursor,n//3,n,n,1)
                row(REQUEST,pieces,1,pieces,4,n,n,1,cursor)
                row(PIECE,lists,0,1,0,n,1)
                cursor+=n
                row(RETURN,pieces,0,cursor,pieces,n)
        if not each:
            row(SELECTED,1,1,cursor,0,0,cursor)
            row(EXIT,1,1,cursor,0,0,cursor,1)
        row(END,cursor,cursor,pieces,0,cursor//3,0,0,lists)
        draws+=pieces
        total+=cursor
        records+=len(small)//ROW.size
        size+=len(codec.compress(small))
        digest.update(small)
        packed.extend(dictionary.feed(small))
        small.clear()
        if over is None and (records>lab.LIMIT or size>lab.PACKED):
            over=seq
    size+=len(codec.flush())
    packed.extend(bytes(ROW.size-len(packed)%ROW.size))
    compact=zlib.compress(packed,3)
    recovered=delta.decode(lab.expand(compact,len(packed)) if len(compact)<=lab.PACKED else packed)
    demand(hashlib.sha256(recovered).digest()==digest.digest(),'Record reconstruction mismatch')
    return dict(chunk=maximum,isolated_lists=each,source_draws=draws,indices=total,
                compact_bytes=len(packed),compact_z=len(compact),roundtrip=True,
                compact_fits=len(compact)<=lab.PACKED and len(packed)<=lab.MAX and records<=delta.MAX_ROWS,
                rows=records,raw=records*ROW.size,packed=size,first_limit_seen=over,
                fits=records<=lab.LIMIT and size<=lab.PACKED,live_estimate=False)


def audit():
    inputs=sizes()
    lengths=Counter(n for block in inputs for n in block)
    out=dict(sha256=REFERENCE,frames=len(inputs),indexed=lengths.total(),indices=sum(n*c for n,c in lengths.items()),
             above_216=sum(c for n,c in lengths.items() if n>216),longest=max(lengths))
    demand(tuple(out.values())[1:]==(5352,611359,101779755,128960,1896),'Unexpected control')
    out['cases']=[model(inputs,n,each=separate) for n,separate in ((213,False),(213,True),(72,True))]
    return out


if __name__=='__main__':
    print(json.dumps(audit()))

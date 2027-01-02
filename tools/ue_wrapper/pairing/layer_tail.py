"""Track the resource route through the two final draws in the historical SDK trace.

An observed copy pair does not tell us what wrote its pixels. The survey
has no map/unmap events. This analysis never approves a replacement.
"""
from collections import Counter, defaultdict
import hashlib
import json
from typing import NamedTuple
from zipfile import ZipFile

from survey_order import ROOT, RUN, RECORD, Header, validate


class Event(NamedTuple):
    op: str
    context: int
    writes: tuple
    depth: int = 0
    reads: tuple = ()
    count: int = 0  # Non-indexed vertices, zero for every other operation.


def secondary(scene,colour,depth):
    """Identify a separate four-vertex pass feeding the next scene draw.

    Resource IDs are creation sequences. Binding at slot zero is observable,
    actual shader usage and the purpose of the texture are not.
    """
    targets=[]
    clears=other=0
    for i,op in enumerate(scene):
        if op.op=='clear colour':
            clears+=1
            continue
        if op.op=='draw' and op.writes==(colour,) and op.depth==depth:
            continue
        nxt=scene[i+1] if i+1<len(scene) else None
        if (op.op=='draw' and op.count==4 and not op.depth and len(op.writes)==1
                and op.writes[0] not in (0,colour,depth) and op.reads
                and all(v not in (0,colour,depth,*op.writes) for v in op.reads)
                and nxt and nxt.context==op.context and nxt.op=='draw'
                and nxt.writes==(colour,) and nxt.depth==depth and nxt.reads[:1]==op.writes):
            targets.append(op.writes[0])
        else:
            other+=1
    return targets,clears,other


def ending(rows, output):
    if len(rows)<7 or [r.op for r in rows[-6:]] != ['resolve', 'draw', 'copy', 'copy', 'draw', 'resolve']:
        return 'other operations'
    r, pack, out, back, finish, last = rows[-6:]
    if not r.context or any(x.context != r.context for x in rows):
        return 'multiple contexts'
    if len(r.reads)!=1 or len(r.writes)!=1 or len(pack.writes)!=2 or len(out.writes)!=1:
        return 'unresolved attachments'
    if not output or last.writes!=(output,):
        return 'different output'
    depth = rows[-7].depth
    labels = (*r.reads, *r.writes, *pack.writes, *out.writes, output, depth)
    if not all(labels) or len(set(labels))!=len(labels):
        return 'alias or unknown'
    if (pack.depth or finish.depth or pack.reads!=r.writes or
            out.reads!=pack.writes[:1] or back.reads!=out.writes or back.writes!=out.reads or
            finish.reads[:2]!=pack.writes or finish.writes!=r.reads or last.reads!=r.reads):
        return 'changed dependencies'
    if any(x.op!='draw' or x.writes!=r.reads or x.depth!=depth for x in rows[:-6]):
        return 'other scene targets'
    return 'same scene'


def profile(stream, expected, markers):
    raw=stream.read(128)
    h=Header.from_buffer_copy(raw)
    validate(h)
    if h.error or h.dropped or h.queued or h.attempts!=h.written or h.fileBytes!=128*(1+h.written):
        raise ValueError('Incomplete resource survey')
    digest=hashlib.sha256(raw)
    resources, views, descriptors, targets, contexts = {}, {}, defaultdict(dict), {}, {}
    pending=defaultdict(list)
    tagged=Counter()
    summary=Counter()
    samples=Counter()
    formats=Counter()
    traced=Counter()
    extra=Counter()
    shapes=Counter()
    unique=set()
    seq=0
    while block:=stream.read(1048576):
        digest.update(block)
        for key,_,ev,_,obj,dev,*v in RECORD.iter_unpack(block):
            if key!=seq+1:
                raise ValueError('Survey record gap')
            seq=key
            pair=(dev,obj)
            if ev==1 and v[0]!=0xb000:
                raise ValueError('Expected D3D11')
            if ev==2:
                for t in (resources,views,descriptors,targets,contexts):
                    for k in [k for k in t if k[0]==dev]:
                        del t[k]
                pending.pop(dev,None)
                tagged.pop(dev,None)
            elif ev==3:
                resources[pair]=(seq,tuple(v))
            elif ev==4:
                resources.pop(pair,None)
            elif ev==5:
                views[pair]=(v[0],resources.get((dev,v[0]),(0,))[0])
            elif ev==6:
                views.pop(pair,None)
            elif ev in (7,8,9):
                contexts[pair]=seq
                descriptors.pop(pair,None)
                targets.pop(pair,None)
            elif ev==24 and v[0]==16 and v[5]==2:
                if v[3]+v[4]>=128:
                    raise ValueError('Unsupported pixel shader resource slot')
                descriptors[pair][v[3]+v[4]]=views.get((dev,v[6]),(0,0)) if v[6] else None
            elif ev==10:
                if v[0]>8:
                    raise ValueError('Truncated attachment list')
                targets[pair]=(tuple(views.get((dev,k),(0,0)) if k else None
                                     for k in v[2:2+v[0]]),views.get((dev,v[1]),(0,0)) if v[1] else None)
            elif ev in (11,12) and v[0] and v[1]:
                def live(view):
                    if view and view[1] and resources.get((dev,view[0]),(0,))[0]==view[1]:
                        return view[1]
                    return 0
                colour,z=targets.get(pair,((),None))
                while colour and colour[-1] is None:
                    colour=colour[:-1]
                ps=descriptors[pair]
                inputs=tuple(live(ps.get(k)) for k in range(1+max((i for i,x in ps.items() if x),default=-1)))
                pending[dev].append(Event('draw',contexts.get(pair,0),tuple(map(live,colour)),live(z),inputs,
                                           v[0] if ev==11 and v[1]==1 else 0))
                if key in markers:
                    tagged[dev]+=1
            elif ev in (13,14):
                # A clear names a view. Its other parameters are values, never
                # a destination resource or a serialized copy dependency.
                view=views.get((dev,v[0]))
                target=view[1] if view and resources.get((dev,view[0]),(0,))[0]==view[1] else 0
                pending[dev].append(Event('clear colour' if ev==14 else 'clear depth',
                                          contexts.get(pair,0),(target,)))
            elif ev in (15,16,17):
                kind={17:'resolve',15:'copy'}.get(ev,'other')
                # Present's backbuffer may have no resource creation in this trace.
                # Give it the external handle only for the final resolve and Present.
                src=resources.get((dev,v[0]),(0,))[0]
                dst=resources.get((dev,v[1]),(-v[1] if ev==17 else 0,))[0]
                pending[dev].append(Event(kind,contexts.get(pair,0),(dst,),reads=(src,)))
            elif ev==18:
                rows=pending.pop(dev,[])
                why=ending(rows,resources.get((dev,v[1]),(-v[1],))[0])
                summary[why]+=1
                samples[why]+=tagged.pop(dev,0)
                if why in ('same scene','other scene targets'):
                    ids=[rows[-6].reads[0],rows[-7].depth,rows[-6].writes[0],*rows[-5].writes,rows[-4].writes[0]]
                    by_id={i:desc for (d,_),(i,desc) in resources.items() if d==dev}
                    if why=='other scene targets':
                        aux,clears,unknown=secondary(rows[:-6],ids[0],ids[1])
                        extra['frames_with_aux']+=bool(aux)
                        extra['frames_with_clears']+=bool(clears)
                        extra['with_both']+=bool(aux and clears)
                        extra['other_operations']+=unknown
                        extra['clears']+=clears
                        extra['aux_draws']+=len(aux)
                        unique.update(aux)
                        for target in aux:
                            desc=by_id.get(target)
                            key=(desc[5],desc[6],desc[9],desc[10]) if desc else ()
                            shapes[key]+=1
                    if any(i not in by_id for i in ids):
                        raise ValueError('Retired dependency before Present')
                    formats[tuple((by_id[i][5],by_id[i][6],by_id[i][9],by_id[i][10],by_id[i][2]) for i in ids)]+=1
                    traced[tuple(len(x.reads) for x in (rows[-5],rows[-2]))]+=1
    if h.written!=seq or digest.hexdigest()!=expected or sum(samples.values())!=len(markers):
        raise ValueError('Historical join failed')
    return dict(presents=sum(summary.values()),paths=summary,shield_contexts=samples,
                secondary=dict(extra,distinct=len(unique),width_height_format_samples=shapes.most_common()),
                width_height_format_samples_heap=formats.most_common(),
                bound_pixel_slots=traced.most_common(),scope='Resource bindings only. No ownership or mapped bytes.')


def audit():
    control=json.loads((ROOT/'docs/reconnaissance/evidence/20261027-shield-native-boundary.json').read_bytes())
    digest=control['origin_hashes'][RUN]
    raw=(ROOT/'artifacts/player-replacement/run217/shield-origins.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!='346e33ba715e79d7056171dc0835f8414873dd6b55c650da00affa5032cb6e4a':
        raise ValueError('Changed shield index')
    src=next(x for x in json.loads(raw) if x['run']==RUN)
    if src['trace_sha256'].lower()!=digest:
        raise ValueError('Index points to a different survey')
    with ZipFile(ROOT/'artifacts/d3d9-tuning/run204'/f'{RUN}-reviewed.zip') as z:
        with z.open(f'artifacts/remix-runtime/runs/{RUN}/broad.bin') as stream:
            return dict(source=RUN,sha256=digest,**profile(stream,digest,set(src['parent_sequences'])))


if __name__=='__main__':
    print(json.dumps(audit()))

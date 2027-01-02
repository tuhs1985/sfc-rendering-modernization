"""Cross-check a complete Run172 metadata stream. No game, extraction or pixel access."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools/recon'))
from analyze_render_families import Header,RECORD,validate,enum_values,effective_state,retire_pipeline

RUN='20261025-141645-535316-in-game'


def summarize(frames,markers):
    seen=set()
    stats=Counter(frames=0,frames_with_interleave=0,sampled_followed_on_context=0,
                  sampled_followed_on_same_views=0,max_following_opaque=0)
    for draws in frames:
        stats['frames']+=1
        stats['draws']+=len(draws)
        stats['max_frame_draws']=max(stats['max_frame_draws'],len(draws))
        tail=(len(draws)>=2 and draws[-2][1]==draws[-1][1] and
              all(r[2] is not None and r[2][-1]==0 and r[3]==n for r,n in zip(draws[-2:],(2,1))))
        stats['dual_then_single_tail']+=int(tail)
        opaque=Counter()
        by_target=Counter()
        interleaved=False
        for seq,context,views,colours,mode in reversed(draws):
            stats['multiple_colour_draws']+=int(colours>1)
            stats['unresolved_or_unbound']+=int(views is None)
            stats[mode]+=1
            key=(context,views)
            if mode=='opaque':
                opaque[context]+=1
                if views is not None and views[-1]:
                    by_target[key]+=1
            later=by_target[key]
            if mode=='additive' and later:
                interleaved=True
                stats['additive_before_opaque']+=1
            if seq in markers:
                if mode!='additive' or seq in seen:
                    raise ValueError('Changed or duplicate shield-context state')
                seen.add(seq)
                stats['sampled_before_tail']+=int(tail and seq<draws[-2][0] and context==draws[-2][1])
                stats['sampled_followed_on_context']+=int(opaque[context]>0)
                stats['sampled_followed_on_same_views']+=int(later>0)
                stats['max_following_opaque']=max(stats['max_following_opaque'],later)
        stats['frames_with_interleave']+=int(interleaved)
    if not markers or seen!=markers:
        raise ValueError('Missing sampled context')
    return dict(stats,sampled=len(seen))


def frames(stream,expected):
    """Only completed Present intervals. Tag bindings by view creation sequence."""
    raw=stream.read(128)
    h=Header.from_buffer_copy(raw)
    validate(h)
    if h.error or h.dropped or h.queued or h.attempts!=h.written or h.fileBytes!=128*(1+h.written):
        raise ValueError('Partial survey')
    digest=sha256(raw)
    types=enum_values('pipeline_subobject_type')
    ctx,pipes,views={},{},{}
    current=defaultdict(list)
    seq=0
    while block:=stream.read(1024*1024):
        digest.update(block)
        for key,_,event,_,obj,dev,*v in RECORD.iter_unpack(block):
            if key!=seq+1:
                raise ValueError('Missing survey event')
            seq=key
            pair=(dev,obj)
            if event==1 and v[0]!=0xb000:
                raise ValueError('Expected D3D11')
            if event==2:
                for table in (ctx,pipes,views):
                    for k in [k for k in table if k[0]==dev]:
                        del table[k]
                current.pop(dev,None)
            elif event==5:
                views[pair]=seq
            elif event==6:
                views.pop(pair,None)
                for (d,_),c in ctx.items():
                    if d==dev and c['depth']==obj:
                        c['depth']=0
            elif event in (7,8,9):
                ctx.pop(pair,None)
            elif event==29:
                pipes[dev,obj,v[0]]=v
            elif event==30:
                retire_pipeline(dev,obj,pipes,ctx)
            elif event==18:
                yield current.pop(dev,[])
            elif event in (10,11,12,20,21):
                c=ctx.setdefault(pair,dict(device=dev,pipeline={},dynamic={},depth=0,colour=(),birth=seq))
                if event==10:
                    if v[0]>8:
                        raise ValueError('Unrecorded colour slots')
                    c['colour']=tuple(v[2:2+v[0]])
                    c['depth']=v[1]
                elif event==20:
                    c['pipeline'][v[0]]=v[1]
                elif event==21:
                    c['dynamic'][v[0]]=v[1]
                elif v[0] and v[1]:
                    state=effective_state(c,pipes,types)
                    mode='opaque' if state[:4]==(1,1,1,0) else (
                        'additive' if state[:6]==(1,1,0,1,1,1) else 'other')
                    targets=tuple(views.get((dev,k)) if k else 0 for k in (*c['colour'],c['depth']))
                    count=sum(bool(k) for k in c['colour'])
                    known=count and None not in targets
                    current[dev].append((seq,(pair,c['birth']),targets if known else None,count,mode))
    if h.written!=seq or digest.hexdigest()!=expected:
        raise ValueError('Historical trace identity failed')


def audit():
    control=json.loads((ROOT/'docs/reconnaissance/evidence/20261027-shield-native-boundary.json').read_bytes())
    digest=control['origin_hashes'][RUN]
    path=ROOT/'artifacts/player-replacement/run217/shield-origins.json'
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!='346e33ba715e79d7056171dc0835f8414873dd6b55c650da00affa5032cb6e4a':
        raise ValueError('Run217 origin index changed')
    origin=next(x for x in json.loads(raw) if x['run']==RUN)
    if origin['trace_sha256'].lower()!=digest:
        raise ValueError('Cannot join Run217')
    with zipfile.ZipFile(ROOT/'artifacts/d3d9-tuning/run204'/f'{RUN}-reviewed.zip') as arc:
        with arc.open(f'artifacts/remix-runtime/runs/{RUN}/broad.bin') as stream:
            result=summarize(frames(stream,digest),set(origin['parent_sequences']))
    ref=next(r for r in control['trace_summaries'] if r['run']==RUN)
    if (result['sampled']!=ref['matched_context_draws'] or
            result['sampled_followed_on_context']!=ref['qualified_with_later_opaque']):
        raise ValueError('Run217 comparison changed')
    return dict(result,source=RUN,sha256=digest,scope='Recorded state and flush context only. No exclusive draw ownership.')


if __name__=='__main__':
    print(json.dumps(audit(),indent=2))

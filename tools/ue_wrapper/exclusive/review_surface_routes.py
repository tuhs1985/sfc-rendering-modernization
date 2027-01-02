"""Offline native WORK-001 route inventory. No input, loader or renderer changes.

Run with the documented Python and -B. The optional --library switch reads
the test copy's model library to look up position and BRK range fingerprints.
--details includes all texture rows. --ink adds the separate terminal replay.
--save keeps the full report in the experiment area. No suppression.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

import operation_trace as op
from operation_trace import demand
import work_join
import review_operations
import review_ship_spans as spans
from gameplay_mcp import catalog, work
from gameplay_mcp.primary import dv, models, storage, Snapshot
from gameplay_mcp.recording import timing
from surface_routes import continuous, matches, Targets
from terminal_candidates import TerminalStudy, compare_ink

# The replay catalogue omits game art. Check these additional private inputs
# separately, never ingest asset paths from replay data or expose them via MCP.
ASSETS={
    1: ('ea54dd5afadf97f6c8ccf48eece83c228988ad84d7ecb27b0d2e648ac8296d74',
        '8a374183a35365e87358ac985aa001929fe2943381e98025426145ba981a8332'),
    2: ('234063c3f86a35d7b6b9e7a321d1b34d0a85f9961304343ceed5e38a7ad8a8d4',
        'af503e09be8e76b4394a7e62127a1b6a7befb060514eaeac4a9cfa192a9d48a5')
}


def assets(run):
    result={}
    for rev,digests in ASSETS.items():
        parts=[]
        for ext,digest in zip(('bin','json'),digests,strict=True):
            path,n=catalog._regular(run,f'gate/LIVE-SCENE-001-asset-{rev}.'+ext)
            with path.open('rb') as stream:
                data=stream.read(n+1)
            demand(len(data)==n and hashlib.sha256(data).hexdigest()==digest,'Mesh or references changed')
            parts.append(data)
        mesh=spans.decode_mesh(*parts)
        points=np.column_stack((mesh['points'],np.ones(len(mesh['points']))))
        result[rev]=(mesh,points,spans.geometry(mesh,parts[0]))
    return result


def prediction(data,pose,view):
    """Face order and material boundaries only. Never guess a clipped triangle."""
    _,points,(anchors,normals,layers)=data
    camera,projection=np.reshape(view[:32],(2,4,4))
    mv=camera@np.reshape(pose,(4,4))
    clip=points@(projection@mv).T
    x,y,z,w=clip.T
    if (not np.isfinite(clip).all() or np.any(w<=0) or np.any(np.abs(x)>w)
            or np.any(np.abs(y)>w) or np.any(z<0) or np.any(z>w)):
        return None
    eye=np.linalg.solve(mv,[0.,0.,0.,1.])[:3]
    facing=np.einsum('ij,ij->i',normals,eye-anchors)>0
    if not facing.any():
        return None
    result=[]
    for layer in layers:
        ids=layer[facing]
        start=np.r_[0,np.flatnonzero(np.diff(ids))+1]
        result.append(list(zip(ids[start].tolist(),(3*np.diff(np.r_[start,len(ids)])).tolist())))
    return result


class Patterns:
    def __init__(self,meshes,thread):
        self.meshes=meshes
        self.thread=thread
        self.seen={}
        self.bindings={}
        self.counts=Counter()
        self.examples={}

    def fit(self,main,call,header,view):
        stats=self.counts
        stats['submitted']+=1
        if not call.revision:
            stats['missing_revision']+=1
            return None
        data=self.meshes[call.revision]
        spans.check_source(data[0],call.owner,self.thread,header.frame)
        pose=dv.model(call.pose)
        demand(pose and view,'Missing transform')
        layers=prediction(data,pose,view)
        if not layers:
            stats['outside_or_ambiguous']+=1
            return None
        a,b=layers
        hits=matches(main,a+b)
        key=(header.epoch,call.owner,call.revision)
        old=self.seen.get(key)
        self.seen[key]=(header.frame,pose,view,a+b)
        if old and old[0]+1==header.frame and old[1:3]!=(pose,view):
            stats['changed_pose_or_view']+=1
            stats['previous_also_fits']+=int(bool(matches(main,old[3])))
        stats['reversed_also_fits']+=int(bool(matches(main,b+a)))
        if len(hits)!=1:
            stats['ambiguous' if hits else 'no_fit']+=1
            return None
        lo,hi,bound=hits[0]
        stats['unique']+=1
        stats['extra_translator_cuts']+=hi-lo-len(a)-len(b)
        stats['indices']+=sum(e.f for e in main[lo:hi])
        stats['begins_before_entry']+=int(main[lo].tick<call.tick)
        stats['ends_after_scene']+=int(main[hi-1].tick>header.finish)
        for material,texture in bound.items():
            source=key+(material,)
            if source not in self.bindings:
                self.bindings[source]=texture
            else:
                stats['repeat_bindings']+=1
                stats['changed_bindings']+=int(self.bindings[source]!=texture)
        self.examples.setdefault(str(call.owner),dict(frame=header.frame,ordinal=call.ordinal,
            first_main_draw=lo+1,last_main_draw=hi,indices=sum(e.f for e in main[lo:hi])))
        return lo,hi,'candidate_'+str(call.owner)

    def labels(self,main,entry):
        if not entry or not entry[3]:
            return ['outside_models']*len(main)
        f,_,cams,calls,_,_=entry
        fits=[]
        for call in calls:
            if call.kind==dv.PRIMARY:
                result=self.fit(main,call,f,cams['draw'])
                if result:
                    fits.append(result)
        if not fits:
            return ['other_models' if not f.primary else 'unresolved']*len(main)
        if any(a[1]>b[0] for a,b in zip(fits,fits[1:])):
            self.counts['overlap_or_reorder']+=1
            return ['unresolved']*len(main)
        # Keep observations beside an unresolved primary and around a BRK
        # burst separate. Neither the neighboring texture nor an earlier mesh
        # supplies a missing identity. The supplement verifies paired fragments.
        prefix='before'
        suffix='after'
        if any(c.kind==dv.PRIMARY and not c.revision for c in calls):
            suffix='after_fit_with_missing_revision'
        if any(c.kind==dv.UNRESOLVED and c.ordinal<next(t.ordinal for t in calls if t.kind==dv.PRIMARY)
               for c in calls):
            prefix='before_fit_with_extra_models'
        result=[prefix]*fits[0][0]
        for lo,hi,tag in fits:
            result+=['between']*(lo-len(result))+[tag]*(hi-lo)
        return result+[suffix]*(len(main)-len(result))


def index_scenes(files,packets,hz):
    source=Snapshot(files)
    scenes=storage.load(source,'outer-scenes')
    owners=storage.load(source,'owner-draws')
    extra=storage.load(source,'model-draws')
    meta=json.loads(files['outer-scenes.json'])
    demand(models.compare(scenes,owners,extra)==meta['models'],'Model route mismatch')
    entries=list(dv.journal(scenes,owners))
    stamps=[row[0] for row in timing.ROW.iter_unpack(files['image-timing.bin'])]
    control=review_operations.account(packets,stamps,entries,hz)
    aligned=work_join.correlate(packets,entries)
    demand(len(entries)==len(aligned),'Unlinked outer scene')
    by_seq={e[0].seq:e for e in entries}
    return {k:by_seq[v.seq] for k,v in aligned.items()},control


def survey(events,packet,entry,pattern,book,counts,main_targets,cpu,terminal,extra):
    pair=work_join.check_pair(events,packet)
    demand(pair or entry is None or not entry[3],'Unresolved conversion during a model scene')
    primary=next((e.a for e in events if e.op==6),0) if pair else 0
    roles={}
    main=[]
    for ev in events:
        if ev.op not in (1,2):
            continue
        if not pair:
            roles[id(ev)]='exception'
        elif id(ev) in pair:
            roles[id(ev)]='conversion'
        elif ev.a!=primary:
            roles[id(ev)]='texture'
        else:
            demand(not ev.c and ev.b and ev.g==1 and not ev.flags,'Unknown scene attachment or draw')
            main.append(ev)
    if main:
        demand(entry and entry[3] and len({e.b for e in main})==1,'Unverified main stream')
        continuous(events,main[0],main[-1])
        main_targets[(primary,main[0].b)]+=1
        labels=pattern.labels(main,entry)
        for ev,label in zip(main,labels,strict=True):
            roles[id(ev)]=label
    if pair:
        cpu['roundtrips']+=1
        cpu['with_models']+=bool(main)
        cpu['read_before_write']+=int(packet.read<packet.write)
    for i,e in enumerate(events,1):
        label=roles.get(id(e),'other')
        if e.op in (1,2):
            counts[op.OPS[e.op]][label]+=1
            if label not in ('texture','exception','conversion'):
                demand(book.viewport==[packet.width,packet.height],'Different main viewport')
        book.observe(e,i,label)
    if main:
        terminal.observe(main,entry,book.outputs)
        if extra:
            extra.observe(main,labels,entry,pattern.bindings,book.outputs)


def summary(report):
    rows=report['targets']
    inputs=Counter()
    positions=Counter()
    cross=Counter()
    first=Counter()
    paths=Counter()
    for row in rows:
        uses=row['positions']
        hits=any(k.startswith('candidate_') for k in uses)
        other=any(not k.startswith('candidate_') for k in uses)
        cross['both' if hits and other else 'candidate_only' if hits else 'other_only']+=1
        first[next(iter(uses))]+=1
        paths[','.join(sorted(uses))]+=1
        positions.update(uses)
        inputs[','.join(str(i['slot'])+'='+i['last'] for i in row['inputs'])]+=1
    report.update(groups=cross,first_binding=first,by_position=positions,position_sets=paths,
        input_histories=inputs,display_intervals=len({r['produced'][0] for r in rows}),
        boxed_after_clear=sum(r['boxed_upload'] and r['prior'][0]=='clear' for r in rows),
        initial_sources=len({r['inputs'][0]['resource'] for r in rows}),
        slot_zero_only=sum(r['slots']=={0:r['bindings']} for r in rows),
        after_last_display=sum(r['retired'][0]>report['intervals'] for r in rows))


def lookup(run,files,meshes):
    # Compare to the current local library only. A position match does not
    # supply the missing revision, draw result, material contents or UI role.
    import review_origins as origins
    meta=json.loads(files['outer-scenes.json'])
    review=dict(models=meta['models'],admission=meta['draws'],
        assets=[dict(revision=i,owner=m['header'][4],mesh_sha256=m['packet_sha256'],
                     ship=Path(m['refs']['model_filename']).stem)
                for i,(m,_,_) in meshes.items()])
    return origins.examine(catalog.RUNS/run.name,review,origins.b.TEST/'Assets/Models')


def review(library=False,details=False,ink=False):
    run,files=catalog.snapshot('work-001')
    result=json.loads(files['result.json'])
    route=result['layer_route']
    work.verify_trial(json.loads(files['manifest.json']),result,route,files)
    closed,packets,stats=work.open_trace(files,route,result['work_trace'],
                                        retired_buffers=run.retired_buffers)
    demand(not stats['unsupported'] and not stats['flags'],'Unobserved operation or context')
    tail=memoryview(closed.obj)[len(closed):]
    # Verify the retained strict failure independently. Never issue a pass in its place.
    try:
        op.review_tail(closed,tail,len(packets),False)
    except ValueError as error:
        demand(str(error)=='Unbound work after last display','Unexpected shutdown failure')
    else:
        raise ValueError('Strict tail result has changed')
    scenes,control=index_scenes(files,packets,route['hz'])
    meshes=assets(run)
    patterns=Patterns(meshes,route['thread'])
    terminal=TerminalStudy()
    extra=None
    if library:
        import review_origins as origins
        from surface_correlations import Correlations
        local=lookup(run,files,meshes)
        extra=Correlations(origins.b.TEST/'Assets/Models',local,
                           storage.load(Snapshot(files),'model-draws'),meshes)
    counts=defaultdict(Counter)
    targets=Counter()
    cpu=Counter()
    book=Targets()
    for i,(events,packet) in enumerate(zip(op.frames(closed),packets,strict=True)):
        survey(events,packet,scenes.get(i),patterns,book,counts,targets,cpu,terminal,extra)
    for j,fields in enumerate(op.EVENT.iter_unpack(tail),1):
        book.observe(op.Event(*fields),j,'shutdown')
    report=book.report()
    report['intervals']=len(packets)
    demand(sum(sum(v.values()) for v in counts.values())==stats['draw_ranges']==control['observed']['draws']
           and report['count']==stats['different_target_draws'] and cpu['roundtrips']==stats['routes']
           and patterns.counts['submitted']==control['source']['primary'],'Incomplete route inventory')
    summary(report)
    if not details:
        report.pop('targets')
    output=dict(run=run.name,snapshot=run.digest,assets=ASSETS,draws=counts,observed=stats['draw_ranges'],
        cpu=cpu,patterns=patterns.counts,examples=patterns.examples,textures=report,
        attachments=[dict(colour=k[0],depth=k[1],intervals=n) for k,n in targets.items()],
        model_routes=json.loads(files['outer-scenes.json'])['models']['routes'],
        shutdown=stats['after_present'],strict_review_passed=False,
        accepted_native_ranges=None,actual_shader_reads=None,cpu_edit_intent=None,
        verified_gpu_execution=False,suppression_allowed=False,
        scope='First-pass hypotheses. No inferred owner, HUD identity or GPU completion.')
    output['terminal']=terminal.report()
    if extra:
        output['library']=local
        supplement=extra.report(patterns,book)
        predicted=sum(n for k,n in counts['indexed'].items() if k.startswith('candidate_'))
        demand(supplement['main']==predicted+sum(supplement['attempts'].values())+supplement['remaining']
               and supplement['main']+report['count']+sum(counts['draw'][tag] for tag in ('exception','conversion'))
               ==output['observed'],'Missing or overlapping draw interval')
        output['supplement']=supplement
    if ink:
        output['earlier_ink']=compare_ink(catalog.RUNS/'20261231-194617-495076-in-game')
    return output


def save(output):
    from experiment_storage import preflight
    data=json.dumps(output,indent=2,allow_nan=False).encode()
    demand(len(data)<=1024**2 and 'targets' in output['textures'],'Expected a bounded full inventory')
    digest=hashlib.sha256(data).hexdigest()
    folder=catalog.ROOT/'artifacts/ue-exclusive/operations/routes'
    path=folder/('work-001-'+digest[:12]+'.json')
    demand(path.resolve()==path,'Unexpected report location')
    if not path.exists():
        preflight(2*1024**2)
        folder.mkdir(exist_ok=True)
        with path.open('xb') as file:
            file.write(data)
    demand(path.stat().st_size==len(data) and path.read_bytes()==data,'Report collision')
    return dict(path=str(path),sha256=digest)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--library',action='store_true')
    parser.add_argument('--details',action='store_true')
    parser.add_argument('--ink',action='store_true')
    parser.add_argument('--save',action='store_true')
    args=parser.parse_args()
    output=review(args.library,args.details or args.save,args.ink)
    print(json.dumps(save(output) if args.save else output,indent=2,allow_nan=False))

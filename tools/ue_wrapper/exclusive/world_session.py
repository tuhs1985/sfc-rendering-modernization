"""After exit, replay one --world skirmish on private UE targets.
Use 'control' to exercise the same path with labelled fixture operations.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
import world_replay as world
import world_ink as ink
import world_layers as layers
import world_commands as commands
import world_scenery as scenery
import render_scenery as sky
import render_world as render
import stage_world
from world_replay import require,sha
from contact_trace import WORLD_PROBE
from runtime_context import CONTEXT
from source_reader import SourceReader

C=world.contact


def sealed(folder,names):
    result={}
    for name in sorted(names):
        path=folder/name
        require(path.resolve()==path and path.is_file() and path.stat().st_size<=128*1024**2,
                'Unrecognized replay evidence')
        result[name]=sha(path)
    return result


def control(view,faces):
    """Put a line and labels across UE content to exercise both occlusion and text."""
    x,y,w,h=view['viewport']
    points=[(i,x+w*f,y+h/2,.95,0xff006699,0,0,0) for i,f in enumerate((0.05,0.95))]
    ops=[dict(kind='grid',points=points)]
    # Two triangles at opposite ends of the depth range over the same screen area.
    for z in (0.,1.):
        coords=((x,y),(x+w,y),(x+w,y+h),(x,y),(x+w,y+h),(x,y+h))
        pts=[(i,u,v,z,0xffffffff,1.,0.,0.) for i,(u,v) in enumerate(coords)]
        ops.append(dict(kind='shield',points=pts))
    for x,y,w,h,colour,clip,mask in ink.layout(faces,True):
        ops.append(dict(kind='letter',role=2,mode=28,x=x,y=y,w=w,h=h,colour=colour,
                        clip=clip,key=commands.fingerprint(mask),generation=1,image=1))
    return dict(scene=view['scene'],operations=ops,misses={})


def pick_effect(counts,kind):
    # On equal hits, prefer the following complete grid to an initial
    # trigger that started in the middle of a draw sequence.
    return max((k for k,c in counts.items() if c[kind]),
               key=lambda k:(counts[k][kind],bool(counts[k]['grid'])),default=None)


def select(fleet,items):
    """Choose at most eight different poses, favoring successful real operations."""
    candidates={}
    reasons=Counter()
    for frame,row in sorted(fleet.views.items()):
        sample=items.get(row['scene'])
        if sample is None:
            continue
        if not row['native_interval'] or not row['pose'] or row['pieces']:
            reasons['incomplete_or_fragment']+=1
            continue
        draws=list(C.primary.placements(fleet,row))
        if not draws or len({d[0] for d in draws})!=len(draws):
            reasons['unqualified_membership']+=1
            continue
        counts=Counter(p['kind'] for p in sample['operations'])
        candidates[frame]=(counts,tuple(row['pose'][32:36]))
    require(candidates,'No eligible ship and command samples in the same view')
    selected=set()
    for kind in ('shield','drone','pause','letter','grid'):
        frame=pick_effect({k:c[0] for k,c in candidates.items()},kind)
        if frame is not None:
            selected.add(frame)
    seen=set()
    for frame,(_,vp) in candidates.items():
        if vp not in seen and len(selected)<7:
            selected.add(frame)
            seen.add(vp)
    selected.add(max(candidates))
    return sorted(selected),dict(eligible=len(candidates),excluded=reasons)


def inputs(name,faces,*,reader=None,extra=()):
    if name=='control':
        require(reader is None and not extra,'No recorded commands in the synthetic control')
        fleet,boundary,route,session=world.recording()
        frames=[1400,1549,2800]
        require(max(frames)<boundary['retired_frame'],'Wrong control battle')
        views=world.select(world.samples(fleet,frames),boundary['retired_frame'],{1:1,2:2})
        samples={v['scene']:control(v,faces) for v in views}
        skies,stats=scenery.submissions()
        return (world.RUN,route,session,views,samples,skies,
                dict(controlled=True,trace=world.TRACE_SHA,sky=stats,actual_commands=False),{})
    require(re.fullmatch(r'\d{8}-\d{6}-\d{6}-in-game',name),'Use a completed --world recording name')
    folder=world.RUN.parent/name
    require(folder.resolve()==folder,'Unexpected recording path')
    names=C.catalog.Run(name,'005','').required()
    names={k for k in names if not k.startswith('performance/')}
    pins=sealed(folder,names|{'source-ops.z','source-ops.json','graphics-ops.json'})
    data={k:(folder/k).read_bytes() for k in names}
    manifest=json.loads(data['manifest.json'])
    require(manifest['probe']==WORLD_PROBE and manifest['scene_missions']==1,'Expected one world sample')
    samples=commands.Samples() if reader is None else reader
    report=C.review(folder,samples=samples)
    require('mcp' in report and report['mcp']['boundary']['missions']==1 and
            not (set(report['source']['gaps'])-{'source_placement'}) and
            not any(report['source']['limits'][k] for k in ('other_thread','outstanding','lost')),
            'Incomplete native scene or MCP evidence')
    route=json.loads(data['layer-route.json'])
    trace=json.loads(data['zoom-poses.json'])
    offers=C.recording.read_offers(data['zoom-poses.bin'],trace)
    images=list(C.recording.timing.ROW.iter_unpack(data['image-timing.bin']))
    fleet=C.primary.Primary(data,route['pid'],route['hz'],dict(missions=1),route,images,offers)
    frames,stats=select(fleet,samples.items)
    if extra:
        frames=sorted(set(frames).union(extra))
        require(len(frames)<=16 and all(k in fleet.views and
                fleet.views[k]['scene'] in samples.items for k in frames),'Missing sampled command scene')
    poses=world.samples(fleet,frames)
    revisions={i:r for row in poses for i,r,*_ in row.placements}
    require(all(i==v and 0<i<=0x7fffffff for i,v in revisions.items()),'Unsupported owner or revision')
    views=world.select(poses,None,revisions,one_mission=True)
    store=C.primary.Snapshot(data)
    skies,scene=scenery.submissions(lambda k:C.storage.load(store,k))
    info=dict(controlled=False,actual_commands=True,sky=scene,selection=stats,
              observer=report['receipt'],journal=report['source']['commands'],
              mcp_views=report['mcp']['scenes'],unverified=report['unverified'])
    return folder,route,manifest['source_session'],views,samples.items,skies,info,pins


def prepare(tmp,folder,views,route,session,baseline):
    keys=sorted({p['revision'] for v in views for p in v['draws']})
    if baseline:
        world.inputs([f'gate/LIVE-SCENE-001-asset-{i}.{ext}' for i in range(1,5)
                      for ext in ('bin','json')],world.MESH_SHA)
    pins=sealed(folder,[f'gate/LIVE-SCENE-001-asset-{i}.{ext}' for i in keys for ext in ('bin','json')])
    reader=SourceReader(SimpleNamespace(name=session,retain_assets=False,break_models=False),
                        CONTEXT.game_root,route['pid'])
    defs=tmp/'definitions'
    try:
        for i in keys:
            root=folder/f'gate/LIVE-SCENE-001-asset-{i}'
            _,mesh,asset=reader._prepare_transfer(i,root.with_suffix('.bin').read_bytes(),
                                                 root.with_suffix('.json').read_bytes())
            require(mesh['header'][5]==route['thread'] and asset and
                    (not baseline or asset.content==world.CONTENTS[i-1]),'Changed asset or thread')
            reader._admit_prepared(i,mesh,asset)
        revisions={info[1]:k for k,info in reader.revisions.items()}
        require(revisions=={i:i for i in keys},'Changed revision bindings')
        files=world.publish(defs,reader,revisions,route,session,views)
    finally:
        reader.close()
    require(pins==sealed(folder,pins),'Model packets changed during transfer')
    return defs,{a['owner_epoch']:a for a in (sky.read_json(defs/file) for file in files)},pins


def capture(tmp,defs,views,skies):
    original=render.inventory_files(defs)
    out=tmp/'ships'
    out.mkdir()
    code=render.launch(defs,out)
    render.outcome(code,{p.name for p in out.iterdir()},views)
    require(render.inventory_files(defs)==original,'Ship assets changed')
    selected=sky.select(views,skies,sample_frames=[v['frame'] for v in views])
    require(len(selected)==1,'Unexpected background change')
    key,track=next(iter(selected.items()))
    evidence=sky.shoot(tmp,key,track)
    return evidence,{v['frame']:v for v in track}


def rgb(pixels):
    return np.frombuffer(pixels,np.uint8).reshape(1080,1920,4)[:,:,2::-1].copy()


def compose(tmp,out,view,assets,header,sky_report,sky_view,sample,masks,control_trial,*,art=None,isolated=None):
    k,seq=view['frame'],view['scene']
    require(seq==sample['scene']==sky_view['scene'],'Mismatched sampling clock')
    stem=f'scene-{seq}'
    ships=tmp/'ships'
    render.receipt(view,(ships/(stem+'.txt')).read_text(encoding='utf8'),0)
    planes=[render.unpack((ships/f'{stem}.{ext}.z').read_bytes()) for ext in ('bgra','depth','ids')]
    backdrop=render.unpack((tmp/f'sky-1/{stem}.bgra.z').read_bytes())
    uv=sky.check_uv(sky_report,sky_view,backdrop)
    require(not uv['unexplained'] and (uv['coloured'] or uv['verified_black_triangles']),
            f"Sky mismatch at {k} {uv}")
    plain=render.resolve(header,assets,view,planes)
    # Projected bounding boxes are a strong test of the disjoint reference
    # views. In an arbitrary live view clipping and occlusion remain possible.
    diagnostics={}
    try:
        diagnostics=render.check_pixels(view,assets,planes,plain,isolated=isolated)
    except ValueError as error:
        if control_trial or art is not None:
            raise ValueError(f"Frame {k} failed placement checks. {error}") from error
        diagnostics['unverified_bounds']=str(error)
    path=tmp/'foreground.png'
    Image.fromarray(rgb(plain)).save(path)
    base=render.resolve(header,assets,view,planes,backdrop)
    commands=sample['operations']
    grid,lines=layers.grid(backdrop,view['viewport'],commands)
    with_grid=render.resolve(header,assets,view,planes,grid)
    for actual,sky_layer in ((base,backdrop),(with_grid,grid)):
        test=sky.composition(view,actual,sky_layer,path)
        require(not test['inside_changed'] and not test['outside_changed'],'Failed UE layer separation')
    a=np.frombuffer(base,np.uint8).reshape(1080,1920,4)
    b=np.frombuffer(with_grid,np.uint8).reshape(a.shape)
    diff=(a[:,:,:3]!=b[:,:,:3]).any(axis=2)
    require(np.array_equal(a[:,:,3],b[:,:,3]) and not np.any(diff&(a[:,:,3]==255)),
            'Foreground or coverage changed')
    lines['visible_pixels']=int(diff.sum())
    effects=layers.effect_coverage(view,planes[1],commands)
    preview,text=layers.labels(rgb(with_grid),commands,masks)
    if control_trial:
        shape=effects['shield']
        require(shape['nearer_or_equal'] and shape['behind'] and shape['no_hull'] and
                lines['visible_pixels'] and text['modified_pixels'] and text['painted']+
                text.get('clipped_or_blank',0)==35,'Missing fixture contribution')
    images={}
    outputs=[('world',rgb(base)),('commands',preview)]
    candidate={}
    if art is not None:
        import world_effects
        start=rgb(with_grid)
        result,by_family=world_effects.draw(start,view,planes[1],commands,art)
        after,labels=layers.labels(result,commands,masks)
        require(labels.get('painted')==text.get('painted'),'Text coverage changed over effects')
        pixels=int(np.count_nonzero(np.any(after!=preview,axis=2)))
        require(bool(by_family)==bool(pixels),'Missing or invented effect contribution')
        if pixels:
            outputs.append(('candidate',after))
        candidate=dict(effects=by_family,before_text=int(np.count_nonzero(
                       np.any(result!=start,axis=2))),after_text=pixels)
    for label,pixels in outputs:
        output=out/f'{label}-{k:04}.png'
        with output.open('xb') as f:
            Image.fromarray(pixels).save(f,format='PNG')
        images[output.name]=sha(output)
    return dict(frame=k,scene=seq,viewport=view['viewport'],sky_check=uv,grid=lines,texture_dependent=effects,
                **(dict(candidate=candidate) if candidate else {}),
                letters=text,misses=sample['misses'],assets=diagnostics,files=images,
                opaque_foreground=test['inside'],fractional=test['edge'],mixed_error=test['max_blend_error'])


def run(source,name,*,encounter=False):
    require(re.fullmatch('sample-[0-9]{3}',name),'Expected a new sample number')
    out=world.LAB/name
    require(out.resolve()==out and not out.exists(),'Choose a fresh sample folder')
    world.preflight(740*1024**2)
    before=stage_world.verify(),sha(render.RESOLVE),sha(world.PROFILE)
    require(before[2]==world.PROFILE_SHA,'Appearance reference changed')
    faces=ink.catalog()
    masks=commands.lookup(faces)
    reader=art=None
    extra=()
    if encounter:
        import world_encounter,world_effects
        require(source==world_encounter.RUN,'Use CONTACT-003 for the encounter control')
        reader=world_encounter.Contact()
        extra=(2784,3168,3264,3360)
        art=world_effects.catalog()
    folder,route,session,views,samples,skies,details,pins=inputs(source,faces,reader=reader,extra=extra)
    if encounter:
        models,stats=world_encounter.index(folder,reader)
        details.update(extra_models=stats,candidates=world_effects.SOURCES,exact_effect_pixels=False,
                       effect_method='Local sample, bilinear flipped V, depth-tested additive, no depth writes')
        print('Independent placements',stats,flush=True)
    out.mkdir()
    results=[]
    with TemporaryDirectory(dir=world.LAB,prefix='world-control-') as temp:
        tmp=Path(temp)
        defs,assets,packets=prepare(tmp,folder,views,route,session,details['controlled'])
        if encounter:
            additional,omitted=world_encounter.include(defs,session,views,models,skies)
            require(not assets.keys()&additional.keys(),'Conflicting temporary owner')
            assets.update(additional)
            details['omitted_models']=omitted
        materials=render.inventory_files(defs)
        report,track=capture(tmp,defs,views,skies)
        isolated=world_encounter.isolated_waypoints(tmp,assets,views) if encounter else {}
        if encounter:
            details['waypoint_material']='MATS RGBA bytes as solid albedo, UE lighting. Unverified native appearance.'
        with render.geometry(assets) as header:
            for view in views:
                result=compose(tmp,out,view,assets,header,report,track[view['frame']],
                               samples[view['scene']],masks,details['controlled'],art=art,
                               isolated=isolated.get(view['scene']))
                results.append(result)
                if encounter:
                    print('Candidate',result['frame'],result['candidate']['after_text'],flush=True)
                else:
                    print(result['frame'],result['grid'],result['letters'],result['texture_dependent'])
    sky.validate_track([row['sky_check'] for row in results])
    if encounter:
        world_effects.catalog()
        require({k for r in results for k in r['candidate']['effects']}==world_effects.SOURCES.keys(),
                'Did not exercise every effect family')
    pinned={**pins,**packets}
    require(sealed(folder,pinned)==pinned and
            before==(stage_world.verify(),sha(render.RESOLVE),sha(world.PROFILE)),'Changed proof inputs')
    world.preflight()
    with (out/'results.json').open('x',encoding='utf8') as f:
        json.dump(dict(source=folder.name,sample=details,views=results,inputs=pinned,
                       definitions=materials,host=before[0],helper=before[1],profile=before[2],
                       original_pixels=False,suppression=False,effects_drawn=encounter,complete_hud=False),f,indent=2)


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('Usage: world_session.py <control|closed-run-name> sample-NNN')
    run(*sys.argv[1:])

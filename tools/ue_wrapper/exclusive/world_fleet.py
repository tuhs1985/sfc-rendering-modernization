"""Draw repeated primary submissions in the closed fleet-005 on independent UE targets.

An occurrence slot exists to satisfy the isolated host's one-transform-per-ID
protocol only. The original owner, revision and ordinal are checked before
allocating it. No claims about fighter identity between frames.
"""
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
import world_session as s
from world_session import C,world,render,sky,require,sha

FRAMES=(529,530,625,1250,1580,2300)
PACKETS='65ff037993612c3964b6eaa46b1695eb1d68a297b05a06677a9a3ae02f95e826'


def schedule(rows):
    """Use only an exact source revision in the current view, never a future one."""
    revisions={}
    slots={}
    single=[]
    for row in rows:
        counts=Counter()
        draws=[]
        for pose in row.placements:
            owner,revision,ordinal,model,*_=pose
            require(owner and revision and ordinal and model and
                    revisions.setdefault(owner,revision)==revision,'Missing or changed revision')
            counts[owner]+=1
            key=(owner,revision,counts[owner])
            slot=slots.setdefault(key,len(slots)+1)
            draws.append((slot,slot,*pose[2:]))
        single.append(SimpleNamespace(**{**vars(row),'placements':draws}))
    require(len(revisions)==len(set(revisions.values())) and len(slots)<=256,'Ambiguous asset or slot overflow')
    v=world.select(single,None,{k:k for k in slots.values()},one_mission=True)
    for a,b in zip(rows,v,strict=True):
        require(len(a.placements)==len(b['draws']) and all(
            p[2]==draw['ordinal'] and world.matrix(p[3])==draw['model']
            for p,draw in zip(a.placements,b['draws'],strict=True)),'Changed pose or draw order')
    return v,slots,revisions


def source():
    run,files=C.catalog.snapshot('fleet-005')
    path=world.RUN.parent/run.name
    route=json.loads(files['layer-route.json'])
    session=json.loads(files['manifest.json'])['source_session']
    trace=json.loads(files['zoom-poses.json'])
    offers=C.recording.read_offers(files['zoom-poses.bin'],trace,poses=False)
    images=list(C.recording.timing.ROW.iter_unpack(files['image-timing.bin']))
    fleet=C.primary.Primary(files,route['pid'],route['hz'],dict(missions=1),route,images,offers)
    first,*rows=world.samples(fleet,(528,*FRAMES))
    require(first.frame==528 and len(first.placements)==151 and sum(t[1]==0 for t in first.placements)==4,
            'Expected incomplete preceding frame')
    try:
        schedule([first])
    except ValueError as error:
        require(str(error)=='Missing or changed revision','Different predecessor failure')
    else:
        raise ValueError('Accepted pending primary')
    views,slots,revisions=schedule(rows)
    require(len(slots)==151 and len(revisions)==65 and len(views[0]['draws'])==151 and
            views[0]['frame']==529,'Wrong fleet peak')
    pins=s.sealed(path,[f'gate/LIVE-SCENE-001-asset-{i}.{ext}'
                        for i in range(1,68) for ext in ('bin','json')])
    require(hashlib.sha256(json.dumps(pins,sort_keys=True).encode()).hexdigest()==PACKETS,'Changed fleet packets')
    store=C.primary.Snapshot(files)
    skies,stats=s.scenery.submissions(lambda k:C.storage.load(store,k))
    # Include only primaries in this control. Preserve the inventory of omissions.
    extra=defaultdict(Counter)
    for seq,frame,ordinal,kind,*rest in s.scenery.review_models.ROW.iter_unpack(C.storage.load(store,'model-draws')):
        if frame in FRAMES and kind!=4:
            extra[frame][str(kind)]+=1
    return path,route,session,pins,rows,views,slots,revisions,skies,stats,extra


def definitions(temp,path,route,session,rows,views,slots,revisions):
    reader=s.SourceReader(SimpleNamespace(name=session,retain_assets=False,break_models=False),
                          s.CONTEXT.game_root,route['pid'])
    folder=temp/'definitions'
    try:
        for owner,revision in sorted(revisions.items()):
            f=path/f'gate/LIVE-SCENE-001-asset-{revision}'
            meta=f.with_suffix('.json').read_bytes()
            first=min(v.frame for v in rows if any(p[0]==owner for p in v.placements))
            require(json.loads(meta)['frame']<=first,'Future asset')
            _,mesh,asset=reader._prepare_transfer(owner,f.with_suffix('.bin').read_bytes(),meta)
            require(mesh['header'][5]==route['thread'] and getattr(asset,'content',None),
                    f'Unavailable owner {owner}, revision {revision}')
            reader._admit_prepared(revision,mesh,asset)
        require(all(reader.revisions[r][1]==o for o,r in revisions.items()),'Asset identity changed')
        originals=[]
        for row,v in zip(rows,views,strict=True):
            draws=[dict(d,owner=p[0],revision=p[1]) for d,p in zip(v['draws'],row.placements,strict=True)]
            originals.append(dict(v,draws=draws))
        # First use the normal publisher with the unmodified owner and revision.
        names=world.publish(folder,reader,revisions,route,session,originals)
    finally:
        reader.close()
    assets={}
    by_owner={o:[] for o in revisions}
    for (owner,revision,rank),slot in slots.items():
        by_owner[owner].append((slot,rank))
    for name in names:
        original=folder/name
        item=sky.read_json(original)
        owner=item['owner_epoch']
        require(item['asset']['revision']==revisions[owner],'Different source asset')
        for slot,rank in by_owner[owner]:
            frames=[world.frame_for(v,d) for v in views for d in v['draws'] if d['owner']==slot]
            # References always name the whole original geometry, never another clone.
            if rank==1:
                target=original
                copy=dict(item)
            else:
                target=folder/f'formation-{slot}.json'
                copy={k:item[k] for k in ('proof_schema','session','source_binding','source_packet',
                                           'source_packet_sha256')}
                copy['asset_reference']=item.get('asset_reference',name)
            copy.update(owner_epoch=slot,asset=dict(item['asset'],revision=slot),frames=frames,
                        source_scope='Fleet fixture only. Slot is a local occurrence, not a persistent identity.')
            require(frames and (rank==1 or not target.exists()),'Unexpected alias')
            target.write_text(json.dumps(copy,separators=(',',':'),allow_nan=False),encoding='utf8')
            assets[slot]=copy
    require(set(assets)==set(slots.values()) and len(list(folder.glob('*.json')))==len(slots),
            'Not all formation positions were published')
    return folder,assets


def centres(points,mesh,x,y):
    """Nearest analytic depth at each candidate pixel centre. Opaque meshes only.

    Both windings count. A boundary tie does not prove a sample. This is an
    independent check on a small footprint, not a rasterizer for the image.
    """
    index=np.asarray([c[0] for c in mesh['corners']],dtype=np.int64)
    faces=index[np.asarray(mesh['indices'])].reshape(-1,3)
    require(0<len(faces) and len(faces)*np.size(x)<=1000000 and np.size(x)==np.size(y)
            and np.isfinite(points).all() and (points[:,2]>0).all(),'Invalid fleet reference')
    a,b,c=points[faces].transpose(1,0,2)
    px=np.asarray(x).reshape(-1,1)
    py=np.asarray(y).reshape(-1,1)
    def edge(u,v):
        return (v[:,0]-u[:,0])*(py-u[:,1])-(v[:,1]-u[:,1])*(px-u[:,0])
    p,q,r=edge(b,c),edge(c,a),edge(a,b)
    inside=((p>0)&(q>0)&(r>0))|((p<0)&(q<0)&(r<0))
    with np.errstate(divide='ignore',invalid='ignore'):
        depth=(p+q+r)/(p/a[:,2]+q/b[:,2]+r/c[:,2])
    return np.min(np.where(inside,depth,np.inf),axis=1)


def check_depth(points,mesh,x,y,observed):
    """Keep 2 cm as the normal bound. Report every exception at extreme range."""
    require(np.isfinite(observed).all() and (observed>0).all(),'Invalid depth')
    lo,hi=points[:,2].min(),points[:,2].max()
    diff=np.maximum(lo-observed,observed-hi)
    failed=diff>2
    if not failed.any():
        return []
    # Float32 depth at 52 km advances by 0.5 cm. For the separate fleet
    # experiment, require the right triangle at this exact sample, not just
    # a larger bounding box. Retain both errors and refuse >4 cm anywhere.
    expected=centres(points,mesh,x[failed],y[failed])
    allowance=np.minimum(4.,8*np.spacing(observed[failed].astype(np.float32)))
    error=np.abs(observed[failed]-expected)
    require(np.isfinite(expected).all() and (allowance>2).all() and
            (diff[failed]<=allowance).all() and (error<=allowance).all(),'Unexplained fleet depth')
    return [dict(x=float(u),y=float(v),box_cm=float(d),centre_cm=float(e),step_cm=float(m/8))
            for u,v,d,e,m in zip(x[failed],y[failed],diff[failed],error,allowance,strict=True)]


def empty_pose(points,mesh,depth,valid):
    left,top=np.floor(points[:,:2].min(axis=0)).astype(int)
    right,bottom=np.ceil(points[:,:2].max(axis=0)).astype(int)
    require(0<=left<right<=valid.shape[1] and 0<=top<bottom<=valid.shape[0] and
            (right-left)*(bottom-top)<=256,'Empty fleet pose needs separate review')
    yy,xx=np.mgrid[top:bottom,left:right]
    expected=centres(points,mesh,xx+.5,yy+.5)
    require(not np.isnan(expected).any(),'Indeterminate sample')
    hit=np.isfinite(expected)
    if not hit.any():
        return 'no_strict_centre',0
    sample=(yy.ravel()[hit],xx.ravel()[hit])
    require(valid[sample].all() and (depth[sample]<expected[hit]).all(),'Unexplained missing fleet pose')
    return 'nearer',int(hit.sum())


def measure(view,assets,planes):
    shape=(2160,3840)
    depth,ids=[np.frombuffer(k,'<f4').reshape(shape) for k in planes[1:]]
    _,_,w,h=view['viewport']
    p=view['projection'][2]
    with np.errstate(divide='ignore',invalid='ignore'):
        z=-p[2]+np.float32(p[3]*30500./15.897722721099854)/depth
    valid=np.isfinite(depth)&(depth>0)&(z>=0)&(z<1)
    valid[h*2:]=False
    valid[:,w*2:]=False
    sy,sx=np.nonzero(valid)
    values=ids[valid]
    depths=depth[valid]
    require(values.size and np.isin(values,np.arange(len(view['draws']))).all(),'Unexpected owner')
    meshes={a['asset']['content']:a for a in assets.values() if 'positions' in a}
    groups=defaultdict(list)
    rows=[]
    for i,d in enumerate(view['draws']):
        asset=assets[d['owner']]['asset']
        groups[(asset['content'],tuple(map(tuple,d['model'])))].append(i)
        rows.append(dict(slot=d['owner'],ordinal=d['ordinal'],samples=0))
    poses=Counter()
    exceptions=0
    for (content,_),indices in groups.items():
        mesh=meshes[content]
        points=render.projected_vertices(mesh,view,view['draws'][indices[0]])
        lo,hi=points.min(axis=0),points.max(axis=0)
        visible=[]
        for i in indices:
            hit=values==i
            if not hit.any():
                continue
            visible.append(i)
            item=rows[i]
            item['samples']=int(hit.sum())
            xy=np.c_[sx[hit]+.5,sy[hit]+.5]
            require((xy>=lo[:2]-.5).all() and (xy<=hi[:2]+.5).all(),
                    f"Unexpected fleet footprint at {view['frame']} slot {item['slot']}")
            extra=check_depth(points,mesh,xy[:,0],xy[:,1],depths[hit].astype(float))
            if extra:
                item['depth_review']=extra
                exceptions+=len(extra)
            item['box']=[int(sx[hit].min()),int(sy[hit].min()),int(sx[hit].max()+1),int(sy[hit].max()+1)]
        lead=visible[0] if visible else indices[0]
        reason='covered'
        if not visible:
            reason,centres_count=empty_pose(points,mesh,depth[:2*h,:2*w],valid[:2*h,:2*w])
            rows[lead]['predicted_centres']=centres_count
        poses[reason]+=1
        for i in indices:
            if i!=lead:
                rows[i]['coincident_slot']=rows[lead]['slot']
            rows[i]['pose']=reason
    require(sum(v['samples'] for v in rows)==len(values),'Unaccounted samples')
    return dict(count=len(rows),visible=sum(bool(v['samples']) for v in rows),poses=dict(poses),
                coincident=len(rows)-len(groups),depth_review=exceptions,
                active_samples=len(values),instances=rows)


def run(name):
    require(re.fullmatch('fleet-[0-9]{3}',name),'Use fleet-NNN')
    folder=world.LAB/name
    require(folder.resolve()==folder and not folder.exists(),'Use a fresh fleet tag')
    world.preflight(840*1024**2)
    before=s.stage_world.verify(),sha(render.RESOLVE),sha(world.PROFILE)
    require(before[2]==world.PROFILE_SHA,'Changed calibration')
    path,route,session,pins,rows,views,slots,revisions,skies,stats,extra=source()
    print('Poses',[(v['frame'],len(v['draws'])) for v in views],'excluded',dict(extra),flush=True)
    results=[]
    with TemporaryDirectory(dir=world.LAB,prefix='fleet-control-') as temp:
        tmp=Path(temp)
        defs,assets=definitions(tmp,path,route,session,rows,views,slots,revisions)
        require(s.sealed(path,pins)==pins,'Changed source data')
        print('Unique meshes',len({k['asset']['content'] for k in assets.values()}),flush=True)
        report,track=s.capture(tmp,defs,views,skies)
        folder.mkdir()
        with render.geometry(assets) as header:
            for view in views:
                k=view['frame']
                stem=tmp/'ships'/f"scene-{view['scene']}"
                attempts=render.receipt(view,stem.with_suffix('.txt').read_text(encoding='utf8'),0)
                planes=[render.unpack(stem.with_suffix('.'+kind+'.z').read_bytes()) for kind in ('bgra','depth','ids')]
                backdrop=render.unpack((tmp/'sky-1'/(stem.name+'.bgra.z')).read_bytes())
                uv=sky.check_uv(report,track[k],backdrop)
                require(not uv['unexplained'],'Different backdrop')
                q=measure(view,assets,planes)
                print('Coverage',k,q['visible'],q['count'],q['active_samples'],flush=True)
                colour=s.rgb(render.resolve(header,assets,view,planes,backdrop))
                pic=folder/f'fleet-{k:04}.png'
                with pic.open('xb') as f:
                    Image.fromarray(colour).save(f,format='PNG')
                results.append(dict(frame=k,scene=view['scene'],viewport=view['viewport'],checks=attempts,
                                    sky=uv,coverage=q,sha256=sha(pic)))
    sky.validate_track([k['sky'] for k in results])
    require(before==(s.stage_world.verify(),sha(render.RESOLVE),sha(world.PROFILE)) and
            s.sealed(path,pins)==pins,'Changed inputs')
    world.preflight()
    mapped=[dict(owner=o,revision=r,rank=k,slot=v,model=assets[v]['asset']['model'])
            for (o,r,k),v in slots.items()]
    data=dict(source=path.name,packets=PACKETS,inputs=before,sky=stats,positions=mapped,
              views=results,other_models=extra,pending_predecessor=4,controller='Closed primary poses only',
              original_pixels=False,full_hud=False,suppression=False)
    with (folder/'results.json').open('x',encoding='utf8') as out:
        json.dump(data,out,indent=2)
    print(folder)


if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Usage: world_fleet.py fleet-NNN')
    run(sys.argv[1])

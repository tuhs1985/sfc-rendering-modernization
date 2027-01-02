"""Experiment A. Prepare a private UE world directly from the sealed CONTACT-001 scene.
No game, live IPC, native frame, matching by proximity or capture of the desktop.
"""
import hashlib
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE),str(HERE.parent),str(HERE.parent/'pairing')]
sys.path.extend(str(ROOT/p) for p in ('src/rendering/ue','src/transport','src/assets','src/runtime','src/rendering'))
import review_contact as contact
from experiment_storage import preflight

LAB = ROOT/'artifacts/ue-exclusive/world'
RUN = ROOT/'artifacts/remix-runtime/runs/20270102-061312-088521-in-game'
PROFILE = RUN.parent/'20261231-130448-440498-in-game/ue-source/appearance-profile.json'
PROFILE_SHA = 'b958bd6889f1e0be3e39cf6ffa49ae3c0f70b8cc6c83a439e97058eeea7c60e7'
TRACE_SHA = 'a9406e03be8986b7b087cce4be145ce65d23555cecae8f4e97d78e90c6ed2fc4'
MESH_SHA = 'a4524856423db64bfb356a464c0b27df6637fe840bea3248947851259ad4d0e0'
CONTENTS = ('798ec9db4e031e75e919ddb5b7da8974e127d2d4dc74cc0703a68f5a94a7b5dd',
            'e3dad5dba00ac41a1bb1a6dcd57bb64cbb8c62b4e52b1f2d0a823fd3fb35ac8d')
VIEWS = (0,3,40,75,76,331,1400,1548,1549,1617,1618,2239,2800,2940,3900,5500,6006,6197,6199,6290)

def require(ok,message):
    if not ok:
        raise ValueError(message)

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def inputs(names,expected):
    digest=hashlib.sha256()
    files={}
    for name in sorted(names):
        p=RUN/name
        require(p.resolve()==p and p.stat().st_size<=128*1024**2,'Unexpected recording path or extent')
        files[name]=p.read_bytes()
        digest.update(name.encode()+b'\x00'+hashlib.sha256(files[name]).digest())
    require(digest.hexdigest()==expected,'Replay control changed')
    return files

def recording():
    names=contact.catalog.Run(RUN.name,'005','').required()
    files=inputs([k for k in names if not k.startswith('performance/')],TRACE_SHA)
    route=json.loads(files['layer-route.json'])
    trace=json.loads(files['zoom-poses.json'])
    offers=contact.recording.read_offers(files['zoom-poses.bin'],trace)
    boundary=contact.recording.missions.boundaries(offers,trace,route['hz'])
    images=list(contact.recording.timing.ROW.iter_unpack(files['image-timing.bin']))
    fleet=contact.primary.Primary(files,route['pid'],route['hz'],boundary,route,images,offers)
    return fleet,boundary,route,json.loads(files['manifest.json'])['source_session']

def samples(fleet,frames):
    result=[]
    for k in frames:
        v=fleet.views.get(k)
        require(v is not None and v['native_interval'],'Missing tactical frame')
        result.append(SimpleNamespace(frame=k,scene=v['scene'],camera=v['pose'],pieces=v['pieces'],
            placements=list(contact.primary.placements(fleet,v))))
    return result

def matrix(words):
    require(words and len(words)==16 and all(map(math.isfinite,words)),'Missing or invalid transform')
    return [list(words[i:i+4]) for i in range(0,16,4)]

def select(rows,cut,revisions,*,expected_pieces=0,one_mission=False):
    result=[]
    for row in rows:
        require(row.camera and len(row.camera)==38 and row.placements and row.pieces==expected_pieces,
                'Incomplete camera or unsupported scene')
        require(not result or (result[-1]['frame']<row.frame and result[-1]['scene']<row.scene),
                'Regressing scene')
        x,y,w,h=row.camera[32:36]
        require(all(math.isfinite(a) and a==int(a) for a in (x,y,w,h)) and
                0<=x<x+w<=1920 and 0<=y<y+h<=1080,'Invalid tactical viewport')
        require(not one_mission or cut is None,'Unexpected retirement in a one-mission sample')
        mission=1 if one_mission else 1+int(row.frame>cut)
        draws=[]
        for owner,revision,ordinal,model,_,_ in row.placements:
            require(owner in revisions and revisions[owner]==revision and
                    (one_mission or (owner>2)==(mission==2)),
                    'Wrong epoch, mission or asset revision')
            require(not any(p['owner']==owner for p in draws) and
                    ordinal>(draws[-1]['ordinal'] if draws else 0),'Unsupported duplicate owner or order')
            draws.append(dict(owner=owner,revision=revision,ordinal=ordinal,model=matrix(model)))
        result.append(dict(frame=row.frame,scene=row.scene,mission=mission,view=matrix(row.camera[:16]),
                           projection=matrix(row.camera[16:32]),viewport=list(map(int,(x,y,w,h))),draws=draws))
    return result

def frame_for(view,p):
    return dict(owner=p['owner'],revision=p['revision'],model=p['model'],active=1,
                source_frame=view['frame'],source_sequence=view['scene'],ordinal=p['ordinal'],
                mission=view['mission'],count=len(view['draws']),view=view['view'],
                projection=view['projection'],viewport=view['viewport'])

def publish(defs,reader,revisions,route,session,views):
    from appearance_profile import load
    from scene_definition import DefinitionPublisher
    require(sha(PROFILE)==PROFILE_SHA,'Calibrated reference changed')
    appearance=load(PROFILE)
    require(0<len(views)<=64,'Choose 1–64 recorded frames')
    defs.mkdir()
    publisher=DefinitionPublisher(defs,appearance=appearance,deferred_surface=True,packed_images=True)
    definitions=[]
    for epoch in revisions:
        track=[frame_for(v,p) for v in views for p in v['draws'] if p['owner']==epoch]
        if not track:
            continue
        first=track[0]
        revision=first['revision']
        content=reader.revisions[revision][0]
        instance=dict(session=session,owner_epoch=epoch,revision=revision,asset=content,model=first['model'])
        snap=dict(session=session,source_pid=route['pid'],frame=first['source_frame'],
                  sequence=first['source_sequence'],instances=[instance],
                  camera=[first[k] for k in ('view','projection','viewport')])
        path=publisher.publish(reader,snap,instance)
        data=json.loads(path.read_bytes())
        data['frames']=track
        path.write_text(json.dumps(data,separators=(',',':'),allow_nan=False),encoding='utf8')
        definitions.append(path.name)
    return definitions


def prepare(folder,frames):
    from runtime_context import CONTEXT
    from source_reader import SourceReader
    fleet,boundary,route,session=recording()
    blobs=inputs([f'gate/LIVE-SCENE-001-asset-{i}.{ext}' for i in range(1,5)
                  for ext in ('bin','json')],MESH_SHA)
    reader=SourceReader(SimpleNamespace(name=session,retain_assets=False,break_models=False),
                        CONTEXT.game_root,route['pid'])
    try:
        for owner in range(1,5):
            prefix=f'gate/LIVE-SCENE-001-asset-{owner}'
            _,mesh,asset=reader._prepare_transfer(owner,blobs[prefix+'.bin'],blobs[prefix+'.json'])
            require(mesh['header'][5]==route['thread'] and
                    getattr(asset,'content',None)==CONTENTS[(owner-1)%2],'Captured asset or texture mismatch')
            reader._admit_prepared(owner,mesh,asset)
        revisions={value[1]:k for k,value in reader.revisions.items()}
        all_views=select(samples(fleet,fleet.views),boundary['retired_frame'],revisions)
        views=select(samples(fleet,frames),boundary['retired_frame'],revisions)
        folder.mkdir(parents=True,exist_ok=False)
        definitions=publish(folder/'definitions',reader,revisions,route,session,views)
        result=dict(recording=RUN.name,trace=TRACE_SHA,packets=MESH_SHA,appearance=PROFILE_SHA,
                    scene_count=len(all_views),submissions=sum(len(v['draws']) for v in all_views),
                    retirement=boundary['retired_frame'],views=views,definitions=definitions,
                    damage=None,lights=None,world_pixels_received=False)
        (folder/'scene.json').write_text(json.dumps(result,indent=2),encoding='utf8')
        return result
    finally:
        reader.close()

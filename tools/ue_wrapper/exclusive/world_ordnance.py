"""CONTACT-001 projectile experiment. Two local draw slots, no inferred entity lifetime."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import world_replay as world
from world_replay import require
import world_scenery as scenery
import contact_trace
import contact_replay

EXTRA=(5520,5521,5535,5536,5540,5599,5600,5800)
MODEL='e89e7eb79772ada83963d97bb8e70d304047fb1b357af236a873fa715cdab299'
REQUESTS='f9d7d2a72ff1b23a4f9add7c47c7aa65b1df9c156ea253e526b8767aeaefc16b'
META='923fe99a68394e3103cfb6db4a504f2ffb26607eab382cf8833fb2472553683e'

def check_passes(passes):
    # These are observed (mode, texture birth, upload attempt) labels for
    # this recording only. They do not identify which file supplied a texel.
    require([p[:3] for p in passes]==[(4,173,171),(4,172,170)]
            and passes[0][3]==passes[1][3] and 0<passes[0][3]<=90 and passes[0][3]%3==0,
            'Changed or incomplete missile submission')

def consumed():
    packed=world.RUN/'source-ops.z'
    meta=world.RUN/'source-ops.json'
    require(packed.resolve()==packed and meta.resolve()==meta and
            world.sha(packed)==REQUESTS and world.sha(meta)==META,'Source operation recording changed')
    events=contact_trace.records(packed.read_bytes(),json.loads(meta.read_bytes()))
    accepted=defaultdict(list)
    for seq,_,_,calls in contact_replay.source_scenes(events):
        for c in calls:
            for _,n,label in c.ranges:
                if label[0]=='unlinked':
                    _,kind,ordinal=label
                    require(kind in (3,4) and c.mode==4,'Unexpected unlinked placement')
                    accepted[seq,kind,ordinal].append((c.mode,c.birth,c.content,n))
    return accepted

def placement(view,row,pose,camera,slot):
    require(row[:2]==(view['scene'],view['frame']) and row[3:6]==(1,30,63) and
            row[-1].rstrip(b'\0').lower()==b'missile.mod' and view['mission']==1 and
            slot in (5,6) and pose and row[2]>view['draws'][-1]['ordinal']
            and not any(d['owner']==slot for d in view['draws']),'Wrong missile slot or scene')
    x,y,w,h=view['viewport']
    require(camera==tuple(sum(view['view']+view['projection'],[])+[x,y,w,h,w/2,h/2]),
            'Missile and ship cameras disagree')
    return dict(owner=slot,revision=slot,ordinal=row[2],model=world.matrix(pose),role='missile')

def observations():
    observations=defaultdict(list)
    accepted=consumed()
    outer={f.seq:(f,c) for f,_,c in scenery.origins.o.rows(scenery.stream('outer-scenes')) if f.primary}
    for row in scenery.review_models.ROW.iter_unpack(scenery.stream('model-draws')):
        seq,frame,ordinal,route=row[:4]
        key=seq,3 if route==4 else 4,ordinal
        require(key in accepted,'No accepted and submitted range for placement')
        ranges=accepted.pop(key)
        if route==4:
            require(ordinal==1 and ranges[0][1:3]==(0,0),'Changed sky first pass')
            continue
        check_passes(ranges)
        f,cam=outer[seq]
        require(f.frame==frame and not f.faults and row[3:6]==(1,30,63) and
                row[-1].rstrip(b'\0').lower()==b'missile.mod','Unclassified non-ship submission')
        pose=scenery.draw_visibility.model(row[-2])
        require(pose and cam['draw'] and len(observations[frame])<2,'Missing or ambiguous missile pose')
        observations[frame].append((row,pose,cam['draw']))
    require(not accepted and len(observations)==486 and sum(map(len,observations.values()))==957,
            'Missing or unclaimed tactical placement')
    return observations

def definitions(folder,session,views,*,slots=(5,6)):
    from render_scenery import texture
    files=sorted(scenery.MODELS.rglob('missile.mod'))
    require(len(files)==1 and files[0].resolve()==files[0] and world.sha(files[0])==MODEL,
            'Changed or ambiguous local missile candidate')
    path=files[0]
    model=scenery.materials.inspect(path)
    group,=model['materials']
    require(len(model['polygons'])==30 and group['faces']==30 and group['flags']==35,
            'Missile material or face count changed')
    primary,pimage,base=texture(path.parent,group['diffuse'])
    secondary,simage,light=texture(path.parent,group['illumination'])
    content=hashlib.sha256(bytes.fromhex(MODEL)+base+light).hexdigest()
    with (folder/(content+'.sfcimg')).open('xb') as f:
        f.write(base)
        f.write(light)
    result=[]
    require(slots in ((5,),(5,6)),'Unsupported projectile slots')
    for slot in slots:
        frames=[world.frame_for(view,d) for view in views for d in view['draws'] if d['owner']==slot]
        require(frames,'Expected a sampled missile')
        item=dict(proof_schema='sfc.ue5.offline-proof.v1',session=session,owner_epoch=slot,
                  source_scope='Local ordinal slot, not an SFC owner or persistent identity',
                  source_packet_sha256=MODEL,source_binding=dict(pid=1,model=slot,source=slot),
                  asset=dict(content=content,revision=slot,model='assets/models/missile/missile.mod'),
                  frames=frames)
        if not result:
            item.update(positions=model['points'],corners=model['corners'],indices=list(range(90)),
                        groups=[dict(group=0,flags=35,first_index=0,index_count=90,
                                     primary=dict(filename=primary),secondary_filename=secondary,
                                     secondary_sha256=simage['original_sha256'],ue_emission_image=secondary)],
                        images={primary:pimage},ue_emission={secondary:simage},
                        ue_emission_policy='active-secondary-original.v1',
                        ue_image_pack=dict(version=1,bytes=len(base)+len(light),
                            offsets={pimage['file']:0,simage['file']:len(base)}))
        else:
            item['asset_reference']=result[0]
        name=f'{content}-{slot}-{slot}.json'
        with (folder/name).open('x',encoding='utf8') as f:
            json.dump(item,f,separators=(',',':'),allow_nan=False)
        result.append(name)
    return result

def extend(folder,scene):
    shots=observations()
    views=scene['views']
    directory=folder/'definitions'
    by_scene={v['scene']:v for v in views}
    for v in views:
        for index,(row,pose,camera) in enumerate(shots.get(v['frame'],())):
            v['draws'].append(placement(v,row,pose,camera,5+index))
    # All views on one UE tick must agree on the submitted count.
    sessions=set()
    for name in scene['definitions']:
        path=directory/name
        data=json.loads(path.read_bytes())
        sessions.add(data['session'])
        for v in data['frames']:
            v['count']=len(by_scene[v['source_sequence']]['draws'])
        path.write_text(json.dumps(data,separators=(',',':'),allow_nan=False),encoding='utf8')
    session,=sessions
    scene['definitions']+=definitions(directory,session,views)
    scene['projectiles']=dict(frames=len(shots),draws=sum(map(len,shots.values())),source=REQUESTS,
                              control=META,model=MODEL,texture_bindings='local candidates only',
                              identity='frame-local ordinal',device_passes=1914)
    (folder/'scene.json').write_text(json.dumps(scene,indent=2),encoding='utf8')

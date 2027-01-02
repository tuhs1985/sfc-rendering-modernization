"""Replay one measured heavy-to-medium transition on a controlled, fixed camera.

The Dec 12 Hydran record has only an admission pose. Retain its orientation,
projection, owner, geometry, legacy surface and scalar history. Never treat
the control camera as a recovered game pose or splice in another battle.
"""
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
import world_damage as damage
from world_damage import read,render,require,sha,stage_world,world

RUN='20261212-034740-362674-in-game'
KEY='b3f3dabc0c61bfe90b6c21faab29c70cad91a584f2031fdd7980f2bedbdb6b6e'
DIGEST='51cc486247c903440ce86d47a3b191479944edcbae4e4458d8a131e4501f8ea4'
FRAMES=(2823,6667,7340,7674,8144)


def transitions(source,applied,layout):
    states={}
    for row in source:
        if row['owner']!=34:
            continue
        event=row['damage']
        seq=row['sequence']
        words=tuple(event['raw_words'])
        require(row['revision']==26 and seq>max(states,default=0) and row['frame']==seq+12 and
                words==(34,26,event['scalar_bits'],0,1)==(event['owner_epoch'],event['revision'],
                    event['scalar_bits'],event['family'],event['qualified']) and
                damage.tier(words[2])==event['severity'],'Wrong source or unordered damage')
        states[seq]=words
    result=[]
    for row in applied:
        if row['owner']!=34 or not row['surface_bound']:
            continue
        seq=row['sequence']
        words=damage.at(states,seq)
        require(row['frame']==seq+12 and row['revision']==26 and row['qualified'] and
                not row['native_fixed_heavy'] and row['surface_layout_key']==layout and
                words[2]==row['scalar_bits'] and row['applied_family']==0 and
                damage.tier(words[2])==row['applied_tier'],'Source and applied damage disagree')
        result.append((row['frame'],seq,words))
    require(tuple(f for f,_,_ in result)==FRAMES and
            [damage.tier(w[2]) for _,_,w in result]==[-1,0,1,2,1],'Missing repair')
    return result


def inputs():
    root=world.RUN.parent/RUN
    u=root/'ue-source'
    defs=u/'definitions'
    path=defs/(KEY+'-34-26.json')
    base=read(path)
    overlay=path.with_suffix('.surface.json')
    surface=read(overlay)
    uv=surface['ue_surface_damage']
    meta=read(damage.MANIFEST)
    textures=Path(meta['root'])
    files=[path,overlay,root/'gate/LIVE-SCENE-001-asset-26.bin',u/'source-damage.jsonl',
           u/'applied-damage.jsonl',u/'damage-source.json',u/'damage-summary.json',
           damage.MANIFEST,world.PROFILE,damage.SOURCE/'damage-summary.json']
    stored=[i for k in ('ue_emission','ue_roughness') for i in base[k].values()]
    require(all(Path(i['file']).name==i['file'] for i in stored) and
            sha(damage.MANIFEST)=='b8c54af418aaad8686f4c1598910978992690ae952f8c3d0b0a9dd5e69e9c6b2',
            'Changed material set')
    files.extend(defs/i['file'] for i in stored)
    files.extend(textures/p[k] for p in meta['pairs'] for k in ('primary','companion'))
    require(all(p.is_file() and p.resolve()==p and p.stat().st_size<=64*1024**2 for p in files) and
            hashlib.sha256(''.join(p.name+' '+sha(p)+'\n' for p in files).encode()).hexdigest()==DIGEST,
            'Changed historical repair inputs')
    require(base['asset']['content']==KEY and base['asset']['revision']==26 and
            base['owner_epoch']==34 and base['source_packet_sha256']==sha(files[2]) and
            all(base[k]==surface[k] for k in ('session','source_packet_sha256','asset','frames','owner_epoch')) and
            surface['asset_reference']==path.name and uv['source_geometry']==base['asset']['geometry_content'] and
            surface['ue_damage_projection']['root_owner_epoch']==34 and not read(files[6])['dropped'] and
            read(files[5])['pairs']==meta['pairs'] and sha(world.PROFILE)==world.PROFILE_SHA,
            'Unmatched Hydran binding')
    images={i['file']:(defs/i['file']).read_bytes() for i in stored}
    # Two duplicate base maps are no longer in the archive. Reconstruct only
    # on exact matches of both original BMP and decoded payload.
    for name,info in base['images'].items():
        src=textures.parents[1]/name
        require(src.resolve()==src and src.is_relative_to(textures.parents[1]) and
                sha(src)==info['original_sha256'],'Unmatched hull source')
        with Image.open(src) as image:
            images[info['file']]=image.convert('RGBA').tobytes('raw','BGRA')
    for item in [*stored,*base['images'].values()]:
        payload=images[item['file']]
        require(Path(item['file']).name==item['file'] and len(payload)==4*item['width']*item['height'] and
                hashlib.sha256(payload).hexdigest()==item['sha256'],'Changed hull pixels')
    for k in ('ue_surface_damage','ue_damage_projection'):
        base[k]=surface[k]
    rows=transitions(*(map(json.loads,p.read_bytes().splitlines()) for p in files[3:5]),uv['geometry_key'])
    f,=base['frames']
    # Keep the intake orientation. Translate the eye for a readable view.
    camera=np.array(f['view'])
    camera[:3,3]=[0.,0.,-32.]-camera[:3,:3]@np.asarray(f['model'])[:3,3]
    draw=dict(owner=34,revision=26,model=f['model'],ordinal=1)
    views=[dict(frame=frame,scene=seq,mission=1,view=camera.tolist(),projection=f['projection'],
                viewport=list(map(int,f['viewport'])),draws=[draw],words=words) for frame,seq,words in rows]
    return base,views,images,read(files[9])


def occurrence(asset,views):
    # Same isolated-host convention as world_fleet.definitions. Only after
    # checking the exact owner, revision, layout and five source transitions.
    # One local slot. Retain the original tuples in the result.
    require(asset['owner_epoch']==34 and asset['asset']['revision']==26 and
            asset['ue_damage_projection']['revision']==26 and
            tuple(v['frame'] for v in views)==FRAMES,'Wrong occurrence source')
    alias=dict(asset,asset=dict(asset['asset'],revision=34),
               ue_damage_projection=dict(asset['ue_damage_projection'],revision=34),
               source_scope='Fixed camera control. Slot 34 represents source (34,26) in this test only.')
    local=[]
    for v in views:
        draw,=v['draws']
        require((draw['owner'],draw['revision'])==v['words'][:2]==(34,26),'Unmatched damage draw')
        local.append(dict(v,draws=[dict(draw,revision=34)],words=(34,34,*v['words'][2:]),
                          original=v['words']))
    # The host reserves worst-case output space for four full 200% reads.
    # Keep light, medium, heavy and repaired medium in one UE process.
    return alias,local[1:]


def verify(output,asset,views,record,save):
    reports=[]
    guards=None
    colours=[]
    with render.geometry({34:asset}) as geo:
        for v in views:
            stem=output/f"scene-{v['scene']}"
            def load(ext):
                return stem.with_suffix('.'+ext).read_bytes()
            settle=read(stem.with_suffix('.damage.json'))
            row,=settle['instances']
            level=damage.tier(v['words'][2])
            require(row['owner_materials'] and row['surface_bound'] and row['damage_rest_qualified']
                    and row['damage_rest_root']==34 and not row['native_fixed_heavy'] and
                    row['surface_layout_key']==asset['ue_surface_damage']['geometry_key'] and
                    row['tier']==level and row['family']==0 and not row['transition_active'] and
                    row['weights']==[int(i==level) for i in range(3)] and
                    all(settle[k]==record[k] for k in ('damage_hashes','transition_seconds',
                        'damage_emissive_strength','mask_feather_start_percent','mask_feather_percent')),
                    'Fallback or wrong damage state')
            attempts=render.receipt(v,load('txt').decode(),0)
            planes=[render.unpack(load(ext+'.z')) for ext in ('bgra','depth','ids')]
            pixels=render.resolve(geo,{34:asset},v,planes)
            bounds=render.check_pixels(v,{34:asset},planes,pixels)
            current=[hashlib.sha256(p).hexdigest() for p in planes[1:]]
            require(guards is None or current==guards,'Damage changed geometry or ownership')
            guards=current
            img=save/f"frame-{v['frame']}.png"
            Image.frombytes('RGB',(render.WIDTH,render.HEIGHT),pixels,'raw','BGRX').save(img)
            colour=np.frombuffer(pixels,np.uint8).reshape(-1,4)[:,:3].astype(np.int16)
            def count(old):
                return int((np.abs(colour-old).max(axis=1)>10).sum())
            reports.append(dict(frame=v['frame'],sequence=v['scene'],tier=level,attempts=attempts,
                      source=v['original'],sha256=sha(img),bounds=bounds,
                      changed_from_previous=count(colours[-1]) if colours else 0,
                      changed_from_medium=count(colours[1]) if len(colours)>=2 else None))
            colours.append(colour)
    require(all(v['changed_from_previous'] for v in reports[1:]) and
            reports[-1]['changed_from_medium']==0,'No visible change or retained heavy damage')
    return dict(results=reports,depth_owner_sha256=guards)


def run(name):
    output=world.LAB/name
    require(re.fullmatch(r'repair-[0-9]{3}',name) and output.resolve()==output and
            not output.exists(),'Choose an unused repair-NNN output')
    world.preflight(805437440)
    host=stage_world.verify()
    resolver=sha(render.RESOLVE)
    asset,views,images,record=inputs()
    asset,views=occurrence(asset,views)
    output.mkdir()
    with tempfile.TemporaryDirectory(dir=output,prefix='control-') as tmp:
        defs=Path(tmp)/'defs'
        defs.mkdir()
        for key,value in images.items():
            (defs/key).write_bytes(value)
        folder=Path(tmp)/'readback'
        identity=damage.shoot(folder,defs,asset,views,record,False)
        result=verify(folder,asset,views,record,output)
    inputs()
    require(stage_world.verify()==host and sha(render.RESOLVE)==resolver,'Host or resolver changed')
    result.update(source=RUN,digest=DIGEST,definition=identity,host=host,resolver=resolver,
                  recorded_repair_camera=False,legacy_layout=True,calibration=world.PROFILE_SHA,
                  original_owner=34,original_revision=26,private_slot=34)
    with (output/'verified.json').open('x',encoding='utf8') as file:
        json.dump(result,file,indent=2)
    world.preflight(805437440)
    print(output,[(v['frame'],v['changed_from_previous'],v['changed_from_medium']) for v in result['results']])


if __name__=='__main__':
    run(sys.argv[1] if len(sys.argv)==2 else '')

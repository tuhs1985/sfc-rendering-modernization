"""Isolated replay of the Dec 31 FCA surface transition at recorded camera poses."""
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
import world_replay as world
import render_world as render
import stage_world
from world_replay import require, sha

SOURCE=world.PROFILE.parent
MANIFEST=SOURCE/'damage-source.json'
DEFS=SOURCE/'definitions'
KEY='4161cd7b279e4a0cbae5dcec4c3f5a4ff787fc18a96e61d03e2b68a3eec2e7db'
DIGEST='90f620ebdccd44d05b6f32ce31f33873d2ad8a4e7188f30e314c47e84f3480c2'
FRAMES=(3478,3479,3550,3673,3800,3812)


def tier(bits):
    value,=struct.unpack('<f',struct.pack('<I',bits))
    require(math.isfinite(value),'Invalid health')
    return -1 if value<.125 else 2 if value>=.625 else int(value*4+.5)-1


def states(events,offers,owner):
    rows={}
    for event in events:
        if event['owner']!=owner:
            continue
        seq=event['sequence']
        frame=offers.get(seq)
        state=event['damage']
        raw=tuple(state['raw_words'])
        require(frame and frame['frame']==event['frame'] and
                any((i['owner_epoch'],i['revision'])==(owner,event['revision']) for i in frame['instances']) and
                seq>max(rows,default=0) and raw==(owner,event['revision'],state['scalar_bits'],0,1)
                and state['severity']==tier(raw[2]),'Unmatched owner, pose or damage event')
        rows[seq]=raw
    return rows


def at(rows,seq):
    prior=[k for k in rows if k<=seq]
    require(prior,'No prior damage event')
    return rows[max(prior)]


def read(path):
    require(path.is_file() and path.resolve()==path and path.stat().st_size<=8*1024**2,'Unexpected evidence file')
    return json.loads(path.read_bytes())


def inputs(*,additional=()):
    require(sha(MANIFEST)=='b8c54af418aaad8686f4c1598910978992690ae952f8c3d0b0a9dd5e69e9c6b2'
            and sha(world.PROFILE)==world.PROFILE_SHA,'Changed calibration or texture sources')
    meta=read(MANIFEST)
    base,binding,overlay=[DEFS/(KEY+'-'+suffix+'.json') for suffix in ('2-2','4-4','4-4.surface')]
    surface=read(overlay)
    uv=surface['ue_surface_damage']
    require(all(re.fullmatch('[0-9a-f]{64}',uv[k]) for k in ('cards','lookup')),'Invalid damage artwork id')
    blobs=[DEFS/(KEY+'.sfcimg')]+[DEFS/(uv[k]+'.surfacebin') for k in ('lookup','cards')]
    files=[SOURCE.parent/'zoom-poses.json',SOURCE.parent/'zoom-poses.bin',world.PROFILE,
           SOURCE/'source-damage.jsonl',SOURCE/'applied-damage.jsonl',SOURCE/'damage-summary.json',
           MANIFEST,base,binding,overlay,*blobs]
    files.extend(Path(meta['root'])/p[k] for p in meta['pairs'] for k in ('primary','companion'))
    require(all(p.is_file() and p.resolve()==p and p.stat().st_size<=64*1024**2 for p in files) and
            hashlib.sha256(''.join(p.name+' '+sha(p)+'\n' for p in files).encode()).hexdigest()==DIGEST,
            'Damaged or changed historical encounter')
    a,b=read(base),read(binding)
    require(a['session']==b['session']==surface['session'] and b['asset_reference']==base.name and
            surface['asset_reference']==binding.name and b['asset']==surface['asset'] and
            a['asset']['content']==b['asset']['content']==KEY and
            a['asset']['geometry_content']==uv['source_geometry']==b['asset']['geometry_content'] and
            sha(SOURCE.parent/'gate/LIVE-SCENE-001-asset-4.bin')==b['source_packet_sha256'],
            'Wrong binding or surface for recorded owner')
    # This owner's definition references the earlier immutable mesh, while
    # the layout belongs to the new binding. Expand only this reference.
    b.pop('asset_reference')
    asset={**a,**b}
    for k in ('ue_damage_projection','ue_surface_damage'):
        asset[k]=surface[k]
    offers=world.contact.recording.read_offers(files[1].read_bytes(),read(files[0]))
    by_sequence={v['sequence']:v for v in offers.values()}
    require(len(by_sequence)==len(offers),'Duplicate observed sequence')
    rows=states(map(json.loads,files[3].read_bytes().splitlines()),by_sequence,4)
    applied=[row for row in map(json.loads,files[4].read_bytes().splitlines())
             if row['owner']==4 and row['surface_bound']]
    require([(e['frame'],e['applied_tier']) for e in applied]==[(1940,-1),(3479,0)]
            and all(e['surface_layout_key']==uv['geometry_key'] and
                    e['scalar_bits']==at(rows,e['sequence'])[2] for e in applied),
            'Recorded prepared damage does not match source changes')
    views=[]
    require(tuple(sorted(set(FRAMES+additional)))==FRAMES+additional and all(k in offers for k in additional),
            'Unrecorded or unordered zoom views')
    for k in FRAMES+additional:
        v=offers[k]
        camera,projection,viewport=v['camera']
        x,y,w,h,cx,cy=viewport
        require(cx==w/2 and cy==h/2 and all(int(f)==f for f in viewport[:4]),'Invalid camera extent')
        (i,p),=((i,p) for i,p in enumerate(v['instances'],1) if p['owner_epoch']==4)
        require(p['revision']==4,'FCA revision changed')
        draw=dict(owner=4,revision=4,model=p['model'],ordinal=i)
        views.append(dict(frame=k,scene=v['sequence'],mission=2,view=camera,projection=projection,
                          viewport=list(map(int,viewport[:4])),draws=[draw],words=at(rows,v['sequence'])))
    require([tier(v['words'][2]) for v in views]==[-1]+[0]*(len(views)-1),'Missing FCA change')
    return asset,views,blobs,read(files[5])

def check_state(receipt,expected,asset,record):
    require(receipt['library_generation']>0 and
            all(receipt[k]==record[k] for k in ('damage_hashes','damage_emissive_strength',
                'transition_seconds','projection_mode','mask_feather_percent','mask_feather_start_percent')),
            'Mismatched damage assets or calibration')
    row,=receipt['instances']
    require(row['owner_materials'] and row['surface_bound'] and row['damage_rest_qualified'] and
            row['damage_rest_root']==4 and not row['native_fixed_heavy'] and
            row['surface_layout_key']==asset['ue_surface_damage']['geometry_key'] and
            row['tier']==expected and row['family']==0 and not row['transition_active'] and
            row['weights']==[int(k==expected) for k in range(3)],'Fallback, wrong tier or unsettled surface')


def shoot(output,defs,asset,views,record,clean):
    output.mkdir()
    frames=[]
    for v in views:
        pose=world.frame_for(v,v['draws'][0])
        words=v['words'] if not clean else (4,4,0,0,1)
        pose.update(zip(('hit_owner','hit_revision','hit_scalar_bits','hit_family','hit_qualified'),words))
        frames.append(pose)
    path=defs/'recorded.json'
    path.write_text(json.dumps(dict(asset,frames=frames),separators=(',',':'),allow_nan=False),encoding='utf8')
    identity=sha(path)
    code=render.launch(defs,output,damage=MANIFEST)
    expected=render.expected(views)|{f"scene-{v['scene']}.damage.json" for v in views}
    require(code==0 and render.inventory_files(output).keys()==expected and sha(path)==identity,
            'Missing or changed UE damage output')
    return identity


def resolve(folder,asset,views,record):
    reports=[]
    with render.geometry({4:asset}) as geometry:
        for v in views:
            stem=f"scene-{v['scene']}"
            item=dict(frame=v['frame'],sequence=v['scene'],source_words=v['words'])
            base=None
            for arm in ('clean','observed'):
                path=folder/arm
                def load(ext):
                    return (path/f'{stem}.{ext}').read_bytes()
                expected=-1 if arm=='clean' else tier(v['words'][2])
                check_state(json.loads(load('damage.json')),expected,asset,record)
                attempts=render.receipt(v,load('txt').decode(),0)
                planes=[render.unpack(load(ext+'.z')) for ext in ('bgra','depth','ids')]
                pixels=render.resolve(geometry,{4:asset},v,planes)
                check=render.check_pixels(v,{4:asset},planes,pixels)
                image=path/f"frame-{v['frame']}.png"
                Image.frombytes('RGB',(render.WIDTH,render.HEIGHT),pixels,'raw','BGRX').save(image)
                item[arm]=dict(sha256=sha(image),attempts=attempts,tier=expected,bounds=check)
                color=np.frombuffer(pixels,np.uint8).reshape(-1,4)[:,:3].astype(np.int16)
                guards=tuple(hashlib.sha256(p).digest() for p in planes[1:])
                if base is None:
                    base,control=color,guards
                else:
                    require(guards==control,'Damage affected scene depth or owner data')
                    delta=np.abs(color-base).max(axis=1)
                    item.update(changed_over_10=int((delta>10).sum()),peak=int(delta.max()))
                    require((expected==-1 and item['peak']<=10) or (expected==0 and item['changed_over_10']>0),
                            'No distinguishable transition on resolved hull')
            reports.append(item)
    return reports


def run(name):
    require(re.fullmatch(r'damage-[0-9]{3}',name),'Usage: world_damage.py damage-NNN')
    lab=world.LAB
    folder=lab/name
    require(folder.resolve()==folder and not folder.exists(),'Choose a new damage proof')
    world.preflight(730*1024**2)
    host=stage_world.verify()
    helper=sha(render.RESOLVE)
    asset,views,blobs,record=inputs()
    folder.mkdir()
    with tempfile.TemporaryDirectory(dir=folder,prefix='input-') as tmp:
        defs=Path(tmp)
        for src in blobs:
            dst=defs/src.name
            shutil.copyfile(src,dst)
            require(sha(src)==sha(dst),'Damage pack copy failed')
        arm_inputs={k:shoot(folder/k,defs,asset,views,record,k=='clean') for k in ('clean','observed')}
    reports=resolve(folder,asset,views,record)
    inputs()
    require(stage_world.verify()==host and sha(render.RESOLVE)==helper,'Damage proof builder changed')
    world.preflight()
    with (folder/'verified.json').open('x',encoding='utf8') as f:
        json.dump(dict(source=SOURCE.parent.name,digest=DIGEST,host=host,resolve=helper,
                       isolated_owner=4,inputs=arm_inputs,settled=True,results=reports),f,indent=2)
    print(folder,[(v['frame'],v['changed_over_10'],v['peak']) for v in reports])


if __name__=='__main__':
    run(sys.argv[1] if len(sys.argv)==2 else '')

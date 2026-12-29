"""Offline UE snapshot adapter. Uses only the local inspection protocol."""
import base64
import hashlib
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import uuid

import numpy as np
from PIL import Image

from load_model import inspect
from surface_chart import chart
from build_preview import preview_engine,PROJECT
from artwork import load, transform

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/rendering/ue'))
import appearance_profile as appearance
from roughness_preparation import RoughnessPreparation

BASE=ROOT.parent/'SFC-Modernize Engine/artifacts/ue-foundation'
EXE=Path(os.environ.get('SFC_INSPECT_UE',BASE/'Shipping/package/Windows/SFCUEWrapper/Binaries/Win64/SFCUEWrapper-Win64-Shipping.exe'))
LAYOUT={'damage_projection_'+s for s in ('mode','tile','variation','sharpness','rotation_x','rotation_y','rotation_z','offset_x','offset_y','offset_z')}
LAYOUT.update(('damage_surface_density','damage_surface_scar_scale'))


# Optional gameplay controls for powered lights on detached pieces only.
BREAKUP_RANGES = {'emissive_break_peak':(1,3), 'emissive_break_rate':(1,12),
                  'emissive_break_duration':(.5,10)}


def profile(path):
    if not path:
        result=appearance.defaults()
        result['values']['shading']='Lit'
        return result
    if Path(path).stat().st_size>appearance.LIMIT:
        raise ValueError('Oversized appearance profile')
    data=json.loads(Path(path).read_text(encoding='utf-8-sig'),object_pairs_hook=appearance._unique)
    if not isinstance(data,dict) or not isinstance(data.get('values'),dict):
        raise ValueError('Expected an appearance profile with values')
    values=data['values']
    if type(values.pop('emissive_break_enabled',False)) is not bool:
        raise ValueError('Invalid appearance value: emissive_break_enabled')
    for key,(low,high) in BREAKUP_RANGES.items():
        if key in values:
            value=values.pop(key)
            if type(value) not in (int,float) or not low<=value<=high:
                raise ValueError('Invalid appearance value: '+key)
    for name in LAYOUT:
        values.pop(name,None)
    return appearance.validate(data)


def preview_settings(request):
    """Apply inspector-only controls to a copy. Never update the source profile."""
    saved=profile(request.get('profile'))
    overrides={key:request[key] for key in ('quality_scale','quality_sampling','quality_aa','quality_interior_aa') if key in request}
    return appearance.validate(dict(saved,values={**saved['values'],**overrides}))


def unit(v):
    length=np.linalg.norm(v)
    if not np.isfinite(length) or length<1e-10:
        raise ValueError('Invalid camera or surface basis')
    return v/length


def camera(position,direction,width,height,up=None):
    forward=unit(np.array(direction,dtype=float))
    right=unit(np.cross(forward,[0,1,0] if up is None else up))
    view=np.eye(4)
    view[:3,:3]=[right,np.cross(right,forward),-forward]
    view[:3,3]=-view[:3,:3]@position
    f=1/math.tan(math.radians(21))
    projection=[[f,0,0,0],[0,f*width/height,0,0],[0,0,-1,-.02],[0,0,-1,0]]
    return dict(owner=1,revision=1,view=view.tolist(),model=np.eye(4).tolist(),projection=projection,
                active=1,viewport=[0,0,width,height],source_frame=1,source_sequence=1)


def scene_camera(request):
    """Run206 starting heading. Local bow +X faces -X, local +Y is world +Z."""
    frame=camera(request['position'],request['direction'],request['width'],request['height'],request.get('up'))
    # Still images can use the stock wrapper. Rotate ship and camera together
    # opposite the lighting offset, keeping framing and relative light angles.
    angle=math.radians(-request.get('rig_degrees',0))
    c,s=math.cos(angle),math.sin(angle)
    model=np.array([[-c,0,-s,0],[-s,0,c,0],[0,1,0,0],[0,0,0,1]])
    frame['model']=model.tolist()
    frame['view']=(np.asarray(frame['view'])@model.T).tolist()
    return frame


def save_image(folder,img,source=None):
    raw=img.convert('RGBA').tobytes('raw','BGRA')
    digest=hashlib.sha256(raw).hexdigest()
    name=digest+'.bgra'
    if not (folder/name).exists():
        (folder/name).write_bytes(raw)
    return dict(width=img.width,height=img.height,file=name,sha256=digest,original_sha256=source or digest)


def add_stamp(scene,folder,art):
    pack=load(Path(art['path']))
    card=next((s for s in pack if s['id']==art['id']),None)
    if not card or not 1<=art['tier']<=len(card['levels']):
        raise ValueError('Artwork changed. Reload the pack first.')
    turn=art['turns']
    maps={k:transform(im,turn,art['mirror'],k=='normal')
          for k,im in card['levels'][art['tier']-1].items()}
    w,h=maps['color'].size
    pixel=(card['width'] or 10)*art['scale']*15.897722721099854/305/(h if turn%2 else w)
    uv=chart(scene,art,w*pixel,h*pixel)
    # Reserve a transparent gutter and reverse image rows before the native upload reversal.
    uv=(uv*[w,h]+2)/[w+4,h+4]
    scene['damage_uv']=uv.tolist()
    scene['damage_mapping_policy']='sfc.polygon-normal-projection.v1'
    scene['inspector']={}
    for name,key,fill in [('DamageTexture0','color',(0,0,0,0)),
                          ('DamageEmissionTexture0','illumination',(0,0,0,255)),
                          ('DamageRoughnessTexture0','roughness',(230,230,230,255)),
                          ('InspectorNormal','normal',(128,128,255,255))]:
        img=Image.new('RGBA',(w+4,h+4),fill)
        if key in maps:
            src=maps[key].copy()
            if key!='color':src.putalpha(255)
            img.paste(src,(2,2))
        scene['inspector'][name]=save_image(folder,img.transpose(Image.Transpose.FLIP_TOP_BOTTOM))


def definition(folder,request,settings):
    from prepared_materials import open_selected
    path=Path(request['model'])
    frame=scene_camera(request)
    edits=request.get('edits',{})
    # Resolve the selected add-on by the original game-relative name. Manual
    # inspector edits are explicit and always take precedence over this layer.
    game=next((p.parent for p in path.parents if p.name.casefold()=='assets'),None)
    prepared=open_selected(BASE) if game else None
    data=None
    if prepared:
        from prepared_geometry import inspection
        data=inspection(prepared,game,path.relative_to(game).as_posix())
    if not data:
        data=inspect(path,0)
    rough=RoughnessPreparation(settings,enhancements=prepared)
    prepared_indices=dict(data.get('indices_by_group',()))
    groups=[];indices=[];images={};emission={};maps={}
    for i,material in enumerate(data['materials']):
        if not material['faces'] or request.get('solo',-1) not in (-1,i):
            continue
        first=len(indices)
        if prepared_indices:
            indices.extend(prepared_indices.get(i,()))
        else:
            for slot,start in data['polygons']:
                if slot==i:
                    indices.extend((start,start+1,start+2))
        key=str(i)
        group=dict(first_index=first,index_count=len(indices)-first,group=i,flags=1,primary=dict(filename=key))
        groups.append(group)
        for channel,field in enumerate(('diffuse','illumination')):
            link=material[field]
            file=edits.get(f'{i}:{channel}',link and link.get('path'))
            if not file:
                if not channel:
                    images[key]=save_image(folder,Image.new('RGB',(1,1),'slategray'))
                continue
            raw=Path(file).read_bytes()
            source=hashlib.sha256(raw).hexdigest()
            name=None
            if prepared and f'{i}:{channel}' not in edits and Path(file).is_relative_to(game):
                name=Path(file).relative_to(game).as_posix()
            hit=prepared.image(name,source) if name else None
            if hit:
                pixels,info=hit
                digest=hashlib.sha256(pixels).hexdigest()
                desc=dict(info,file=digest+'.bgra',sha256=digest,original_sha256=source)
                if not (folder/desc['file']).exists():
                    (folder/desc['file']).write_bytes(pixels)
            else:
                with Image.open(io.BytesIO(raw)) as image:
                    desc=save_image(folder,image,source)
            if channel:
                emission[key]=desc
                group.update(flags=33,secondary_filename=key,secondary_sha256=desc['original_sha256'],ue_emission_image=key)
            else:
                images[key]=desc
                if rough.enabled:
                    info,pixels=rough.derive(SimpleNamespace(filename=name,width=desc['width'],height=desc['height'],
                        bgra=(folder/desc['file']).read_bytes(),decoded_sha256=desc['sha256'],original_sha256=desc['original_sha256']))
                    maps[key]=info
                    (folder/info['file']).write_bytes(pixels)
    if not groups:
        raise ValueError('No visible material faces')
    scene=dict(proof_schema='sfc.ue5.offline-proof.v1',session=uuid.uuid4().hex,owner_epoch=1,
               source_packet_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
               inspector_triangle_aa=request.get('quality_aa',settings['values'].get('quality_aa','Off'))=='Triangle coverage',
               inspector_depth_blend=settings['values'].get('quality_scale')=='200%',
               inspector_interior_aa=('Off','Adaptive','Bends only').index(settings['values'].get('quality_interior_aa','Off')),
               frames=[frame],positions=data['points'],corners=data['corners'],groups=groups,indices=indices,
               images=images,ue_roughness=maps,ue_emission=emission,ue_emission_policy='active-secondary-original.v1')
    if request.get('atlas'):
        from prepared_atlas import add_atlas
        if settings['values']['shading']!='Lit':raise ValueError('Atlas requires a Lit profile.')
        add_atlas(scene,folder,request,save_image)
    elif request.get('art'):
        if settings['values']['shading']!='Lit':raise ValueError('Damage requires a Lit profile.')
        add_stamp(scene,folder,request['art'])
    digest=hashlib.sha256(json.dumps([scene.get('inspector'),scene.get('damage_uv'),images,emission,maps,scene['source_packet_sha256'],indices]).encode()).hexdigest()
    scene['asset']=dict(model=path.name,revision=1,content=digest)
    return scene


def render(request,settings,folder):
    art=request.get('art')
    if request.get('quality_aa',settings['values'].get('quality_aa','Off'))=='Triangle coverage' or settings['values'].get('quality_interior_aa','Off')!='Off' or art or request.get('atlas') or not EXE.is_file():
        if not (PROJECT.parent/'Content/Bridge/SourceLit.uasset').is_file():
            raise ValueError('Build the development preview with build_preview.py first.')
        engine=[preview_engine()/'Binaries/Win64/UnrealEditor.exe',PROJECT,'-game','-nop4','-nosplash','-d3d12','-NoAssetRegistryCache']
    else:
        engine=[EXE]
    scene=definition(folder,request,settings)
    (folder/'scene.json').write_text(json.dumps(scene,allow_nan=False),encoding='utf-8')
    appearance.save_atomic(folder/'profile.json',settings)
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('SFC_')}
    args=[*engine,'-RenderOffscreen','-windowed','-ResX=640','-ResY=360','-nosound','-nolog','-unattended','-NoCrashDialog',
          '-SFCDiagnostics','-SFCExit',f'-SFCScene={folder}/scene.json',f'-SFCOutput={folder}',
          f'-SFCAppearance={folder}/profile.json',f'-UserDir={folder}/user']
    result=subprocess.run(args,cwd=folder,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=90)
    reject=folder/'rejected.txt'
    if reject.exists():
        raise ValueError(reject.read_text(encoding='utf-8-sig',errors='replace')[:350])
    if result.returncode or not (folder/'result.json').is_file():
        raise ValueError(f'UE failed to produce a snapshot (exit {result.returncode})')
    receipt=json.loads((folder/'result.json').read_text(encoding='utf-8-sig'))
    if not receipt['engine'].startswith('5.8.') or not receipt['constructed_arrays_checked']:
        raise ValueError('Expected UE 5.8 and a verified mesh')
    if receipt['session']!=scene['session'] or receipt['source_packet_sha256']!=scene['source_packet_sha256']:
        raise ValueError('Unmatched UE snapshot')
    with Image.open(folder/'ship.bmp') as im:
        if im.size!=(request['width'],request['height']):
            raise ValueError('Incorrect UE extent')
        return im.convert('RGB'),receipt


def main(request):
    settings=preview_settings(request)
    scratch=ROOT/'artifacts/inspector'
    scratch.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        image,receipt=render(request,settings,Path(tmp))
        buf=io.BytesIO()
        image.save(buf,format='PNG')
        png=base64.b64encode(buf.getvalue()).decode('ascii')
        if request.get('include_receipt'):
            selected=request.get('quality_aa',settings['values'].get('quality_aa','Off'))
            effective='Triangle coverage' if receipt.get('inspector_triangle_aa_applied',False) else 'Off'
            return json.dumps(dict(png=png,effective_aa=effective,requested_aa=selected,
                                   requested_interior_aa=settings['values'].get('quality_interior_aa','Off'),
                                   effective_interior_aa=('Off','Adaptive','Bends only')[int(receipt.get('inspector_interior_aa_applied',0))],
                                   status=receipt.get('inspector_aa_status','Off')))
        return png


if __name__=='__main__':
    try:
        print(main(json.load(sys.stdin)))
    except Exception as error:
        sys.exit('UE preview: '+str(error))

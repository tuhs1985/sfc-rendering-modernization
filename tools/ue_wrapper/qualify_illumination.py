"""Original-secondary UE emission checks using retained packets; never starts SFC."""
import argparse,copy,hashlib,json,os,struct,subprocess,sys,time
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from PIL import Image
from qualify import ROOT,runtime_exe
from qualify_live_appearance import Channel,close_window
sys.path.insert(0,str(ROOT/'src/rendering/ue'))
from appearance_profile import defaults,save_atomic
from source_reader import SourceReader
from scene_definition import DefinitionPublisher
from live_scene import decode_mesh


def prepare(packet,camera,game,folder):
    """Normal source decoding, original image loading and definition publication."""
    mesh=decode_mesh(packet.read_bytes(),packet.with_suffix('.json').read_bytes())
    reader=SourceReader(SimpleNamespace(retain_assets=False,name='Local\\SFCBridge_'+'a'*32),game,42)
    asset=reader._prepare_decoded(mesh);reader._install_prepared(1,mesh,asset)
    frame=json.loads(camera.read_text(encoding='utf-8-sig'))['frames'][0]
    instance=dict(session=reader.session,owner_epoch=mesh['header'][4],revision=1,asset=asset.content,model=frame['model'])
    snapshot=dict(session=reader.session,source_pid=42,frame=1,sequence=1,
        camera=(frame['view'],frame['projection'],frame['viewport']),instances=[instance])
    # This combines retained geometry/resources with an explicitly identified
    # saved camera, not a claim of a new live/game-coherent observation.
    path=DefinitionPublisher(folder,appearance=defaults()).publish(reader,snapshot,instance)
    report=dict(packet=str(packet),packet_sha256=hashlib.sha256(packet.read_bytes()).hexdigest(),
        camera=str(camera),camera_sha256=hashlib.sha256(camera.read_bytes()).hexdigest(),
        scope='Retained FCA source plus separately saved camera; no live gameplay claim',
        content=asset.content,geometry=asset.geometry_content,images={})
    for name,image in reader.images.items():report['images'][name]=dict(original=image.original_sha256,decoded=image.decoded_sha256,width=image.width,height=image.height)
    (folder/'provenance.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return path


def pixels(path):
    with Image.open(path) as image:return np.asarray(image.convert('RGB')).astype(np.int16)


def changed(a,b):return int(np.any(np.abs(a-b)>2,axis=2).sum())


def run(exe,scene,output,colour_probe=False):
    scene=scene.resolve();output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    data=json.loads(scene.read_text(encoding='utf-8-sig'));source_hash=hashlib.sha256(scene.read_bytes()).hexdigest()
    original_scene=scene
    if colour_probe:
        folder=output/'synthetic-colour-input';folder.mkdir()
        for desc in data['images'].values():
            dest=folder/desc['file']
            if not dest.exists():os.link(scene.parent/desc['file'],dest)
        # Deliberately synthetic RGB/black cells qualify color shaping when the
        # visible original FCA illumination is grayscale. Never source evidence.
        raw=bytes((0,0,255,255,0,255,0,255,255,0,0,255,0,0,0,255))
        digest=hashlib.sha256(raw).hexdigest();name='diagnostic-rgb-black'
        (folder/'rgb-black.bgra').write_bytes(raw)
        data['ue_emission']={name:dict(file='rgb-black.bgra',width=2,height=2,sha256=digest,original_sha256=digest)}
        for g in data['groups']:
            if g.get('ue_emission_image'):g.update(ue_emission_image=name,secondary_filename=name,secondary_sha256=digest)
        data['source_scope']='SYNTHETIC emission RGB/black probe on retained FCA geometry, not original-image fidelity'
        scene=folder/'scene.json';scene.write_text(json.dumps(data),encoding='utf-8')
    groups=[g for g in data['groups'] if g.get('ue_emission_image')]
    if not groups:raise ValueError('Fixture has no original active-secondary emission bindings')
    profile=defaults();profile['values'].update(light0_enabled=False,light1_enabled=False,sky_enabled=False)
    report=dict(scope='Actual packaged original-map and live emission, no SFC',groups=len(groups),
        images=len(data['ue_emission']),source_sha256=source_hash,synthetic_colour_probe=colour_probe,cases=[])
    images={};channel=Channel();process=None
    try:
        path=output/'launch.json';save_atomic(path,profile);before=path.read_bytes()
        log=(output/'process.log').open('wb')
        process=subprocess.Popen([str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog',
            '-SFCDiagnostics','-SFCLiveAppearanceCheck',f'-SFCScene={scene}',f'-SFCOutput={output}',f'-SFCAppearance={path}',f'-SFCAppearanceLive={channel.name}'],stdout=log,stderr=subprocess.STDOUT)
        cases=[('original',{}),('ray-boost',dict(emissive_raytraced_multiplier=20)),('off',dict(emissive_enabled=False)),('strong',dict(emissive_strength=2)),
            ('desaturated',dict(emissive_desaturation=1)),('gamma',dict(emissive_gamma=2)),
            ('levels',dict(emissive_black=.2,emissive_white=.8)),('tint',dict(emissive_tint_r=.1)),
            ('diffuse_modulation',dict(emissive_diffuse_modulation=True)),
            ('diffuse_off',dict(base_multiplier=0,tint_r=0,tint_g=0,tint_b=0)),('restore',{})]
        for name,values in cases:
            p=copy.deepcopy(profile);p['values'].update(values);revision=channel.publish(p)
            deadline=time.monotonic()+(90 if revision==1 else 15)
            photo=output/f'live-{revision}00000.bmp';stats=output/f'live-{revision}.json'
            while not(channel.word(36)==revision and channel.word(40)==1 and photo.exists() and stats.exists()):
                if process.poll() is not None:raise ValueError('Renderer exited during '+name)
                if time.monotonic()>deadline:raise ValueError('Missing live emission readback: '+name)
                time.sleep(.01)
            images[name]=pixels(photo);receipt=json.loads(stats.read_text(encoding='utf-8-sig'))
            report['cases'].append(dict(name=name,receipt=receipt,pixels_sha256=hashlib.sha256(images[name].tobytes()).hexdigest()))
        base=images['original'];mask=np.any(base>5,axis=2)
        if mask.sum()<30 or images['off'].max()>2:raise ValueError('Emission not independent from dark hull/background')
        report['changed_pixels']={name:changed(image,base) for name,image in images.items()}
        visible_colored_pixels=int(((base.max(axis=2)-base.min(axis=2))>5).sum())
        report['visible_colored_pixels']=visible_colored_pixels
        required=['strong','gamma','levels','tint','diffuse_modulation']
        if colour_probe or visible_colored_pixels>=10:required.append('desaturated')
        else:report['desaturation_original_view']='Visible original emission is grayscale; require separate synthetic RGB probe'
        for name in required:
            if report['changed_pixels'][name]<10:raise ValueError('No demonstrated live illumination effect: '+name)
        for name in ('restore','diffuse_off','ray-boost'):
            if report['changed_pixels'][name]:raise ValueError('Original illumination changed with diffuse or restore')
        counters=[tuple(c['receipt'][k] for k in ('asset_builds','image_builds','material_builds')) for c in report['cases']]
        if len(set(counters))!=1:raise ValueError('Live material adjustment rebuilt resources')
        report['resource_builds']=counters[0]
        struct.pack_into('<I',channel.map,48,1);deadline=time.monotonic()+5
        while channel.word(40)!=3 and time.monotonic()<deadline:time.sleep(.01)
        if channel.word(40)!=3:raise ValueError('Live control did not detach')
        close_window(process);log.close()
        if process.returncode or path.read_bytes()!=before:raise ValueError('Exit or launch profile preservation failed')
        report['optional']={}
        for name in ('absent','association-mismatch','inactive','missing-file','unknown-policy','black-map'):
            folder=output/name;folder.mkdir();variant=copy.deepcopy(data)
            for desc in list(data['images'].values())+list(data.get('ue_emission',{}).values()):
                dest=folder/desc['file']
                if not dest.exists():os.link(scene.parent/desc['file'],dest)
            if name=='absent':variant.pop('ue_emission')
            if name=='unknown-policy':variant['ue_emission_policy']='unknown'
            for g in variant['groups']:
                if name=='inactive':g['flags']&=~0x20
                if name=='association-mismatch' and 'ue_emission_image' in g:g['secondary_sha256']='0'*64
            if name=='missing-file':
                for desc in variant['ue_emission'].values():desc['file']='missing-optional.bgra'
            if name=='black-map':
                black=bytes((0,0,0,255));digest=hashlib.sha256(black).hexdigest()
                (folder/'diagnostic-black.bgra').write_bytes(black)
                for desc in variant['ue_emission'].values():desc.update(file='diagnostic-black.bgra',width=1,height=1,sha256=digest,original_sha256=digest)
                for g in variant['groups']:
                    if g.get('ue_emission_image'):g['secondary_sha256']=digest
                variant['source_scope']='SYNTHETIC all-black emission test, not original-image fidelity'
            definition=folder/'scene.json';definition.write_text(json.dumps(variant),encoding='utf-8')
            settings=folder/'profile.json';p=copy.deepcopy(profile)
            if name=='black-map':p['values']['emissive_gamma']=4
            save_atomic(settings,p)
            args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog','-SFCDiagnostics','-SFCExit',f'-SFCScene={definition}',f'-SFCOutput={folder}',f'-SFCAppearance={settings}']
            with (folder/'process.log').open('wb') as log:r=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,timeout=90)
            if r.returncode or not(folder/'result.json').exists():raise ValueError('Optional map rejected base ship: '+name)
            image=pixels(folder/'ship.bmp')
            if changed(image,images['off']):raise ValueError('Invalid optional map still emitted: '+name)
            report['optional'][name]=dict(base_admitted=True,dark_pixels_match=True)
        if hashlib.sha256(original_scene.read_bytes()).hexdigest()!=source_hash:raise ValueError('Input modified')
        report.update(result='UE_ORIGINAL_ILLUMINATION_QUALIFIED',normal_exit=True,launch_unchanged=True)
        (output/'qualified.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps(report,indent=2))
    finally:
        if process and process.poll() is None:process.terminate();process.wait(timeout=10)
        channel.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('prepare')
    for key in ('packet','camera','game','folder'):p.add_argument(key,type=Path)
    p=sub.add_parser('run')
    for key in ('exe','scene','output'):p.add_argument(key,type=Path)
    p.add_argument('--colour-probe',action='store_true')
    a=vars(parser.parse_args());command=a.pop('command')
    if command=='prepare':print(prepare(**a))
    else:run(**a)

"""Saved fragment damage/SI qualification with explicit diagnostic mapping bounds."""
import copy,hashlib,json,struct,subprocess,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from qualify import ROOT,runtime_exe
from qualify_live_appearance import Channel,close_window
from qualify_break_stream import run as native_stream
from qualify_breaks import qualify as native_ue
sys.path.insert(0,str(ROOT/'src/rendering/ue'))
from appearance_profile import load,save_atomic

def diagnostic_inputs(capture,output):
    output.mkdir(parents=True,exist_ok=False);originals={}
    for revision in range(4,12):
        p=capture/f'LIVE-SCENE-001-asset-{revision}.bin';source=p.read_bytes();r=p.with_suffix('.json');refs=json.loads(r.read_text())
        originals[str(p)]=hashlib.sha256(source).hexdigest();originals[str(r)]=hashlib.sha256(r.read_bytes()).hexdigest()
        raw=bytearray(source);struct.pack_into('<3I',raw,27*4,0x41200000,0,1) # DIAGNOSTIC whole-model 10..0, not captured bounds.
        struct.pack_into('<I',raw,12,0);checksum=2166136261
        for b in raw:checksum=((checksum^b)*16777619)&0xffffffff
        struct.pack_into('<I',raw,12,checksum);refs['packet_fnv1a']=checksum
        refs['break_damage']=dict(schema='sfc.break.damage.v1',owner_epoch=refs['owner_epoch'],family=0,level=2)
        assert raw[256:]==source[256:]
        (output/p.name).write_bytes(raw);(output/r.name).write_text(json.dumps(refs),encoding='utf-8')
    (output/'diagnostic-provenance.json').write_text(json.dumps(dict(original_hashes=originals,bounds=[10,0],family=0,
        scope='Historical geometry/UV0/images unchanged. Bounds/family header annotations are explicit offline fixture input; live bounds/family use actual capture.'),indent=2))
    return originals

def pixels(exe,scene,profile,manifest,output,*,power=False):
    output.mkdir(parents=True,exist_ok=False);saved=profile.read_bytes();source=scene.read_bytes();images={};reports={}
    close=close_window
    if power:
        from qualify_damage_projection import close_projection_probe
        close=close_projection_probe
    base=json.loads(source);base['frames']=[copy.deepcopy(base['frames'][0])];f=base['frames'][0];f['viewport']=[0,0,512,288]
    # Diagnostic closer framing only, same model/projection/UV/images.
    view=np.array(f['view'],float);center=view@np.array(f['model'])@np.array([0,0,0,1]);view[:3,3]-=center[:3]*2/3;f['view']=view.tolist()
    for fixed in (False,True):
        label='heavy' if fixed else 'clean-reference';folder=output/label;folder.mkdir();data=copy.deepcopy(base)
        if not fixed:data['fragment'].pop('damage',None)
        path=scene.with_name('break-damage-pixels-'+label+'-'+hashlib.sha256(str(output).encode()).hexdigest()[:8]+'.json')
        assert not path.exists();path.write_text(json.dumps(data),encoding='utf-8')
        launch=load(profile);v=launch['values'];v.update(light0_enabled=True,light0_type='Directional',light0_intensity=3,
            light0_shadows=False,light1_enabled=False,sky_enabled=False,gi_method='None',reflection_method='None',
            emissive_enabled=False,emissive_strength=1,emissive_gamma=1,emissive_black=0,emissive_white=1,
            emissive_tint_r=1,emissive_tint_g=1,emissive_tint_b=1,emissive_desaturation=0,emissive_raytraced_multiplier=0,
            damage_emissive_strength=1,damage_transition_seconds=.15)
        if power:v.update(emissive_break_enabled=False)
        cfg=folder/'launch.json';save_atomic(cfg,launch);channel=Channel();process=None;samples=[];captures={}
        try:
            args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog','-SFCDiagnostics',
                '-SFCLiveAppearanceCheck',f'-SFCLiveDamageManifest={manifest.resolve()}','-SFCLiveDamageTier=-1',
                f'-SFCScene={path.resolve()}',f'-SFCAppearance={cfg}',f'-SFCOutput={folder}',f'-SFCAppearanceLive={channel.name}']
            if power:
                # Fixed time, two different deadlines. Compare against a neutral
                # gain and against zero hull tint with unchanged damage heat.
                args.append('-SFCBreakProbeSeconds=0.6')
            with (folder/'process.log').open('wb') as log:
                process=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
                checks=[('color',{}),('glow-off',dict(emissive_enabled=True,damage_emissive_strength=0)),
                    ('glow-on',dict(emissive_enabled=True,damage_emissive_strength=1)),
                    ('glow-boost',dict(emissive_enabled=True,damage_emissive_strength=4)),
                    ('restore',dict(emissive_enabled=True,damage_emissive_strength=1))]
                if power:
                    checks[0:0]=[
                        ('normal',dict(emissive_enabled=True,emissive_break_enabled=False)),
                        ('surge',dict(emissive_enabled=True,emissive_break_enabled=True,emissive_break_duration=10,emissive_break_peak=3)),
                        ('blackout',dict(emissive_enabled=True,emissive_break_enabled=True,emissive_break_duration=.5)),
                        ('zero-hull',dict(emissive_enabled=True,emissive_break_enabled=False,emissive_tint_r=0,emissive_tint_g=0,emissive_tint_b=0))]
                for name,changes in checks:
                    candidate=copy.deepcopy(launch);candidate['values'].update(changes);rev=channel.publish(candidate)
                    photo=folder/f'live-{rev}00000.bmp';stats=folder/f'live-{rev}.json';deadline=time.monotonic()+90
                    while True:
                        if process.poll() is not None:raise RuntimeError('Break damage renderer exited')
                        try:
                            if channel.word(36)==rev and channel.word(40)==1:
                                receipt=json.loads(stats.read_text(encoding='utf-8-sig'))
                                with Image.open(photo) as im:picture=np.asarray(im.convert('RGB')).copy()
                                break
                        except (OSError,ValueError):pass
                        if time.monotonic()>deadline:raise RuntimeError('Missing matching break damage pixels')
                        time.sleep(.01)
                    state=receipt['damage']['instances'][0]
                    assert state['tier']==(2 if fixed else -1) and state['native_fixed_heavy']==fixed
                    assert state['weights']==([0,0,1] if fixed else [0,0,0])
                    captures[name]=picture;samples.append(receipt);Image.fromarray(picture).save(folder/(name+'.png'))
                close(process)
            assert process.returncode==0
            assert len({tuple(x[k] for k in ('asset_builds','image_builds','material_builds')) for x in samples})==1
            assert np.abs(captures['restore'].astype(int)-captures['glow-on'].astype(int)).max()<=2
            delta=captures['glow-boost'].astype(int)-captures['glow-off'].astype(int)
            brighter=int((delta.max(axis=2)>3).sum())
            if fixed:assert brighter>0,'Damage SI did not light fragment'
            else:assert np.abs(delta).max()<=2,'Damage gain affected clean fragment'
            images[label]=captures;reports[label]=dict(samples=samples,damage_gain_brighter_pixels=brighter,normal_exit=True)
            if power:
                surge=captures['surge'].astype(int)-captures['normal'].astype(int)
                dark=captures['blackout'].astype(int)-captures['zero-hull'].astype(int)
                assert (surge>3).any(),'No visible power surge'
                assert np.abs(dark).max()<=2,'Blackout differs from zero hull emission'
                assert np.abs(captures['restore'].astype(int)-captures['normal'].astype(int)).max()<=2
                if fixed:assert (captures['blackout'].astype(int)-captures['color'].astype(int)>3).any()
                reports[label]['surge_pixels']=int((surge.max(axis=2)>3).sum())
                reports[label]['blackout_error']=int(np.abs(dark).max())
        finally:
            if process and process.poll() is None:close(process)
            channel.close()
    delta=np.abs(images['heavy']['color'].astype(int)-images['clean-reference']['color'].astype(int))
    changed=int((delta.max(axis=2)>3).sum());assert changed>0,'Heavy damage did not change fragment colour'
    assert profile.read_bytes()==saved and scene.read_bytes()==source
    report=dict(result='BREAK_DAMAGE_PIXELS_PASS',changed_color_pixels=changed,cases=reports,settings_unchanged=True,
        scope='Actual saved-piece material pixels with explicit diagnostic bounds/closer camera; not live native-bound mapping acceptance')
    (output/'qualified.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('PASS break damage colour pixels',changed,'SI brighter',reports['heavy']['damage_gain_brighter_pixels'],flush=True)
    return report

def run(output,exe,capture,camera,profile,game,power=False):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    original=diagnostic_inputs(capture,output/'annotated')
    native_stream(output/'annotated',output/'stream',ROOT/'artifacts/break-live/bin/m1_break_stream_saved_tests.exe')
    native_ue(exe,output/'stream/received',camera,profile,game,output/'ue-native')
    q=json.loads((output/'ue-native/input/prepared.json').read_text())
    for index in range(4):
        folder=output/f'ue-native/piece-{index}'
        events=[json.loads(s) for s in (folder/'applied-damage.jsonl').read_text().splitlines()]
        assert events and all(e['native_fixed_heavy'] and e['applied_tier']==2 and e['applied_family']==0 for e in events)
    manifest=output/'ue-native/piece-0/service/damage-source.json'
    pixels(exe,Path(q['inputs'][0]['path']),profile,manifest,output/'pixels',power=power)
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in original.items())
    (output/'qualified.json').write_text(json.dumps(dict(result='SAVED_BREAK_DAMAGE_PASS',originals_unchanged=True,
        scope='Native deterministic capture bounds tested separately. Saved geometry receives labelled diagnostic metadata; live acceptance pending.'),indent=2))

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path)
    p.add_argument('--exe',type=Path,default=ROOT/'artifacts/ue-foundation/Shipping/package/Windows/SFCUEWrapper.exe')
    p.add_argument('--capture',type=Path,default=ROOT/'artifacts/remix-runtime/runs/20261108-054758-017705-in-game/gate')
    p.add_argument('--camera',type=Path,default=ROOT/'artifacts/ue-foundation/stream-resize-20261204-01/input/scene.json')
    p.add_argument('--profile',type=Path,default=ROOT/'artifacts/ue-foundation/appearance/profiles/calibration.json')
    p.add_argument('--game',type=Path,default=(Path(__file__).resolve().parents[3]/'SFC-Remix-Return-Test'))
    p.add_argument('--power',action='store_true',help='Compare hull surge and blackout independently of damage heat')
    run(**vars(p.parse_args()))

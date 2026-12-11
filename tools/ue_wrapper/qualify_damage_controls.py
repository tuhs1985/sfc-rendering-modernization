"""Bounded actual packaged damage-SI live-control qualification; never starts SFC."""
import copy,hashlib,json,subprocess,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from qualify import ROOT,runtime_exe
from qualify_live_appearance import Channel,close_window
sys.path.insert(0,str(ROOT/'src/rendering/ue'))
from appearance_profile import load,save_atomic


def run(exe,scene,profile,manifest,output,feather_start=0,feather_stop=5):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    original=scene.read_bytes();saved=profile.read_bytes();data=json.loads(original)
    data['frames']=[copy.deepcopy(data['frames'][0])]
    data['frames'][0]['viewport']=[0,0,512,288]
    data['source_scope']='Diagnostic output extent only; original captured FCA arrays, UVs and images unchanged'
    derived=scene.with_name('damage-controls-'+hashlib.sha256(str(output).encode()).hexdigest()[:12]+'.json')
    assert not derived.exists();derived.write_text(json.dumps(data),encoding='utf-8')
    report=dict(source_sha256=hashlib.sha256(original).hexdigest(),profile_sha256=hashlib.sha256(saved).hexdigest(),cases={})
    for tier in (-1,2):
        folder=output/('undamaged' if tier<0 else 'heavy');folder.mkdir()
        launch=load(profile);v=launch['values']
        # Isolate original self-emission from direct/GI noise. This is a private
        # diagnostic copy, never a saved calibration update or proposed default.
        v.update(light0_enabled=False,light1_enabled=False,sky_enabled=False,gi_method='None',reflection_method='None',
            emissive_enabled=True,emissive_strength=1,emissive_gamma=1,emissive_black=0,emissive_white=1,
            emissive_tint_r=1,emissive_tint_g=1,emissive_tint_b=1,emissive_desaturation=0,
            emissive_raytraced_multiplier=0,damage_transition_seconds=.15,damage_emissive_strength=1,
            damage_feather_start_percent=feather_start,damage_feather_percent=feather_stop)
        path=folder/'launch.json';save_atomic(path,launch);channel=Channel();process=None;images={};samples=[]
        try:
            args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog','-SFCDiagnostics',
                '-SFCLiveAppearanceCheck',f'-SFCLiveDamageManifest={manifest.resolve()}',f'-SFCLiveDamageTier={tier}',
                f'-SFCScene={derived}',f'-SFCAppearance={path}',f'-SFCOutput={folder}',f'-SFCAppearanceLive={channel.name}']
            with (folder/'process.log').open('wb') as log:
                process=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
                cases=[('initial',{},1),('off',{'damage_emissive_strength':0},1),('boost',{'damage_emissive_strength':4},1),
                    ('restore',{},1),('duration',{'damage_transition_seconds':.45},1),
                    ('locked',{'damage_transition_seconds':.45,'damage_feather_percent':feather_stop+1},2),
                    ('locked-start',{'damage_transition_seconds':.45,'damage_feather_start_percent':feather_start+1},2),('restore-duration',{},1)]
                for name,changes,status in cases:
                    candidate=copy.deepcopy(launch);candidate['values'].update(changes);revision=channel.publish(candidate)
                    photo=folder/f'live-{revision}00000.bmp';stats=folder/f'live-{revision}.json';deadline=time.monotonic()+90
                    while not (channel.word(36)==revision and channel.word(40)==status and photo.exists() and stats.exists()):
                        if process.poll() is not None:raise RuntimeError('Damage control renderer exited')
                        if time.monotonic()>deadline:raise RuntimeError('No matching damage-control image/receipt: '+name)
                        time.sleep(.01)
                    images[name]=np.asarray(Image.open(photo).convert('RGB')).copy()
                    receipt=json.loads(stats.read_text(encoding='utf-8-sig'));damage=receipt['damage']
                    assert damage['instances'][0]['tier']==tier
                    expected_duration=.45 if name in ('duration','locked','locked-start') else .15
                    assert abs(damage['transition_seconds']-expected_duration)<1e-6
                    assert damage['mask_feather_percent']==feather_stop
                    assert damage['mask_feather_start_percent']==feather_start
                    assert damage['instances'][0]['weights']==([0,0,0] if tier<0 else [0,0,1])
                    samples.append(dict(name=name,status=status,receipt=receipt))
                close_window(process)
            assert process.returncode==0
            counts={tuple(s['receipt'][k] for k in ('asset_builds','image_builds','material_builds')) for s in samples}
            assert len(counts)==1,'Live tuning rebuilt retained resources'
            initial=images['initial'].astype(int)
            for name in ('restore','duration','locked','locked-start','restore-duration'):
                assert np.abs(images[name].astype(int)-initial).max()<=2,(tier,name,'restoration differs')
            if tier<0:
                assert all(np.abs(a.astype(int)-initial).max()<=2 for a in images.values()),'Damage gain changed normal ship emission'
                metrics=dict(max_normal_difference=max(int(np.abs(a.astype(int)-initial).max()) for a in images.values()))
            else:
                delta=images['boost'].astype(int)-images['off'].astype(int)
                metrics=dict(brighter_pixels=int((delta.max(axis=2)>5).sum()),mean_boost=float(delta.mean()),
                    initial_mean=float(images['initial'].mean()),off_mean=float(images['off'].mean()),boost_mean=float(images['boost'].mean()))
                assert metrics['brighter_pixels']>5 and metrics['boost_mean']>metrics['initial_mean']>metrics['off_mean'],metrics
                Image.fromarray(images['boost']).save(folder/'boost.png')
            report['cases'][str(tier)]=dict(metrics=metrics,samples=samples,resource_counts=list(counts)[0],normal_exit=True)
            print('PASS tier',tier,metrics,flush=True)
        finally:
            if process and process.poll() is None:close_window(process)
            channel.close()
    assert profile.read_bytes()==saved and scene.read_bytes()==original
    report.update(result='UE_DAMAGE_LIVE_CONTROLS_QUALIFIED',saved_inputs_unchanged=True,feather=[feather_start,feather_stop],
        scope='Original damage SI self-emission under isolated diagnostic lighting; not bloom, GI quality or live SFC destruction acceptance')
    (output/'qualified.json').write_text(json.dumps(report,indent=2),encoding='utf-8');return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','scene','profile','manifest','output'):p.add_argument(name,type=Path)
    p.add_argument('--feather-start',type=float,default=0);p.add_argument('--feather-stop',type=float,default=5)
    run(**vars(p.parse_args()))

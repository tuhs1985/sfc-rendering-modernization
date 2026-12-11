"""Separate mapped self-emission from GI response on retained hull pixels."""
import argparse,copy,hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image
from qualify import ROOT,runtime_exe
sys.path.insert(0,str(ROOT/'src/rendering/ue'))
from appearance_profile import validate,save_atomic


def run(exe,scene,profile,output,separate=False):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    original=profile.read_bytes();source=scene.read_bytes();data=json.loads(source)
    base=validate(json.loads(original));(output/'user-profile-snapshot.json').write_bytes(original)
    f=copy.deepcopy(data['frames'][0]);view=np.array(f['view'],float)
    center=view@np.array(f['model'])@np.array([0,0,0,1]);view[:3,3]-=center[:3]*2/3
    f.update(view=view.tolist(),viewport=[0,0,512,288]);data['frames']=[f]
    data['source_scope']='Explicit closer diagnostic camera; original FCA arrays/images; no live observation'
    token=hashlib.sha256(str(output).encode()).hexdigest()[:12];derived=scene.parent/('emissive-spill-'+token+'.json')
    if derived.exists():raise ValueError('Use fresh output')
    derived.write_text(json.dumps(data),encoding='utf-8')
    report=dict(scope='Display RGB diagnostic, not HDR radiometry. GI-on/off and map-on/off separate self-emission; original rig unchanged.',
        source_sha256=hashlib.sha256(source).hexdigest(),profile_sha256=hashlib.sha256(original).hexdigest(),cases={},analysis={})
    samples={};expected_mask=None
    setups=[('current',float(base['values']['emissive_strength']),'None'),('strong',20.,'None'),
            ('current-reflections',float(base['values']['emissive_strength']),base['values']['reflection_method'])]
    if separate:setups=[('current',1.,'None'),('strong',20.,'None'),('current-reflections',20.,base['values']['reflection_method'])]
    for group,strength,reflection in setups:
        for gi,emission in ((False,False),(False,True),(True,False),(True,True)):
            name=f'{group}-gi{int(gi)}-map{int(emission)}';folder=output/name;folder.mkdir()
            p=copy.deepcopy(base);p['values'].update(gi_method='Lumen' if gi else 'None',reflection_method=reflection,
                lumen_ray_lighting_mode='Hit Lighting',emissive_enabled=emission,emissive_strength=strength)
            if separate:p['values'].update(emissive_strength=base['values']['emissive_strength'],emissive_raytraced_multiplier=strength)
            launch=folder/'profile.json';save_atomic(launch,p)
            args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog',
                  '-SFCDiagnostics','-SFCStillLightingProbe','-SFCStillLightingPasses=both',
                  f'-SFCScene={derived.resolve()}',f'-SFCAppearance={launch}',f'-SFCOutput={folder}']
            with (folder/'process.log').open('wb') as log:r=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,timeout=90)
            if r.returncode:raise ValueError('Spill process failed: '+name)
            photos=sorted(folder.glob('still-*.bmp'));assert len(photos)==16
            arrays=[]
            for photo in photos:
                a=np.asarray(Image.open(photo).convert('RGB')).copy();dest=photo.with_suffix('.png');Image.fromarray(a).save(dest)
                assert np.array_equal(a,np.asarray(Image.open(dest).convert('RGB')));arrays.append(a);photo.unlink()
            frames=np.stack(arrays).astype(float);mask=np.fromfile(folder/'physical-ship-mask.bin',np.uint8).reshape(288,512)!=0
            if expected_mask is None:expected_mask=mask
            assert np.array_equal(mask,expected_mask),'Physical coverage changed'
            samples[group,gi,emission]=(frames.mean(0),frames.var(0))
            report['cases'][name]=dict(coverage=int(mask.sum()),mean_hull_rgb=float(frames[:,mask].mean()),
                mean_temporal_std=float(frames.std(0)[mask].mean()),gi=gi,emission=emission,strength=strength,reflection=reflection)
            (output/'observations.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        off0=samples[group,False,False][0];off1=samples[group,False,True][0]
        on0=samples[group,True,False][0];on1=samples[group,True,True][0]
        direct=np.any(abs(off1-off0)>2,axis=2)
        # Exclude self-emitting/reflected-source pixels and a one-pixel edge ring.
        padded=np.pad(direct,1);dilated=np.zeros_like(direct)
        for y in range(3):
            for x in range(3):dilated|=padded[y:y+288,x:x+512]
        receiving=expected_mask&~dilated
        delta=on1-on0;residual=delta-(off1-off0)
        variance=sum(samples[group,g,e][1] for g in (False,True) for e in (False,True))
        guard=np.maximum(2,3*np.sqrt(variance))
        report['analysis'][group]=dict(non_self_lit_hull_pixels=int(receiving.sum()),
            map_response_pixels_over2=int((receiving&np.any(delta>2,axis=2)).sum()),
            gi_residual_pixels_over2=int((receiving&np.any(residual>2,axis=2)).sum()),
            gi_residual_over_noise_guard=int((receiving&np.any(residual>guard,axis=2)).sum()),
            mean_positive_gi_residual=float(np.maximum(residual[receiving],0).mean()) if receiving.any() else None,
            maximum_gi_residual=float(residual[receiving].max()) if receiving.any() else None)
        print(group,json.dumps(report['analysis'][group]),flush=True)
    if separate:
        direct_difference=abs(samples['strong',False,True][0]-samples['current',False,True][0])
        report['separation']=dict(primary_camera_pixels_over2=int(np.any(direct_difference>2,axis=2).sum()),
            primary_max_difference=float(direct_difference.max()),
            neutral_multiplier=1,boosted_multiplier=20,visible_strength=base['values']['emissive_strength'],
            reflection_limitation='Native ray-traced material also affects Lumen reflections')
        assert report['separation']['primary_camera_pixels_over2']==0,'Primary-camera glow changed'
        assert report['analysis']['strong']['mean_positive_gi_residual']>report['analysis']['current']['mean_positive_gi_residual']*2,'No stronger receiving-hull contribution'
        print('separation',json.dumps(report['separation']),flush=True)
    report.update(original_scene_unchanged=scene.read_bytes()==source,
        user_profile_unchanged=profile.read_bytes()==original,result='EMISSIVE_HULL_RESPONSE_MEASURED_NOT_GAMEPLAY_ACCEPTANCE')
    (output/'observations.json').write_text(json.dumps(report,indent=2),encoding='utf-8');return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('exe','scene','profile','output'):p.add_argument(key,type=Path)
    p.add_argument('--separate',action='store_true')
    run(**vars(p.parse_args()))

"""Bounded saved-record UE adapter test, not a live hardpoint-placement claim."""
import copy,hashlib,json,struct,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image
from qualify import ROOT,runtime_exe
sys.path.insert(0,str(ROOT/'src/rendering/ue'))
from appearance_profile import load,save_atomic

def run(exe,scene,profile,trace,output):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    source=scene.read_bytes();saved=profile.read_bytes();data=json.loads(source)
    f=copy.deepcopy(data['frames'][0]);view=np.array(f['view'],float)
    center=view@np.array(f['model'])@np.array([0,0,0,1]);view[:3,3]-=center[:3]*2/3
    f.update(view=view.tolist(),viewport=[0,0,512,288]);data['frames']=[f]
    data['source_scope']='Explicit stationary camera and diagnostic light placement; saved FCA geometry; no cross-session pose association'
    derived=scene.parent/('weapon-light-'+hashlib.sha256(str(output).encode()).hexdigest()[:12]+'.json')
    if derived.exists():raise ValueError('Use a fresh output')
    derived.write_text(json.dumps(data),encoding='utf-8')
    sample=None
    with trace.open(encoding='utf-8') as stream:
        for line in stream:
            event=json.loads(line)
            sample=next((s for s in event['slots'] if s.get('submitted') and s.get('native_words')),None)
            if sample:break
    if not sample:raise ValueError('No original light record')
    words=sample['native_words'];base=load(profile)
    base['values'].update(gi_method='None',reflection_method='None',sky_enabled=False,light0_enabled=False,
        light1_enabled=False,emissive_enabled=False,weapon_lights_enabled=True,weapon_intensity=1,
        weapon_source_radius=2,weapon_attenuation_radius=100,weapon_shadows=False)
    report=dict(scope=data['source_scope'],profile_sha256=hashlib.sha256(saved).hexdigest(),
        source_sha256=hashlib.sha256(source).hexdigest(),trace=str(trace),original_record=words,cases={})
    for name,x,enabled,off_step in [('off',-4,False,False),('left',-4,True,False),('right',4,True,False),('off-step',-4,True,True),('inside',0,True,False),('overlap',-4,True,False)]:
        folder=output/name;folder.mkdir();p=copy.deepcopy(base);p['values']['weapon_lights_enabled']=enabled
        launch=folder/'profile.json';save_atomic(launch,p)
        # Retain native type/RGB/range; only placement is an explicit fixture.
        position=np.array(f['model'])@np.array([x,0 if name=='inside' else 5,0,1]);record=list(words)
        record[4:7]=struct.unpack('<3I',struct.pack('<3f',*position[:3]))
        records=[0]*1024;records[32:48]=record
        enables=[1,1,1]+[0]*61
        if name=='overlap':
            second=list(record);second[7:10]=struct.unpack('<3I',struct.pack('<3f',0,0,1))
            records[48:64]=second;enables[3]=1
        raw=struct.pack('<4IQ',1,event.get('manager',1),event.get('thread',1),1,1)
        raw+=struct.pack('<1024I',*records)+bytes(enables)
        bank=folder/'source-light-frame.bin';bank.write_bytes(raw)
        args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog',
            '-SFCDiagnostics','-SFCStillLightingProbe','-SFCStillLightingPasses=both',
            f'-SFCWeaponLightProbe={bank}',f'-SFCScene={derived.resolve()}',f'-SFCAppearance={launch}',f'-SFCOutput={folder}']
        if off_step:args.append('-SFCWeaponLightOffStep')
        with (folder/'process.log').open('wb') as log:
            result=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,timeout=90)
        if result.returncode:raise ValueError('Weapon light fixture process failed: '+name)
        receipt=json.loads((folder/'weapon-64.json').read_text(encoding='utf-8-sig'))
        photos=sorted(folder.glob('still-*.bmp'));assert len(photos)==16
        arrays=[]
        for photo in photos:
            a=np.asarray(Image.open(photo).convert('RGB')).copy();dest=photo.with_suffix('.png');Image.fromarray(a).save(dest)
            assert np.array_equal(a,np.asarray(Image.open(dest).convert('RGB')));arrays.append(a);photo.unlink()
        mask=np.fromfile(folder/'physical-ship-mask.bin',np.uint8).reshape(288,512)!=0
        frames=np.stack(arrays).astype(float)
        np.savez_compressed(folder/'pixels.npz',frames=frames.astype(np.uint8),mask=mask)
        report['cases'][name]=dict(receipt=receipt,position_native=position[:3].tolist(),
            hull_rgb=frames[:,mask].mean(axis=(0,1)).tolist(),early_mean=float(frames[:4,mask].mean()),late_mean=float(frames[-4:,mask].mean()))
        print(name,report['cases'][name],flush=True)
    off=report['cases']['off'];left=report['cases']['left'];right=report['cases']['right'];step=report['cases']['off-step']
    assert off['receipt']['retained_components']==0
    for case in (left,right,step):
        assert case['receipt']['retained_components']==1 and case['receipt']['lights'][0]['visible']
        assert case['receipt']['lights'][0]['slot']==2
        assert sum(case['hull_rgb'])>sum(off['hull_rgb'])+3
    assert left['receipt']['lights'][0]['position_cm']!=right['receipt']['lights'][0]['position_cm']
    overlap=report['cases']['overlap']
    assert overlap['receipt']['retained_components']==2
    assert overlap['hull_rgb'][2]>left['hull_rgb'][2]+1
    final=json.loads((output/'off-step/weapon-73.json').read_text(encoding='utf-8-sig'))
    assert final['retained_components']==1 and not final['lights'][0]['visible']
    assert step['late_mean']<step['early_mean']*.5+1
    assert scene.read_bytes()==source and profile.read_bytes()==saved
    report.update(result='SOURCE_LIGHT_UE_ADAPTER_GPU_PASS',original_inputs_unchanged=True)
    (output/'qualified.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('exe','scene','profile','trace','output'):p.add_argument(key,type=Path)
    run(**vars(p.parse_args()))

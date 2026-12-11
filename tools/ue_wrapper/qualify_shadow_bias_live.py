"""Verify live normal-bias readback and bridge pixels with fixed saved lighting."""
import argparse,json,subprocess,time,struct
from pathlib import Path
import numpy as np
from PIL import Image
from qualify_live_appearance import Channel,close_window,load,save_atomic,runtime_exe

def run(exe,scene,profile_path,output):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    profile=load(profile_path);original={k:v for k,v in profile['values'].items() if k.startswith(('light','sky_'))};path=output/'launch.json';save_atomic(path,profile);saved=path.read_bytes()
    channel=Channel();process=None;report={'cases':[]};images={}
    try:
        args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog','-SFCDiagnostics','-SFCLiveAppearanceCheck',f'-SFCScene={scene.resolve()}',f'-SFCOutput={output}',f'-SFCAppearance={path}',f'-SFCAppearanceLive={channel.name}']
        with (output/'process.log').open('wb') as log:
            process=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
            for name,value in [('corrected',.01),('engine_default',.1),('restored',.01)]:
                candidate={'schema_version':1,'values':dict(profile['values'],raytracing_normal_bias=value)}
                assert {k:v for k,v in candidate['values'].items() if k.startswith(('light','sky_'))}==original
                revision=channel.publish(candidate);photo=output/f'live-{revision}00000.bmp';receipt=output/f'live-{revision}.json';until=time.monotonic()+90
                while not(channel.word(36)==revision and channel.word(40)==1 and photo.exists() and receipt.exists()):
                    if process.poll() is not None:raise ValueError('Renderer exited')
                    if time.monotonic()>until:raise TimeoutError('Live bias readback '+name)
                    time.sleep(.01)
                data=json.loads(receipt.read_text(encoding='utf-8-sig'))
                if abs(data['ray_normal_bias']-value)>1e-6:raise ValueError('Native bias differs from control value')
                with Image.open(photo) as im:images[name]=np.asarray(im.convert('RGB')).astype(int)
                report['cases'].append(dict(name=name,receipt=data))
            delta=images['corrected']-images['engine_default'];changed=np.any(abs(delta)>2,axis=2)
            if changed.sum()<20:raise ValueError('No live shadow detail response')
            # Manually identified bridge region in this exact archived FCA camera, not a universal part selector.
            roi=delta[740:770,900:945];bridge=int((roi.mean(axis=2)<-2).sum())
            if bridge<5:raise ValueError('No demonstrated bridge-region shadow recovery')
            restored_changed=int(np.any(abs(images['restored']-images['corrected'])>2,axis=2).sum())
            if restored_changed:raise ValueError('Restored bias did not restore shadow pixels within measured2LSB dither')
            counters=[tuple(c['receipt'][k] for k in ('asset_builds','image_builds','material_builds')) for c in report['cases']]
            if len(set(counters))!=1 or path.read_bytes()!=saved:raise ValueError('Bias rebuilt resources or rewrote launch profile')
            struct.pack_into('<I',channel.map,48,1);until=time.monotonic()+5
            while channel.word(40)!=3 and time.monotonic()<until:time.sleep(.01)
            if channel.word(40)!=3:raise ValueError('Control stop not acknowledged')
            report.update(restored_changed_pixels=restored_changed,changed_pixels=int(changed.sum()),bridge_darker_pixels=bridge,resource_builds=counters[0],lighting_unchanged=True,launch_unchanged=True)
            (output/'observations.json').write_text(json.dumps(report,indent=2))
            close_window(process)
            if process.returncode:raise ValueError('Normal shutdown failed')
        report.update(result='UE_LIVE_SHADOW_BIAS_QUALIFIED',restored_changed_pixels=restored_changed,changed_pixels=int(changed.sum()),bridge_darker_pixels=bridge,resource_builds=counters[0],lighting_unchanged=True,launch_unchanged=True,normal_exit=True)
        (output/'qualified.json').write_text(json.dumps(report,indent=2));return report
    finally:
        if process and process.poll() is None:process.terminate();process.wait(timeout=10)
        channel.close()
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','scene','profile','output'):p.add_argument(name,type=Path)
    a=p.parse_args();print(json.dumps(run(a.exe,a.scene,a.profile,a.output),indent=2))

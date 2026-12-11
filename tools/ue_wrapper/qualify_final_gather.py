"""Bounded native Final Gather quality/noise/GPU and live-update checks; no SFC."""
import argparse,copy,hashlib,json,struct,subprocess,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from qualify import ROOT,runtime_exe
from qualify_live_appearance import Channel,close_window
sys.path.insert(0,str(ROOT/'src/rendering/ue'))
from appearance_profile import load,save_atomic


def statistics(values):
    a=np.asarray(values,float)
    return dict(median=float(np.median(a)),p95=float(np.percentile(a,95)),p99=float(np.percentile(a,99)),maximum=float(a.max()),samples=len(a))


def run(exe,scene,profile,output,compare_quality=2):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    source=scene.read_bytes();saved=profile.read_bytes();base=load(profile)
    (output/'user-profile-snapshot.json').write_bytes(saved)
    base['values'].update(gi_method='Lumen',reflection_method='None',lumen_ray_lighting_mode='Hit Lighting',
                          emissive_raytraced_multiplier=20,light1_enabled=False)
    data=json.loads(source);f=copy.deepcopy(data['frames'][0]);view=np.array(f['view'],float)
    center=view@np.array(f['model'])@np.array([0,0,0,1]);view[:3,3]-=center[:3]*2/3
    f.update(view=view.tolist(),viewport=[0,0,512,288]);data['frames']=[f]
    token=hashlib.sha256(str(output).encode()).hexdigest()[:12];derived=scene.parent/('gather-quality-'+token+'.json')
    assert not derived.exists();derived.write_text(json.dumps(data),encoding='utf-8')
    report=dict(scope='Stationary original FCA/private fill-off emission20; 512x288; color capture GPU only. Diagnostic timestamps/readback serialize work, not game FPS or end-to-end timing.',
                source_sha256=hashlib.sha256(source).hexdigest(),profile_sha256=hashlib.sha256(saved).hexdigest(),cases={})
    mask0=None
    # ABBA reduces simple warm-cache/order bias; not a statistical confidence claim.
    for name,quality in [('q1-a',1),(f'q{compare_quality}-a',compare_quality),(f'q{compare_quality}-b',compare_quality),('q1-b',1)]:
        folder=output/name;folder.mkdir();p=copy.deepcopy(base);p['values']['lumen_final_gather_quality']=quality
        launch=folder/'profile.json';save_atomic(launch,p)
        args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog',
              '-SFCDiagnostics','-SFCStillLightingProbe','-SFCStillLightingPasses=both',
              '-SFCStillLightingTiming','-SFCStillLightingSamples=64',
              f'-SFCScene={derived.resolve()}',f'-SFCAppearance={launch}',f'-SFCOutput={folder}']
        with (folder/'process.log').open('wb') as log:r=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,timeout=90)
        if r.returncode:raise ValueError('Quality fixture process failed:'+name)
        receipt=json.loads((folder/'still-lighting.json').read_text(encoding='utf-8-sig'))
        if receipt['final_gather_quality']!=quality or receipt['samples']!=64:raise ValueError('Quality/sample readback mismatch')
        arrays=[]
        photos=sorted(folder.glob('still-*.bmp'),key=lambda p:int(p.stem.split('-')[-1]));assert len(photos)==64
        for photo in photos:
            a=np.asarray(Image.open(photo).convert('RGB')).copy();dest=photo.with_suffix('.png');Image.fromarray(a).save(dest)
            assert np.array_equal(a,np.asarray(Image.open(dest).convert('RGB')));arrays.append(a);photo.unlink()
        frames=np.stack(arrays).astype(float);mask=np.fromfile(folder/'physical-ship-mask.bin',np.uint8).reshape(288,512)!=0
        if mask0 is None:mask0=mask
        assert np.array_equal(mask,mask0),'Physical coverage changed'
        times=receipt['capture_gpu_ms'];assert len(times)>=128,'Missing bounded GPU timestamps'
        # Final capture at tick128 is not a saved image; tail excludes it.
        measured=times[-65:-1];std=frames.std(0).mean(2)
        report['cases'][name]=dict(quality=quality,coverage=int(mask.sum()),samples=64,
            mean_hull_rgb=float(frames[:,mask].mean()),mean_temporal_std=float(std[mask].mean()),
            p95_temporal_std=float(np.percentile(std[mask],95)),
            mean_adjacent_change=float(abs(np.diff(frames,axis=0))[:,mask].mean()),gpu_color_ms=statistics(measured))
        (output/'observations.json').write_text(json.dumps(report,indent=2));print(name,json.dumps(report['cases'][name]),flush=True)
    aggregate={}
    for quality in (1,compare_quality):
        cases=[r for r in report['cases'].values() if r['quality']==quality]
        aggregate[str(quality)]={k:float(np.mean([r[k] for r in cases])) for k in ('mean_temporal_std','p95_temporal_std','mean_adjacent_change')}
        aggregate[str(quality)]['gpu_median_ms']=float(np.mean([r['gpu_color_ms']['median'] for r in cases]))
    report['aggregate']=aggregate
    report['relative']=dict(adjacent_noise_change_percent=(aggregate[str(compare_quality)]['mean_adjacent_change']/aggregate['1']['mean_adjacent_change']-1)*100,
        gpu_median_change_percent=(aggregate[str(compare_quality)]['gpu_median_ms']/aggregate['1']['gpu_median_ms']-1)*100)
    assert scene.read_bytes()==source and profile.read_bytes()==saved
    report.update(original_inputs_unchanged=True,all_masks_equal=True,result='FINAL_GATHER_QUALITY_NOISE_COST_MEASURED_NOT_GAMEPLAY_ACCEPTANCE')
    (output/'observations.json').write_text(json.dumps(report,indent=2));print('relative',report['relative'],flush=True)
    return report


def live(exe,scene,profile,output):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    saved=profile.read_bytes();base=load(profile);base['values'].update(gi_method='Lumen',lumen_ray_lighting_mode='Hit Lighting',lumen_final_gather_quality=1)
    path=output/'launch.json';save_atomic(path,base);initial=path.read_bytes();channel=Channel();process=None;receipts=[]
    try:
        with (output/'process.log').open('wb') as log:
            process=subprocess.Popen([str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog',
                '-SFCDiagnostics','-SFCLiveAppearanceCheck',f'-SFCScene={scene.resolve()}',f'-SFCOutput={output}',
                f'-SFCAppearance={path}',f'-SFCAppearanceLive={channel.name}'],stdout=log,stderr=subprocess.STDOUT)
            for quality in (1,2,1):
                p=copy.deepcopy(base);p['values']['lumen_final_gather_quality']=quality;revision=channel.publish(p)
                stats=output/f'live-{revision}.json';photo=output/f'live-{revision}00000.bmp';deadline=time.monotonic()+90
                while not(channel.word(36)==revision and channel.word(40)==1 and stats.exists() and photo.exists()):
                    if process.poll() is not None or time.monotonic()>deadline:raise ValueError('Missing live quality acknowledgement')
                    time.sleep(.01)
                receipt=json.loads(stats.read_text(encoding='utf-8-sig'));assert receipt['capture_lighting']['final_gather_quality']==quality
                receipts.append(receipt)
            counters={(r['asset_builds'],r['image_builds'],r['material_builds']) for r in receipts};assert len(counters)==1
            struct.pack_into('<I',channel.map,48,1);deadline=time.monotonic()+5
            while channel.word(40)!=3 and time.monotonic()<deadline:time.sleep(.01)
            assert channel.word(40)==3;close_window(process)
        assert not process.returncode and profile.read_bytes()==saved and path.read_bytes()==initial
        report=dict(result='NATIVE_LIVE_FINAL_GATHER_QUALITY_QUALIFIED',sequence=[1,2,1],receipts=receipts,resource_builds=list(next(iter(counters))),
                    normal_exit=True,user_profile_unchanged=True)
        (output/'qualified.json').write_text(json.dumps(report,indent=2));print('live quality1/2/1; builds',report['resource_builds'],flush=True)
        return report
    finally:
        if process and process.poll() is None:process.terminate();process.wait(timeout=10)
        channel.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('exe','scene','profile','output'):p.add_argument(k,type=Path)
    p.add_argument('--live',action='store_true');p.add_argument('--compare-quality',type=int,choices=(2,8),default=2)
    args=vars(p.parse_args());mode=args.pop('live')
    if mode:args.pop('compare_quality')
    (live if mode else run)(**args)

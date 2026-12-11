"""Explicit GPU history verification then isolated Lumen control experiments; no SFC."""
import argparse,copy,hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image
from qualify import ROOT,runtime_exe
sys.path.insert(0,str(ROOT/'src/rendering/ue'))
from appearance_profile import load,save_atomic


def decode_history(packed,max_frames):
    if not np.isfinite(max_frames) or max_frames<=0:raise ValueError("Invalid effective history cap")
    raw=np.asarray(packed,np.uint8);low=(raw&15).astype(float)
    frames=np.where(low==15,max_frames,low/15*min(max_frames,15))
    return frames,(raw>>4).astype(float)/15


def require_accumulation(r):
    if not r.get('available') or r.get('fraction_over1',0)<.25:
        raise ValueError('Useful warmed pixel history not established; do not proceed to clamp/smoothing tests')


def run(exe,scene,profile,output,case='baseline'):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    source=scene.read_bytes();saved=profile.read_bytes();base=load(profile)
    (output/'user-profile-snapshot.json').write_bytes(saved)
    base['values'].update(gi_method='Lumen',reflection_method='None',lumen_ray_lighting_mode='Hit Lighting',
                          emissive_raytraced_multiplier=20,light1_enabled=False,lumen_final_gather_quality=1)
    options={
        'response-baseline':['-SFCStillLightingResponse'], 'response-history':['-SFCStillLightingResponse','-SFCProbeHistory=20'],
        'baseline':[], 'gi-emission-off':[], 'temporal-off':['-SFCProbeTemporal=0'],
        'gi-clamp':['-SFCProbeMaxRay=5'], 'gi-history':['-SFCProbeHistory=20'],
        'gi-history15':['-SFCProbeHistory=15'], 'response-history15':['-SFCStillLightingResponse','-SFCProbeHistory=15'],
        'reflection-only':[], 'reflection-clamp':['-SFCProbeReflectionTonemap=5'], 'both':[]}
    if case not in options:raise ValueError('Unknown isolated case')
    if case.startswith('reflection'):base['values'].update(gi_method='None',reflection_method='Lumen')
    if case=='both':base['values']['reflection_method']='Lumen'
    if case=='gi-emission-off':base['values']['emissive_raytraced_multiplier']=0
    data=json.loads(source);f=copy.deepcopy(data['frames'][0]);view=np.array(f['view'],float)
    center=view@np.array(f['model'])@np.array([0,0,0,1]);view[:3,3]-=center[:3]*2/3
    f.update(view=view.tolist(),viewport=[0,0,512,288]);data['frames']=[f]
    token=hashlib.sha256(str(output).encode()).hexdigest()[:12];derived=scene.parent/('history-probe-'+token+'.json')
    assert not derived.exists();derived.write_text(json.dumps(data),encoding='utf-8')
    launch=output/'profile.json';save_atomic(launch,base)
    args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog',
          '-SFCDiagnostics','-SFCStillLightingProbe','-SFCStillLightingPasses=both',
          '-SFCStillLightingTiming','-SFCStillLightingHistory','-SFCStillLightingSamples=64',
          f'-SFCScene={derived.resolve()}',f'-SFCAppearance={launch}',f'-SFCOutput={output}']+options[case]
    with (output/'process.log').open('wb') as log:r=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,timeout=90)
    if r.returncode:raise ValueError('History fixture process failed:'+case)
    receipt=json.loads((output/'still-lighting.json').read_text(encoding='utf-8-sig'))
    if not receipt.get('history_module_loaded'):raise ValueError('Missing actual GPU history instrumentation')
    mask=np.fromfile(output/'physical-ship-mask.bin',np.uint8).reshape(288,512)!=0
    histories=[]
    max_frames=receipt['r.Lumen.ScreenProbeGather.Temporal.MaxFramesAccumulated']
    for path in sorted(output.glob('history-*.json'),key=lambda p:int(p.stem.split('-')[-1])):
        h=json.loads(path.read_text(encoding='utf-8-sig'))
        if h.get('available'):
            if (h['view_width'],h['view_height'])!=(512,288):raise ValueError('History view does not match physical mask')
            raw_path=path.with_suffix('.bin')
            raw=(np.fromfile(raw_path,np.uint8) if raw_path.exists() else np.load(path.with_suffix('.npz'))['data']).reshape(h['height'],h['width'])
            x,y=h['view_x'],h['view_y'];packed=raw[y:y+288,x:x+512]
            if packed.shape!=mask.shape:raise ValueError('History crop is incomplete')
            max_frames=h['effective_max_frames']
            frames,fast=decode_history(packed[mask],max_frames)
            h.update(median_frames=float(np.median(frames)),p10_frames=float(np.percentile(frames,10)),
                fraction_over1=float((frames>1).mean()),fraction_at_cap=float((frames>=max_frames-.01).mean()),
                fast_update_fraction=float((fast>0).mean()),mean_fast_update=float(fast.mean()),
                packed_histogram=np.bincount(packed[mask],minlength=256).tolist())
        histories.append(h)
    photos=sorted(output.glob('still-*.bmp'),key=lambda p:int(p.stem.split('-')[-1]));assert len(photos)==64
    arrays=[]
    for photo in photos:
        a=np.asarray(Image.open(photo).convert('RGB')).copy();dest=photo.with_suffix('.png');Image.fromarray(a).save(dest)
        assert np.array_equal(a,np.asarray(Image.open(dest).convert('RGB')));arrays.append(a);photo.unlink()
    images=np.stack(arrays).astype(float);std=images.std(0).mean(2);times=np.asarray(receipt['capture_gpu_ms'][-65:-1])
    report=dict(case=case,scope='Stationary original FCA at512x288/private emission20/fill-off. Actual packed GPU history, not persistent-state metadata. No gameplay claim.',
                native=receipt,histories=histories,coverage=int(mask.sum()),
                mean_hull_rgb=float(images[:,mask].mean()),mean_temporal_std=float(std[mask].mean()),
                p95_temporal_std=float(np.percentile(std[mask],95)),p99_temporal_std=float(np.percentile(std[mask],99)),
                mean_adjacent_change=float(abs(np.diff(images,axis=0))[:,mask].mean()),
                peak_adjacent_change=float(abs(np.diff(images,axis=0))[:,mask].max()),
                gpu_color_ms=dict(zip(('median','p95','p99','max'),map(float,np.quantile(times,[.5,.95,.99,1])))),
                source_sha256=hashlib.sha256(source).hexdigest(),profile_sha256=hashlib.sha256(saved).hexdigest(),
                inputs_unchanged=scene.read_bytes()==source and profile.read_bytes()==saved)
    if case.startswith('response'):
        report['scope']='Diagnostic emission off/on and camera-away/return sequence; not a stationary noise score or gameplay claim'
        report['events']=dict(ray_off=72,ray_on=88,camera_away=104,camera_return=108)
    if not report['inputs_unchanged']:raise ValueError('Original input changed')
    (output/'observations.json').write_text(json.dumps(report,indent=2))
    print(case,{k:v for k,v in report.items() if k not in ('native','histories')},flush=True)
    if case=='baseline':
        warmed=[h for h in histories if h['tick']>=64]
        if len(warmed)!=64:raise ValueError('Missing warmed history observations')
        for h in warmed:require_accumulation(h)
        print('actual warmed history', {k:v for k,v in warmed[-1].items() if k!='packed_histogram'},flush=True)
    if case=='temporal-off' and any(h.get('fraction_over1',0)>.01 for h in histories if h['tick']>=64):
        raise ValueError('Temporal-off negative control unexpectedly retains accumulated history')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('exe','scene','profile','output'):p.add_argument(k,type=Path)
    p.add_argument('--case',choices=('baseline','temporal-off','gi-clamp','gi-history','reflection-only','reflection-clamp','both','gi-emission-off','response-baseline','response-history','gi-history15','response-history15'),default='baseline')
    run(**vars(p.parse_args()))

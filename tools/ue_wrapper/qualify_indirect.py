"""Bounded native GI/reflection capability observation; never launches SFC."""
import argparse
import hashlib
import json
import subprocess
import copy
import struct
import time
import sys
from pathlib import Path

from qualify import ROOT, runtime_exe
sys.path.insert(0, str(ROOT / 'src/rendering/ue'))
from appearance_profile import load, save_atomic


def run_live(exe, scene, profile, output, reflection_only=False, emission_separation=False):
    import numpy as np
    from PIL import Image
    from qualify_live_appearance import Channel, close_window
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    before=profile.read_bytes();base=load(profile)
    base['values'].update(light0_enabled=False,light1_enabled=False,sky_enabled=False,
                          emissive_strength=20,gi_method='None',reflection_method='None',
                          lumen_ray_lighting_mode='Hit Lighting')
    if emission_separation:base['values'].update(emissive_strength=1,emissive_raytraced_multiplier=1,gi_method='Lumen')
    path=output/'launch.json';initial=copy.deepcopy(base)
    if reflection_only:initial['values']['reflection_method']='Lumen'
    save_atomic(path,initial);saved=path.read_bytes()
    channel=Channel();process=None;images={};receipts={}
    try:
        args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog',
              '-SFCDiagnostics','-SFCIndirectProbe','-SFCLiveAppearanceCheck','-SFCIndirectLiveCheck',
              f'-SFCScene={scene.resolve()}',f'-SFCOutput={output}',f'-SFCAppearance={path}',
              f'-SFCAppearanceLive={channel.name}']
        if reflection_only:args.append('-SFCReflection=1')
        if emission_separation:args.extend(('-SFCGI=1','-SFCHitLighting=1','-SFCScreenTraces=0'))
        with (output/'process.log').open('wb') as log:
            process=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
            cases=[('off',{},0,0),('reflection',{'reflection_method':'Lumen'},0,1),('restored',{},0,0)] if reflection_only else [
                ('off',{},0,0),('gi',{'gi_method':'Lumen'},1,0),('restored',{},0,0)]
            if emission_separation:cases=[('off',{},1,0),('gi',{'emissive_raytraced_multiplier':20},1,0),('restored',{},1,0)]
            for name,updates,gi,reflection in cases:
                p=copy.deepcopy(base);p['values'].update(updates);revision=channel.publish(p)
                until=time.monotonic()+90;photo=output/f'live-{revision}00000.bmp';stats=output/f'live-{revision}.json'
                while not(channel.word(36)==revision and channel.word(40)==1 and photo.exists() and stats.exists()):
                    if process.poll() is not None:raise ValueError('Renderer exited during '+name)
                    if time.monotonic()>until:raise ValueError('Missing live lighting response: '+name)
                    time.sleep(.01)
                images[name]=np.asarray(Image.open(photo).convert('RGB')).astype(int)
                receipts[name]=json.loads(stats.read_text(encoding='utf-8-sig'))
                c=receipts[name]['capture_lighting']
                if (c['gi'],c['reflection'])!=(gi,reflection):raise ValueError('Capture did not apply live method')
            mask=np.fromfile(output/'physical-ship-mask.bin',np.uint8).reshape(512,512)!=0
            changes={name:int((np.any(abs(image-images['off'])>2,axis=2)&~mask).sum()) for name,image in images.items()}
            mode='reflection' if reflection_only else 'gi'
            if changes[mode]<(20 if reflection_only else 1000):raise ValueError('No live receiver response: '+str(changes))
            if not emission_separation and changes['restored']:raise ValueError('Live disable did not restore baseline: '+str(changes))
            if emission_separation and np.abs(images['restored']-images['off']).mean()>1:raise ValueError('Live ray emission restore exceeds noise allowance')
            counters={(r['asset_builds'],r['image_builds'],r['material_builds']) for r in receipts.values()}
            if len(counters)!=1:raise ValueError('Lighting toggles rebuilt assets')
            struct.pack_into('<I',channel.map,48,1);until=time.monotonic()+5
            while channel.word(40)!=3 and time.monotonic()<until:time.sleep(.01)
            if channel.word(40)!=3:raise ValueError('Live detach missing')
            close_window(process)
        if process.returncode or path.read_bytes()!=saved or profile.read_bytes()!=before:raise ValueError('Exit/profile preservation failed')
        report=dict(result='UE_NATIVE_LIVE_EMISSION_SEPARATION_QUALIFIED' if emission_separation else 'UE_NATIVE_LIVE_INDIRECT_METHODS_QUALIFIED',receiver_changes=changes,
                    asset_counters=list(next(iter(counters))),scope='Retained FCA/synthetic receiver, live profile channel; no SFC',
                    unchanged_user_profile=True,normal_exit=True)
        (output/'qualified.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
        return report
    finally:
        if process and process.poll() is None:process.terminate();process.wait(timeout=10)
        channel.close()


def run(exe, scene, profile, output, gi=0, reflection=0, hit=0, screen=1):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    before = profile.read_bytes()
    source = hashlib.sha256(scene.read_bytes()).hexdigest()
    private = load(profile)
    private['values'].update(light0_enabled=False, light1_enabled=False,
                             sky_enabled=False, emissive_strength=20)
    launch = output / 'profile.json'
    save_atomic(launch, private)
    args = [str(runtime_exe(exe)), '-windowed', '-ResX=640', '-ResY=360',
            '-nosound', '-nolog', '-SFCDiagnostics', '-SFCExit',
            '-SFCIndirectProbe', f'-SFCGI={gi}', f'-SFCReflection={reflection}',
            f'-SFCHitLighting={hit}', f'-SFCScreenTraces={screen}',
            f'-SFCScene={scene.resolve()}', f'-SFCAppearance={launch}',
            f'-SFCOutput={output}']
    with (output / 'process.log').open('wb') as log:
        result = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, timeout=150)
    if result.returncode:
        raise ValueError(f'Indirect diagnostic exit {result.returncode}; see {output}')
    receipt = json.loads((output / 'result.json').read_text(encoding='utf-8-sig'))
    if 'indirect_probe' not in receipt:
        raise ValueError('Package lacks the isolated native indirect fixture/readback')
    observed = receipt['indirect_probe']
    if (observed['gi'], observed['reflection'], observed['hit_lighting'],
            observed['screen_traces']) != (gi, reflection, hit, screen):
        raise ValueError('Native diagnostic method readback differs from requested case')
    if profile.read_bytes() != before or hashlib.sha256(scene.read_bytes()).hexdigest() != source:
        raise ValueError('Original profile or scene changed')
    report = dict(scope='Synthetic receiver with retained FCA; no live SFC or production mode',
                  case=dict(gi=gi, reflection=reflection, hit=hit, screen=screen),
                  source_sha256=source, profile_sha256=hashlib.sha256(before).hexdigest(),
                  receipt=receipt, result='OBSERVATION_ONLY_NOT_FEATURE_QUALIFICATION')
    (output / 'observations.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({k:v for k,v in observed.items() if k!='capture_gpu_ms'}, indent=2))
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('exe', 'scene', 'profile', 'output'):
        p.add_argument(name, type=Path)
    for name in ('gi', 'reflection', 'hit'):
        p.add_argument('--' + name, type=int, choices=(0, 1, 2), default=0)
    p.add_argument('--screen', type=int, choices=(0, 1), default=1)
    p.add_argument('--live',action='store_true')
    p.add_argument('--live-reflection',action='store_true')
    p.add_argument('--emission-separation',action='store_true')
    a=vars(p.parse_args());live=a.pop('live');reflection_only=a.pop('live_reflection');separation=a.pop('emission_separation')
    if live or reflection_only or separation:run_live(**{k:a[k] for k in ('exe','scene','profile','output')},reflection_only=reflection_only,emission_separation=separation)
    else:run(**a)

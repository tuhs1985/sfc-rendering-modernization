"""Stationary Sky Light/Lumen variance, with actual numeric capture passes."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from PIL import Image
from qualify import ROOT, runtime_exe
sys.path.insert(0,str(ROOT/'src/rendering/ue'))
from appearance_profile import load, save_atomic


def verify_history(report):
    cases=report['cases'];base=cases['color-sky']
    limit=base['hull_mean_adjacent_change']*2+.25
    for name in ('depth-sky','owner-sky','both-sky'):
        case=cases[name]
        if case['coverage']!=base['coverage']:raise ValueError('Stationary geometry coverage changed')
        if case['hull_mean_adjacent_change']>limit:
            raise ValueError(f'{name} destroys lighting stability: {case["hull_mean_adjacent_change"]:.3f} > {limit:.3f}')
        if abs(case['hull_mean_rgb']-base['hull_mean_rgb'])>base['hull_mean_rgb']*.05+1:
            raise ValueError('Numeric passes changed average hull lighting')
    return dict(result='NUMERIC_PASSES_PRESERVE_LUMEN_HISTORY',maximum_adjacent_change=limit)


def run(exe, scene, profile, output):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    source=scene.read_bytes();saved=profile.read_bytes();data=json.loads(source)
    f=copy.deepcopy(data['frames'][0]);view=np.array(f['view'],float)
    center=view@np.array(f['model'])@np.array([0,0,0,1]);view[:3,3]-=center[:3]*2/3
    f.update(view=view.tolist(),viewport=[0,0,512,288]);data['frames']=[f]
    data['source_scope']='Explicit closer stationary camera; unchanged captured FCA arrays/images; no live SFC claim'
    token=hashlib.sha256(str(output).encode()).hexdigest()[:12]
    derived=scene.parent/('lighting-still-'+token+'.json')
    if derived.exists():raise ValueError('Use a fresh output')
    derived.write_text(json.dumps(data),encoding='utf-8')
    base=load(profile);base['values'].update(gi_method='Lumen',reflection_method='None',lumen_ray_lighting_mode='Hit Lighting')
    report=dict(source_sha256=hashlib.sha256(source).hexdigest(),profile_sha256=hashlib.sha256(saved).hexdigest(),
                scope='Stationary original ship, isolated UE capture; numeric passes are real native-return capture methods',cases={})
    for name,passes,sky,gi in [('color-sky','none',True,'Lumen'),('depth-sky','depth',True,'Lumen'),
          ('owner-sky','owner',True,'Lumen'),('both-sky','both',True,'Lumen'),
          ('color-no-sky','none',False,'Lumen'),('both-no-sky','both',False,'Lumen'),
          ('both-no-gi','both',True,'None')]:
        folder=output/name;folder.mkdir();p=copy.deepcopy(base);p['values'].update(sky_enabled=sky,gi_method=gi)
        launch=folder/'profile.json';save_atomic(launch,p)
        args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog',
              '-SFCDiagnostics','-SFCStillLightingProbe',f'-SFCStillLightingPasses={passes}',
              f'-SFCScene={derived.resolve()}',f'-SFCAppearance={launch}',f'-SFCOutput={folder}']
        with (folder/'process.log').open('wb') as log:
            result=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,timeout=90)
        if result.returncode:raise ValueError('Stationary process failed: '+name)
        receipt=json.loads((folder/'still-lighting.json').read_text(encoding='utf-8-sig'))
        photos=sorted(folder.glob('still-*.bmp'));assert len(photos)==16
        arrays=[];hashes=[]
        for photo in photos:
            a=np.asarray(Image.open(photo).convert('RGB')).copy();dest=photo.with_suffix('.png');Image.fromarray(a).save(dest)
            assert np.array_equal(a,np.asarray(Image.open(dest).convert('RGB')))
            arrays.append(a);hashes.append(hashlib.sha256(a.tobytes()).hexdigest());photo.unlink()
        frames=np.stack(arrays).astype(float);mask=np.fromfile(folder/'physical-ship-mask.bin',np.uint8).reshape(288,512)!=0
        if mask.sum()<100:raise ValueError('No useful stationary hull coverage')
        variability=frames.std(axis=0).mean(axis=2);steps=abs(np.diff(frames,axis=0))[:,mask]
        report['cases'][name]=dict(receipt=receipt,coverage=int(mask.sum()),frame_pixel_sha256=hashes,
            hull_mean_rgb=float(frames[:,mask].mean()),hull_mean_temporal_std=float(variability[mask].mean()),
            hull_p95_temporal_std=float(np.percentile(variability[mask],95)),
            hull_mean_adjacent_change=float(steps.mean()),hull_pixels_std_over1=int((variability[mask]>1).sum()))
        (output/'observations.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(name,{k:round(v,5) if isinstance(v,float) else v for k,v in report['cases'][name].items() if k not in ('receipt','frame_pixel_sha256')},flush=True)
    assert scene.read_bytes()==source and profile.read_bytes()==saved
    report['original_inputs_unchanged']=True
    (output/'observations.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('exe','scene','profile','output'):p.add_argument(key,type=Path)
    p.add_argument('--baseline',type=Path)
    args=vars(p.parse_args());baseline=args.pop('baseline');report=run(**args)
    if baseline:
        original=json.loads((baseline/'observations.json').read_text(encoding='utf-8'))
        if any(report[k]!=original[k] for k in ('source_sha256','profile_sha256')):raise ValueError('Comparison source/profile changed')
        q=verify_history(report)
        for name in report['cases']:
            if (baseline/name/'physical-ship-mask.bin').read_bytes()!=(args['output']/name/'physical-ship-mask.bin').read_bytes():
                raise ValueError('Original coverage differs: '+name)
        q['all_masks_byte_equal_to_red']=True
        (args['output']/'qualified.json').write_text(json.dumps(q,indent=2),encoding='utf-8')
        print(q)

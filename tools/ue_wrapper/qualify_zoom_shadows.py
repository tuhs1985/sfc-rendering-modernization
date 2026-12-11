"""Bounded fixed-light camera-depth sweep; no SFC process or native fallback.

Compare RT against shadows-off at every pose, then change only the final-lighting
fade radius. Source geometry/images stay untouched; derived cameras are explicit.
"""
import argparse,copy,hashlib,json,os,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image
from qualify import runtime_exe
from qualify_live_appearance import defaults,save_atomic


def run(exe,scene,output,*,production=False):
    scene=scene.resolve();output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    base=json.loads(scene.read_text(encoding='utf-8-sig'));source_hash=hashlib.sha256(scene.read_bytes()).hexdigest()
    folder=output/'input';folder.mkdir()
    names={image['file'] for image in base['images'].values()}
    names.update(image['file'] for image in base.get('ue_roughness',{}).values())
    for name in names:os.link(scene.parent/name,folder/name)
    profile=defaults();profile['values'].update(light0_enabled=True,light0_shadows=True,light0_raytraced_shadows=True,
        light0_source_angle=0,light1_enabled=False,sky_enabled=False,specular=0,metallic=0,raytracing_culling='0')
    report={'source_sha256':source_hash,'scope':'Derived camera sweep, no fresh SFC pose or insertion claim','depths':[]}
    scale=30500/15.897722721099854
    for depth in (170000,190000,230000):
        definition=copy.deepcopy(base);frame=definition['frames'][0];definition['frames']=[frame]
        view=np.asarray(frame['view']);model=np.asarray(frame['model']);center=model@np.array([0,0,0,1])
        old_depth=-(view@center)[2];view[2,3]+=old_depth-depth/scale;frame['view']=view.tolist()
        definition['source_scope']=report['scope'];definition['diagnostic_camera_depth_cm']=depth
        path=folder/f'scene-{depth}.json';path.write_text(json.dumps(definition),encoding='utf-8')
        images={};values={}
        extended_radius=profile['values']['unbuilt_shadow_radius'] if production else 10000000
        for name,radius,shadow in [('off',200000,False),('native_fade',200000,True),('extended_fade',extended_radius,True)]:
            target=output/f'{depth}-{name}';target.mkdir();p=copy.deepcopy(profile)
            p['values']['light0_shadows']=shadow
            if production:p['values']['unbuilt_shadow_radius']=radius
            settings=target/'profile.json';save_atomic(settings,p)
            args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog','-SFCDiagnostics','-SFCExit',
                f'-SFCScene={path}',f'-SFCOutput={target}',f'-SFCAppearance={settings}']
            if production:args.append('-SFCShadowControlReadback')
            else:args.extend(['-SFCShadowBiasProbe','-SFCRayCulling=0','-SFCNormalBias=0.01',f'-SFCUnbuiltShadowRadius={radius}'])
            with (target/'process.log').open('wb') as log:r=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,timeout=90)
            if r.returncode or not (target/'result.json').exists():raise ValueError('Zoom fixture failed: '+str(target))
            receipt=json.loads((target/'result.json').read_text(encoding='utf-8-sig'));actual=receipt['shadow_probe_values']
            if actual['r.RayTracing.Culling']!=0 or actual['r.Shadow.UnbuiltWholeSceneDynamicShadowRadius']!=radius:
                raise ValueError('Native diagnostic controls not applied')
            with Image.open(target/'ship.bmp') as im:images[name]=np.asarray(im.convert('RGB')).astype(int)
            values[name]=actual
        a=images['native_fade']-images['off'];b=images['extended_fade']-images['off']
        am=np.any(abs(a)>2,axis=2);bm=np.any(abs(b)>2,axis=2)
        entry=dict(depth_cm=depth,native_shadow_pixels=int(am.sum()),
            extended_shadow_pixels=int(bm.sum()),native_contrast=int(abs(a)[am].sum()),
            extended_contrast=int(abs(b)[bm].sum()),actual=values)
        report['depths'].append(entry);print(json.dumps(entry),flush=True)
        (output/'observations.json').write_text(json.dumps(report,indent=2))
    near,middle,far=report['depths']
    if min(d['extended_shadow_pixels'] for d in report['depths'])<20:raise ValueError('No extended-range RT shadow control')
    if far['native_shadow_pixels']>2 or far['native_contrast']>far['extended_contrast']*.02:
        raise ValueError('Native radius did not eliminate distant shadows')
    if not(near['native_contrast']>near['extended_contrast']*.9 and middle['native_contrast']<middle['extended_contrast']*.9):
        raise ValueError('Fade transition was not isolated')
    if hashlib.sha256(scene.read_bytes()).hexdigest()!=source_hash:raise ValueError('Original scene changed')
    report['result']='UE_ZOOM_FINAL_LIGHTING_FADE_FIXED' if production else 'UE_ZOOM_FINAL_LIGHTING_FADE_IDENTIFIED';report['source_unchanged']=True
    report['production_profile_controls']=production
    (output/'qualified.json').write_text(json.dumps(report,indent=2));return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','scene','output'):parser.add_argument(name,type=Path)
    parser.add_argument('--production',action='store_true')
    args=parser.parse_args();run(args.exe,args.scene,args.output,production=args.production)

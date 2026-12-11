"""Bounded actual packaged colour-control checks; never launches SFC."""
import argparse,copy,json,subprocess,sys,time,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/rendering/ue'))
sys.path.insert(0,str(ROOT/'src/assets'))
from appearance_profile import defaults,save_atomic
from qualify import runtime_exe

def roughness_fixture(scene,profile,folder):
    """Diagnostic-only copy of a saved scene, using the production derivative worker."""
    from types import SimpleNamespace
    from roughness_preparation import RoughnessPreparation
    import shutil
    definition=json.loads(scene.read_text(encoding='utf-8-sig'))
    prep=RoughnessPreparation(profile);maps={};folder.mkdir()
    for name,descriptor in definition['images'].items():
        raw=(scene.parent/descriptor['file']).read_bytes()
        shutil.copyfile(scene.parent/descriptor['file'],folder/descriptor['file'])
        image=SimpleNamespace(width=descriptor['width'],height=descriptor['height'],bgra=raw,
            decoded_sha256=descriptor['sha256'],original_sha256=descriptor['original_sha256'])
        result=prep.derive(image)
        if result:
            info,pixels=result;maps[name]=info;(folder/info['file']).write_bytes(pixels)
    if maps:definition['ue_roughness']=maps
    path=folder/'scene.json';path.write_text(json.dumps(definition),encoding='utf-8');return path

def run(exe,scene,output):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    variants={'lit':{},'dark':{'light0_enabled':False,'light1_enabled':False},
        'above':{'light0_elevation':90,'light0_intensity':3,'light0_shadows':False,'light1_enabled':False,'specular':0,'metallic':0},
        'below':{'light0_elevation':-90,'light0_intensity':3,'light0_shadows':False,'light1_enabled':False,'specular':0,'metallic':0},
        'sky_only':{'light0_enabled':False,'light1_enabled':False,'sky_enabled':True,'sky_intensity':.3},
        'sky_brighter':{'light0_enabled':False,'light1_enabled':False,'sky_enabled':True,'sky_intensity':.6},
        'sky_red':{'light0_enabled':False,'light1_enabled':False,'sky_enabled':True,'sky_intensity':.3,'sky_g':0,'sky_b':0},
        'exposure':{'exposure':1},'roughness':{'roughness':.05},
        'metallic':{'metallic':1},'tint':{'tint_r':.1},
        'grading':{'contrast':1.4,'gamma':.75},'nearest':{'filter':'Nearest'},'specular':{'specular':0},
        'shadows':{'light0_shadows':False},'source_angle':{'light0_source_angle':5},
        'bearing':{'light0_azimuth':135},
        'point':{'light0_type':'Point','light0_intensity':5000,'light0_x':-300,'light0_y':-300,'light0_z':100,'light1_enabled':False},
        'spot':{'light0_type':'Spot','light0_intensity':5000,'light0_x':-300,'light0_y':-300,'light0_z':100,'light0_elevation':90,'light1_enabled':False},
        'rect':{'light0_type':'Rect','light0_intensity':5000,'light0_x':-300,'light0_y':-300,'light0_z':100,'light0_elevation':90,'light1_enabled':False}}
    # A specular test needs a real highlight, not a light away from the view.
    # Reflect the captured view direction about the ship's SFC world-Z plane.
    import math
    fixture=json.loads(scene.read_text(encoding='utf-8-sig'))['frames'][0]
    view=np.linalg.inv(np.asarray(fixture['view']))[:3,3]-np.asarray(fixture['model'])[:3,3]
    view/=np.linalg.norm(view)
    spec=dict(light0_azimuth=math.degrees(math.atan2(-view[1],-view[0])),
        light0_elevation=math.degrees(math.asin(view[2])),light0_intensity=10,
        light1_enabled=False,roughness=.35,specular=1)
    variants['spec_reference']=spec
    for key,value in [('roughness',.05),('specular',0),('source_angle',5)]:
        variants[key]=dict(spec,**{('light0_source_angle' if key=='source_angle' else key):value})
    variants['roughness_map']=dict(spec,roughness_map_enabled=True,roughness_map_strength=1,roughness_map_black=.15,roughness_map_white=.85)
    variants['roughness_map_inverted']=dict(variants['roughness_map'],roughness_map_invert=True,roughness_map_gamma=2)
    images={};report={'scope':'Actual packaged offline captured camera/material test, no SFC launch','variants':{}}
    for name,changes in variants.items():
        folder=output/name;folder.mkdir();profile=defaults();profile['values'].update(changes)
        path=folder/'profile.json';save_atomic(path,profile)
        variant_scene=roughness_fixture(scene,profile,folder/'input') if profile['values']['roughness_map_enabled'] else scene.resolve()
        args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog',
            '-SFCDiagnostics','-SFCExit',f'-SFCScene={variant_scene}',f'-SFCOutput={folder}',f'-SFCAppearance={path}']
        start=time.monotonic()
        with (folder/'process.log').open('wb') as log:p=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,timeout=90)
        if p.returncode or (folder/'rejected.txt').exists():raise ValueError('Appearance fixture failed: '+name)
        images[name]=np.asarray(Image.open(folder/'ship.bmp').convert('RGB')).copy()
        report['variants'][name]={'process_seconds':time.monotonic()-start,'image_sha256':hashlib.sha256(images[name].tobytes()).hexdigest()}
    base=images['lit'];mask=np.any(base>5,axis=2)
    if mask.sum()<1000:raise ValueError('Lit fixture has no substantial visible ship')
    for name,img in images.items():
        if img.shape!=base.shape:raise ValueError('Appearance changed image extent')
        reference_name='roughness_map' if name=='roughness_map_inverted' else ('spec_reference' if name in ('roughness','specular','source_angle','roughness_map') else 'lit')
        reference=images[reference_name]
        change=np.any(np.abs(img.astype(int)-reference.astype(int))>2,axis=2)
        report['variants'][name].update(comparison_reference=reference_name,changed_pixels=int(change.sum()),mean_lit_region=float(img[mask].mean()))
        if name not in ('lit','spec_reference') and change.sum()<50:raise ValueError('Setting has no demonstrated pixel effect: '+name)
    if images['dark'][mask].mean()>=base[mask].mean()*.2:raise ValueError('Disabling lights did not substantially darken the material')
    for name in ('point','spot','rect'):
        if images[name][mask].mean()<=images['dark'][mask].mean()+5:raise ValueError('Local light did not illuminate the captured ship: '+name)
    if images['sky_only'][mask].mean()<=images['dark'][mask].mean()+5:
        raise ValueError('Sky Light did not illuminate the actual source capture')
    if images['sky_brighter'][mask].mean()<=images['sky_only'][mask].mean()+2:
        raise ValueError('Sky Light Intensity Scale had no increasing effect')
    red=images['sky_red'][mask].mean(axis=0)
    if red[0]<=1.5*max(red[1],red[2]):raise ValueError('Sky Light Color did not tint source illumination')
    if images['exposure'][mask].mean()<=base[mask].mean():raise ValueError('Positive Exposure Compensation did not brighten output')
    # This captured above-plane FCA view must be lit from above, not through its
    # underside. Two-sided materials otherwise hide an adapter winding error.
    if images['above'].astype('uint64').sum()<=2*images['below'].astype('uint64').sum():
        raise ValueError('Captured upper hull is lit from below: light-facing/winding regression')
    if np.count_nonzero(np.any(np.abs(images['roughness_map'].astype(int)-images['spec_reference'].astype(int))>2,axis=2))<50:
        raise ValueError('Generated roughness was not visibly applied')
    if np.count_nonzero(np.any(np.abs(images['roughness_map_inverted'].astype(int)-images['roughness_map'].astype(int))>2,axis=2))<50:
        raise ValueError('Map inversion/gamma had no visible effect')
    report['result']='UE_APPEARANCE_PIXELS_QUALIFIED';(output/'qualified.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('exe','scene','output'):p.add_argument(n,type=Path)
    a=p.parse_args();run(a.exe,a.scene,a.output)

"""Bounded actual GPU damage roughness/isolation check. No SFC launched."""
import copy,hashlib,json,math,subprocess,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from qualify import ROOT,runtime_exe
from qualify_live_appearance import Channel,close_window
sys.path.insert(0,str(ROOT/'src/rendering/ue'))
from appearance_profile import load,save_atomic
KEYS=['damage_roughness_'+x for x in ('dark','bright','red','green','blue')]
def run(exe,scene,profile,manifest,output):
 output=output.resolve();output.mkdir(parents=True,exist_ok=False)
 saved=profile.read_bytes();original=scene.read_bytes();data=json.loads(original)
 data['frames']=[copy.deepcopy(data['frames'][0])];data['frames'][0]['viewport']=[0,0,512,288]
 derived=scene.with_name('damage-roughness-'+hashlib.sha256(str(output).encode()).hexdigest()[:12]+'.json')
 assert not derived.exists();derived.write_text(json.dumps(data),encoding='utf-8')
 f=data['frames'][0];view=np.linalg.inv(np.array(f['view']))[:3,3]-np.array(f['model'])[:3,3];view/=np.linalg.norm(view)
 photos={};report=dict(source_sha256=hashlib.sha256(original).hexdigest(),profile_sha256=hashlib.sha256(saved).hexdigest(),cases={})
 for tier in (-1,2):
  for label,value in [('smooth',.05),('matte',.95)]:
   name=str(tier)+'-'+label;folder=output/name;folder.mkdir();launch=load(profile);v=launch['values']
   v.update({k:value for k in KEYS});v.update(light0_enabled=True,light0_type='Directional',light0_intensity=10,
    light0_azimuth=math.degrees(math.atan2(-view[1],-view[0])),light0_elevation=math.degrees(math.asin(view[2])),
    light0_shadows=False,light1_enabled=False,sky_enabled=False,gi_method='None',reflection_method='None',
    emissive_enabled=False,metallic=.5,specular=1,roughness=.6,base_multiplier=.4)
   path=folder/'launch.json';save_atomic(path,launch);channel=Channel();process=None
   try:
    args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog','-SFCDiagnostics',
     '-SFCLiveAppearanceCheck',f'-SFCLiveDamageManifest={manifest.resolve()}',f'-SFCLiveDamageTier={tier}',
     f'-SFCScene={derived.resolve()}',f'-SFCAppearance={path}',f'-SFCOutput={folder}',f'-SFCAppearanceLive={channel.name}']
    samples=[]
    with (folder/'process.log').open('wb') as log:
     process=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
     for locked in (False,True):
      candidate=copy.deepcopy(launch)
      if locked:candidate['values'][KEYS[0]]=1-value
      revision=channel.publish(candidate);photo=folder/f'live-{revision}00000.bmp';stats=folder/f'live-{revision}.json';deadline=time.monotonic()+90
      while not(channel.word(36)==revision and channel.word(40)==(2 if locked else 1) and photo.exists() and stats.exists()):
       if process.poll() is not None:raise RuntimeError('Renderer exited: '+name)
       if time.monotonic()>deadline:raise RuntimeError('Missing matching GPU result: '+name)
       time.sleep(.01)
      while True:
       try:
        receipt=json.loads(stats.read_text(encoding='utf-8-sig'))
        with Image.open(photo) as opened:image=np.asarray(opened.convert('RGB')).copy()
        break
       except (OSError,ValueError):
        if time.monotonic()>deadline:raise
        time.sleep(.01)
      damage=receipt['damage']
      assert len(damage['roughness_maps'])==9 and all(r['linear'] and r['width']==256 and r['height']==256 for r in damage['roughness_maps'])
      assert all(abs(damage[k]-value)<1e-6 for k in KEYS)
      assert damage['instances'][0]['weights']==([0,0,0] if tier<0 else [0,0,1])
      if locked:assert np.abs(image.astype(int)-photos[name].astype(int)).max()<=2
      else:photos[name]=image;Image.fromarray(image).save(folder/'initial.png')
      samples.append(receipt)
     close_window(process)
    assert process.returncode==0
    assert len({tuple(r[k] for k in ('asset_builds','image_builds','material_builds')) for r in samples})==1
    report['cases'][name]=dict(samples=samples,normal_exit=True)
   finally:
    if process and process.poll() is None:close_window(process)
    channel.close()
 for tier in (-1,2):
  delta=np.abs(photos[str(tier)+'-smooth'].astype(int)-photos[str(tier)+'-matte'].astype(int))
  changed=int((delta.max(axis=2)>3).sum());print('tier',tier,'changed pixels',changed,flush=True)
  if tier<0:assert delta.max()<=2,'Damage roughness changed intact hull'
  else:assert changed>5,'Damage roughness not visible in rendered material'
  report['cases'][str(tier)+'-comparison']=dict(changed_pixels=changed,max_difference=int(delta.max()))
 assert profile.read_bytes()==saved and scene.read_bytes()==original
 report.update(result='UE_DAMAGE_ROUGHNESS_QUALIFIED',saved_inputs_unchanged=True,scope='Standalone captured FCA damage material, not live gameplay acceptance')
 (output/'qualified.json').write_text(json.dumps(report,indent=2),encoding='utf-8');return report
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('exe','scene','profile','manifest','output'):p.add_argument(name,type=Path)
 run(**vars(p.parse_args()))

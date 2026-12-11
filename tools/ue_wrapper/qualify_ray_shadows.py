"""Bounded actual single-process live ray-shadow pixel qualification; no SFC."""
import argparse,json,subprocess,sys,time,hashlib,struct
from pathlib import Path
import numpy as np
from PIL import Image
from qualify_live_appearance import Channel,close_window,defaults,save_atomic,runtime_exe

def run(exe,scene,output,*,culling_controls=False,fade_radius=False):
    if culling_controls and fade_radius:raise ValueError('Select one bounded qualification mode')
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    profile=defaults();profile['values'].update(light1_enabled=False,sky_enabled=False,specular=0,metallic=0,light0_shadows=True,light0_source_angle=.53)
    cases=[('raster',{}),('ray',{'light0_raytraced_shadows':True}),('soft_ray',{'light0_raytraced_shadows':True,'light0_source_angle':8}),('no_shadow',{'light0_raytraced_shadows':True,'light0_shadows':False}),('ray_again',{'light0_raytraced_shadows':True}),('raster_again',{})]
    if culling_controls:
        profile['values'].update(light0_raytraced_shadows=True,light0_source_angle=0)
        cases=[('baseline',{}),('near_cutoff',{'raytracing_culling_radius':30000}),
               ('disabled',{'raytracing_culling':'0','raytracing_culling_radius':30000}),
               ('behind_only',{'raytracing_culling':'1','raytracing_culling_radius':30000}),
               ('angular_cutoff',{'raytracing_culling_angle':45}),('restored',{}),
               ('raster_near',{'light0_raytraced_shadows':False,'light0_shadow_distance':30000}),
               ('raster_far',{'light0_raytraced_shadows':False,'light0_shadow_distance':300000}),('final_restored',{})]
    if fade_radius:
        profile['values'].update(light0_raytraced_shadows=True,light0_source_angle=0,raytracing_culling='0')
        cases=[('baseline',{}),('cutoff',{'unbuilt_shadow_radius':200000}),('restored',{})]
    path=output/'launch.json';save_atomic(path,profile);original=path.read_bytes()
    channel=Channel();process=None;report={'cases':[]};images={}
    try:
        with (output/'process.log').open('wb') as log:
            args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog','-SFCDiagnostics','-SFCLiveAppearanceCheck',f'-SFCScene={scene.resolve()}',f'-SFCOutput={output}',f'-SFCAppearance={path}',f'-SFCAppearanceLive={channel.name}']
            process=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
            for name,changes in cases:
                candidate={'schema_version':1,'values':dict(profile['values'],**changes)};revision=channel.publish(candidate)
                photo=output/f'live-{revision}00000.bmp';stats=output/f'live-{revision}.json';until=time.monotonic()+90
                while not(channel.word(36)==revision and channel.word(40)==1 and photo.exists() and stats.exists()):
                    if process.poll() is not None:raise ValueError('Renderer exited')
                    if time.monotonic()>until:raise TimeoutError('Ray-shadow live update/readback: '+name)
                    time.sleep(.01)
                with Image.open(photo) as im:images[name]=np.asarray(im.convert('RGB')).copy()
                receipt=json.loads(stats.read_text(encoding='utf-8-sig'))
                if fade_radius:
                    expected=float(np.float32(candidate['values']['unbuilt_shadow_radius']))
                    if receipt['ray_culling']!=0 or receipt['unbuilt_shadow_radius']!=expected:raise ValueError('Native fade control not applied')
                if culling_controls:
                    values=candidate['values']
                    for key,field in [('ray_culling','raytracing_culling'),('ray_culling_radius','raytracing_culling_radius'),('ray_culling_angle','raytracing_culling_angle')]:
                        expected=float(np.float32(float(values[field])))
                        if abs(receipt[key]-expected)>max(1e-6,abs(expected)*1e-7):raise ValueError('Native control readback mismatch: '+field)
                    if receipt['directional_shadow_distances']!=[float(np.float32(values['light0_shadow_distance']))]:raise ValueError('Native raster shadow distance differs')
                report['cases'].append(dict(name=name,receipt=receipt,pixel_sha256=hashlib.sha256(images[name].tobytes()).hexdigest()))
            changes={}
            pairs=[('ray','raster'),('soft_ray','ray'),('no_shadow','ray'),('raster_again','raster')]
            if culling_controls:pairs=[('near_cutoff','baseline'),('disabled','baseline'),('behind_only','baseline'),('angular_cutoff','baseline'),('restored','baseline'),('raster_far','raster_near'),('final_restored','baseline')]
            if fade_radius:pairs=[('cutoff','baseline'),('restored','baseline')]
            for name,reference in pairs:
                changes[name]=int(np.any(abs(images[name].astype(int)-images[reference].astype(int))>2,axis=2).sum())
            required=('near_cutoff','angular_cutoff','raster_far') if culling_controls else ('ray','soft_ray','no_shadow')
            if fade_radius:required=('cutoff',)
            if min(changes[k] for k in required)<20:raise ValueError('No qualified shadow pixel response: '+str(changes))
            if culling_controls and any(changes[k] for k in ('disabled','behind_only','restored','final_restored')):raise ValueError('Restored participation differs from baseline: '+str(changes))
            if fade_radius and changes['restored']:raise ValueError('Restored fade radius did not restore the image')
            counters=[tuple(case['receipt'][k] for k in ('asset_builds','image_builds','material_builds')) for case in report['cases']]
            if len(set(counters))!=1:raise ValueError('Shadow tuning rebuilt source resources')
            if path.read_bytes()!=original:raise ValueError('Launch profile changed')
            report.update(pixel_changes=changes,resource_builds=counters[0],launch_unchanged=True)
            (output/'observations.json').write_text(json.dumps(report,indent=2))
            struct.pack_into('<I',channel.map,48,1);until=time.monotonic()+5
            while channel.word(40)!=3 and time.monotonic()<until:time.sleep(.01)
            if channel.word(40)!=3:raise ValueError('Control stop not acknowledged')
            close_window(process)
            if process.returncode:raise ValueError('Renderer exit failed')
        result='UE_LIVE_SHADOW_FADE_QUALIFIED' if fade_radius else 'UE_LIVE_CULLING_CONTROLS_QUALIFIED' if culling_controls else 'UE_LIVE_RAY_SHADOW_PIXELS_QUALIFIED'
        report.update(result=result,pixel_changes=changes,resource_builds=counters[0],normal_exit=True,launch_unchanged=True)
        (output/'qualified.json').write_text(json.dumps(report,indent=2));return report
    finally:
        if process and process.poll() is None:process.terminate();process.wait(timeout=10)
        channel.close()
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','scene','output'):p.add_argument(name,type=Path)
    p.add_argument('--culling-controls',action='store_true')
    p.add_argument('--fade-radius',action='store_true')
    a=p.parse_args();print(json.dumps(run(a.exe,a.scene,a.output,culling_controls=a.culling_controls,fade_radius=a.fade_radius),indent=2))

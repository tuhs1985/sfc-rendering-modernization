"""Fixed-light shadow geometry/bias investigation with verified native CVar readback."""
import argparse,hashlib,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from qualify_live_appearance import load,save_atomic,runtime_exe

CASES=[('default',{}),('huge_bias',{'SFCNormalBias':100}),('normal_bias',{'SFCNormalBias':.01}),('epsilon',{'SFCSelfIntersectionDistance':0}),('both',{'SFCNormalBias':.01,'SFCSelfIntersectionDistance':0}),('raw',{'SFCShadowDenoiser':0}),('both_raw',{'SFCNormalBias':.01,'SFCSelfIntersectionDistance':0,'SFCShadowDenoiser':0}),('one_sided',{'SFCTwoSidedShadowGeometry':0})]
NAMES={'SFCNormalBias':'r.RayTracing.NormalBias','SFCSelfIntersectionDistance':'r.RayTracing.Shadows.AvoidSelfIntersectionTraceDistance','SFCShadowDenoiser':'r.Shadow.Denoiser','SFCTwoSidedShadowGeometry':'r.RayTracing.Shadows.EnableTwoSidedGeometry','SFCRayCulling':'r.RayTracing.Culling','SFCRayCullingRadius':'r.RayTracing.Culling.Radius'}
def run(exe,scene,profile_path,output,*,metric_culling=False):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    profile=load(profile_path);images={};report={'profile_sha256':hashlib.sha256(profile_path.read_bytes()).hexdigest(),'cases':{}}
    if not(profile['values']['light0_enabled'] and profile['values']['light0_shadows'] and profile['values']['light0_raytraced_shadows']):raise ValueError('Selected profile must already request main RT shadows')
    cases=[('default',{}),('unculled',{'SFCRayCulling':0}),('metric_radius',{'SFCRayCullingRadius':float(np.float32(30000*30500/15.897722721099854))})] if metric_culling else CASES
    for name,overrides in cases:
        folder=output/name;folder.mkdir();path=folder/'profile.json';save_atomic(path,profile)
        args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog','-SFCDiagnostics','-SFCExit','-SFCShadowBiasProbe',f'-SFCScene={scene.resolve()}',f'-SFCOutput={folder}',f'-SFCAppearance={path}']
        args.extend(f'-{key}={value}' for key,value in overrides.items())
        with (folder/'process.log').open('wb') as log:process=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,timeout=90)
        if process.returncode:raise ValueError('Shadow probe failed: '+name)
        receipt=json.loads((folder/'result.json').read_text(encoding='utf-8-sig'));values=receipt['shadow_probe_values']
        for key,value in overrides.items():
            if abs(values[NAMES[key]]-float(np.float32(value)))>1e-6:raise ValueError('CVar not actually applied: '+key)
        geometry=receipt['shadow_geometry_audit']
        if not all(geometry[k] for k in ('shared_vertex_buffers','shared_index_buffer','shared_sections')):raise ValueError('RT geometry differs; investigate before bias conclusion')
        with Image.open(folder/'ship.bmp') as im:images[name]=np.asarray(im.convert('RGB')).astype(int)
        reference=images['default'];delta=images[name]-reference
        report['cases'][name]={'actual':values,'geometry':geometry,'changed_pixels':int(np.any(abs(delta)>2,axis=2).sum()),'darker_pixels':int((delta.mean(axis=2)<-2).sum()),'absolute_difference':int(abs(delta).sum())}
        print(name,report['cases'][name],flush=True)
        (output/'observations.json').write_text(json.dumps(report,indent=2))
    if metric_culling:
        if report['cases']['metric_radius']['changed_pixels']<20:raise ValueError('Metric culling radius did not recover shadow pixels')
        restored=int(np.any(abs(images['unculled']-images['metric_radius'])>2,axis=2).sum())
        if restored:raise ValueError('Mapped radius differs from unculled reference: '+str(restored))
        report['unculled_equivalent_pixels']=True
        (output/'observations.json').write_text(json.dumps(report,indent=2))
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','scene','profile','output'):p.add_argument(name,type=Path)
    p.add_argument('--metric-culling',action='store_true')
    a=p.parse_args();run(a.exe,a.scene,a.profile,a.output,metric_culling=a.metric_culling)

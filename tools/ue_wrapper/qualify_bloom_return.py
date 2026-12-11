"""Bounded bloom/GI/reflection return checks; actual GPU compositor, no SFC."""
import argparse,copy,hashlib,json,subprocess,sys,time
from pathlib import Path
import numpy as np
from qualify import ROOT,runtime_exe
from qualify_stream import validate_packet
sys.path.insert(0,str(ROOT/'src/rendering/ue'))
from appearance_profile import load,save_atomic


def load_pixels(path,dtype,shape):
    """Read original diagnostic bytes or their verified lossless compact copy."""
    path=Path(path)
    if path.exists():return np.fromfile(path,dtype).reshape(shape)
    packed=Path(str(path)+'.npz')
    if packed.exists():
        with np.load(packed,allow_pickle=False) as archive:return archive['data'].reshape(shape)
    from PIL import Image
    with Image.open(str(path)+'.png') as image:
        rgba=np.asarray(image.convert('RGBA'))
        return rgba[:,:,[2,1,0,3]].reshape(shape)


def positive_halo(on,off,covered):
    # BGRA readbacks: require positive luminance, not arbitrary color change.
    delta=on[:,:,:3].astype(float)-off[:,:,:3].astype(float)
    return (delta@np.array([.0722,.7152,.2126])>2)&~covered


def check_far(far,native,covered):
    if np.max(abs(far[covered,:3].astype(int)-native[covered,:3].astype(int)))>1:
        raise ValueError('Far native effect drew over ship')
    if np.max(abs(far[~covered,:3].astype(float)-np.array([0,127.5,0])))>1:
        raise ValueError('Far native effect did not draw on uncovered background')


def run(exe,receiver,scene,profile,output,feature='bloom'):
    if feature not in ('bloom','indirect','reflection','emission'):raise ValueError('Unknown qualified feature')
    scene=scene.resolve();profile=profile.resolve();output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    source_bytes=scene.read_bytes();settings_bytes=profile.read_bytes()
    definition=json.loads(source_bytes.decode('utf-8-sig'));first=copy.deepcopy(definition['frames'][0])
    # Smaller explicit viewport/target fixture, preserving projection and all
    # original arrays/images. No claim of a new coherent SFC observation.
    first['viewport']=[100,15,860,510];first['target_width']=960;first['target_height']=540
    second=copy.deepcopy(first);second['model'][0][3]+=2
    for frame in (first,second):
        frame.pop('source_frame',None);frame.pop('source_sequence',None)
    definition['frames']=[first,second]
    definition['source_scope']='Diagnostic bloom camera/extent and alternating pose; original FCA arrays/images; not live gameplay'
    # Nested candidate cases share names such as "accepted". Isolate their
    # derived input names without rewriting any prior diagnostic definition.
    token=hashlib.sha256(str(output).encode('utf-8')).hexdigest()[:12]
    inputs=scene.parent/('bloom-return-'+output.name+'-'+token+'.json')
    if inputs.exists():raise ValueError('Use fresh bloom input path')
    inputs.write_text(json.dumps(definition),encoding='utf-8')
    base=load(profile)
    if feature!='emission':base['values']['emissive_strength']=20
    report=dict(scope='Standalone UE D3D12 → shared GPU receiver → actual unchanged native compositor on synthetic 8xMSAA RGBA8/D32 targets. No SFC/game gate/ReShade.',
        scene_sha256=hashlib.sha256(source_bytes).hexdigest(),settings_sha256=hashlib.sha256(settings_bytes).hexdigest(),
        diagnostic_override=dict(emissive_strength=20,bloom_method='Standard',bloom_intensity=3,bloom_threshold=1),variants={},checks=[])
    if feature=='indirect':report.update(feature='Native Lumen hardware GI / Hit Lighting',diagnostic_override=dict(emissive_strength=20,gi='Lumen',reflection='None',ray_lighting_mode='Hit Lighting',bloom=False))
    if feature=='reflection':report.update(feature='Native Lumen hardware reflections',diagnostic_override=dict(emissive_strength=20,gi='None',reflection='Lumen',ray_lighting_mode='Hit Lighting for Reflections',bloom=False))
    if feature=='emission':report.update(feature='Native ray-traced emission multiplier',diagnostic_override=dict(emissive_strength=base['values']['emissive_strength'],emissive_raytraced_multiplier=[1,20],gi='Lumen',reflection='None',ray_lighting_mode='Hit Lighting',bloom=False))
    samples={}
    for name in ('off','on'):
        folder=output/name;folder.mkdir();settings=folder/'profile.json'
        variant=copy.deepcopy(base)
        if feature=='indirect':variant['values'].update(gi_method='Lumen' if name=='on' else 'None',reflection_method='None',lumen_ray_lighting_mode='Hit Lighting')
        if feature=='reflection':variant['values'].update(gi_method='None',reflection_method='Lumen' if name=='on' else 'None',lumen_ray_lighting_mode='Hit Lighting for Reflections')
        if feature=='emission':variant['values'].update(gi_method='Lumen',reflection_method='None',lumen_ray_lighting_mode='Hit Lighting',emissive_raytraced_multiplier=20 if name=='on' else 1)
        save_atomic(settings,variant)
        args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog','-SFCDiagnostics','-SFCGpuStream',
            '-SFCNativeWidth=960','-SFCNativeHeight=540','-SFCStreamFrames=4',
            f'-SFCScene={inputs}',f'-SFCOutput={folder}',f'-SFCGpuConsumer={receiver.resolve()}',f'-SFCAppearance={settings}']
        if name=='on' and feature=='bloom':args.append('-SFCBloomProbe')
        start=time.monotonic()
        with (folder/'process.log').open('wb') as log:r=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,timeout=120)
        if r.returncode or not(folder/'stream.json').exists():raise ValueError('Bloom stream failed: '+name)
        stream=json.loads((folder/'stream.json').read_text(encoding='utf-8-sig'))
        if stream['submitted']!=4 or stream['completed']!=4:raise ValueError('Bloom export leases incomplete')
        report['variants'][name]=dict(process_seconds=time.monotonic()-start,submitted=4,completed=4)
        for index in range(1,5):
            p=folder/'receiver'/str(index);packet=p.with_suffix('.packet').read_bytes();validate_packet(packet)
            def image(suffix,dtype=np.uint8,channels=4):
                shape=(540,960,channels) if channels>1 else (540,960)
                return load_pixels(str(p)+suffix,dtype,shape)
            colour=image('-0.raw');depth=image('-1.raw','<f4',1);owners=image('-2.raw','<u4',1)
            native=image('-native.bgra');far=image('-far.bgra');near=image('-near.bgra');text=image('-text.bgra')
            covered=(owners!=0)&np.isfinite(depth)&(depth>=0)&(depth<1)
            if covered.sum()<100:raise ValueError('No substantial ship coverage')
            if np.max(abs(native[covered,:3].astype(int)-colour[covered,:3].astype(int)))>1:raise ValueError('Covered source colour changed in native compositor')
            if np.any(native[~covered,:3]>1):raise ValueError('Unexpected native draw outside owner coverage')
            if np.any(native[covered,3]!=255):raise ValueError('Covered hull became transparent')
            check_far(far,native,covered)
            expected=native[:,:,:3].astype(float)*.5+np.array([127.5,0,0])
            if np.max(abs(near[:,:,:3].astype(float)-expected))>1:raise ValueError('Near native translucent effect failed')
            if not np.all(text==np.array([0,255,255,255],dtype=np.uint8)):raise ValueError('Depth-disabled native text failed')
            samples[name,index]=(colour,native,depth,owners,covered,packet)
    for index in range(1,5):
        off=samples['off',index];on=samples['on',index]
        if not np.array_equal(off[2],on[2]) or not np.array_equal(off[3],on[3]):raise ValueError('Bloom changed physical depth/owner')
        difference=np.any(abs(on[0][:,:,:3].astype(int)-off[0][:,:,:3].astype(int))>2,axis=2)
        halo=positive_halo(on[0],off[0],on[4])
        surviving=halo&np.any(abs(on[1][:,:,:3].astype(int)-off[1][:,:,:3].astype(int))>2,axis=2)
        entry=dict(output=index,covered_pixels=int(on[4].sum()),outside_halo_pixels=int(halo.sum()),native_halo_pixels=int(surviving.sum()),
            interior_bloom_pixels=int((difference&on[4]).sum()),depth_owner_unchanged=True,near_far_text_pass=True)
        if feature!='bloom':entry['interior_changed_pixels']=entry.pop('interior_bloom_pixels')
        report['checks'].append(entry)
        if feature=='bloom':
            if halo.sum()<20:raise ValueError('Native UE bloom did not produce a qualified exterior halo')
            if surviving.any():raise ValueError('Unexpected halo support; investigate before asserting clipping')
        elif (difference&on[4]).sum()<20:raise ValueError('No demonstrated indirect/reflected surface change through native return')
    if np.count_nonzero(np.any(samples['on',1][0]!=samples['on',2][0],axis=2))<20:raise ValueError('Changing poses reused stale content')
    for name in ('off','on'):
        if not np.array_equal(samples[name,1][3],samples[name,3][3]) or not np.array_equal(samples[name,2][3],samples[name,4][3]):raise ValueError('Pose/coverage replay not repeatable')
    if scene.read_bytes()!=source_bytes or profile.read_bytes()!=settings_bytes:raise ValueError('Original scene/settings changed')
    report.update(result='UE_NATIVE_EMISSION_RETURN_QUALIFIED' if feature=='emission' else 'UE_NATIVE_REFLECTION_RETURN_QUALIFIED' if feature=='reflection' else 'UE_NATIVE_INDIRECT_RETURN_QUALIFIED' if feature=='indirect' else 'UE_BLOOM_HALO_DROPPED_BY_SURFACE_COMPOSITOR',source_settings_unchanged=True,wire_coverage_unchanged=True)
    (output/'qualified.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('exe','receiver','scene','profile','output'):parser.add_argument(key,type=Path)
    parser.add_argument('--feature',choices=('bloom','indirect','reflection','emission'),default='bloom')
    a=parser.parse_args();run(a.exe,a.receiver,a.scene,a.profile,a.output,feature=a.feature)

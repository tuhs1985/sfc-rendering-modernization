"""Bounded original-image UE damage/repair GPU qualification. Never launches SFC."""
import copy,hashlib,json,struct,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image
from qualify import ROOT,runtime_exe
for part in ('src/assets','src/transport','src/rendering/ue'):sys.path.insert(0,str(ROOT/part))
from damage_resources import manifest,PAIRS
from damage_mapping import scale,projected_uv
from appearance_profile import load,save_atomic

def fixture_scene(scene,output):
    data=json.loads(scene.read_text(encoding='utf-8-sig'));uv=[None]*len(data['corners'])
    # Explicit offline projection fixture where no saved bounds are supplied.
    # Live use must instead obtain original captured bounds and polygon normals.
    positions=np.array(data['positions'],float)
    factor=scale(float(positions[:,0].max()),float(positions[:,0].min()))
    for i in range(0,len(data['indices']),3):
        ids=data['indices'][i:i+3];p=[positions[data['corners'][c][0]] for c in ids]
        n=np.cross(p[1]-p[0],p[2]-p[0]);n=n/(np.linalg.norm(n) or 1)
        for corner in ids:uv[corner]=projected_uv(positions[data['corners'][corner][0]],n,factor)
    if any(x is None for x in uv):raise ValueError('Fixture must cover all corners')
    data.update(damage_uv=uv,damage_mapping_policy='sfc.polygon-normal-projection.v1')
    f=copy.deepcopy(data['frames'][0]);view=np.array(f['view'],float)
    center=view@np.array(f['model'])@np.array([0,0,0,1]);view[:3,3]-=center[:3]*2/3
    f.update(view=view.tolist(),viewport=[0,0,512,288]);data['frames']=[f]
    data['source_scope']='Diagnostic closer camera and geometry-derived face projection; live source-bound projection tested separately'
    path=scene.parent/('damage-'+hashlib.sha256(str(output).encode()).hexdigest()[:12]+'.json')
    if path.exists():raise ValueError('Use fresh evidence output')
    path.write_text(json.dumps(data),encoding='utf-8');return path

def run(exe,scene,profile,game,output,*,enhancements=None):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    original=scene.read_bytes();saved=profile.read_bytes();derived=fixture_scene(scene,output)
    report=dict(source_sha256=hashlib.sha256(original).hexdigest(),profile_sha256=hashlib.sha256(saved).hexdigest(),cases={})
    refs={}
    if enhancements:
        from enhancement_store import Library
        from prepared_damage import references
        refs=references(Library(enhancements).open(),load(profile)['values'])
        if not refs or len(refs['channels'])!=27:
            raise ValueError('Use the same profile with a complete prepared library')
    cases=['originals','missing']
    if refs:
        cases.extend(['prepared','partial'])
    for case in cases:
        folder=output/case;folder.mkdir();launch=folder/'profile.json'
        settings=load(profile)
        if refs:
            # Each tier lasts two frames. Compare settled materials, with no
            # stochastic lighting or wall-clock-dependent blending between tiers.
            report['fixture_changes']=dict(damage_transition_seconds=0,gi_method='None',reflection_method='None')
            settings['values'].update(report['fixture_changes'])
        save_atomic(launch,settings)
        optional=copy.deepcopy(refs) if case in ('prepared','partial') else None
        if case=='partial':
            optional['channels']['0.primary']['source']='0'*64
            optional['channels']['1.companion']['sha']='f'*64
            optional['channels']['2.roughness']['options']['damage_roughness_dark']=-1
        library=manifest(output/'nonexistent-game' if case=='missing' else game,folder,prepared=optional)
        args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog','-SFCDiagnostics',
            '-SFCStillLightingProbe','-SFCStillLightingPasses=both',f'-SFCDamageProbe={library}',
            f'-SFCScene={derived.resolve()}',f'-SFCAppearance={launch}',f'-SFCOutput={folder}']
        with (folder/'process.log').open('wb') as log:r=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,timeout=90)
        if r.returncode:raise ValueError(f'GPU damage fixture failed: {case}')
        pixels={}
        for path in folder.glob('still-*.bmp'):
            # FFileHelper::CreateBitmap appends its five-digit file counter.
            a=np.asarray(Image.open(path).convert('RGB')).copy();pixels[int(path.stem.split('-')[-1][:-5])]=a
            dest=path.with_suffix('.png');Image.fromarray(a).save(dest);assert np.array_equal(a,np.asarray(Image.open(dest).convert('RGB')));path.unlink()
        assert len(pixels)==16
        mask=np.fromfile(folder/'physical-ship-mask.bin',np.uint8).reshape(288,512)!=0
        base=pixels[65].astype(float);metrics={}
        for tick in (67,69,71,73,75,77,79):
            delta=abs(pixels[tick].astype(float)-base).max(axis=2)
            metrics[tick]=dict(changed_hull=int((delta[mask]>5).sum()),mean_difference=float(delta[mask].mean()))
        receipts={tick:json.loads((folder/f'damage-{tick}.json').read_text(encoding='utf-8-sig')) for tick in (64,66,68,70,72,74,76)}
        assert len({r['geometry_builds'] for r in receipts.values()})==1
        tiers=[receipts[t]['instances'][0]['tier'] for t in receipts]
        if case!='missing':
            assert tiers==[-1,0,1,2,1,0,-1],tiers
            # The original light image has sparse marks in this camera. Require
            # visible signal above dither and increasing original-pattern coverage,
            # rather than inventing a minimum scar area unrelated to SFC assets.
            assert 0<metrics[67]['changed_hull']<metrics[69]['changed_hull']<metrics[71]['changed_hull'],metrics
            assert metrics[79]['mean_difference']<1,metrics
            if case=='originals':
                baseline=pixels
            elif refs:
                expected=27 if case=='prepared' else 24
                assert receipts[76]['prepared_channels']==expected,receipts[76]
                assert receipts[76]['generated_channels']==27-expected
                hashes=receipts[76]['damage_hashes']
                assert len(hashes)==27 and hashes==report['cases']['originals']['receipts'][76]['damage_hashes']
                # Dithering may differ between runs. Require matching visible pixels.
                differences=[np.abs(frame.astype(int)-baseline[tick]).max(axis=2)[mask] for tick,frame in pixels.items()]
                delta=float(np.mean(differences))
                assert delta<1,delta
                report[case+'_mean_difference']=delta
        else:
            assert tiers==[-1]*7,tiers
            assert max(m['mean_difference'] for m in metrics.values())<1
        report['cases'][case]=dict(tiers=tiers,metrics=metrics,coverage=int(mask.sum()),receipts=receipts)
        print(case,tiers,metrics,flush=True)
    assert report['cases']['originals']['coverage']==report['cases']['missing']['coverage']
    assert profile.read_bytes()==saved and scene.read_bytes()==original
    report.update(result='UE_DAMAGE_REPAIR_GPU_PASS',original_inputs_unchanged=True)
    (output/'qualified.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','scene','profile','game','output'):p.add_argument(name,type=Path)
    p.add_argument('--enhancements',type=Path,help='Additional native prepared and selective fallback checks')
    run(**vars(p.parse_args()))

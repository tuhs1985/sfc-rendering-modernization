"""Reject unsafe glow shortcuts with actual UE/normalizer/native GPU fixtures."""
import argparse,copy,hashlib,json,sys
from pathlib import Path
import numpy as np
from qualify_bloom_return import run as bloom_run,load_pixels,positive_halo
from appearance_profile import load,save_atomic


def check(folder):
    root=folder/'on/receiver';results=[]
    for i in range(1,5):
        def image(suffix,dtype=np.uint8,shape=(540,960,4)):
            return load_pixels(root/(str(i)+suffix),dtype,shape)
        a=image('-0.raw');owner=image('-2.raw','<u4',(540,960))
        native=image('-native.bgra');once=image('-candidate-once.bgra');twice=image('-candidate-twice.bgra')
        before=image('-candidate-occluder-before.bgra');after=image('-candidate-occluder-after.bgra')
        covered=owner!=0
        # The opaque foreground is wholly nearer than the enhanced ship.
        expected=np.array([0,64,0]);assert np.max(abs(before[:,:,:3].astype(int)-expected))<=1
        assert np.array_equal(once[covered],native[covered])
        changed=np.any(abs(after[:,:,:3].astype(int)-before[:,:,:3].astype(int))>2,axis=2)
        added=np.any(abs(once[:,:,:3].astype(int)-native[:,:,:3].astype(int))>2,axis=2)
        doubled=np.any(abs(twice[:,:,:3].astype(int)-once[:,:,:3].astype(int))>2,axis=2)
        assert changed.sum()>20 and added.sum()>20 and doubled.sum()>20
        viewport=np.zeros((540,960),bool);viewport[15:525,100:960]=True
        background=viewport&~covered
        results.append(dict(output=i,halo_pixels_added_once=int(added.sum()),second_add_changes=int(doubled.sum()),
            leaks_over_fully_nearer_native_geometry=int(changed.sum()),background_pixels=int(background.sum()),
            additive_colored_background=int((added&background).sum()),native_hull_was_correctly_occluded=True))
    return results


def run(exe,receiver,scene,profile,output):
    scene=scene.resolve();profile=profile.resolve();output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    source=scene.read_bytes();settings=profile.read_bytes();data=json.loads(source)
    frame=data['frames'][0];view=np.asarray(frame['view'],float);model=np.asarray(frame['model'],float)
    center=view@(model@np.array([0,0,0,1]));old_depth=-center[2]
    # Dolly toward the target along its view ray, preserving screen placement.
    # Moving only camera-Z would push this off-centre captured ship out of view.
    view[:3,3]-=center[:3]*(2/3)
    frame['view']=view.tolist();data['frames']=[frame]
    data['source_scope']='Explicit closer diagnostic camera; original FCA geometry/images; no live SFC observation'
    close_scene=scene.parent/('glow-close-'+output.name+'.json');close_scene.write_text(json.dumps(data),encoding='utf-8')
    report=dict(scope='Diagnostic candidate only; no production glow/suppression or settings changes',
        source_sha256=hashlib.sha256(source).hexdigest(),profile_sha256=hashlib.sha256(settings).hexdigest(),
        camera_depth_native_before=float(old_depth),camera_depth_native_test=float(old_depth/3),cases={})
    for name,offset in (('accepted',None),('lifted-background',.2)):
        p=load(profile)
        if offset is not None:p['values']['offset']=offset
        private=output/(name+'-profile.json');save_atomic(private,p)
        folder=output/name
        bloom_run(exe,receiver,close_scene,private,folder)
        results=check(folder);report['cases'][name]=results
        (output/'observations.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    if scene.read_bytes()!=source or profile.read_bytes()!=settings:raise ValueError('Original data/settings changed')
    assert report['cases']['lifted-background'][0]['additive_colored_background']>400000
    report.update(result='GLOW_SHORTCUT_REJECTED_NATIVE_VISIBILITY_AND_BACKGROUND',candidate_acceptable=False,
        current_production_unchanged=True,needs='Isolated glow and native source-visibility/ordering relationship')
    (output/'qualified.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2));return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('exe','receiver','scene','profile','output'):p.add_argument(key,type=Path)
    a=p.parse_args();run(a.exe,a.receiver,a.scene,a.profile,a.output)

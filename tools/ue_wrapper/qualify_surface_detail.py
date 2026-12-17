"""One saved FCA surface stamp through existing UE damage material, no SFC."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import time
import sys
import shutil

import numpy as np
from PIL import Image

from damage_surface_spike import Surface, reconcile
from qualify import runtime_exe
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/assets'))
from damage_resources import PAIRS


def run(exe, prepared, profile, textures, output):
    output.mkdir(parents=True,exist_ok=False)
    record=json.loads(prepared.read_text())['records'][0]
    scene=Path(record['path'])
    original=scene.read_bytes()
    cfg_original=profile.read_bytes()
    data=json.loads(original)
    start=time.perf_counter()
    surface=Surface.from_scene(data,305/15.897722721099854)
    stamp=surface.unfold(4007,35*1.15)
    stamp.uv={f:tuple(tuple(.5+1.15*(x-.5) for x in p) for p in uv)
              for f,uv in stamp.uv.items()}
    fitted=reconcile(surface,stamp,fit_gradients=True)
    assert not fitted.flipped_or_collapsed and not fitted.uncovered
    assert not stamp.ambiguous and not stamp.boundaries
    # Convert common surface coordinates to the original atlas. Only the right
    # scar is used in this deliberately single-patch proof.
    uv=[(0.,0.)]*len(data['corners'])
    for face,points in fitted.uv.items():
        for i,p in enumerate(points):
            uv[data['indices'][3*face+i]]=tuple((p[j]-.5)*70/100+([194,131][j]+.5)/256 for j in range(2))
    data['damage_uv']=uv
    data['damage_mapping_policy']='sfc.polygon-normal-projection.v1'
    derived=scene.with_name('surface-detail-probe.json')
    assert not derived.exists()
    derived.write_text(json.dumps(data,separators=(',',':')))
    pairs=[dict(family=i//3,severity=i%3,primary=a,companion=b) for i,(a,b) in enumerate(PAIRS)]
    for a,b in PAIRS:
        for name in (a,b):shutil.copyfile(textures/name,output/name)
    source_hashes={}
    for tier,name in enumerate(('light','medium','heavy')):
        for suffix in ('',' SI'):
            source=textures/(name+' damage'+suffix+'.bmp')
            source_hashes[str(source)]=hashlib.sha256(source.read_bytes()).hexdigest()
            image=np.array(Image.open(source).convert('RGB'))
            y,x=np.indices(image.shape[:2]);support=(x+y>=135)&(x-y>=-13)
            image[~support]=0
            Image.fromarray(image).save(output/source.name)
    manifest=output/'damage-source.json'
    manifest.write_text(json.dumps(dict(schema='sfc.damage-originals.v1',root=str(output.resolve()),pairs=pairs)))
    launch=json.loads(cfg_original)
    launch['values'].update(damage_projection_mode='SFC-derived',damage_transition_seconds=0)
    config=output/'launch.json';config.write_text(json.dumps(launch))
    preparation=time.perf_counter()-start
    try:
        args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog',
              '-SFCDiagnostics','-SFCStillLightingProbe','-SFCStillLightingPasses=both',
              f'-SFCDamageProbe={manifest.resolve()}',f'-SFCScene={derived.resolve()}',
              f'-SFCAppearance={config.resolve()}',f'-SFCOutput={output.resolve()}']
        with (output/'process.log').open('wb') as log:
            result=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,timeout=120)
        assert result.returncode==0,result.returncode
        damage=json.loads((output/'damage-71.json').read_text(encoding='utf-8-sig'))
        assert damage['instances'][0]['tier']==2, 'No actual heavy damage applied'
        for photo in output.glob('still-*.bmp'):
            if photo.stem in ('still-6500000','still-7100000','still-12700000'):
                Image.open(photo).save(photo.with_suffix('.png'))
            photo.unlink()
        assert scene.read_bytes()==original and profile.read_bytes()==cfg_original
        assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in source_hashes.items())
        report=dict(scope='Single offline surface stamp on saved FCA using existing SourceLit and source damage tiers. No live layout integration or gameplay qualification.',
                    preparation_seconds=preparation,faces=len(fitted.uv),edge_ratio=fitted.edge_ratio,
                    area_ratio=fitted.area_ratio,source_hashes=source_hashes,saved_settings_unchanged=True)
        (output/'result.json').write_text(json.dumps(report,indent=2))
        print(report)
    finally:
        derived.unlink()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('exe','prepared','profile','textures','output'):p.add_argument(key,type=Path)
    run(**vars(p.parse_args()))

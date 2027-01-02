"""Compare bounded draws on original maximum-zoom cameras. Offline only."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import world_costs as costs
import world_damage as damage
from world_costs import render,world,require,sha

# Camera changes in the real second mission, including a pull-back at 3903.
MAXIMUM=(3816,3861,3902,3950,4050)
FRAMES=(3816,3861,3902,3903,3950,4050)


def check_zoom(views):
    selected=views[-len(FRAMES):]
    require(tuple(v['frame'] for v in selected)==FRAMES,'Different zoom poses')
    for v in selected:
        draw,=v['draws']
        depth=np.linalg.multi_dot([v['projection'],v['view'],draw['model']])[3,3]
        require(v['mission']==2 and v['scene']==v['frame']-490 and
                v['viewport']==[200,30,1720,1020] and
                (draw['owner'],draw['revision'])==(4,4) and damage.tier(v['words'][2])==0 and
                np.isfinite(depth) and (abs(depth-10)<.001 if v['frame'] in MAXIMUM else 14<depth<15),
                'Different FCA or zoom distance')
    return selected


def projection_tests(tmp):
    vc=Path(os.environ['ProgramFiles'])/'Microsoft Visual Studio/18/Community/VC/Auxiliary/Build/vcvars32.bat'
    src=costs.EXE.with_name('ue_exclusive_world_bounds.cpp')
    params=(f'"{vc}" >nul && cl /nologo /std:c++20 /EHsc /MT /O2 /W4 /WX '
            f'"{src}" /Fe:projection.exe /link /Brepro && projection.exe')
    r=subprocess.run(f'"{os.environ["ComSpec"]}" /d /s /c "{params}"',cwd=tmp,
                     stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=80,
                     creationflags=subprocess.CREATE_NO_WINDOW)
    require(r.returncode==0,'Projection control failed '+r.stdout.decode(errors='replace')[:1200])


def compare(folder,asset,view,record,header,apps,reverse):
    stem=folder/f"scene-{view['scene']}"
    damage.check_state(json.loads(stem.with_suffix('.damage.json').read_bytes()),0,asset,record)
    attempts=render.receipt(view,stem.with_suffix('.txt').read_text(encoding='utf8'),0)
    planes=[render.unpack(stem.with_suffix('.'+kind+'.z').read_bytes())
            for kind in ('bgra','depth','ids')]
    # Clear background exercises the same path. No native pixels or other
    # mission members in this isolated coverage and cost control.
    packet=render.resolve_packet(header,{4:asset},view,planes,bytes(render.BYTES))
    published=costs.client(render.RESOLVE,packet)
    plain=costs.client(apps['plain'],packet)
    order=['control','bounded']
    if reverse:
        order.reverse()
    pair={k:costs.client(apps[k],packet,True) for k in order}
    ref=pair['control']
    delta=costs.compare_output(ref,pair['bounded'])
    costs.require_parity(published,plain,ref,pair['bounded'])
    x,y,w,h=view['viewport']
    mask=np.frombuffer(published,'u1').reshape(1080,1920,4)[:,:,3]
    require(np.count_nonzero(mask)==np.count_nonzero(mask[y:y+h,x:x+w]),'Out-of-view coverage')
    fraction=ref[1]['covered_samples']/(w*h*8)
    print(view['frame'],round(100*fraction,2),'%','exact',delta['exact'],flush=True)
    return dict(frame=view['frame'],scene=view['scene'],viewport=view['viewport'],order=order,
                fraction=fraction,delta=delta,attempts=attempts,
                readback_sha256=[hashlib.sha256(p).hexdigest() for p in planes],
                rgba_sha256=hashlib.sha256(published).hexdigest(),
                **{k:v[1] for k,v in pair.items()})


def run(tag):
    require(re.fullmatch('zoom-[0-9]{3}',tag),'Use a fresh zoom-NNN')
    output=world.LAB/tag
    require(output.resolve()==output and not output.exists(),'Existing or redirected receipt')
    world.preflight(800*1024**2)
    def baseline():
        return [damage.stage_world.verify(),sha(render.RESOLVE),sha(world.PROFILE)]
    expected=baseline()
    receipt=world.LAB/'damage-002/verified.json'
    require(sha(receipt)=='eb952cc5a9781ff6e070c34fb4c523c12a44bb18fc13f8e00186278fd140a4e6',
            'Changed damage control')
    previous=json.loads(receipt.read_bytes())
    # The isolated damage replay predates the sky-aware resolve. Check
    # that dependency against the current sealed fleet, not its predecessor.
    fleet_receipt=world.LAB/'fleet-002/results.json'
    require(sha(fleet_receipt)==costs.FLEET and expected==json.loads(fleet_receipt.read_bytes())['inputs']
            and previous['host']==expected[0] and expected[2]==world.PROFILE_SHA and
            previous['digest']==damage.DIGEST,'Changed private build or controls')
    asset,views,blobs,record=damage.inputs(additional=FRAMES)
    views=check_zoom(views)
    with TemporaryDirectory(dir=world.LAB,prefix='zoom-proof-') as where:
        tmp=Path(where)
        projection_tests(tmp)
        apps=dict(plain=costs.build(tmp,timed=False),control=costs.build(tmp,timed=True),
                  bounded=costs.build(tmp,timed=True,bounded=True))
        pins={k:sha(a) for k,a in apps.items()}
        defs,reads=tmp/'inputs',tmp/'output'
        defs.mkdir()
        for src in blobs:
            dst=defs/src.name
            shutil.copyfile(src,dst)
            require(sha(src)==sha(dst),'Unmatched input')
        identity=damage.shoot(reads,defs,asset,views,record,False)
        with render.geometry({4:asset}) as header:
            rows=[compare(reads,asset,v,record,header,apps,i%2) for i,v in enumerate(views)]
        require(pins=={k:sha(a) for k,a in apps.items()},'Changed comparison helper')
    require(baseline()==expected and check_zoom(damage.inputs(additional=FRAMES)[1])==views,
            'Changed control at exit')
    require(all(v['delta']['exact'] for v in rows) and
            any(v['frame'] in MAXIMUM and v['fraction']>=.65 for v in rows),'Missing zoom stress')
    report=dict(source=damage.SOURCE.parent.name,digest=damage.DIGEST,host=expected,clients=pins,
                pose_input=identity,owner=4,revision=4,tier=0,maximum=MAXIMUM,views=rows,live=False,
                measured='Fixed-input resolve to packed 565 only. Isolated damaged FCA on black.',
                units='microseconds',warmups=8,repeats=24)
    world.preflight()
    output.mkdir()
    with (output/'results.json').open('x',encoding='utf8') as f:
        json.dump(report,f,indent=2)
    print(tag,sha(output/'results.json'))


if __name__=='__main__':
    run(sys.argv[1] if len(sys.argv)==2 else '')

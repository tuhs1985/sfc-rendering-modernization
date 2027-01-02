"""Compare a real CONTACT-003 overlay against earlier private aggregate counters.

Replay only the sampled quad. The cross-layout tests move it to the centre
of each previously witnessed viewport without using any native world image.
"""
from collections import Counter
import json
from pathlib import Path
import re
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from world_encounter import Contact,world,C,require,RUN,SOURCE
import world_effects as fx
from review_terminal import VIEWS
from world_replay import sha


EARLIER='20261231-194617-495076-in-game'
COUNTS='1f7cfe3a0111e92f195a1335b4262dfcf9cd1bc7327a080bcbc94961b35c22fd'
# The same 96 pairs as pairing/ink_reduce.hlsl, in local coordinates.
PROBES=((6,10),(15,20),(26,31),(37,42),(48,54),(60,65),
        (71,76),(81,86),(92,97),(103,108),(114,119),(124,119))


def box(viewport):
    x,y,w,h=viewport
    return x+w//2-64,y+h//2-24


def scores(rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'Unexpected display')
    values=[]
    for viewport in VIEWS.values():
        x,y=box(viewport)
        plane=rgb[y:y+48,x:x+128,1].astype(int)>>2
        values.append(sum(int(plane[j,u]>=39 and plane[j,u]>=plane[j,v]+8)
                          for u,v in PROBES for j in (17,18,19,20,34,35,36,37)))
    return values


def original():
    path=world.RUN.parent/EARLIER/'ink-counts.bin'
    require(path.resolve()==path and sha(path)==COUNTS,'Changed isolated native proof')
    rows=np.fromfile(str(path),'<u4').reshape(-1,25)
    good=rows[rows[:,3]==7]
    require(len(good)==193 and not good[:,4].any() and (good[:,5]==1920*1080*8).all()
            and not good[:,6].any() and sha(path)==COUNTS,'Changed native results')
    values={}
    for row in good:
        measured=row[[11,15,19,23]].tolist()
        key=list(VIEWS)[int(np.argmax(measured))]
        entry=values.setdefault(key,dict(samples=0,lit=int(row[8]),scores=measured))
        require(entry['lit']==row[8] and entry['scores']==measured,'Ambiguous position')
        entry['samples']+=1
    require(values.keys()==VIEWS.keys(),'Incomplete viewport references')
    return values


def evaluate(command,art,prior):
    require(command['kind']=='pause' and len(command['points'])==6,'Missing pause')
    fx.validate(command)
    xx,yy=box(VIEWS['normal'])
    require({p[1:3] for p in command['points']}=={(xx+i,yy+j) for i in (0,128) for j in (0,48)},
            'Unexpected pause extent')
    results={}
    dark=np.zeros((1080,1920,3),dtype=np.uint8)
    clear=bytes(2160*3840*4)
    for i,(name,viewport) in enumerate(VIEWS.items()):
        x,y=box(viewport)
        points=[(p[0],p[1]+x-xx,p[2]+y-yy,*p[3:]) for p in command['points']]
        v=dict(viewport=viewport,projection=[[],[],[0,0,-1,1]])
        rendered,metrics=fx.draw(dark,v,clear,[dict(command,points=points)],art)
        lit=np.any(rendered!=0,axis=-1)
        n=int(lit.sum())
        require(n and lit[y:y+48,x:x+128].sum()==n and
                metrics['pause']['over_sky']==128*48*4,'Partial or misplaced pause')
        values=scores(rendered)
        require(int(np.argmax(values))==i and values[i]>max(values[:i]+values[i+1:]),
                'Unexpected best viewport')
        results[name]=dict(lit=n,scores=values,position=(x,y),reference=prior[name],
                           difference=n-prior[name]['lit'],score_difference=values[i]-prior[name]['scores'][i],
                           translated=name!='normal')
    return results


def run(sample,out):
    require(re.fullmatch('sample-[0-9]{3}',sample) and re.fullmatch('pause-[0-9]{3}',out),
            'Expected sample and new pause label')
    folder=world.LAB/out
    path=world.LAB/sample/'results.json'
    require(path.resolve()==path and path.stat().st_size<2**20 and folder.resolve()==folder
            and not folder.exists(),'Unrecognized receipt or existing output')
    stored=json.loads(path.read_bytes())
    require(stored['source']==RUN and stored['inputs']['source-ops.z']==SOURCE
            and stored['effects_drawn'] and not stored['original_pixels'] and not stored['suppression'],
            'Expected recorded encounter')
    world.preflight()
    src=world.RUN.parent/RUN
    reader=Contact()
    report=C.review(src,samples=reader)
    require(not report['unverified'] and report['receipt']==stored['sample']['observer']
            and report['source']['commands']==stored['sample']['journal'],'Different scene report')
    art=fx.catalog()
    reference=original()
    ops=[op for item in reader.items.values() for op in item['operations'] if op['kind'] in fx.SOURCES]
    for op in ops:
        fx.validate(op)
    quads=[o for o in ops if o['kind']=='pause']
    require(quads and all(q['points']==quads[0]['points'] for q in quads),'Changed quad')
    checks=evaluate(quads[0],art,reference)
    result=dict(earlier=EARLIER,source=RUN,verified_shapes=Counter(o['kind'] for o in ops),
                measured=checks,exact_native_match=False,
                scope='CONTACT-003 supplied one layout. Other positions are controlled transpositions. No captured colour.')
    folder.mkdir()
    with (folder/'results.json').open('x',encoding='utf8') as output:
        json.dump(result,output,indent=2)
    print(result)


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('Usage: world_pause.py sample-NNN pause-NNN')
    run(*sys.argv[1:])

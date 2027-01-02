"""Check every CONTACT-003 preview and publish a private, local layer switcher."""
import json
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
from world_encounter import RUN,SOURCE,world,session,require
from world_effects import SOURCES


def read(folder,name,digest):
    p=folder/name
    require(p.resolve()==p and p.is_file() and world.sha(p)==digest,'Changed preview')
    with Image.open(p) as im:
        require(im.format=='PNG' and im.mode=='RGB' and im.size==(1920,1080),'Unexpected image size')
        return np.asarray(im)


def review(folder,entry,omitted):
    k=entry['frame']
    v=entry['viewport']
    x,y,w,h=v
    c=entry['candidate']
    files=entry['files']
    modes=['world','commands']+(['candidate'] if c['effects'] else [])
    names=[f'{name}-{k:04}.png' for name in modes]
    require(set(files)==set(names),'Unexpected image set')
    base,hud,*fx=[read(folder,n,files[n]) for n in names]
    require(np.any(hud!=base) and entry['grid']['visible_pixels']>0,'Missing grid control')
    focus=[]
    if fx:
        changed=np.any(fx[0]!=hud,axis=2)
        row,col=np.nonzero(changed)
        require(col.size==c['after_text'] and x<=col.min()<=col.max()<x+w and
                y<=row.min()<=row.max()<y+h,'Misplaced or unaccounted effect')
        focus=[int(col.min()),int(row.min()),int(col.max()+1),int(row.max()+1)]
    visible=[]
    details=[]
    for s in entry['assets']['ships']:
        if s['outside']:
            continue
        obj={5:'Missile',7:'Mine A',8:'Mine B',9:'XWP A',10:'XWP B'}.get(s['owner'],Path(s['model']).stem.upper())
        visible.append(obj)
        l,t,r,b=s['box']
        details.append(dict(name=obj,box=[x+l//2,y+t//2,x+(r+1)//2,y+(b+1)//2]))
    markers=[s for s in entry['assets']['ships'] if s['owner'] in (9,10)]
    if markers:
        require(len(markers)==2 and all(s['occlusion']['visible']==s['samples'] and
                s['occlusion']['hidden']==s['occlusion']['nearer'] for s in markers),
                'Unchecked marker occlusion')
    require(details,'Missing objects')
    return dict(frame=k,mission=1,camera=v,visible=visible,layers=names,focus=focus,
                effects=list(c['effects']),changed=c['after_text'],details=details,
                letters=entry['letters'].get('painted',0),lines=entry['grid']['lines'],
                markers=len(markers),skipped=len(omitted.get(str(k),[])))


def publish(name):
    require(re.fullmatch('sample-[0-9]{3}',name),'Expected a completed encounter sample')
    folder=world.LAB/name
    path=folder/'results.json'
    require(path.resolve()==path and path.stat().st_size<2**20,'Bad encounter receipt')
    result=json.loads(path.read_bytes())
    sample=result['sample']
    require(result['source']==RUN and result['inputs']['source-ops.z']==SOURCE and
            result['effects_drawn'] and not result['complete_hud'] and not result['original_pixels']
            and not result['suppression'] and result['profile']==world.PROFILE_SHA and
            sample['actual_commands'] and not sample['exact_effect_pixels'] and
            not sample['controlled'] and not sample['unverified'] and
            session.sealed(world.RUN.parent/RUN,result['inputs'])==result['inputs'],
            'Unverified or different recording')
    items=[review(folder,item,sample['omitted_models']) for item in result['views']]
    frames=[v['frame'] for v in items]
    require(frames==sorted(set(frames)) and {2438,2688,2880,3168,3264,3360,4224,4574}<=set(frames)
            and {key for v in items for key in v['effects']}==SOURCES.keys(),'Missing comparison')
    data=dict(encounter=True,items=items)
    template=Path(__file__).with_name('review_world.html').read_text(encoding='utf8')
    require(template.count('__PROOF__')==1,'Review template mismatch')
    payload=json.dumps(data,allow_nan=False).replace('<',r'\u003c')
    with (folder/'review.html').open('x',encoding='utf8') as output:
        output.write(template.replace('__PROOF__',payload))
    print(folder/'review.html',len(items),'views',sum(len(v['layers']) for v in items),'images')


if __name__=='__main__':
    publish(sys.argv[1] if len(sys.argv)==2 else '')

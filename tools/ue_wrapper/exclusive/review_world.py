"""Review the same sparse poses with the two additions toggled independently.

Requires closed trial directories. Only the authenticated local PNGs are shown.
"""
import json
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
import render_scenery as sky
import render_world as renderer
import world_ordnance
import world_replay as world
from world_replay import require


def compare(a,b):
    require(a['scene']==b['scene'] and a['mission']==b['mission'] and
            a['frame']==b['frame'] and a['viewport']==b['viewport'] and
            a['projection']==b['projection'] and a['view']==b['view'] and
            [d for d in a['draws'] if 'role' not in d]==b['draws'],
            'Different control camera or primary placements')


def subtract(subject,control,rectangles):
    """Return one measurement in the exact, unpadded box of each projectile."""
    delta=np.abs(subject.astype(np.int16)-control.astype(np.int16)).max(axis=2)
    remaining=delta.copy()
    occupied=np.zeros(delta.shape,bool)
    results=[]
    for l,t,r,b in rectangles:
        require(0<=l<r<=delta.shape[1] and 0<=t<b<=delta.shape[0] and
                not occupied[t:b,l:r].any(),'Overlapping or offscreen missile boxes')
        occupied[t:b,l:r]=True
        local=delta[t:b,l:r]
        peak=int(local.max())
        require(peak>6,'Missile not distinguished from measured ship variation')
        results.append(dict(box=[l,t,r,b],peak=peak,changed=int((local>1).sum())))
        remaining[max(t-1,0):b+1,max(l-1,0):r+1]=0
    return dict(missiles=results,other_peak=int(remaining.max()),other_pixels=int((remaining>1).sum()))


def pair(trial,baseline):
    a,b=(sky.validated_input(x) for x in (trial,baseline))
    ar,br=(sky.read_json(x/'verified.json') for x in (trial,baseline))
    backdrop=sky.read_json(trial/'scenery/combined.json')
    require(backdrop['source']==world.sha(trial/'verified.json') and
            ar['host']==br['host'] and ar['resolve']==br['resolve']==backdrop['resolve'] and
            'projectiles' in a and 'projectiles' not in b,'Mismatched builders or sources')
    frames=sorted(set(world.VIEWS+world_ordnance.EXTRA))
    require([v['frame'] for v in backdrop['results']]==sorted(set(sky.FRAMES+world_ordnance.EXTRA)) and
            all([v['frame'] for v in vs]==frames for vs in (a['views'],b['views'],ar['results'],br['results'])),
            'Incomplete comparison')
    layers={v['frame']:v for v in backdrop['results']}
    results=[]
    for first,second,check in zip(a['views'],b['views'],ar['results']):
        compare(first,second)
        k=first['frame']
        name=f'frame-{k:04}.png'
        layer=layers.get(k)
        if layer:
            image=trial/'scenery/resolved'/name
            require(image.resolve()==image and world.sha(image)==layer['png'] and
                    layer['scene']==first['scene'] and layer['mission']==first['mission'],'Incorrect sky receipt')
        x,y,_,_=first['viewport']
        boxes=[]
        require(len(first['draws'])==len(check['ships']),'Unexpected submitted count')
        for draw,owner in zip(first['draws'],check['ships']):
            require(draw['owner']==owner['owner'],'Owner order differs')
            if draw.get('role')=='missile':
                l,t,r,bottom=owner['box']
                boxes.append([x+l//2,y+t//2,x+(r+1)//2,y+(bottom+1)//2])
        if not boxes:
            for plane in ('depth','ids'):
                label=f"scene-{first['scene']}.{plane}.z"
                require(ar['planes'][label]==br['planes'][label],'Unrelated depth or ID changed')
        with Image.open(trial/'images'/name) as one,Image.open(baseline/'images'/name) as two:
            require(one.size==two.size==(renderer.WIDTH,renderer.HEIGHT),'Unexpected output size')
            report=subtract(np.asarray(one),np.asarray(two),boxes)
        results.append(dict(frame=k,mission=first['mission'],camera=first['viewport'],
                            sky=Path(layer['sky']).stem if layer else None,
                            visible=[Path(s['model']).stem.upper() for s in check['ships'] if not s['outside']],
                            **report))
    require(sum(len(v['missiles']) for v in results)==14 and
            max(v['other_peak'] for v in results)<=6,'Recheck projectile attribution or unrelated changes')
    return results


def run(names):
    require(len(names)==2 and all(re.fullmatch('trial-[0-9]{3}',n) for n in names) and names[0]!=names[1],
            'Usage: review_world.py trial-NNN trial-MMM (projectile replay, then matched control)')
    trial,base=(world.LAB/n for n in names)
    require(all(p.resolve()==p for p in (trial,base)),'Unexpected trial folder')
    data=dict(control=base.name,items=pair(trial,base))
    template=Path(__file__).with_suffix('.html').read_text(encoding='utf8')
    payload=json.dumps(data,allow_nan=False,indent=2).replace('<',r'\u003c')
    require(template.count('__PROOF__')==1,'Review template mismatch')
    with (trial/'review.html').open('x',encoding='utf8') as out:
        out.write(template.replace('__PROOF__',payload))
    print(trial/'review.html',len(data['items']),'matched views')


if __name__=='__main__':
    run(sys.argv[1:])

"""Review an existing B-pause trace. This reports association, never draw authority."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import layer_survey as layers
from pause_survey import STRIDE
import review_pause

# Indexed, additive ONE + ONE, depth test disabled, square 256-wide SRV in slot 0.
# A depth write mask can still be set on this state. This is NOT a texture ID.
SIGNATURE=(6,0x53110b)
VIEWS={'hidden':(0,30,1920,1020),'normal':(200,30,1720,1020),
       'fleet_hidden':(0,30,1880,980),'fleet_normal':(200,30,1680,980)}


def anchor(view):
    if view in VIEWS.values():
        x,y,w,h=view
        return (x+w//2-64,y+h//2-24)
    return None


def classify(item):
    if item['state']!='ready' or item['overflow']:
        return 'unavailable'
    draws=item['draws']
    hits=draws.count(SIGNATURE)
    if hits==2 and draws[-1]==SIGNATURE:
        return 'terminal'
    if hits==1 and draws[-1]!=SIGNATURE:
        return 'early_only'
    return 'different'


def summarize(items,poses,first,hz):
    def view(i):
        return tuple(poses[i]['camera'][2][:4])
    def elapsed(i):
        return round((poses[i]['offered']-poses[0]['offered'])/hz,4)
    if not poses or hz<=0 or first<1:
        raise ValueError('Invalid source clock')
    lookup={v:k for k,v in VIEWS.items()}
    counts={k:Counter() for k in (*VIEWS,'transition')}
    runs=[]
    positive=inferred=0
    prev=None
    for row in items:
        i=row['ordinal']-first
        if not 0<=i<len(poses):
            continue
        if prev is not None and i-prev!=STRIDE:
            raise ValueError('Missing or reordered source sample')
        key=lookup.get(view(i),'transition')
        status=classify(row)
        count=counts[key]
        count[status]+=1
        terminal=status=='terminal'
        if key in ('normal','hidden') and status!='unavailable':
            k=int(key=='normal')
            pair=row['positions']
            if pair[k]=='scene' and pair[1-k]=='no_signal':
                count['scene_with_tail' if terminal else 'scene_without_tail']+=1
                positive+=1
            elif all(v=='no_signal' for v in pair):
                count['silent_with_tail' if terminal else 'silent_without_tail']+=1
            else:
                count['other_signal']+=1
        elif key.startswith('fleet_') and terminal:
            # These probes were fixed in the old run. Neither tracked the
            # shifted label. Never turn an absent score here into a negative.
            inferred+=1
        if terminal:
            if (not runs or runs[-1]['last_frame']!=poses[i]['frame']-STRIDE or
                    any(view(n)!=view(i) or not 0<poses[n+1]['offered']-poses[n]['offered']<=hz/2
                        for n in range(prev,i))):
                runs.append(dict(view=key,first_frame=poses[i]['frame'],first_s=elapsed(i),samples=0))
            runs[-1].update(last_frame=poses[i]['frame'],last_s=elapsed(i),samples=runs[-1]['samples']+1)
        prev=i
    return dict(views={k:dict(v) for k,v in counts.items()},runs=runs,direct_positive=positive,
                fleet_inferred=inferred,can_replace=False,write_intent_known=False,
                scope='Post-hoc association. Only the two non-fleet views had measured text positions.')


def review(folder):
    source=review_pause.review(folder)
    def verified(name):
        raw=(folder/name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=source['hashes'][name]:
            raise ValueError('Source changed during review')
        return raw
    rows=[layers.Packet(*r) for r in layers.ROW.iter_unpack(verified('layer-route.bin'))]
    route=json.loads((folder/'layer-route.json').read_bytes())
    items=review_pause.check_counts(verified('pause-counts.bin'),rows,route)
    poses=list(review_pause.review_layers.read_poses(folder/'zoom-poses.bin'))
    verified('zoom-poses.bin')
    result=summarize(items,poses,source['first_ordinal'],route['hz'])
    if sum(v['samples'] for v in result['runs'])!=sum(c.get('terminal',0) for c in result['views'].values()):
        raise ValueError('Inconsistent terminal observation count')
    result['hashes']=source['hashes']
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    print(json.dumps(review(parser.parse_args().folder),indent=2))

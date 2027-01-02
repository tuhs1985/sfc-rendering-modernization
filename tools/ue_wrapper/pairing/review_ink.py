"""Offline B-ink readback. A terminal match does not certify general foreground replay."""
import argparse
from collections import Counter
import hashlib
from itertools import groupby
import json
from pathlib import Path

import ink_survey as ink
import review_layers
import review_pause
import review_terminal


def assess(rows,poses,first,hz):
    if not poses or hz<=0 or first<=0:
        raise ValueError('Invalid observation clock')
    seq=[(r['ordinal']-first,r) for r in rows if first<=r['ordinal']<first+len(poses)]
    if [i for i,_ in seq]!=list(range((1-first)%ink.pause.STRIDE,len(poses),ink.pause.STRIDE)):
        raise ValueError('Missing, duplicated or reordered tactical observation')
    keys={v:k for k,v in ink.VIEWS.items()}
    tally={key:Counter() for key in (*ink.VIEWS,'transition')}
    def vote(pair):
        i,row=pair
        key=keys.get(tuple(poses[i]['camera'][2][:4]),'transition')
        if row['state']=='exact':
            state='located' if ink.localized(row,key) else 'exact_other'
        else:
            state=row['state']
        tally[key][state]+=1
        return key,state

    groups=[(k,s,list(g)) for (k,s),g in groupby(seq,vote)]
    def dt(a,b):
        return (poses[b]['offered']-poses[a]['offered'])/hz
    def flank(g):
        for n,(i,_) in enumerate(g,1):
            if n>=4 and abs(dt(g[0][0],i))>=.5:
                return i
        return None

    windows=[]
    located=[]
    for j,(key,state,g) in enumerate(groups):
        if state!='located':
            continue
        start,end=g[0][0],g[-1][0]
        located.append(dict(view=key,first_frame=poses[start]['frame'],last_frame=poses[end]['frame'],
                            samples=len(g),bracketed=False))
        if (j==0 or j==len(groups)-1 or groups[j-1][:2]!=(key,'no_candidate')
                or groups[j+1][:2]!=(key,'no_candidate')):
            continue
        left,right=flank(groups[j-1][2][::-1]),flank(groups[j+1][2])
        if left is None or right is None or len(g)<4 or dt(start,end)<.5:
            continue
        # Check even unsampled frames between the controls. Pose time is
        # native time, unrelated to the simulation freezing while paused.
        if (any(poses[t]['camera']!=poses[start]['camera'] for t in range(left,right+1))
                or any(not 0<dt(t,t+1)<=.5 for t in range(left,right))
                or any(dt(t,t+ink.pause.STRIDE)>.5 for t in range(left,right,ink.pause.STRIDE))):
            continue
        located[-1]['bracketed']=True
        values=[r['counts'][key] for _,r in g]
        windows.append(dict(view=key,first_frame=poses[start]['frame'],last_frame=poses[end]['frame'],
            first_s=round(dt(0,start),3),last_s=round(dt(0,end),3),samples=len(g),
            peak_before=max(v[0] for v in values),min_scene=min(v[1] for v in values),
            min_isolated=min(v[2] for v in values),min_changed=min(v[3] for v in values)))
    return dict(samples=len(seq),views={k:dict(v) for k,v in tally.items()},
        located_runs=located,bracketed=windows,
        errors=dict(Counter(r['errors'] for _,r in seq if r['errors'])),
        compared_samples=sum(row['checked'] for _,row in seq if row['state'] in ('exact','mismatch')),
        mismatched_samples=sum(row['mismatch'] for _,row in seq),can_replace=False,
        scope='Terminal additive draw only. Color before packing, no ship ownership or general UI proof.')


def review(folder,*,segments=False):
    source=review_layers.review(folder,probe_id='PAIRED-INK-001',trial_label='B-ink',segments=segments)
    route=json.loads((folder/'layer-route.json').read_bytes())
    count_path=folder/'ink-counts.bin'
    raw=count_path.read_bytes()
    poses=list(review_layers.read_poses(folder/'zoom-poses.bin'))
    stream=(folder/'layer-route.bin').read_bytes()
    rows=[ink.pause.layers.Packet(*r) for r in ink.pause.layers.ROW.iter_unpack(stream)]
    original=review_pause.check_counts((folder/'pause-counts.bin').read_bytes(),rows,route)
    if (route['ink']!=ink.report(raw,original,route['pid'],route['thread'])
            or route!=json.loads((folder/'result.json').read_bytes())['layer_route']):
        raise ValueError('Changed mirror evidence or producer identity')
    source['hashes'].update({'pause-counts.bin':route['pause']['sha256'],'ink-counts.bin':route['ink']['sha256']})
    if any(hashlib.sha256((folder/k).read_bytes()).hexdigest()!=v for k,v in source['hashes'].items()):
        raise ValueError('Session data changed during review')
    hz=route['hz']
    decoded=ink.decode(raw,original)
    offset=lo=hi=0
    excluded=[]
    for span in source['segments'] if segments else [source]:
        first=span['first_ordinal']
        current=poses[offset:offset+span['combat']]
        offset+=len(current)
        while lo<len(decoded) and decoded[lo]['ordinal']<first:
            excluded.append(decoded[lo])
            lo+=1
        hi=lo
        while hi<len(decoded) and decoded[hi]['ordinal']<=span['last_ordinal']:
            hi+=1
        # Keep the prior two-anchor test distinct from direct four-view replay.
        span['correlation']=review_terminal.summarize(original[lo:hi],current,first,hz)
        span['pause']=review_pause.assess(original[lo:hi],current,first,hz)
        span['mirror']=assess(decoded[lo:hi],current,first,hz)
        lo=hi
    if segments:
        excluded.extend(decoded[hi:])
        source['without_pose']=dict(samples=len(excluded),
            states=dict(Counter(r['state'] for r in excluded)),
            errors=dict(Counter(r['errors'] for r in excluded if r['errors'])),
            mismatched_samples=sum(r['mismatch'] for r in excluded))
    return source


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--segments',action='store_true',
                        help='Report independent continuous spans when frame and draw gaps agree.')
    args=parser.parse_args()
    print(json.dumps(review(args.folder,segments=args.segments),indent=2))

"""Offline only. Locate a likely foreground interval, never authorize replacement."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import layer_survey as layers
import pause_survey as pause
import review_layers

VIEWS=((0,30,1920,1020),(200,30,1720,1020))
STAGES={'scene','cpu_interval','later'}


def check_counts(data,rows,route):
    if not route['pid'] or not route['thread'] or route['pause']!=pause.report(
            data,rows,route['pid'],route['thread']):
        raise ValueError('Different pause stream or producer')
    return pause.decode(data,rows)


def differences(before,active,after):
    """Only report signatures more common in every positive than either flank."""
    if any(item['overflow'] for group in (before,active,after) for item in group):
        return None
    minimum=Counter(active[0]['draws'])
    maximum=Counter()
    for row in active[1:]:
        minimum &= Counter(row['draws'])
    for row in before+after:
        maximum |= Counter(row['draws'])
    return [dict(count=n,state=state,minimum_extra=extra)
            for (n,state),extra in sorted((minimum-maximum).items())]


def assess(items,poses,first,hz):
    if not poses or hz<=0 or first<=0:
        raise ValueError('Missing mission alignment')
    report=dict(can_replace=False,write_intent_known=False,
                scope='Stage candidates only. Signal strength cannot identify a glyph, owner or write intent.')
    selected=[(item,item['ordinal']-first) for item in items if first<=item['ordinal']<first+len(poses)]
    report['combat_samples']=len(selected)
    report['other_viewport']=sum(tuple(poses[i]['camera'][2][:4]) not in VIEWS for _,i in selected)
    for k,name in enumerate(pause.POSITIONS):
        # Split time before grouping votes. A skipped sample must not silently
        # join two runs and a viewport transition may pass between observations.
        groups=[]
        counts=Counter()
        for item,i in selected:
            pose=poses[i]
            if tuple(pose['camera'][2][:4])!=VIEWS[k]:
                continue
            vote=item['state']
            if vote=='ready':
                vote=item['positions'][k] if item['positions'][1-k]=='no_signal' else 'other_anchor'
            counts[vote]+=1
            if (groups and groups[-1][0]==vote and i-groups[-1][2]==pause.STRIDE
                    and 0<pose['offered']-poses[groups[-1][2]]['offered']<=.5*hz
                    and all(tuple(p['camera'][2][:4])==VIEWS[k]
                            for p in poses[groups[-1][2]+1:i])):
                groups[-1][2]=i
                groups[-1][3].append(item)
            else:
                groups.append([vote,i,i,[item]])
        runs=[]
        bracketed=[]
        for j,(vote,start,end,samples) in enumerate(groups):
            if vote not in STAGES:
                continue
            elapsed=lambda i:round((poses[i]['offered']-poses[0]['offered'])/hz,3)
            event=dict(stage=vote,first_frame=poses[start]['frame'],last_frame=poses[end]['frame'],
                       first_s=elapsed(start),last_s=elapsed(end),samples=len(samples),
                       min_votes=[min(it['scores'][5*k+a] for it in samples) for a in range(5)],
                       max_votes=[max(it['scores'][5*k+a] for it in samples) for a in range(5)])
            runs.append(event)
            if not 0<j<len(groups)-1:
                continue
            a,b,c=groups[j-1:j+2]
            if (a[0]!='no_signal' or c[0]!='no_signal' or
                    start-a[2]!=pause.STRIDE or c[1]-end!=pause.STRIDE):
                continue
            # Require at least half a second of measured play on each side.
            # Use the nearest such flank, so a pan earlier in play is harmless.
            def duration(group):
                return (poses[group[2]]['offered']-poses[group[1]]['offered'])/hz
            if any(len(g[3])<4 or duration(g)<.5 for g in (a,b,c)):
                continue
            def flank(g,backward):
                seq=g[3][::-1] if backward else g[3]
                ref=poses[seq[0]['ordinal']-first]['offered']
                for n,row in enumerate(seq,1):
                    if n>=4 and abs(poses[row['ordinal']-first]['offered']-ref)>=.5*hz:
                        return seq[:n]
                raise ValueError('Invalid sample clock')
            left,right=flank(a,True),flank(c,False)
            lo,hi=left[-1]['ordinal']-first,right[-1]['ordinal']-first
            if any(poses[t]['camera']!=poses[start]['camera'] or
                   not 0<poses[t]['offered']-poses[t-1]['offered']<=.5*hz
                   for t in range(lo+1,hi+1)) or poses[lo]['camera']!=poses[start]['camera']:
                continue
            if (poses[start]['offered']-poses[a[2]]['offered']>.5*hz or
                    poses[c[1]]['offered']-poses[end]['offered']>.5*hz):
                continue
            bracketed.append(dict(event,extra_draws=differences(left,samples,right)))
        report[name]=dict(states=dict(counts),candidates=len(runs),
                          longest=sorted(runs,key=lambda x:-x['samples'])[:6],bracketed=bracketed)
    return report


def review(folder):
    original=review_layers.review(folder,probe_id='PAIRED-PAUSE-001',trial_label='B-pause')
    route=json.loads((folder/'layer-route.json').read_bytes())
    raw=(folder/'layer-route.bin').read_bytes()
    data=(folder/'pause-counts.bin').read_bytes()
    poses=list(review_layers.read_poses(folder/'zoom-poses.bin'))
    for name,payload in [('layer-route.bin',raw),('zoom-poses.bin',(folder/'zoom-poses.bin').read_bytes())]:
        if hashlib.sha256(payload).hexdigest()!=original['hashes'][name]:
            raise ValueError('Underlying session changed')
    rows=[layers.Packet(*r) for r in layers.ROW.iter_unpack(raw)]
    items=check_counts(data,rows,route)
    original['hashes']['pause-counts.bin']=route['pause']['sha256']
    original['foreground']=assess(items,poses,original['first_ordinal'],route['hz'])
    return original


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    print(json.dumps(review(parser.parse_args().folder),indent=2))

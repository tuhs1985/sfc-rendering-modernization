"""Check offline receipts and replay the frozen FCA on a separate analysis mesh."""
import argparse
import json
from pathlib import Path

import numpy as np
import damage_benchmark as b
import damage_contacts as c
import damage_spacing as s

FROZEN = {
    'fca':'c70abeca417813fc771c37bb96a5978f0cb6467bb43cdda984977d960749e4d5',
    'xss':'dbb643925c4a718365552f55cbe0ac06615c8bc19442dee0554935b2fabb9e96',
}


def load(name):
    data = json.loads((b.OUT/(name+'.json')).read_bytes())
    if data['pins']!=b.PINS or data['reader']!=b.rc.READER_SHA or name!=data['mode']+'-'+data['case']:
        raise ValueError('Stale receipt '+name)
    return data


def verify():
    worst = dict(resolution=0.,directions=0.,rotations=0.,remesh=0.,target=0.,training=0.)
    for key in b.CASES:
        data = load('ordinary-'+key) if key not in ('lpft','gft') else None
        if key=='panel':
            if data['controls']['hidden'] or data['controls']['gap_crossings']:
                raise ValueError('Control failure')
            if np.ptp([r['metric'] for r in data['panels']],axis=0).max()>.01:
                raise ValueError('Panel instability')
            continue
        if data:
            load('spacing-'+key)
            values = np.asarray([v['percent'] for v in data['views']])
            for k,u,v in [('resolution',0,1),('directions',1,2),('rotations',2,3),('rotations',2,4)]:
                worst[k] = max(worst[k],float(abs(values[u]-values[v]).max()))
        if '-' in key:
            continue
        policy = load('policy-'+key)
        if key in FROZEN:
            digest = b.rc.w.digest(json.dumps(policy['placements'],sort_keys=True).encode())
            if FROZEN[key]!=digest:
                raise ValueError('Changed frozen placements '+key)
        if key in ('rft','lpft','gft'):
            policy = load('scaled-'+key)
        values = np.asarray([v['percent'] for v in policy['tests']])
        train = min(policy['rows'],key=lambda r:r['error'])['training']
        worst['training'] = max(worst['training'],float(abs(values[:2]-train).max()))
        worst['remesh'] = max(worst['remesh'],float(abs(values[0]-values[2]).max()))
        worst['target'] = max(worst['target'],float(abs(values[:2]-policy['targets']).max()))
    if max(worst.values())>1 or worst['remesh']>.01:
        raise ValueError(worst)
    return worst


def replay(args):
    m = b.inputs(args,'fca')
    a = load('policy-fca')
    marks,_ = s.candidate_pool(m,b.xyz_m(m),b.Surface(m.positions,m.triangles,b.rc.w.METRES_PER_UNIT),192)
    chosen = [marks[i] for i in min(a['rows'],key=lambda row:row['error'])['chosen']]
    if a['placements']!=[dict(face=m['seed'],anchor=m['anchor'].tolist(),region=m['region']) for m in chosen]:
        raise ValueError('Replay mismatch')
    result = c.split_trial(m,chosen,b.TILE)
    for method,trial in [('base',a['contacts']),('split',result)]:
        hits = [i for i,r in enumerate(trial['marks']) if r['pairs']]
        passed = [i for i in hits if trial['marks'][i]['variants'].get('expanded',{}).get('accept')]
        print(method,len(hits),'affected, passing',passed)
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    for key in ('game','reader','profile'):
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    worst = verify()
    print(worst)
    result = replay(args)
    (b.OUT/'validation.json').write_text(json.dumps(dict(worst=worst,split=result,frozen=FROZEN),
                                                     indent=2,allow_nan=False),encoding='utf8')

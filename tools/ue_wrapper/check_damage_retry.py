"""Offline retry receipts only. No launcher, profiles or prepared layouts are written."""
import numpy as np
import argparse
import json
from pathlib import Path
from time import perf_counter

import check_damage_exterior as ce
import damage_retry as dr
import damage_benchmark as b


def run(args,name):
    start = perf_counter()
    if name=='fca':
        mesh,pool,_ = ce.replay(args)
        skin = ce.e.skin(mesh,96)
        indices = [18,31,9,20,21,29]
    else:
        b.inputs(args,'fca')
        key = f'assets/models/{name}/{name}.mod'
        mesh,_,digest,_ = b.rc.geometry(args.game,key,b.rc.module)
        if digest!=json.loads((b.rc.OUT/'census.json').read_bytes())['models'][key]['sha256']:
            raise ValueError('Census input changed')
        skin = ce.e.skin(mesh,24)
        pool,_ = ce.spacing.candidate_pool(mesh,b.xyz_m(mesh),
            b.Surface(mesh.positions,mesh.triangles,b.rc.w.METRES_PER_UNIT),limit=48)
        touching = {skin.parent[f] for pair in skin.joins for f in pair}
        exposed = set(skin.parent)
        indices = [i for i,m in enumerate(pool) if exposed.intersection(m['uv'])]
        indices.sort(key=lambda i:not touching.intersection(pool[i]['uv']))
        indices = indices[:6]
    samples = dr.Samples(skin)
    check = dr.Samples(skin,(24,420,37))
    atlas = ce.artwork(args.game)
    rows = {}
    for i in indices:
        mark = pool[i]
        try:
            row,u,v = dr.retry(samples,mark,b.TILE,bounded=name=='fca' and i in (20,21))
        except ValueError as err:
            if str(err) not in ('Offline dense fit limit','Collapsed contact'):
                raise
            rows[i] = dict(error=str(err))
            continue
        for k,uv in [('before',u),('after',v)]:
            row[k]['check'] = check.measure(uv,mark['region'],b.TILE)
        row['seam'] = ce.seams(skin,v,mark['region'],atlas)
        rows[i] = row
        print(name,i,row['attempts'],row['changed'],
              *[round(row[k]['check']['bad'],5) for k in ('before','after')],
              round(row['seam'],5),flush=True)
    if name!='fca' and rows:
        # Distort only the initial fit, keeping input scale and original placement for retries.
        idx = next(k for k,r in rows.items() if 'before' in r)
        mark = pool[idx]
        center = (np.array(b.rc.q.SCARS[mark['region']][:2])+.5)/256
        stats,uv = ce.e.assess(skin,mark,b.TILE)
        bent = {f:(t-center)*[2.2,1/2.2]+center for f,t in uv.items()}
        result,_,fixed = dr.retry(samples,mark,b.TILE,initial=(stats,bent))
        rows['synthetic'] = dict(index=idx,attempts=result['attempts'],changed=result['changed'],
            initial=check.measure(bent,mark['region'],b.TILE),
            final=check.measure(fixed,mark['region'],b.TILE))
        print(name,rows['synthetic'],flush=True)
    out = dict(name=name,rows=rows,seconds=perf_counter()-start)
    (b.OUT/f'retry-{name}.json').write_text(json.dumps(out,indent=2,default=lambda v:v.item()))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    for field in ['reader','profile','game']:
        parser.add_argument('--'+field,type=Path,required=True)
    parser.add_argument('--cases',nargs='+',choices=['fca','fbch','fcv','rln'],
                        default=['fca','fbch','fcv','rln'])
    args = parser.parse_args()
    for name in args.cases:
        run(args,name)

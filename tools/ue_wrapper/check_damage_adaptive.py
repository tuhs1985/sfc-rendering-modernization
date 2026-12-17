"""Compare both adaptive steps with retained whole-hull evidence. No layout publication."""
import argparse
import json
from time import perf_counter
from pathlib import Path

import numpy as np
import check_damage_roster_pack as roster
import damage_adaptive as adaptive

b,bench = roster.b,roster.bench


def run(args,name,census):
    baseline = json.loads((b.OUT/f'pack-test-{name}.json').read_bytes())
    key = f'assets/models/{name}/{name}.mod'
    start = perf_counter()
    mesh,_,digest,_ = b.rc.geometry(args.game,key,b.rc.module)
    if digest!=census['models'][key]['sha256'] or digest!=baseline['digest']:
        raise ValueError('Census mismatch')
    factor = adaptive.ceiling(np.ptp(b.xyz_m(mesh),axis=(0,1)).max())
    tile = b.TILE*factor
    marks,pool = roster.initial(mesh,factor)
    skin = bench.ce.e.skin(mesh,96)
    samples = bench.pack.retry.Samples(skin,(24,280,0))
    visible = set(skin.parent)
    marks = [m for m in marks if visible.intersection(m['uv'])]
    pool = [m for m in pool if visible.intersection(m['uv'])]
    report,_,updated,added = bench.pack.repack(samples,marks,set(),pool,tile)
    base = updated+added
    cap_s = perf_counter()-start
    reference = tile if name in roster.PF else b.TILE
    final,local = adaptive.local(mesh,samples,base,report,tile,reference/8,roster.normal_distances)
    prep = perf_counter()-start
    atlas = bench.ce.artwork(args.game)
    seams = [bench.ce.seams(skin,m['uv'],m['region'],atlas) for m in final]
    checks = [bench.validate(skin,base,base,[],v) for v in b.VIEWS[-2:]]
    result = checks if final is base else [bench.validate(skin,final,final,[],v) for v in b.VIEWS[-2:]]
    region = roster.probe(skin,base,reference)
    after = region if final is base else roster.probe(skin,final,reference)
    out = dict(name=name,scale=factor,sha=digest,cap_s=cap_s,prep=prep,local=local,
               seconds=perf_counter()-start,cap_count=len(base),count=len(final),seams=seams,
               report=report,cap=checks,adaptive=result,region=region,after=after)
    (b.OUT/f'adaptive-{name}.json').write_text(json.dumps(out,indent=2,allow_nan=False,
        default=lambda a:a.tolist()))
    print(name,round(prep,2),local.get('added'),local.get('rejected'),
          region['thin']['heavy'],after['thin']['heavy'],flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    for field in ['game','reader','profile']:
        parser.add_argument('--'+field,type=Path,required=True)
    cases = roster.PF+roster.SHIPS
    parser.add_argument('--cases',nargs='+',choices=cases,default=cases)
    args = parser.parse_args()
    census = json.loads((b.rc.OUT/'census.json').read_bytes())
    b.inputs(args,'fca')
    for case in args.cases:
        run(args,case,census)

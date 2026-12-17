"""Reproduce whole-layout recovery without publishing a layout."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import check_damage_exterior as ce
import damage_repack as pack
import damage_benchmark as b


def validate(skin,old,updated,added,view):
    n = len(old)
    totals = np.zeros((3,9))
    gross = np.zeros_like(totals)
    size = 0
    for ids,bary in b.samples(skin.xyz,view):
        size += len(ids)
        layers = list(ce.spacing.layers_for_view(ids,bary,old+updated+added))
        for i,group in enumerate([layers[:n],layers[n:2*n],layers[n:]]):
            totals[i] += pack.coverage(group,len(ids))*len(ids)
            for _,alpha in group:
                gross[i] += alpha.sum(0,dtype=float)*100
    delta = (totals[2]-totals[0])/size
    return dict(view=view,before=totals[0]/size,retry=totals[1]/size,final=totals[2]/size,
                delta=delta,overlap=(gross-totals)/size,within=bool(max(abs(delta))<=1.))


def run(args):
    start = perf_counter()
    mesh,marks,_ = ce.replay(args)
    skin = ce.e.skin(mesh,96)
    pool,_ = ce.spacing.candidate_pool(mesh,b.xyz_m(mesh),
        b.Surface(mesh.positions,mesh.triangles,b.rc.w.METRES_PER_UNIT),192)
    candidates = [m for m in pool if all(np.linalg.norm(m['point']-a['point'])>=15 for a in marks)]
    print('original',len(marks),'pool',len(candidates),flush=True)
    samples = pack.retry.Samples(skin,(24,280,0))
    report,old,updated,added = pack.repack(samples,marks,{20,21},candidates,b.TILE)
    print('retries',[x for x in report['changes'] if x['attempts']],flush=True)
    print('added',report['placements'],flush=True)
    atlas = ce.artwork(args.game)
    report['seams'] = [ce.seams(skin,m['uv'],m['region'],atlas) for m in updated+added]
    report['checks'] = []
    for view in b.VIEWS[-2:]:
        row = validate(skin,old,updated,added,view)
        report['checks'].append(row)
        print(view,*[np.round(row[k],3) for k in ('before','retry','final')],flush=True)
    report['pass'] = bool(all(row['within'] for row in report['checks']) and
        max(report['seams'])<=.08 and
        [r['i'] for r in report['changes'] if r['changed']]==[18,31] and
        not any(r['residual'] for r in report['changes']))
    report.update(seconds=perf_counter()-start,peak_mib=b.rc.peak_mb())
    (b.OUT/'repack-fca.json').write_text(json.dumps(report,indent=2,allow_nan=False,
        default=lambda a:a.tolist()))
    if not report['pass']:
        raise ValueError('FCA regression outside offline recovery criteria')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    for field in ['game','reader','profile']:
        parser.add_argument('--'+field,type=Path,required=True)
    run(parser.parse_args())

"""Offline whole-layout transfer trial. Never publishes game data."""
import argparse
import json
from pathlib import Path
from time import perf_counter,process_time
import traceback

import numpy as np
import check_damage_repack as bench
import damage_policy as policy
import damage_benchmark as b

PF = ('lpft','rft','gft')
SHIPS = ('lca','lcl','ldd','lff','ldn','lfa','zca','zcl','zdd','zff','zdn','zcv','zfa',
         'hca','rln','fbch','fcv')


from layout_candidates import initial, normal_distances


def probe(skin,marks,tile):
    # Separate view set. Uniform subsampling across depth-tested pixels.
    ids,bary = zip(*b.samples(skin.xyz,(16,240,71)))
    ids = np.concatenate(ids)
    selection = np.random.default_rng(113).choice(len(ids),min(len(ids),8192),replace=False)
    ids,weights = ids[selection],np.concatenate(bary)[selection]
    points = np.einsum('ij,ijk->ik',weights,skin.xyz[ids])
    d = normal_distances(skin.xyz,ids,points)
    layers = list(policy.s.layers_for_view(ids,weights,marks))
    alpha = policy.s.composite(layers,range(len(marks)),len(ids))
    result = {}
    for key,mask in [('thin',d<=tile/8),('thick',(d>tile/8)&np.isfinite(d)),('open',~np.isfinite(d))]:
        result[key] = dict(count=int(mask.sum()),heavy=float(100*alpha[mask,2].mean()) if mask.any() else None)
    return result


def trial(args,name,scale,census,out):
    key = f'assets/models/{name}/{name}.mod'
    mesh,_,digest,_ = b.rc.geometry(args.game,key,b.rc.module)
    if digest!=census['models'][key]['sha256']:
        raise ValueError('Census mismatch')
    span = np.ptp(b.xyz_m(mesh),axis=(0,1)).max()
    factor = span/305 if scale else 1.
    tile = b.TILE*factor
    out.update(span=span,scale=factor,digest=digest)
    marks,pool = initial(mesh,factor)
    out.update(initial=len(marks),pool=len(pool))
    if not marks:
        out.update(status='no placements')
        return
    skin = bench.ce.e.skin(mesh,96)
    samples = bench.pack.retry.Samples(skin,(24,280,0))
    visible = set(skin.parent)
    marks = [m for m in marks if visible.intersection(m['uv'])]
    pool = [m for m in pool if visible.intersection(m['uv'])]
    out.update(exposed=len(marks))
    report,old,updated,added = bench.pack.repack(samples,marks,set(),pool,tile)
    out.update(report=report,placed=len(updated)+len(added),prep_s=perf_counter()-out['start'])
    atlas = bench.ce.artwork(args.game)
    out['seams'] = [bench.ce.seams(skin,m['uv'],m['region'],atlas) for m in updated+added]
    out['checks'] = [bench.validate(skin,old,updated,added,v) for v in b.VIEWS[-2:]]
    out.update(status='measured')
    if args.thickness:
        out['probe'] = probe(skin,updated+added,b.TILE if name not in PF else tile)


def main(args):
    census = json.loads((b.rc.OUT/'census.json').read_bytes())
    b.inputs(args,'fca')
    for case in args.cases:
        name = case.split('-')[0]
        out = dict(start=perf_counter(),case=case)
        cpu = process_time()
        try:
            trial(args,name,case.endswith('-scaled'),census,out)
        except Exception:
            out.update(status='error',error=traceback.format_exc())
            print(out['error'][-350:],flush=True)
        out.update(seconds=perf_counter()-out.pop('start'),cpu_s=process_time()-cpu)
        (b.OUT/('pack-'+('probe' if args.thickness else 'test')+f'-{case}.json')).write_text(json.dumps(out,indent=2,allow_nan=False,
            default=lambda a:a.tolist()))
        print(case,out['status'],round(out['seconds'],2),out.get('placed'),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    for field in ['game','reader','profile']:
        parser.add_argument('--'+field,type=Path,required=True)
    cases = PF+tuple(n+'-scaled' for n in PF+('ldd','lff','lcl','zdd'))+SHIPS
    parser.add_argument('--cases',nargs='+',choices=cases,default=cases)
    parser.add_argument('--thickness',action='store_true')
    main(parser.parse_args())

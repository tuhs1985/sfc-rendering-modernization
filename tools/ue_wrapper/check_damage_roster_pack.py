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


def initial(mesh,factor,layout=0,*,tile=None,density=2.):
    """Use the pilot pool and spacing sweep from damage_policy, before contact fitting."""
    tile = b.TILE*factor if tile is None else tile
    xyz = b.xyz_m(mesh)
    surface = b.Surface(mesh.positions,mesh.triangles,b.rc.w.METRES_PER_UNIT)
    targets = b.rc.masks.sum((0,1))*16.45/b.rc.masks[...,2].sum()
    targets[:3] = [3.92,7.8,16.45]
    targets *= density/2.
    def pool(n):
        return policy.s.candidate_pool(mesh,xyz,surface,n,tile,layout)[0]
    pilot = pool(128)
    if not pilot:
        return [],[]
    layers,lengths = policy.batch(xyz,b.VIEWS[0],pilot)
    gain = np.mean([a.sum(0,dtype=float) for _,a in layers],0)*100/sum(lengths)
    estimates = [policy.s.budget(targets[i:i+3],gain[i:i+3]) for i in range(0,9,3)]
    marks = pool(min(20000,max(192,3*max(x or 0 for x in estimates))))
    layers,lengths = policy.batch(xyz,b.VIEWS[0],marks)
    rows = []
    for nominal in (38,30,24,21,18,15):
        order = list(policy.dart_order(marks,nominal*factor))
        chosen,training = policy.choose(layers,order,sum(lengths),targets)
        rows.append((float(abs(training-targets).max()),chosen))
        if rows[-1][0]<=.75:
            break
    base = [marks[i] for i in min(rows,key=lambda x:x[0])[1]]
    rest = [m for m in marks if all(np.linalg.norm(m['point']-a['point'])>=15*factor for a in base)]
    return base,rest


def normal_distances(tri,faces,points):
    """Nearest nonzero intersection in either normal direction. Open rays stay infinite."""
    ab,ac = tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]
    normals = np.cross(ab,ac)
    normals /= np.maximum(1e-12,np.linalg.norm(normals,axis=1,keepdims=True))
    dual = np.linalg.pinv(np.stack([ab,ac],axis=-1))
    result = np.full(len(points),np.inf)
    for start in range(0,len(points),128):
        sl = slice(start,start+128)
        directions = normals[faces[sl]]
        difference = points[sl,None,:]-tri[None,:,0]
        den = directions@normals.T
        distance = np.divide(-np.einsum('ijk,jk->ij',difference,normals),den,
                             where=abs(den)>1e-9,out=np.zeros_like(den))
        local = difference+directions[:,None]*distance[...,None]
        a,beta = np.einsum('ijk,jlk->lij',local,dual)
        hit = (a>=-1e-8)&(beta>=-1e-8)&(a+beta<=1+1e-8)&(abs(distance)>1e-5)
        result[sl] = np.where(hit,abs(distance),np.inf).min(1)
    return result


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

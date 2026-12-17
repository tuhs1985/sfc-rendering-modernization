"""Offline only. Rebuild and qualify rotations without modifying prepared layouts."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import check_damage_adaptive as c
import damage_rotation as dr

b,bench = c.b,c.bench


def build(args,name,index):
    mesh,_,digest,_ = b.rc.geometry(args.game,f'assets/models/{name}/{name}.mod',b.rc.module)
    factor = c.adaptive.ceiling(np.ptp(b.xyz_m(mesh),axis=(0,1)).max())
    tile = factor*b.TILE
    skin = bench.ce.e.skin(mesh,96)
    samples = bench.pack.retry.Samples(skin,(24,280,0))
    if name=='fca' and not index:
        mesh,marks,_ = bench.ce.replay(args)
        pool,_ = c.roster.policy.s.candidate_pool(mesh,b.xyz_m(mesh),
            b.Surface(mesh.positions,mesh.triangles,b.rc.w.METRES_PER_UNIT),192)
        pool = [m for m in pool if all(np.linalg.norm(m['point']-a['point'])>=15 for a in marks)]
        bounded = {20,21}  # Frozen FCA control only
        tile = b.TILE
    else:
        marks,pool = c.roster.initial(mesh,factor,index)
        visible = set(skin.parent)
        marks,pool = ([m for m in seq if visible.intersection(m['uv'])] for seq in (marks,pool))
        bounded = set()
    r,_,u,a = bench.pack.repack(samples,marks,bounded,pool,tile)
    threshold = (tile if name in c.roster.PF else b.TILE)/8
    old,_ = c.adaptive.local(mesh,samples,u+a,r,tile,threshold,c.roster.normal_distances,index)
    if not old:
        raise ValueError('No fitted marks')
    start = perf_counter()
    new = dr.diversify(samples,old,tile,index)
    elapsed = perf_counter()-start
    def repeat(group):
        axes = dr.signatures(skin,group)
        return sum(dr.penalty(*a,axes[:i],tile*1.5) for i,a in enumerate(axes))
    for before,after in zip(old,new,strict=True):
        for face,t in before['uv'].items():
            v = after['uv'][face]
            np.testing.assert_allclose(np.linalg.norm(t-np.roll(t,1,0),axis=1),
                np.linalg.norm(v-np.roll(v,1,0),axis=1),atol=1e-10)
    checks = [bench.validate(skin,old,new,[],v) for v in b.VIEWS[-2:]]
    scores = [repeat(old),repeat(new)]
    report = dict(model=name,digest=digest,layout=index,seconds=elapsed,repeat=scores,
                  checks=checks,angles=[m.get('turn_deg',0.) for m in new],
                  points=[m['point'] for m in new])
    passed = scores[1]<=scores[0] and all(v['within'] for v in checks)
    report['accepted'] = bool(passed)
    return report,skin,old,new if passed else old


def preview_card(skin,marks,pack,index):
    """Count support on actual visible hull samples. No change to layout scoring."""
    from damage_cards import bind
    bound = bind(marks,pack,index,dr.pivot,lambda uv:dr.physical_tile(skin,uv))
    samples = dr.pack.retry.Samples(skin,(12,280,0))
    counts = {key:[0,0,0] for key in pack}
    for patch in bound:
        for f in patch.local:
            for tier in range(3):
                alpha = patch.sample(f,samples.by_face[f],tier)[:,3]
                counts[patch.key][tier] += int(np.count_nonzero(alpha))
    return counts


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    for field in ['game','reader','profile']:
        parser.add_argument('--'+field,type=Path,required=True)
    parser.add_argument('--cases',nargs='+',default=['fca','lca','zcl','zcv'],choices=('fca',)+c.roster.SHIPS+c.roster.PF)
    parser.add_argument('--layouts',nargs='+',type=int,default=[0])
    parser.add_argument('--preview-card',type=Path)
    args = parser.parse_args()
    b.inputs(args,'fca')
    if args.preview_card:
        from damage_cards import read_pack
        values = json.loads(args.profile.read_bytes())['values']
        feather = [values[k]/100 for k in ('damage_feather_start_percent','damage_feather_percent')]
        pack = read_pack(args.preview_card,feather)
    for name in args.cases:
        for index in args.layouts:
            start = perf_counter()
            report,skin,_,marks = build(args,name,index)
            report['total_seconds'] = perf_counter()-start
            if args.preview_card:
                report['preview_samples'] = preview_card(skin,marks,pack,index)
            (b.OUT/f'rotation-{name}-{index}.json').write_text(json.dumps(report,allow_nan=False,
                default=lambda v:v.tolist()))
            print(name,index,report['accepted'],len(report['angles']),report['repeat'],
                  np.mean([v['final'] for v in report['checks']],0)[:3],flush=True)
            if not report['accepted']:
                raise RuntimeError('Rotation regression')

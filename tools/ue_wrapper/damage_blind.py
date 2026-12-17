"""Offline blind contact qualification. Worker reads no prior placement or census data."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))


def input_guard(files,code_roots):
    allowed = {f.resolve() for f in files}
    def audit(event,args):
        if event!='open' or isinstance(args[0],int):
            return
        name,mode,flags = args
        path = Path(os.fsdecode(name)).resolve()
        if ((flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)) or
                (mode and any(c in mode for c in 'wax+'))):
            raise PermissionError('Blind worker cannot write files')
        if path in allowed:
            return
        if path.suffix in ('.py','.pyc','.pyd') and any(path.is_relative_to(r) for r in code_roots):
            return
        raise PermissionError(f'Unexpected blind input {path}')
    return audit


def chain(labels,edges):
    """Largest number of distinct shells linked by one continuous painted patch."""
    neighbors = {i:set() for i in labels}
    for i,j in edges:
        neighbors[i].add(j)
        neighbors[j].add(i)
    unseen = set(labels)
    largest = 0
    while unseen:
        todo = [unseen.pop()]
        shells = set()
        while todo:
            f = todo.pop()
            shells.add(labels[f])
            extra = neighbors[f]&unseen
            unseen.difference_update(extra)
            todo.extend(extra)
        largest = max(largest,len(shells))
    return largest


def tier_chains(labels,links):
    return [chain(labels,[(f,j) for f,j,tiers in links if tier in tiers])
            for tier in range(9)]


def measure(skin,mark,atlas):
    import numpy as np
    import check_damage_exterior as ce
    uv,region = mark['uv'],mark['region']
    links = []
    crossings = []
    for f,t in uv.items():
        for j,a,d,cross in skin.graph[f]:
            if j<=f or j not in uv:
                continue
            left = ce.e.c.paint(a@t,region)
            right = ce.e.c.paint(d@uv[j],region)
            tiers = np.flatnonzero(np.minimum(left,right).max(axis=0)>.05).tolist()
            if tiers:
                links.append((f,j,tiers))
                if cross:
                    crossings.append((int(skin.parent[f]),int(skin.parent[j]),tiers))
    levels = tier_chains({f:skin.labels[f] for f in uv},links)
    raw = []
    return dict(crossings=crossings,chain=max(levels),levels=levels,seed=mark['seed'],
                region=region,point=mark['point'],turn=mark.get('turn_deg',0),
                seam=ce.seams(skin,uv,region,atlas,raw),raw_roughness_jump=max(raw,default=0.))


def worker(args):
    import numpy as np
    from time import process_time
    from io import BytesIO
    import damage_targets as dt
    cpu = process_time()
    import damage_identity as di
    import check_damage_adaptive as c
    import damage_rotation as dr
    from PIL import Image
    Image.init()
    b,bench = c.b,c.bench
    rc = b.rc
    textures = (args.game/'Assets/Textures').resolve()
    files = [textures/name for pair in rc.PAIRS for name in pair]
    sys.addaudithook(input_guard([args.source,args.profile,args.manifest,*files],
                     [HERE,HERE.parents[1]/'src',Path(sys.base_prefix)]))
    started = perf_counter()
    raw = args.source.read_bytes()
    geo = di.read(raw)[args.lod]
    mesh = rc.Mesh(list(geo.points),np.array([v[0] for v in geo.corners]).reshape(-1,3).tolist())
    profile = args.profile.read_bytes()
    rc.initialize_art(profile,args.manifest)
    atlas = bench.ce.artwork(args.game)
    scale = c.adaptive.ceiling(np.ptp(b.xyz_m(mesh),axis=(0,1)).max())
    tile = b.TILE*scale
    skin = bench.ce.e.skin(mesh,96)
    if args.challenge:
        from damage_challenge import challenge
        rows = challenge(mesh,skin,atlas,tile,local=True)
        return dict(source=di.identity(geo,rc.w.digest(raw),args.lod,rc.w.METRES_PER_UNIT),
                    faces=len(mesh.triangles),joins=len(skin.joins),marks=rows,
                    seconds=perf_counter()-started)
    samples = bench.pack.retry.Samples(skin,(24,280,0))
    if args.fixed:
        options = dict(rc.options)
        if args.defaults:
            options.update(tile=100.,density=1.,scar_scale=1.)
        old,new,stats = dt.pack_fixed(mesh,skin,samples,atlas,options,args.layout,args.pilot)
        if args.recover:
            new = dt.recover(mesh,skin,samples,atlas,new,stats,args.layout,110)
        generated = perf_counter()
        checks = [bench.validate(skin,old,new,[],v) for v in b.VIEWS[-2:]]
        # An experimental, uncompressed representation for comparing cache costs.
        buf = BytesIO()
        np.savez(buf,faces=np.asarray([f for m in new for f in m['uv']],np.int32),
                 uv=np.asarray([t for m in new for t in m['uv'].values()],np.float32),
                 offsets=np.cumsum([0]+[len(m['uv']) for m in new]),
                 regions=np.asarray([m['region'] for m in new],np.uint8),
                 parent=skin.parent,bary=skin.bary.astype(np.float32))
        material,points = dt.material_replay(atlas,json.loads(profile)['values'],new)
        rows = [measure(skin,m,material) for m in new]
        stats.update(raw_m2=float(b.areas(b.xyz_m(mesh)).sum()),
                     exterior_m2=float(b.areas(skin.xyz).sum()),sampled_centres=points,
                     max_seam=max((row['seam'] for row in rows),default=0.),
                     uncovered_edges=skin.open_edges)
        worst = np.max([abs(v['final']-stats['target']) for v in checks],axis=0)
        stats.update(worst_error=worst,shortfall=np.maximum(0,stats['target']-np.mean(
                     [v['final'] for v in checks],axis=0)))
        stats.update(coverage=np.mean([v['final'] for v in checks],axis=0),
                     accepted=bool(new) and stats['max_seam']<=.08 and all(dt.accept(stats['target'],v['final']) for v in checks),
                     progression=dt.sequence(np.asarray([v['final'] for v in checks])),
                     bytes=buf.tell(),peak_mb=rc.peak_mb(),cpu=process_time()-cpu,
                     prep=generated-started)
        return dict(source=di.identity(geo,rc.w.digest(raw),args.lod,rc.w.METRES_PER_UNIT),
                    profile=rc.w.digest(profile),art=rc.footprint.digest,layout=args.layout,
                    marks=rows,checks=checks,stats=stats,seconds=perf_counter()-started)
    marks,pool = c.roster.initial(mesh,scale,args.layout)
    visible = set(skin.parent)
    marks,pool = ([m for m in group if visible.intersection(m['uv'])] for group in (marks,pool))
    prepared = perf_counter()
    report,_,base,added = bench.pack.repack(samples,marks,set(),pool,tile)
    fitted = perf_counter()
    original,_ = c.adaptive.local(mesh,samples,base+added,report,tile,b.TILE/8,
                                 c.roster.normal_distances,args.layout)
    final = dr.diversify(samples,original,tile,args.layout)
    done = perf_counter()
    rows = [measure(skin,m,atlas) for m in final]
    checks = [bench.validate(skin,original,final,[],view) for view in b.VIEWS[-2:]]
    return dict(source=di.identity(geo,rc.w.digest(raw),args.lod,rc.w.METRES_PER_UNIT),
        profile=rc.w.digest(profile),art=rc.footprint.digest,layout=args.layout,
        faces=len(mesh.triangles),exposed=len(skin.parent),joins=len(skin.joins),
        cuts=skin.cuts,open_edges=skin.open_edges,marks=rows,checks=checks,
        fit_warnings=[r for r in report['changes'] if r['residual']],
        seconds=dict(initial=prepared-started,fit=fitted-prepared,adaptive_rotation=done-fitted,
                     checks=perf_counter()-done))


def main():
    parser = argparse.ArgumentParser()
    for key in ['game','source','profile']:
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--lod',type=int,default=0)
    parser.add_argument('--layout',type=int,default=0)
    parser.add_argument('--recover',action='store_true')
    parser.add_argument('--pilot',action='store_true')
    parser.add_argument('--fixed',action='store_true')
    parser.add_argument('--defaults',action='store_true')
    parser.add_argument('--challenge',action='store_true')
    parser.add_argument('--manifest',type=Path)
    args = parser.parse_args()
    if args.lod<0 or args.layout<0:
        parser.error('Invalid index')
    if (args.challenge and args.fixed) or ((args.defaults or args.pilot or args.recover) and not args.fixed):
        parser.error('Select a single test mode. Defaults require fixed mode.')
    if args.manifest:
        print(json.dumps(worker(args),default=lambda a:a.tolist(),allow_nan=False))
        return
    import damage_benchmark as b
    root = b.OUT/'blind'
    root.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=root) as work:
        art = b.rc.manifest(args.game,Path(work))
        result = subprocess.check_output([sys.executable,'-I','-B',str(Path(__file__).resolve()),
            '--game',str(args.game.resolve()),'--source',str(args.source.resolve()),
            '--profile',str(args.profile.resolve()),'--layout',str(args.layout),'--lod',str(args.lod),
            '--manifest',str(art)]+(['--challenge'] if args.challenge else [])+(['--fixed'] if args.fixed else [])+(['--defaults'] if args.defaults else [])+(['--pilot'] if args.pilot else [])+(['--recover'] if args.recover else []),cwd=work,timeout=300)
    data = json.loads(result)
    prefix = 'local' if args.challenge else 'tiers'
    if args.fixed:
        prefix = 'default' if args.defaults else 'fixed'
    if args.pilot:
        prefix = 'pilot-'+prefix
    if args.recover:
        prefix = 'recover-'+prefix
    if args.fixed:
        prefix = 'verified-'+prefix
    dest = root/f"{prefix}-{data['source']}-{args.layout}.json"
    dest.write_bytes(result)
    print(dest,len(data['marks']),data['seconds'])


if __name__=='__main__':
    main()

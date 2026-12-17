"""Offline-only metric damage benchmark. Never publishes game layouts."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import numpy as np
import roster_census as rc
from damage_surface import Surface

OUT = rc.OUT.parent/'damage-benchmark'
PINS = {
    'profile':'c8633f8ffab71be2d71f5b575ed54b6de3a9062e8a2d2a8e3bf846067f4fd9b0',
    'art':'ed707ed362ba1ebcb37ebcec284215f69168fa69ff73e2203e3fa4c8d2e37d82',
    'fca':'32812b75890b508c120e91de4275d6bf4d03046f4e3c4a31ec64563a05f0a109',
    'hca':'0811e0327d2cad5b35bd85e231fe08ce2f6ab80124869a2ed60cba9f397dfa4e',
    'rft':'0288fbb8faf3c655d2f6110b77cf46fbd1eca99a6311c9cffc7b658ceb013ac2',
    'lpft':'20b50134ef546ab888cf252da8cf324655581fadf30a1b2d5e9d81e28b5e946f',
    'gft':'cb4c038ab816e9e35a9f2a36c12fd4e110c9e90694ccbfb696a548750ad84db8',
    'xss':'c9f75d23f94930f6f139eee38b8260163d07cefbbccdb3226f93cad7f50586a9',
}
TILE = 78.125
CASES = ['panel','fca','hca','hca-1','rft','rft-1','xss','xss-1','xss-2','lpft','gft']
VIEWS = [(12,280,0), (12,420,0), (24,420,0), (24,420,37), (24,420,113)]


def check(key, actual):
    if actual != PINS[key]:
        raise ValueError(f'Changed {key} benchmark input')


def inputs(args, case):
    profile = args.profile.read_bytes()
    check('profile',rc.w.digest(profile))
    art = rc.manifest(args.game,OUT)
    root = Path(json.loads(art.read_bytes())['root']).resolve()
    if root != (args.game/'Assets/Textures').resolve():
        raise ValueError('Unexpected artwork directory')
    hashes = {name:rc.w.digest((root/name).read_bytes()) for pair in rc.PAIRS for name in pair}
    check('art',rc.w.digest(json.dumps(hashes,sort_keys=True).encode()))
    rc.initialize(args.reader,profile,art)
    if case != 'panel':
        key,_,depth = case.partition('-')
        mesh,_,sha,_ = rc.geometry(args.game,f'assets/models/{key}/{key}.mod',rc.module)
        check(key,sha)
        for _ in range(int(depth or 0)):
            mesh = refine(mesh)
        return mesh


def xyz_m(mesh):
    return np.asarray(mesh.positions)[mesh.triangles]*rc.w.METRES_PER_UNIT


def areas(xyz):
    return np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)/2


def refine(mesh):
    pts = list(mesh.positions)
    faces, mid = [], {}
    for i,j,k in mesh.triangles:
        for x,y in ((i,j),(j,k),(k,i)):
            if (x,y) not in mid:
                mid[x,y] = mid[y,x] = len(pts)
                pts.append(tuple((np.array(pts[x])+pts[y])*.5))
        a,b,c = mid[i,j],mid[j,k],mid[k,i]
        faces.extend([(i,a,c),(a,j,b),(c,b,k),(a,b,c)])
    return rc.Mesh(pts,faces)


def panel(n):
    s = 320/rc.w.METRES_PER_UNIT/n
    points = [(i*s,0,j*s) for j in range(n+1) for i in range(n+1)]
    faces = []
    for j in range(n):
        for i in range(n):
            k = j*(n+1)+i
            faces.extend([(k,k+1,k+n+2),(k,k+n+2,k+n+1)])
    return rc.Mesh(points,faces)


def panel_hits(n, size):
    u,v = [x.ravel() for x in np.meshgrid(*[(np.arange(size)+.5)*n/size]*2)]
    ix = (v.astype(int)*n+u.astype(int))*2
    x,y = u%1,v%1
    return ix+(x<y),np.stack((1-np.maximum(x,y),np.where(x<y,x,x-y),np.where(x<y,y-x,y)),axis=-1)


def controls():
    outer,inner = [rc.w.box((a,)*3,(1-a,)*3) for a in (0,.2)]
    xyz = np.concatenate([np.array(p)[f] for p,f in (outer,inner)])
    hits = np.concatenate([ids for ids,_ in rc.visible_samples(xyz,96,16)])
    _,points,faces = next(case for case in rc.w.controls() if case[0]=='gap')
    surface = Surface(points,faces,1)
    crossed = sum(j>=12 for i in range(12) for j in surface.unfold(i,3,set()))
    return dict(hidden=int(sum(hits>=12)),shell=int(sum(hits<12)),gap_crossings=crossed)


def summary(rows):
    # Resample entire directions, never pretend adjacent pixels are independent.
    rows = np.asarray(rows,float)
    draw = np.random.default_rng(17).integers(len(rows),size=(1000,len(rows)))
    sums = rows[draw].sum(1)
    interval = np.percentile(100*sums[:,1:]/sums[:,:1],[2.5,97.5],axis=0)
    return dict(percent=(100*rows[:,1:].sum(0)/rows[:,0].sum()).round(6).tolist(),
                interval=interval.round(6).tolist(), pixels=int(rows[:,0].sum()))


def samples(xyz, view):
    count,size,angle = view
    c,s = np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
    return rc.visible_samples(xyz@np.array([[c,-s,0],[s,c,0],[0,0,1]]),size,count)


def ordinary(mesh):
    start = perf_counter()
    layout = rc.build(mesh,**rc.options,footprint=rc.footprint)
    uv = np.asarray(layout.uv,dtype=np.float32).reshape(-1,3,2)
    region = np.asarray(layout.regions)[::3]
    def score(ids,bary):
        valid = region[ids]>=0
        coords = np.einsum('ij,ijk->ik',bary[valid],uv[ids[valid]])
        return [len(ids),*rc.q.sample(rc.masks,coords,region[ids[valid]]).sum(0)]
    return score,dict(marks=len(layout.placements),build_s=perf_counter()-start)


def panels():
    report = []
    for n in (1,2,4,8,16,32):
        mesh = panel(n)
        score,row = ordinary(mesh)
        ids,bary = panel_hits(n,800)
        row.update(faces=len(mesh.triangles),ordinary=summary([score(ids,bary)])['percent'])
        points = np.einsum('ij,ijk->ik',bary,xyz_m(mesh)[ids])[:,[0,2]]
        pitch = 320/6
        cells = (points/pitch).astype(int)
        stamps = cells[:,0]+6*cells[:,1]
        uv = (np.array(rc.q.SCARS[2][:2])+.5)/256+(points%pitch-pitch/2)/TILE
        pigment = rc.q.sample(rc.masks,uv,2)
        painted = pigment[:,2]>.5
        pairs = np.unique(ids[painted]*36+stamps[painted])
        row.update(metric=(100*pigment.mean(0)).round(6).tolist(),
                   max_marks_per_face=int(np.bincount(pairs//36).max()))
        report.append(row)
    if np.ptp([r['metric'] for r in report],axis=0).max()>0.01 or report[0]['max_marks_per_face']<2:
        raise ValueError('Metric panel regression')
    return report


def measure(mesh):
    score,stats = ordinary(mesh)
    xyz = xyz_m(mesh)
    rows = []
    for view in VIEWS:
        t = perf_counter()
        result = summary([score(*hit) for hit in samples(xyz,view)])
        rows.append(dict(view=view,seconds=perf_counter()-t,**result))
    return dict(faces=len(xyz),area_m2=areas(xyz).sum(),views=rows,**stats)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('game','profile','reader'):
        parser.add_argument('--'+key,required=True,type=Path)
    parser.add_argument('--case',choices=CASES)
    parser.add_argument('--mode',choices=['ordinary','spacing','policy','scaled'],default='ordinary')
    args = parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    if not args.case:
        for case in CASES:
            if args.mode=='scaled' and case not in ('rft','lpft','gft'):
                continue
            if case in ('lpft','gft') and args.mode not in ('policy','scaled'):
                continue
            if (args.mode!='ordinary' and case=='panel') or (args.mode=='policy' and '-' in case):
                continue
            subprocess.run([sys.executable,'-B',*sys.argv,'--case',case],check=True)
        return
    start = perf_counter()
    mesh = inputs(args,args.case)
    if args.mode in ('policy','scaled'):
        from damage_policy import run
        factor = 1.
        if args.mode=='scaled':
            factor = min(1.,np.ptp(xyz_m(mesh),axis=(0,1)).max()/305)
        data = run(mesh,factor)
        data.update(scale_trial=factor,tile_m=TILE*factor)
    elif args.mode=='spacing':
        from damage_spacing import compare
        data = compare(mesh)
    elif mesh is None:
        data = dict(controls=controls(),panels=panels())
        if data['controls']['hidden'] or data['controls']['gap_crossings']:
            raise ValueError('Visibility or gap regression')
    else:
        data = measure(mesh)
    data.update(pins=PINS,reader=rc.READER_SHA,case=args.case,mode=args.mode,
                peak_mib=rc.peak_mb(),seconds=perf_counter()-start)
    path = OUT/f'{args.mode}-{args.case}.json'
    path.write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf8')
    print(path.name,round(data['seconds'],2),data['peak_mib'],flush=True)


if __name__=='__main__':
    main()

"""Offline paired threshold replay on the same fitted charts, including rejected fits."""
import argparse
import json
from pathlib import Path
import numpy as np
import damage_challenge as dc
import damage_identity as di
import check_damage_exterior as ce
from damage_adaptive import ceiling

b = ce.b
OUT = b.OUT/'thresholds'
STEPS = [(.05,.08),(.10,.12),(.20,.20),(.30,.30),(.5,.5),(.70,.70),(.95,.95),(.99,.99),(1.,1.)]


def fits(row,edge,seam,minimum=.05):
    return (not row['folds'] and row['stretch']<=2 and row['boundary']<=edge
            and row['seam']<=seam and row['ink']>minimum)


def prepare(args):
    OUT.mkdir(parents=True,exist_ok=True)
    b.rc.initialize_art(args.profile.read_bytes(),b.rc.manifest(args.game,OUT))
    g = di.read(args.source.read_bytes())[0]
    mesh = b.rc.Mesh(list(g.points),np.array([v[0] for v in g.corners]).reshape(-1,3).tolist())
    skin = ce.e.skin(mesh,96)
    atlas = ce.artwork(args.game)
    tile = b.TILE*ceiling(np.ptp(b.xyz_m(mesh),axis=(0,1)).max())
    rows = []
    def collect(pair,k,i,j,line,r,uv,st,seam,levels):
        if not pair:
            return
        rows.append(dict(pair='-'.join(map(str,pair)),trial=k,faces=[i,j],line=line,
                         region=r,ids=list(uv),coords=list(uv.values()),folds=st['folds'],
                         stretch=st['stretch'],ink=min(levels),seam=seam,
                         boundary=max(st['frontier'],st['open_peak']),
                         open_edge=st['open_peak'],frontier=st['frontier']))
    cases = dc.challenge(mesh,skin,atlas,tile,True,collect)
    original = b.rc.build(mesh,**b.rc.options,footprint=b.rc.footprint)
    np.savez(OUT/'geometry.npz',xyz=skin.xyz,labels=skin.labels,
             uv=skin.bary@np.asarray(original.uv).reshape(-1,3,2)[skin.parent],
             regions=np.asarray(original.regions)[::3][skin.parent])
    def convert(obj):
        return np.asarray(obj).tolist()
    (OUT/'fits.json').write_text(json.dumps(rows,default=convert,allow_nan=False))
    for case in cases:
        if case['pair']:
            pair='-'.join(map(str,case['pair']))
            assert any(fits(row,*STEPS[0]) for row in rows if row['pair']==pair)!=case['ordinary']
    print(len(cases)-1,'contact groups')
    return rows


def report(rows):
    for a,s in STEPS:
        def count(edge,seam,minimum=.05):
            return len({m['pair'] for m in rows if fits(m,edge,seam,minimum)})
        print(a,s,count(a,s),count(a,.08),count(.05,s),count(a,s,.01))
    seen=set()
    for a,s in STEPS:
        for m in rows:
            if m['pair'] not in seen and fits(m,a,s):
                seen.add(m['pair'])
                print(a,m['pair'],m['trial'],*[round(m[k],4) for k in ['open_edge','frontier','seam','stretch']])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for key in ['game','profile','source']:
        parser.add_argument('--'+key,type=Path,required=True)
    report(prepare(parser.parse_args()))

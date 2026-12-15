import argparse,json,time
import library_atlas as la
from pathlib import Path
import numpy as np

from view_library_layout import prep,b,ce,view,paint
parser=argparse.ArgumentParser()
parser.add_argument('--game',type=Path,required=True)
parser.add_argument('--profile',type=Path,required=True)
parser.add_argument('--label',default='pilot')
parser.add_argument('--density',type=float,default=0.)
args=parser.parse_args()
game=args.game
profile=args.profile
if not args.label.replace('-','').replace('_','').isalnum():
    raise ValueError('Bad label')
directory=prep.lib.safe(prep.BASE/('v2-'+args.label))
with prep.tempfile.TemporaryDirectory(dir=directory) as tmp:
    b.rc.initialize_art(profile.read_bytes(),b.rc.manifest(game,tmp))
    original=ce.artwork(game)
for row in prep.lib.entries(directory,json.loads((directory/'candidate.json').read_bytes())):
    raw=prep.source(game,row['path'])
    g=prep.mod.read(raw)[row['lod']]
    key=prep.lib.layout_key(g,row['lod'],prep.METRES_PER_UNIT,row['family'],prep.artwork(game),
                            row['variant'],json.loads(profile.read_bytes()))
    if key!=row['key'] or prep.lib.digest(raw)!=row['source']:
        raise ValueError('Stale layout')
    family=row['family']
    atlas=original.copy()
    atlas[:,:,:3]=original[:,:,family*3:family*3+3]
    atlas[:,:,9:27]=original[:,:,9+family*18:27+family*18]
    layout=prep.lib.read_layout(directory,row['key'],row['layout'],len(g.polygons))
    xyz=np.array(g.points)[np.array([[g.corners[start+i][0] for i in range(3)] for _,start in g.polygons])]*prep.METRES_PER_UNIT
    center=(xyz.max((0,1))+xyz.min((0,1)))/2
    span=np.ptp(xyz,axis=(0,1)).max()
    start=time.perf_counter()
    density=args.density or min(16.,2./prep.lib.scar_factor(span,family))
    if family==1 and not args.density:
        density=la.fit_density(xyz,layout,density)
    print('samples per metre',density)
    tex,corners=la.build(xyz,layout,density,la.guarded_support(atlas[:,:,:3],b.rc.q.sample))
    if not args.density:
        import damage_lookup
        saved=damage_lookup.read(directory,row['layout'],len(xyz),row['atlas'])
        np.testing.assert_array_equal(saved[0],tex)
        np.testing.assert_array_equal(saved[1],corners)
        tex,corners=saved
    print(row['path'],tex.nbytes,round(time.perf_counter()-start,3))
    actual=np.zeros(3)
    error=np.zeros(3)
    full=np.zeros(3)
    stats=None if family==1 else np.zeros((len(layout['charts']),len(xyz),3))
    for i in range(12):
        y=1-(i+.5)/6;r=np.sqrt(1-y*y)
        camera=view(xyz,center,[r*np.cos(i*2.4),y,r*np.sin(i*2.4)],span*1.23,320)
        faces=camera[0][camera[0]>=0]
        uv,region=la.sample(tex,corners,faces,camera[1][camera[0]>=0])
        output=b.rc.q.sample(atlas[:,:,:3],uv,region)
        actual+=output.sum(0)
        for tier in range(3):
            if stats is None:
                ref=paint(xyz,layout,atlas,camera,tier,mask_only=True)
                error[tier]+=abs(output[:,tier]-ref).sum()
                full[tier]+=ref.sum()
                continue
            a=paint(xyz,layout,atlas,camera,tier,True)
            error[tier]+=abs(output[:,tier]-a.max(0)).sum()
            full[tier]+=np.max(a,axis=0).sum()
            for j,layer in enumerate(a):
                stats[j,:,tier]+=np.bincount(faces,weights=layer,minlength=len(xyz))
    if stats is None:
        print('atlas change %, relative L1 %',*(np.round(100*x/full,3) for x in [actual-full,error]))
        continue
    best=stats.sum(2).argmax(0)
    limited=stats[best,np.arange(len(xyz))].sum(0)
    print('face loss %, atlas change %, relative L1 %',*(np.round(100*x/full,3) for x in [full-limited,actual-full,error]))

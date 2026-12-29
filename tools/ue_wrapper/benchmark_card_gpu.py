"""Isolated 5P.3 probe. No selection, publication, profile writes or runtime imports of this tool."""
import argparse
import ctypes as ct
import json
import os
from pathlib import Path
import sys
from time import perf_counter as clock
from unittest.mock import patch

for var in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):
    os.environ[var]='1'
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import damage_selection as d
import card_placement as placement
import library_atlas as atlas
from damage_cards import Stamp
from damage_projection_alignment import Mesh
from damage_surface_preparation import SurfacePreparation

from damage_compute import Device


class Probe(Device):
    def alpha(self,stamp,xy):
        xy=np.ascontiguousarray(xy,np.float64)
        out=np.empty((len(xy),3))
        if not len(xy):
            return out
        return self.run('fit',len(xy),out,'samples',self.planes[id(stamp)],self.buffer('xy',xy),
                        self.buffer('samples',out,False),ct.c_double(256/stamp.width_m),
                        ct.c_double(256/stamp.height_m))

    def upload(self,pack):
        self.cells={k:i for i,k in enumerate(pack.stamps)}
        arrays=[np.asarray(s.alpha_planes,np.float64) for s in pack.stamps.values()]
        assert all(a.shape==(256,256,3) for a in arrays)
        self.planes={id(s):self.buffer(k,a) for (k,s),a in zip(pack.stamps.items(),arrays)}
        self.all=self.buffer('all',np.stack(arrays))

def bench(gpu,pack,profile,game,name):
    g=d.prep.mod.read(d.prep.source(game,f'assets/models/{name}/{name}.mod'))[0]
    indices=[[g.corners[start+i][0] for i in range(3)] for _,start in g.polygons]
    xyz=np.asarray(g.points)[indices]*d.prep.METRES_PER_UNIT
    normals=np.asarray([[g.corners[start+i][1] for i in range(3)] for _,start in g.polygons])
    scale=d.lib.scar_factor(np.ptp(xyz,axis=(0,1)).max(),0)*profile['values'].get('damage_surface_scar_scale',1)
    t=clock()
    skin=placement.exterior.skin(Mesh(list(g.points),indices),96)
    print(name,'skin',clock()-t,flush=True)
    whole={i for i,b in enumerate(skin.bary) if np.array_equal(b,np.eye(3))}
    allowed={(skin.parent[i],skin.parent[j]) for i in whole for j,_,_,_ in skin.graph.get(i,()) if j in whole}
    if gpu.full:
        return full_run(gpu,skin,xyz,normals,pack,profile,scale,name)
    def solve():
        return placement.solve(skin,pack.stamps,scale,profile['values'].get('damage_surface_density',1),
                               0,bool(pack.relief),lambda:None)
    def encode(charts):
        return json.dumps(charts,default=lambda a:a.tolist(),sort_keys=True)
    def timed(label,fn):
        gpu.cost.clear()
        t=clock()
        value=fn()
        print(name,label,round(clock()-t,5),dict(gpu.cost),flush=True)
        return value
    cpu=timed('fit_cpu',solve)
    with patch.object(Stamp,'alpha_at',lambda s,xy:gpu.alpha(s,xy)):
        accelerated=timed('fit_gpu',solve)
    same=encode(cpu)==encode(accelerated)
    print('charts',len(cpu),'equal',same,flush=True)
    def paint():
        layout=dict(faces=len(xyz),charts=cpu,allowed=allowed)
        return d.cards.rasterize(layout,xyz,pack,0,normals)
    ref,uv,ids=timed('raster_cpu',paint)
    def build(*args,**kw):
        return gpu.raster(pack,normals,*args,**kw)
    with patch.object(atlas,'build',build):
        tex,corners,keys=timed('raster_gpu',paint)
    delta=np.abs(ref.astype(int)-tex)
    print(name,'size',ref.shape,'diff',np.count_nonzero(delta,axis=(0,1)),
          'max',delta.max(axis=(0,1)),'corners',uv.tobytes()==corners.tobytes(),'ids',keys==ids,flush=True)
    return same and not delta.any() and uv.tobytes()==corners.tobytes() and keys==ids


def full_run(gpu,skin,xyz,normals,pack,profile,scale,name):
    def build(*args,**kw):
        return gpu.raster(pack,normals,*args,**kw)
    def measure(mode):
        charts=[]
        gpu.cost.clear()
        start=clock()
        tex,corners,ids,metrics=placement.prepare(skin,xyz,normals,pack,profile,
            dict(family=0,variant=0),scale,lambda:None,winning=charts)
        elapsed=clock()-start
        payload=d.lookup.encode('0'*64,tex,corners)
        result=(d.lib.digest(payload),json.dumps([charts,ids,metrics],default=lambda a:a.tolist()))
        print(name,mode,elapsed,dict(gpu.cost),result[0],flush=True)
        return result
    solve=placement.solve
    def solve_gpu(*args,**kw):
        with patch.object(Stamp,'alpha_at',lambda s,xy:gpu.alpha(s,xy)):
            return solve(*args,**kw)
    if gpu.raster_only:
        reference=measure('cpu')
        with patch.object(atlas,'build',build):
            accelerated=measure('raster_only')
    else:
        with patch.object(atlas,'build',build),patch.object(placement,'solve',solve_gpu):
            accelerated=measure('accelerated')
        reference=measure('cpu')
    print(name,'full parity',accelerated==reference,flush=True)
    return accelerated==reference


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('game','profile','pack'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('models',nargs='+',choices=['lpft','fca'])
    parser.add_argument('--hybrid',action='store_true')
    parser.add_argument('--full',action='store_true')
    parser.add_argument('--raster-only',action='store_true',help='Full CPU fit then accelerated raster, CPU reference first')
    args=parser.parse_args()
    profile=json.loads(args.profile.read_bytes())
    pack=d.cards.Pack(args.pack,SurfacePreparation(profile)._feather)
    t=clock()
    gpu=Probe()
    print(gpu.name)
    gpu.hybrid=args.hybrid
    gpu.raster_only=args.raster_only
    gpu.full=args.full or args.raster_only
    print('startup',clock()-t,flush=True)
    t=clock()
    gpu.upload(pack)
    print('resident sheets',clock()-t,dict(gpu.cost),flush=True)
    results=[bench(gpu,pack,profile,args.game,name) for name in args.models]
    if not all(results):
        raise SystemExit('Parity failure. Discard GPU result and retain CPU.')


if __name__=='__main__':
    main()

"""Compare the isolated UE readbacks against analytic stamp coordinates."""
import json
import numpy as np
from atlas_probe import ROOT, SIZE, b, c, grid


def raster(screen):
    ids=np.full((SIZE,SIZE),-1)
    weights=np.zeros((SIZE,SIZE,3))
    for i,t in enumerate(screen):
        x,y=np.maximum(0,np.floor(t.min(0)).astype(int))
        u,v=np.minimum(SIZE,np.ceil(t.max(0)).astype(int))
        if x>=u or y>=v or abs(np.linalg.det(t[1:]-t[0]))<1e-8:
            continue
        xy=(grid(u-x,v-y,x,y)-t[0])@np.linalg.inv(t[1:]-t[0])
        w=np.dstack([1-xy.sum(-1),xy])
        valid=w.min(-1)>=-1e-9
        ids[y:v,x:u][valid]=i
        weights[y:v,x:u][valid]=w[valid]
    return ids,weights


def direct(name,masks,material=False):
    if name.startswith('fca'):
        with np.load(ROOT/(name+'.npz')) as m:
            ids,w=raster(m['screen'])
            valid=ids>=0
            f=ids[valid]
            uv=np.einsum('ij,ijk->ik',w[valid],m['uv'][f])
            pos=np.einsum('ij,ijk->ik',w[valid],m['xyz'][f])
            ref=np.zeros((SIZE,SIZE,masks.shape[-1]))
            values=b.rc.q.sample(masks,uv,int(m['region']))
            taper=c.fade(pos,m['cuts'],m['tile']*c.WIDTH)[:,None]
            if material:
                values[:,::4]*=taper
            else:
                values*=taper
            ref[valid]=values
            seam=valid & ((ids!=np.roll(ids,1,0))|(ids!=np.roll(ids,1,1)))
            return ref,seam
    p=grid(SIZE,SIZE)*320/SIZE
    uv=(np.array(b.rc.q.SCARS[2][:2])+.5)/256+(p%(320/6)-320/12)/b.TILE
    ref=b.rc.q.sample(masks,uv,2)
    if name=='xss':
        ids,_=raster(np.load(ROOT/'xss.npy'))
        ref[ids<0]=0
    return ref,np.eye(SIZE,dtype=bool)


def check():
    report={}
    baseline={}
    for i,name in enumerate(json.loads((ROOT/'jobs.json').read_bytes())):
        def read(j):
            path=ROOT/f'{i}-{j}.bgra'
            if path.stat().st_mtime_ns < (ROOT/'input.bin').stat().st_mtime_ns:
                raise ValueError('Stale GPU readback')
            return np.fromfile(path,'u1').reshape(SIZE,SIZE,4)[:,:,2::-1]/255
        full,half=read(0),read(1)
        ref,seam=direct(name.removesuffix('-direct'),np.load(ROOT/'masks.npy'))
        err=abs(full-ref)
        family=name.endswith('-direct')
        baseline.setdefault(family,full)
        row=dict(coverage=100*full.mean((0,1)),expected=100*ref.mean((0,1)),
                 relative_l1=err.sum()/max(ref.sum(),1),edge_mae=err[seam].mean(),
                 gain_error=abs(full*.5-half).max(),retessellation=abs(full-baseline[family]).mean() if name.startswith('panel') else None)
        report[name]=row
        print(name,*(np.round(x,5) for x in row.values() if x is not None))
    (ROOT/'metrics.json').write_text(json.dumps(report,default=lambda v:v.tolist(),allow_nan=False,indent=2))
    for name,r in report.items():
        if not (r['coverage'][2]>.01 and r['relative_l1']<.12 and r['edge_mae']<.025 and
                r['gain_error']<=2/255 and (r['retessellation'] or 0)<.0001):
            raise ValueError(name+' outside diagnostic bounds')


if __name__=='__main__':
    check()

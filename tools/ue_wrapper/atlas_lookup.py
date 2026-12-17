"""Standalone GPU UV lookup probe with a CPU rasterized address buffer."""
import json
import struct
import sys
from pathlib import Path
import numpy as np
from atlas_probe import ROOT, SIZE, PAD, DENSITY, b, c, grid, charts
from check_atlas_probe import raster

NAMES=('panel1','panel4','panel32','xss','fca52','fca152','fca52-half','fca152-half','fca52-quarter','fca152-quarter')


def pack(chart):
    uvf=np.rint(np.clip(chart[:,:,:3],0,1)*65535).astype('<u2')
    # Preserve the original out-of-range rejection even for clamp samplers.
    outside=((chart[:,:,:2]<0)|(chart[:,:,:2]>1)).any(-1)
    uvf[outside,2]=0
    if chart[:,:,3].max()>65535:
        raise ValueError("Chart ID overflow")
    return np.dstack((uvf,chart[:,:,3].astype('<u2')))


def fixture(name):
    name,_,scale=name.partition('-')
    factor={'':1,'half':2,'quarter':4}[scale]
    if name.startswith('fca'):
        with np.load(ROOT/(name+'.npz')) as m:
            chart,corners=charts(m['xyz'],m['uv'],int(m['region']),m['cuts'],float(m['tile']),None,True,DENSITY/factor)
            if factor==1:
                np.testing.assert_allclose(corners,m['atlas'])
            ids,w=raster(m['screen'])
            addr=np.einsum('...i,...ij->...j',w,corners[ids])
    else:
        n=round(320*DENSITY)
        screen=np.load(ROOT/'xss.npy') if name=='xss' else b.xyz_m(b.panel(int(name[5:])))[:,:,[0,2]]*SIZE/320
        ids,w=raster(screen)
        points=np.einsum('...i,...ij->...j',w,screen[ids])*320/SIZE
        addr=(points*n/320+PAD)/(n+2*PAD)
        chart=np.zeros((n+2*PAD,n+2*PAD,4),'f')
        p=grid(n,n)*320/n
        inner=chart[PAD:-PAD,PAD:-PAD]
        inner[:,:,:2]=(np.array(b.rc.q.SCARS[2][:2])+.5)/256+(p%(320/6)-320/12)/b.TILE
        inner[:,:,2]=1
        cells=np.floor(p*6/320)
        inner[:,:,3]=3*(1+cells[:,:,0]+6*cells[:,:,1])
    addr[ids<0]=-1
    return addr,pack(chart)


def prepare(game,profile):
    b.check('profile',b.rc.w.digest(profile.read_bytes()))
    b.rc.initialize_art(profile.read_bytes(),c.OUT/'damage-source.json')
    hashes={n:b.rc.w.digest((game/'Assets/Textures'/n).read_bytes()) for pair in b.rc.PAIRS for n in pair}
    b.check('art',b.rc.w.digest(json.dumps(hashes,sort_keys=True).encode()))
    raw=c.ce.artwork(game)
    fields=[]
    for k in range(3):
        rgb=raw[:,:,9+k*6:12+k*6]
        glow=raw[:,:,12+k*6:15+k*6]
        fields.append(np.dstack([raw[:,:,k],rgb[:,:,0],glow[:,:,0],c.dt.roughness(rgb,json.loads(profile.read_bytes())['values'])]))
    art=np.stack(fields).astype('<f4')
    with (ROOT/'lookup.bin').open('wb') as f:
        f.write(struct.pack('<II',0x314b4c44,len(NAMES)))
        f.write(art.tobytes())
        for name in NAMES:
            addr,data=fixture(name)
            f.write(struct.pack('<II',data.shape[1],data.shape[0]))
            f.write(addr.astype('<f4').tobytes())
            f.write(data.tobytes())
            print(name,data.nbytes)


def check():
    from check_atlas_probe import direct
    source=ROOT/'lookup.bin'
    raw=np.fromfile(source,'<f4',offset=8,count=3*256*256*4).reshape(3,256,256,4)
    art=np.concatenate(raw,axis=2)
    report={}
    for i,name in enumerate(NAMES):
        path=ROOT/f'lookup-{i}.bin'
        if path.stat().st_mtime_ns<source.stat().st_mtime_ns:
            raise ValueError('Stale readback')
        out=np.fromfile(path,'<f4').reshape(6,SIZE,SIZE,4)
        np.testing.assert_array_equal(out[:5],out[4::-1])
        np.testing.assert_array_equal(out[5],out[2]*np.array([1.,1.,2.,.5]))
        if not np.all(out[2].max((0,1))>0):
            raise ValueError('Blank heavy channel')
        if not np.isfinite(out).all():
            raise ValueError('Non-finite pixel')
        if i==0:
            baseline=out
        if name.startswith('panel'):
            np.testing.assert_allclose(out,baseline,atol=1e-5)
        ref,seam=direct(name.split('-')[0],art,material=True)
        ref=ref.reshape(SIZE,SIZE,3,4).transpose(2,0,1,3)
        ref[:,:,:,1:]*=ref[:,:,:,:1]
        err=abs(out[:3]-ref)
        report[name]=dict(relative=err.sum((0,1,2))/np.maximum(1,ref.sum((0,1,2))),
                          edge=err[:,seam].mean(),coverage=100*out[:3,:,:,0].mean((1,2)))
        print(name,report[name])
    (ROOT/'lookup.json').write_text(json.dumps(report,default=lambda x:x.tolist(),indent=2))
    for name,row in report.items():
        if max(row['relative'])>.12 or row['edge']>.025 or not np.all(np.diff(row['coverage'])>0):
            raise ValueError(name+' outside bounds')


if __name__=='__main__':
    if sys.argv[1:]==['--check']:
        check()
    else:
        prepare(*map(Path,sys.argv[1:]))

"""Depth-tested orthographic mesh proof. Run after the atlas lookup preparation."""
import json
import struct
import sys
from pathlib import Path
import numpy as np
from atlas_probe import ROOT,b,c,charts,grid
from atlas_conforming import feathered,pigment_bounds
from atlas_lookup import pack

SIDE=384


def vertices(xyz,ids,uv=None,fade=1,region=0):
    out=np.zeros((*xyz.shape[:2],8),'<f4')
    out[:,:,:3]=xyz
    out[:,:,3]=np.asarray(ids)[:,None]+1
    if uv is not None:
        out[:,:,4:6]=uv
    out[:,:,6]=fade
    out[:,:,7]=region
    return out


def camera(xyz,centre,axes,span):
    q=(xyz-centre)@axes
    q[:,:,:2]*=2/span
    return q


def placement(name,geometry,labels,masks):
    with np.load(ROOT/(name+'.npz')) as m:
        ids=m['ids']
        np.testing.assert_array_equal(geometry[ids],m['xyz'])
        region=int(m['region'])
        chart,atlas=charts(m['xyz'],m['uv'],region,m['cuts'],float(m['tile']),None,True)
        np.testing.assert_allclose(atlas,m['atlas'])
        tex=b.rc.q.sample(masks,grid(256,256)/256,region)
        tri,parents=feathered(m,pigment_bounds(tex),spatial=True)
        # Recover the approved orthographic frame from all saved corners.
        x=m['xyz'].reshape(-1,3)
        matrix=np.linalg.lstsq(np.c_[x,np.ones(len(x))],m['screen'].reshape(-1,2)-256,rcond=None)[0]
        scale=np.linalg.norm(matrix[0:3,0])
        right,down=(matrix[:3]/scale).T
        axes=np.stack([right,-down,np.cross(right,-down)],1)
        centre=x.mean(0)
        centre-=(centre@matrix[:3]+matrix[3])@matrix[:3].T/scale**2
        span=512/scale
        full=vertices(geometry,np.arange(len(geometry)))
        base=vertices(m['xyz'],ids,atlas)
        direct=vertices(tri[:,:,:3],ids[parents],tri[:,:,3:5],tri[:,:,5],region)

        for view,zoom in [('near',1),('mid',2),('far',4),('separate',1.4)]:
            scene=[]
            for source in (full,base,direct):
                v=source.copy()
                v[:,:,:3]=camera(source[:,:,:3].astype(float),centre,axes,span*zoom)
                if view=='separate':
                    # Preserve captured partition membership with synthetic rigid motion.
                    moved=labels[v[:,0,3].astype(int)-1]
                    v[:,:,:3]+=np.array([[0,.18,0],[-.30,0,1],[.30,0,-1],[0,-.22,2]])[moved,None]
                scene.append(v)
            yield name+'-'+view,pack(chart),scene


def projection():
    # Two disconnected planes. The second lies in the projector's depth volume.
    xy=np.array([[[-.9,-.9],[.9,-.9],[.9,.9]],[[-.9,-.9],[.9,.9],[-.9,.9]]])
    plane=np.dstack([xy,np.zeros((2,3))])
    other=plane*.42+[.04,.02,1]
    hull=np.concatenate([plane,other])
    uv=(hull[:,:,:2]*.19+(np.array(b.rc.q.SCARS[2][:2])+.5)/256)
    return vertices(hull,np.arange(4)),vertices(hull,np.arange(4),uv,1,2)


def pieces(path):
    import hashlib
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!='1b8ca3e0321b174240657ee3c799cfa13c5e91bc6e401c8ae03c2f848d3e5a90':
        raise ValueError('Unknown break fixture')
    i=44
    while i<len(data):
        tag,size=struct.unpack_from('<4sI',data,i)
        i+=8
        if tag==b'MOD0':
            n,m,kind,length=struct.unpack_from('<II4sI',data,i)
            assert kind==b'VTXS' and length==12*n and size==16+length+112*m
            pts=np.frombuffer(data,'<f4',count=3*n,offset=i+16).reshape(n,3).astype(float)
            idx=np.ndarray((m,3),'<u2',buffer=data,offset=i+16+length+28,strides=(112,28))
            yield pts[idx]*b.rc.w.METRES_PER_UNIT
        i+=size+(-size)%4

def partitions(game):
    b.check('fca',b.rc.w.digest((game/'Assets/Models/fca/FCA.MOD').read_bytes()))
    src=c.model(game/'Assets/Models/fca/FCA.MOD')
    full=b.xyz_m(src)
    brk=next(pieces(game/'Assets/Models/fca/FCA_BRK.MOD'))
    def normalized(v):
        return (v-v.min((0,1)))/np.ptp(v,(0,1))
    a=normalized(full)
    d=normalized(brk)
    from itertools import product
    cells={}
    for i,v in enumerate(d.mean(1)):
        cells.setdefault(tuple(np.floor(v*10000).astype(int)),[]).append(i)
    correspondence=[]
    for t in a:
        key=np.floor(t.mean(0)*10000).astype(int)
        near=[i for delta in product((-1,0,1),repeat=3) for i in cells.get(tuple(key+delta),[])]
        if not near:raise ValueError(('Missing',key))
        correspondence.append(min(near,key=lambda i:abs(np.sort(d[i],0)-np.sort(t,0)).max()))
    if len(set(correspondence))!=len(full):
        raise ValueError('Ambiguous fragment geometry')
    # Require actual corners to match under a permutation, not just centroids.
    distances=np.linalg.norm(a[:,:,None]-d[correspondence][:,None],axis=3)
    if max(distances.min(1).max(),distances.min(2).max())>1e-6:
        raise ValueError('Unmatched break surface')
    skin=c.ce.e.skin(src,96)
    np.testing.assert_array_equal(skin.xyz,np.load(c.OUT/'geometry.npz')['xyz'])
    # Captured FCA receiver-worker-fix-20261108 revisions 6,5,4,7.
    return np.searchsorted([2923,3812,4701],np.asarray(correspondence)[skin.parent],side='right')

def flat_cases():
    from atlas_conforming import batches
    from atlas_lookup import fixture
    for name in ('panel1','panel32','xss'):
        _,chart=fixture(name)
        points=(np.load(ROOT/'xss.npy').astype(float)*320/512 if name=='xss'
                else b.xyz_m(b.panel(int(name[5:])))[:,:,[0,2]])
        def project(p):
            q=p/160-1
            return np.dstack([q[:,:,0],-q[:,:,1]*.8,q[:,:,1]*96])
        idx=np.arange(len(points))
        hull=vertices(project(points),idx)
        atlas=vertices(project(points),idx,(points*(len(chart)-4)/320+2)/len(chart))
        batch=[]
        for i,face in enumerate(points):
            fragments=np.array(list(batches(face[None])))
            if len(fragments):
                batch.append(vertices(project(fragments[:,:,:2]*320/512),np.full(len(fragments),i),fragments[:,:,2:],1,2))
        yield name,chart,(hull,atlas,np.concatenate(batch))


def prepare(game):
    jobs=[]
    geometry=np.load(c.OUT/'geometry.npz')
    partition=partitions(game)
    masks=np.load(ROOT/'masks.npy')
    empty=np.zeros((1,1,4),'<u2')
    def add(case,hull,overlay,mode,tier=2,chart=empty):
        data=np.concatenate([hull,overlay]).astype('<f4')
        assert np.isfinite(data).all() and data.shape[1:]==(3,8)
        f.write(struct.pack('<6I',chart.shape[1],len(chart),len(hull),len(data),mode,tier))
        f.write(chart.tobytes())
        f.write(data.tobytes())
        jobs.append(dict(case=case,mode=mode,tier=tier,faces=len(overlay)))
    with (ROOT/'mesh.bin').open('wb') as f:
        f.write(struct.pack('<II',0x3148534d,0))
        with (ROOT/'lookup.bin').open('rb') as art:
            art.seek(8)
            f.write(art.read(256*256*3*16))
        for name in ['fca52','fca152']:
            for case,chart,(hull,atlas,direct) in placement(name,geometry['xyz'],partition,masks):
                add(case,hull,hull[:0],0)
                for tier in ([0,1,2,1,0] if case.endswith('near') else [2]):
                    add(case,hull,atlas,1,tier,chart)
                    add(case,hull,direct,2,tier)
                    add(case,hull,direct,4,tier)
        for name,chart,(hull,atlas,direct) in flat_cases():
            add(name,hull,hull[:0],0)
            add(name,hull,atlas,1,2,chart)
            add(name,hull,direct,4)
        hull,projected=projection()
        add('gap',hull,hull[:0],0)
        add('gap',hull,projected[:2],2)
        add('gap',hull,projected,3)
        add('gap',hull,projected[:2],4)
        f.seek(4)
        f.write(struct.pack('<I',len(jobs)))
    (ROOT/'mesh.json').write_text(json.dumps(jobs))
    print(len(jobs),'draw tests')


def check():
    baseline={}
    seen={}
    report={}
    jobs=json.loads((ROOT/'mesh.json').read_bytes())
    if len(jobs)!=69:
        raise ValueError('Incomplete draw sequence')
    for i,job in enumerate(jobs):
        path=ROOT/f'mesh-{i}.bin'
        if path.stat().st_mtime_ns<(ROOT/'mesh.bin').stat().st_mtime_ns:
            raise ValueError('Stale draw')
        img=np.fromfile(path,'<f4').reshape(SIDE,SIDE,4)
        assert np.isfinite(img).all()
        case,mode,tier=job['case'],job['mode'],job['tier']
        if not mode:
            baseline[case]=img
            continue
        ref=baseline[case]
        key=f'{case}-{mode}-{tier}'
        if key in seen:
            np.testing.assert_array_equal(seen[key],img)
            continue
        seen[key]=img
        alpha=img[:,:,0]
        painted=alpha>0
        result=dict(pixels=int(painted.sum()),area=float(alpha.sum()),emission=float(img[:,:,1].sum()),
                    owner=int((painted&(img[:,:,2]!=ref[:,:,2])).sum()),
                    background=int((painted&(ref[:,:,2]==0)).sum()),
                    depth=float(abs(img[:,:,3]-ref[:,:,3]).max()),
                    bleed=int((painted&(ref[:,:,2]>2)).sum()) if case=='gap' else 0)
        report[key]=result
        print(key,result['pixels'],round(result['area'],2),round(result['emission'],2),result['owner'],result['background'],result['depth'],result['bleed'])
    compare(seen,report)
    (ROOT/'mesh-results.json').write_text(json.dumps(report,indent=2))


def compare(seen,report):
    if len(seen)!=45:
        raise ValueError('Incomplete unique draw controls')
    if report['gap-3-2']['bleed']<=0 or report['gap-4-2']['bleed']!=0:
        raise ValueError('Gap control failed')
    for key,row in report.items():
        case,mode,tier=key.rsplit('-',2)
        if mode not in ('1','4'):
            continue
        if row['background'] or row['owner'] or row['depth'] or min(row['area'],row['emission'])<=0:
            raise ValueError('Invalid surface admission '+key)
        if mode=='4' and case!='gap':
            ref=seen[case+'-1-'+tier][:,:,:2].astype(float)
            delta=seen[key][:,:,:2]-ref
            relative=abs(delta).sum((0,1))/ref.sum((0,1))
            row['relative_l1']=relative.tolist()
            if max(relative)>.05:
                raise ValueError('Mismatch '+key)
    for name in ('fca52','fca152'):
        for mode in (1,4):
            areas=[report[f'{name}-near-{mode}-{i}']['area'] for i in range(3)]
            if not areas[0]<areas[1]<areas[2]:
                raise ValueError('Non-progressive damage')


if __name__=='__main__':
    if sys.argv[1:]==['--check']:
        check()
    else:
        prepare(Path(sys.argv[1]))

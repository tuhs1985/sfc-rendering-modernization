"""Pair native TAA with the original FCA area and Adaptive controls."""
import json
import numpy as np
from replay_temporal_return import split, rgb
from experiment_storage import frame_bytes, retire
from audit_temporal_return import ROOT, SHIPS, BASE
from score_internal_smaa import receipt, interiors, neighbours, KEYS, TICKS, W


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def motion():
    path = ROOT/'cross/scale150'
    f=read(BASE/'fca/scene.json')['frames'][0]
    origin=(np.array(f['projection'])@f['view']@f['model'])[3,3]*(30500/15.897722721099854)
    errors=[]
    phases=set()
    prev = None
    speeds = {1:[],2:[]}
    exposed = []
    for t in TICKS:
        a,b = [np.frombuffer(frame_bytes(d/f'frame-{t}.bin'),'<u4').reshape(-1,3)
               for d in (ROOT/'cross-off/scale150',path)]
        np.testing.assert_array_equal(a[:,::2],b[:,::2])
        r=read(path/f'history-{t}.json')
        phases.add((r['jx'],r['jy']))
        if not r['taa_rt'] or r['actual_cut']!=(t==74):
            raise ValueError('History or cut mismatch')
        prev,keep,new,edge = split(a,2880,1620,prev,t==74)
        if keep[new].any():
            raise ValueError('Unsafe history')
        exposed.append(np.abs(rgb(b)[new]-rgb(a)[new]))
        if t in (64,74): continue
        ids=prev[0].reshape(1620,2880)[::8,::8]
        if r.get('velocity_format')!=19 or r.get('velocity_bytes')!=8:
            raise ValueError('Unexpected velocity format')
        v=np.fromfile(path/f'velocity-{t-57}.bin','<u2').reshape(-1,(r['vx_width']+7)//8,2)[:len(ids),:ids.shape[1],0]
        x=(v.astype(float)-32767)/(65535*.2495)
        stable=prev[2].reshape(1620,2880)[::8,::8]
        depth=prev[1].reshape(1620,2880)[::8,::8]
        moved=stable&(ids==1)
        if (v[moved]==0).any():
            raise ValueError('Missing moving object velocity')
        errors.extend(abs(x[moved]*abs(x[moved])*W/4-(40*1.65-.375)*origin/depth[moved]))
        for owner in speeds:
            values=x[(ids==owner)&stable&(v!=0)]
            speeds[owner].extend(values*np.abs(values)*W/4)
    delta=np.concatenate(exposed)
    print('jitter phases',len(phases),'velocity absolute p50/p99',np.percentile(errors,[50,99]))
    print('exposed',len(delta),'mean abs',delta.mean(),'p95',np.percentile(delta,95))
    print('vx',[(k,len(v),np.percentile(v,[10,50,90]).tolist() if len(v) else None) for k,v in speeds.items()])
    for name in ['aft','aft-reset']:
        p=ROOT/name/'scale150'
        r=read(p/'history-68.json')
        a,b=[np.frombuffer(frame_bytes(d/'frame-68.bin'),'<u4').reshape(-1,3) for d in (BASE/'scale150',p)]
        np.testing.assert_array_equal(a[:,::2],b[:,::2])
        print(name,'cut',r['actual_cut'],'off delta',np.abs(rgb(a)-rgb(b)).mean())


def scores():
    totals={}
    edges={150:np.zeros(5),200:np.zeros(5)}
    def add(name,x):
        n,s=totals.get(name,(0,0))
        totals[name]=n+len(x)*3,s+np.square(x,dtype=float).sum(axis=(0,2))
    for name,source,folder,ref in [('aft',BASE,SHIPS/'aft',SHIPS/'ref16'),
                                   ('bow',SHIPS/'bow',SHIPS/'forward',SHIPS/'bow-ref')]:
        meta=receipt(folder,name=='bow')
        area=ROOT.parent/'ue-area-replay/run2'/folder.name
        rows=[json.loads(line) for line in (area/'verification.jsonl').read_text().splitlines()]
        trial=area,{(r['tick'],r['level']):r for r in rows}
        prev=None
        for t in TICKS:
            idx,ids,control,target,_=interiors(source,folder,ref,t,meta,trial)
            layers=[control[:,KEYS.index(k)] for k in ('adaptive','200-adaptive')]
            for scale in (150,200):
                root=ROOT/name
                h=read(root/f'scale{scale}/history-{t}.json')
                if not h['taa_rt'] or h['actual_cut']!=(t in (69,74,76,78)):
                    raise ValueError('Unexpected cut or disabled history')
                with np.load(root/f'replay{scale}/{t}.npz') as z:
                    loc=np.searchsorted(z['packed']&0xffffff,idx)
                    layers.extend(z[key][loc] for key in ('taa','guarded'))
                    edges[scale]+=[float(z[key]) for key in ('shift','edge_abs','edge','kept','count')]
            error=np.stack(layers,axis=1)-target[:,None,:]
            near=neighbours(idx)
            i,j=np.nonzero(near>=0)
            k=near[i,j]
            take=(ids[i]==ids[k])&(np.abs(target[i]-target[k]).max(1)>=8)
            detail=np.zeros(len(idx),bool)
            detail[i[take]]=detail[k[take]]=True
            add('detail',error[detail])
            if t not in (64,68,69,74,76,78):
                add('continuous detail',error[detail])
            if t in (68,69,74,76,78):prev=None
            if prev is not None:
                oi,ow,oe,od=prev
                _,a,b=np.intersect1d(idx,oi,assume_unique=True,return_indices=True)
                keep=(ids[a]==ow[b])&(detail[a]|od[b])
                add('motion',error[a[keep]]-oe[b[keep]])
            prev=idx,ids,error,detail
    for key,(n,s) in totals.items():
        print(key,n,np.sqrt(s/n).round(3))
    for scale,(shift,absolute,count,kept,total) in edges.items():
        print(scale,'edge signed/absolute',shift/(3*count),absolute/(3*count),'retained',kept/total)


def still():
    from audit_ship_quality import integrate
    from score_internal_smaa import read_input
    for name,source,folder,ref in [('aft',BASE,SHIPS/'aft',SHIPS/'ref16'),
                                   ('bow',SHIPS/'bow',SHIPS/'forward',SHIPS/'bow-ref')]:
        idx,_,control,_,_=interiors(source,folder,ref,64,receipt(folder,name=='bow'))
        crop=BASE.parent/'ue-quality-audit/regions'/name/'reference.npy'
        target,z,ok=integrate(np.load(crop),idx,4,name=='bow')
        for s in (150,200):
            _,d,mask=integrate(read_input(source,s,64),idx,s/100)
            ok &= mask & (2015.3*abs(d-z)<=(1 if s==150 else .1)*z)
        with np.load(ROOT/name/'replay200/64.npz') as a:
            t=a['taa'][np.searchsorted(a['packed']&0xffffff,idx)]
        near=neighbours(idx)
        i,j=np.nonzero(near>=0)
        k=near[i,j]
        take=ok[i]&ok[k]&(np.abs(target[i]-target[k]).max(1)>=8)
        detail=np.zeros(len(idx),bool)
        detail[i[take]]=detail[k[take]]=True
        for domain in (ok,detail):
            print(name,domain.sum(),*[round(float(np.mean((im[domain]-target[domain])**2)**.5),3)
                                      for im in (control[:,KEYS.index('200-adaptive')],t)])


if __name__=='__main__':
    still()
    motion()
    scores()
    for case in ('aft','bow','aft-reset','cross','cross-off'):
        for scale in ((150,200) if case in ('aft','bow') else (150,)):
            retire(ROOT/case/f'scale{scale}')

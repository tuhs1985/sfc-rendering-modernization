"""Offline paired FCA and library trials. Does not export runtime layouts."""
import argparse
import csv
import json
from pathlib import Path
from time import perf_counter
import numpy as np
from PIL import Image,ImageDraw,ImageFont

import damage_identity as di
import damage_targets as dt
from damage_challenge import challenge
from damage_local_repair import reuse_ok,crosses,slender,compromised,retention,alternatives,recover,fade,risk,Repair
from view_damage_thresholds import view,render
from damage_thresholds import b,ce,OUT,ceiling
from damage_stretch import local,assess

WIDTH=3/256


def model(path):
    g=di.read(path.read_bytes())[0]
    return b.rc.Mesh(list(g.points),np.array([v[0] for v in g.corners]).reshape(-1,3).tolist())


def original(m):
    return Repair(dict(zip(m['ids'],np.asarray(m['coords']))),set(),set(),[])


def mapping(skin,patch,ids,w,tile):
    xy=np.einsum('ij,ijk->ik',w,np.array([patch.uv[f] for f in ids]))
    pos=np.einsum('ij,ijk->ik',w,skin.xyz[ids])
    return xy,fade(pos,patch.cuts,tile*WIDTH)


def samples(skin,angle):
    ids,w=map(np.concatenate,zip(*b.samples(skin.xyz,(24,420,angle))))
    order=np.argsort(ids)
    return np.split(w[order],np.bincount(ids,minlength=len(skin.xyz)).cumsum()[:-1]),len(ids)


def evaluate(skin,patch,m,atlas,tile,sets):
    ids=list(patch.uv)
    if not ids:
        return None
    uv=np.array(list(patch.uv.values()))
    xyz=skin.xyz[ids]
    region=m['region']
    stretch,aspect,area,bright=local(xyz,uv,tile,region,atlas[:,:,[2,21,22,23,24,25,26]])
    if not area.sum():
        return None
    metrics=assess(stretch,aspect,area,bright)
    coverage=[]
    preserved=[]
    for byface,n in sets:
        w=np.concatenate([byface[f] for f in ids])
        indices=np.repeat(ids,[len(byface[f]) for f in ids])
        if not len(indices):
            return None
        coords,alpha=mapping(skin,patch,indices,w,tile)
        raw=b.rc.q.sample(atlas[:,:,:9],coords,region)
        pigment=raw*alpha[:,None]
        good=~np.isin(indices,list(patch.remapped))
        preserved.append(1-(raw[good]-pigment[good]).sum(0)/np.maximum(raw[good].sum(0),1e-10))
        coverage.append(pigment.sum(0)*100/n)
    xy,mask=mapping(skin,patch,np.array(ids),np.full((len(ids),3),1/3),tile)
    values=b.rc.q.sample(atlas,xy,region)
    alpha=values[:,:9,None]*mask[:,None,None]
    rgba=np.concatenate([alpha,alpha*values[:,9:63].reshape(-1,9,6),
                         alpha*values[:,63:,None]],axis=2)
    for v in rgba.transpose(2,0,1):
        seq=dt.sequence(v)
        if not np.allclose(seq,seq[:,::-1],atol=1e-10):
            raise AssertionError('Repair replay failed')
    kept,repeated=retention(xyz,uv,STAMPS[region],patch.cuts,WIDTH*tile,repeat=True)
    joint=crosses(skin,patch,m['faces'],lambda q:b.rc.q.sample(atlas[:,:,:9],q,region),tile*WIDTH)
    return dict(joint=joint,kept=kept[:9],repeat=repeated,preserved=np.min(preserved),coverage=np.array(coverage),bad=metrics['bad_area'],cuts=len(patch.cuts),
                peak=max(np.maximum(stretch,aspect)),faces=len(ids),changed=len(patch.remapped))


def picture(skin,patch,region,atlas,tile,camera):
    ids,w,z=camera
    data=dict(xyz=skin.xyz,regions=np.full(len(skin.xyz),-1),uv=np.zeros((len(skin.xyz),3,2)))
    base=np.asarray(render(data,atlas,None,camera)).astype(float)
    if not patch.uv:
        return Image.fromarray(base.astype(np.uint8))
    mark=dict(ids=list(patch.uv),coords=list(patch.uv.values()),region=region)
    painted=np.asarray(render(data,atlas,mark,camera)).astype(float)
    active=np.isin(ids,mark['ids'])
    pos=np.einsum('ij,ijk->ik',w[active],skin.xyz[ids[active]])
    feather=fade(pos,patch.cuts,WIDTH*tile)
    base[active]+=(painted[active]-base[active])*feather[:,None]
    return Image.fromarray(np.clip(base,0,255).astype(np.uint8))


def panel(skin,variants,m,atlas,tile,angle,name,labels=('Original attempt','Local remap','Feather only')):
    z=np.asarray(angle,float)
    if np.linalg.norm(z)<1e-9:
        z=np.array([0.,1.,0.])
    if abs(z[0])>.999:
        z=z+[0,.05,0]
    center=np.mean(m['line'],axis=0)
    camera=view(skin.xyz,center,z,tile*.67,580)
    img=Image.new('RGB',(960,376),'#12202d')
    draw=ImageDraw.Draw(img)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
    for k,(label,patch) in enumerate(zip(labels,variants)):
        x=10+316*k
        draw.text((x,9),str(name)+'   /   '+label,fill='#bee2fa',font=font)
        pic=picture(skin,patch,m['region'],atlas[:,:,[2,21,22,23,24,25,26]],tile,camera)
        img.paste(pic.resize((308,308),Image.Resampling.LANCZOS),(x,45))
    img.save(DEST/(str(name)+'.png'))


def experiment(skin,m,atlas,tile,sets,angle,name):
    start=perf_counter()
    old=original(m)
    stretch,aspect,area,_=local(skin.xyz[m['ids']],np.asarray(m['coords']),tile,
                                m['region'],atlas[:,:,[2,21,22,23,24,25,26]])
    expand=compromised(skin.labels[m['ids']],np.maximum(stretch,aspect),area)
    def attempt(entry):
        return recover(skin,old.uv,tile,pigment=lambda line:
            ce.e.c.paint(line,m['region'])[:,:3].max(),expand=expand,entry=entry)
    best=None
    for entry in range(4 if expand else 1):
        candidate=attempt(entry)
        test=evaluate(skin,candidate,m,atlas,tile,sets)
        if not test:
            continue
        loss=1-min(test['kept'])+max(test['repeat'])+1-test['preserved']
        if best is None or loss<best[0]:
            best=(loss,candidate,test,entry)
        if max(test['repeat'])<=.08 and min(test['kept'])>=.75 and test['preserved']>=.9:
            break
    variants=[old,best[1] if best else attempt(0),recover(skin,old.uv,tile,False,expand=expand)]
    metrics=[evaluate(skin,old,m,atlas,tile,sets),best[2] if best else None,
             evaluate(skin,variants[2],m,atlas,tile,sets)]
    before=metrics[0]
    chosen='retry'
    if before:
        for label,p,stats in zip(['remap','feather'],variants[1:],metrics[1:]):
            if not stats or stats['peak']>2.00001:
                continue
            for i in set(old.uv)-p.unsafe:
                np.testing.assert_array_equal(old.uv[i],p.uv[i])
            ratio=stats['coverage']/np.maximum(before['coverage'],1e-12)
            stats['min_ratio']=ratio.min()
            stats['max_ratio']=ratio.max()
            action=label if p.unsafe else 'unchanged'
            if chosen=='retry' and reuse_ok(action,stats['joint'],stats['repeat'],stats['kept'],stats['preserved']) and (not p.unsafe or (min(stats['kept'])>=.75 and stats['preserved']>=.90
                                                   and np.min(stats['coverage'])>0)):
                chosen=action
    retry=[]
    if chosen=='retry' and before:
        for degrees,p in alternatives(skin,variants[1],np.mean(m['line'],axis=0)):
            stats=evaluate(skin,p,m,atlas,tile,sets)
            if not stats:
                continue
            ratio=stats['coverage']/np.maximum(before['coverage'],1e-12)
            retry.append(dict(turn=degrees,metrics=stats))
            if stats['joint'] and max(stats['repeat'])<=.08 and stats['peak']<=2.00001 and min(stats['kept'])>=.75 and np.min(stats['coverage'])>0:
                chosen='turn'
                if angle is not None:
                    panel(skin,[old,variants[1],p],m,atlas,tile,angle,str(name)+'-turn',
                          labels=['Original attempt','Local remap','Rigid retry'])
                break
    if chosen=='retry':
        chosen='ordinary'
    elapsed=perf_counter()-start
    if angle is not None:
        panel(skin,variants,m,atlas,tile,angle,name)
    return dict(strict=m.get('strict',False),label=name,trial=m['trial'],pair=m['pair'],chosen=chosen,seconds=elapsed,
                entry=best[3] if best else None,expand=sorted(expand),retry=retry,unsafe=len(variants[1].unsafe),before=before,remap=metrics[1],feather=metrics[2])


def run(args):
    global DEST
    DEST=OUT/'continuity'/('thin' if args.thin else 'repair-review')
    DEST.mkdir(parents=True,exist_ok=True)
    b.rc.initialize_art(args.profile.read_bytes(),OUT/'damage-source.json')
    atlas,_=dt.material_replay(ce.artwork(args.game),json.loads(args.profile.read_bytes())['values'],[])
    global STAMPS
    y,x=np.mgrid[:256,:256]
    STAMPS=[]
    for r in range(3):
        stamp=b.rc.q.sample(atlas,(np.stack([x,y],-1)+.5)/256,r)
        STAMPS.append(np.dstack([stamp[:,:,:9],stamp[:,:,2]*stamp[:,:,21:27].max(-1)**2]))
    for key in args.models:
        start=perf_counter()
        mesh=model(args.game/f'Assets/Models/{key}/{key}.mod')
        skin=ce.e.skin(mesh,96)
        tile=b.TILE*ceiling(np.ptp(b.xyz_m(mesh),axis=(0,1)).max())
        jobs=[]
        if key=='fca' and not args.thin:
            np.testing.assert_array_equal(skin.xyz,np.load(OUT/'geometry.npz')['xyz'])
            fits=json.loads((OUT/'fits.json').read_text())
            with (OUT/'ranking.csv').open() as stream:
                ranks=list(csv.DictReader(stream))
            for rid in [52,152,55,70,99,155,175,11,15,92,114]:
                r=ranks[rid-1]
                fits[int(r['index'])]['strict']=r['current']=='True'
                jobs.append((fits[int(r['index'])],json.loads(r['direction']),rid))
        else:
            def collect(pair,k,i,j,line,r,uv,st,seam,levels):
                m=dict(faces=[i,j],ids=list(uv),coords=list(uv.values()),pair=pair,region=r,line=line,trial=k)
                m['strict']=not bool(st['open_ink'] or st['frontier']>.05 or st['folds'] or st['stretch']>2 or seam>.08 or min(levels)<=.05)
                n=skin.xyz[[i,j]]
                axis=-np.cross(n[:,1]-n[:,0],n[:,2]-n[:,0])
                direction=(axis/np.linalg.norm(axis,axis=1)[:,None]).mean(0)
                jobs.append((m,direction if len(jobs)<2 or (pair and k==0 and len(jobs)<25) else None,key+str(len(jobs))))
            challenge(mesh,skin,atlas[:,:,:63],tile,True,collect,slender(skin,tile) if args.thin else None,1 if args.thin else 6)
        prep=perf_counter()-start
        sets=[samples(skin,angle) for angle in (37,113)]
        rows=[experiment(skin,m,atlas,tile,sets,angle,name) for m,angle,name in jobs]
        receipt=dict(model=key,prep=prep,tile=tile,seconds=perf_counter()-start,peak_mb=b.rc.peak_mb(),rows=rows)
        (DEST/(key+'.json')).write_text(json.dumps(receipt,default=lambda x:x.tolist(),allow_nan=False))
        print(key,len(rows),receipt['seconds'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for key in ['game','profile']:
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--thin',action='store_true')
    parser.add_argument('models',nargs='+')
    run(parser.parse_args())

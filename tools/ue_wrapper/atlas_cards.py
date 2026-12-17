"""Isolated 3B.2 card trials. Only generated probe data goes to Saved/Atlas/Cards."""
import argparse
import csv
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
from atlas_probe import ROOT, SIZE, b, c, charts
from atlas_lookup import pack
from damage_cards import read_pack, TIERS
from damage_card_fit import fit

OUT=ROOT/'Cards'


def example(game,profile,root):
    """Repack local original marks with a separate crop per severity and stamp."""
    b.rc.initialize_art(profile.read_bytes(),c.OUT/'damage-source.json')
    values=json.loads(profile.read_bytes())['values']
    art=c.ce.artwork(game)
    y,x=np.mgrid[:256,:256]
    groups=np.where(x+y<135,0,np.where(x-y< -13,1,2))
    specs=[]
    for region in range(3):
        y0,x0=np.nonzero((groups==region)&(art[:,:,:3].max(2)>0))
        left,top=int(x0.min()),int(y0.min())
        w,h=int(x0.max())-left+5,int(y0.max())-top+5
        specs.append(dict(id=f'scar{region}',width_m=w*b.TILE/256,rects={}))
    levels=[]
    for tier,name in enumerate(TIERS):
        rgb=art[:,:,9+6*tier:12+6*tier]
        light=art[:,:,12+6*tier:15+6*tier]
        rough=c.dt.roughness(rgb,values)
        data=np.dstack((rgb,art[:,:,tier],light,rough))
        canvas=np.zeros((256,768,8),np.uint8)
        for region,spec in enumerate(specs):
            y0,x0=np.nonzero((groups==region)&(art[:,:,:3].max(2)>0))
            x,y=int(x0.min()),int(y0.min())
            w,h=int(x0.max())-x+1,int(y0.max())-y+1
            left=(region+tier)%3*256
            patch=data[y:y+h,x:x+w].copy()
            patch[groups[y:y+h,x:x+w]!=region]=0
            canvas[2:2+h,left+2:left+2+w]=np.rint(patch*255).astype(np.uint8)
            spec['rects'][name]=[left,0,w+4,h+4]
        level=dict(tier=name)
        for key,channel in [('color',canvas[:,:,:4]),('illumination',canvas[:,:,4:7]),('roughness',canvas[:,:,7])]:
            level[key]=name+key+'.png'
            Image.fromarray(channel).save(root/level[key])
        levels.append(level)
    manifest=root/'pack.json'
    manifest.write_text(json.dumps(dict(version=1,alpha='authored',levels=levels[::-1],stamps=specs)))
    return manifest


def encode(stamp):
    # One diagnostic component per channel. Coverage already premultiplies each.
    header=[]
    chunks=[]
    offset=3
    for pixels in stamp.tiers:
        h,w=pixels.shape[:2]
        header.append((offset,w,h,0))
        chunks.append(pixels[:,:,[3,0,4,7]].astype('<f4').tobytes())
        offset+=w*h
    return np.asarray(header,'<u4').tobytes()+b''.join(chunks)


def crossing(model,m,stamp):
    with (c.OUT/'ranking.csv').open() as f:
        index=int(list(csv.DictReader(f))[int(model[3:])-1]['index'])
    fit_data=json.loads((c.OUT/'fits.json').read_bytes())[index]
    line=np.array(fit_data['line'])
    edge=np.linspace(*line,129)
    keep=c.fade(edge,m['cuts'],float(m['tile'])*c.WIDTH)
    weights=[]
    for face in fit_data['faces']:
        k,=np.flatnonzero(m['ids']==face)
        w=np.c_[edge,np.ones(len(edge))]@np.linalg.pinv(np.c_[m['xyz'][k],np.ones(3)])
        if w.min() < -1e-6 or not np.allclose(w@m['xyz'][k],edge):
            raise ValueError('Stale crossing')
        weights.append((k,w))

    def accept(local):
        left,right=[w@local[k] for k,w in weights]
        if not np.allclose(left,right,atol=1e-5):
            return False
        for tier in range(3):
            paint=np.minimum(stamp.sample(left,tier)[:,3],stamp.sample(right,tier)[:,3])
            if np.max(keep*paint)<=.05:
                return False
        return True
    return accept


def visible_faces(model,m):
    """Resolve overlapping faces at each pixel using the complete hull."""
    from view_damage_thresholds import view
    xyz=np.load(c.OUT/'geometry.npz')['xyz']
    np.testing.assert_allclose(m['xyz'],xyz[m['ids']])
    with (c.OUT/'ranking.csv').open() as f:
        rank=list(csv.DictReader(f))[int(model[3:])-1]
    row=json.loads((c.OUT/'fits.json').read_bytes())[int(rank['index'])]
    ids,w,z=view(xyz,np.mean(row['line'],axis=0),json.loads(rank['direction']),float(m['tile'])*.67,SIZE)
    indices=np.full(len(xyz)+1,-1)
    indices[m['ids']]=np.arange(len(m['ids']))
    return indices[ids],w


def case(model,m,stamp):
    tile=float(m['tile'])
    pivot=(np.array(b.rc.q.SCARS[int(m['region'])][:2])+.5)/256
    local=(m['uv']-pivot)*tile
    answer=fit(stamp,m['xyz'],local,m['cuts'],tile*c.WIDTH,crossing(model,m,stamp),repeat_limit=.45)
    if answer is None:
        return None
    local,stats=answer
    uv=local/[stamp.width_m,stamp.height_m]+.5
    chart,corners=charts(m['xyz'],uv,0,m['cuts'],tile,None,True)
    ids,w=visible_faces(model,m)
    addr=np.einsum('...i,...ij->...j',w,corners[ids])
    addr[ids<0]=-1
    visible=ids>=0
    faces=ids[visible]
    def interp(arr):
        return np.einsum('ij,ijk->ik',w[visible],arr[faces])
    xy=interp(local)
    fade=c.fade(interp(m['xyz']),m['cuts'],tile*c.WIDTH)
    ref=np.zeros((3,SIZE,SIZE,4),'<f4')
    for i in range(3):
        ref[i,visible]=stamp.sample(xy,i)[:,[3,0,4,7]]*fade[:,None]
    return addr,pack(chart),stats,ref


def prepare(game,profile,manifest):
    OUT.mkdir(parents=True,exist_ok=True)
    values=json.loads(profile.read_bytes())['values']
    feather=[values[k]/100 for k in ('damage_feather_start_percent','damage_feather_percent')]
    with TemporaryDirectory(dir=OUT) as folder:
        path=manifest or example(game,profile,Path(folder))
        stamps=read_pack(path,feather)
    jobs=[]
    with (OUT/'lookup.pending').open('wb') as f:
        f.write(bytes(8))
        for model in ('fca52','fca152'):
            with np.load(ROOT/(model+'.npz')) as data:
                for key,stamp in sorted(stamps.items()):
                    result=case(model,data,stamp)
                    if result is None:
                        print('No fit',model,key)
                        continue
                    addr,chart,stats,ref=result
                    payload=encode(stamp)
                    f.write(struct.pack('<I',len(payload)))
                    f.write(payload)
                    f.write(struct.pack('<II',chart.shape[1],chart.shape[0]))
                    f.write(addr.astype('<f4').tobytes())
                    f.write(chart.tobytes())
                    np.savez_compressed(OUT/f'ref-{len(jobs)}.npz',ref=ref)
                    jobs.append(dict(model=model,key=key,width=stamp.width_m,height=stamp.height_m,
                                     exploratory=max(t[2] for t in stats['tiers'])>.08,**stats))
                    print(model,key,stats['angle'],np.max(np.array(stats['tiers'])[:,2]),flush=True)
        if not 0<len(jobs)<=32:
            raise ValueError('Expected 1-32 fitted proof jobs')
        f.seek(0)
        f.write(struct.pack('<II',0x324b4c44,len(jobs)))
    (OUT/'jobs.json').write_text(json.dumps(jobs,indent=2))
    (OUT/'lookup.pending').replace(OUT/'lookup.bin')


def check():
    jobs=json.loads((OUT/'jobs.json').read_bytes())
    for i,job in enumerate(jobs):
        path=OUT/f'lookup-{i}.bin'
        if path.stat().st_mtime_ns<(OUT/'lookup.bin').stat().st_mtime_ns:
            raise ValueError('Stale card output')
        out=np.fromfile(path,'<f4').reshape(6,SIZE,SIZE,4)
        with np.load(OUT/f'ref-{i}.npz') as data:
            ref=data['ref']
        np.testing.assert_array_equal(out[:5],out[4::-1])
        np.testing.assert_array_equal(out[5],out[2]*[1,1,2,.5])
        if not np.isfinite(out).all() or not out[:3,:,:,0].any() or out[out[...,0]==0].any():
            raise ValueError('Invalid coverage or leaking channels')
        error=abs(out[:3]-ref).sum((1,2),dtype=float)/np.maximum(1,ref.sum((1,2),dtype=float))
        job['error']=error.tolist()
        print(job['model'],job['key'],error.max(),out[:3,:,:,0].sum((1,2)))
    if max(np.max(j['error']) for j in jobs)>.12:
        raise ValueError('Outside existing lookup bounds')
    (OUT/'results.json').write_text(json.dumps(jobs,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game',type=Path)
    parser.add_argument('--profile',type=Path)
    parser.add_argument('--pack',type=Path)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    if args.check:
        check()
    else:
        if args.game is None or args.profile is None:
            parser.error('Supply --game and --profile')
        prepare(args.game,args.profile,args.pack)

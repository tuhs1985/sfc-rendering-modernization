"""Offline checks on the actual resolved motion captures, never on user profiles."""
import argparse
from pathlib import Path
import subprocess
import tempfile
import json
import numpy as np
from check_smaa import native, read_input

W,H=1920,1080
LEVELS=(0., .25, .5, 1.)


def eligible(cover, owners, depth, scale):
    """Conservative test mask, not an additional source of runtime ownership.

    Require eight visible samples and an unambiguous source footprint,
    including the full four-texel donor search. Exclude depth discontinuities.
    """
    h,w=cover.shape
    y,x=[np.arange(n)*scale//100 for n in (h,w)]
    if (scale not in (100,125,150,200) or owners.shape!=depth.shape
            or owners.shape!=((h*scale+99)//100,(w*scale+99)//100)):
        raise ValueError('Source extent')
    # Separable min and max over every texel reachable by a sample.
    def extrema(a,op):
        def window(q,n,axis):
            def select(k):
                return np.take(q,np.clip(k,0,q.shape[axis]-1),axis)
            result=select(n-4)
            for i in range(-3,6):
                op(result,select(n+i),out=result)
            return result
        return window(window(a,x,1),y,0)
    oid=extrema(owners,np.minimum)
    good=(cover==8)&(oid>0)&(oid==extrema(owners,np.maximum))
    near=extrema(depth,np.minimum)
    good&=(near>0)&(extrema(depth,np.maximum)<=near*1.01)
    return np.where(good,oid,0).astype(np.uint8)


def kernel(colour,owners):
    h,w=owners.shape
    valid=owners[1:-1,1:-1]>0
    for j in range(3):
        for i in range(3):
            valid&=owners[j:h-2+j,i:w-2+i]==owners[1:-1,1:-1]
    y,x=np.nonzero(valid)
    y+=1
    x+=1
    centre=colour[y,x].astype('f4')
    sides=np.stack([colour[y+dy,x+dx] for dy,dx in ((0,-1),(0,1),(-1,0),(1,0))]).astype('f4')
    lo=np.minimum(centre,sides.min(0))
    hi=np.maximum(centre,sides.max(0))
    gain=np.maximum(0,1-(hi-lo).max(1,keepdims=True)*(1.5/255))
    return (y,x),lo,hi,centre,gain*(centre-sides.mean(0))


def sharpen(colour,owners,strength):
    if not 0<=strength<=1:
        raise ValueError('Sharpening strength')
    out=colour.copy()
    if strength:
        loc,lo,hi,centre,delta=kernel(colour,owners)
        out[loc]=np.rint(np.clip(centre+strength*delta,lo,hi)).astype('u1')
    return out


def blocks(a):
    h,w=a.shape[:2]
    return a.reshape(h//2,2,w//2,2,*a.shape[2:]).mean((1,3))


def variance_mip(rough,normals,mask=None):
    """Filter one octave. Exclude transparent cells from the normal moments."""
    base=blocks(rough)
    if normals is None:
        return base
    alpha=mask if mask is not None else np.ones_like(rough)
    mass=blocks(alpha)
    mean=blocks(normals*alpha[...,None])/np.maximum(1e-9,mass[...,None])
    variance=np.where(mass>0,np.clip(1-(mean*mean).sum(-1),0,1),0)
    # Test model for unresolved slope variance. Keep the original source level.
    return np.minimum(1,(base**4+variance*.5)**.25)

def detail_frame(lab,tick):
    dest=lab/'smaa-results'
    count,rgb=native(dest/f'150-{tick}-depth.bin')
    clean,control=native(dest/f'200-{tick}-off.bin')
    items=read_input(lab,150,tick)
    rows,cols=H*3//2,W*3//2
    index=items[:,0]&0xffffff
    owners=np.zeros(rows*cols,'u1')
    depths=np.zeros(rows*cols,'f4')
    owners[index]=items[:,0]>>24
    depths[index]=items[:,2].view('<f4')
    ids=eligible(count,owners.reshape(rows,cols),depths.reshape(rows,cols),150)
    return rgb,ids,control,clean==255,int(np.count_nonzero(count))


def check_detail(program,work,tick,rgb,mask,level,repeats):
    name=f'view{tick}'
    # Input and output are temporary. No user images or game files are written.
    frame=np.full((H,W,4),255,'u1')
    frame[:,:,:3]=rgb[:,:,::-1]
    with (work/(name+'.input')).open('wb') as file:
        frame.tofile(file)
        mask.tofile(file)
    measurements=[]
    for _ in range(repeats):
        result=subprocess.run([program,str(level),name,str(int(repeats>1))],cwd=work,
                              capture_output=True,text=True,timeout=40)
        if result.returncode:
            raise RuntimeError(result.stderr+result.stdout)
        for line in result.stdout.splitlines():
            measurements.append([float(x) for x in line.split(',')[1:]])
    rendered=np.fromfile(work/(name+'.output'),'u1').reshape(4,H,W,4)
    if not np.array_equal(rendered[0],frame) or np.any(rendered[...,3]!=255):
        raise ValueError('Zero strength or alpha changed')
    (y,x),lo,hi,centre,delta=kernel(rgb,mask)
    forbidden=np.ones((H,W),bool)
    forbidden[y,x]=False
    for n,strength in enumerate(LEVELS[1:],1):
        got=rendered[n,...,2::-1]
        if not np.array_equal(got[forbidden],rgb[forbidden]):
            raise ValueError('Mixed-owner, background, partial sample or edge changed')
        actual=got[y,x]
        expected=np.clip(centre+strength*delta,lo,hi)
        if (np.any(actual<lo) or np.any(actual>hi)
                or np.max(abs(actual-expected),initial=0)>.501):
            j,k=np.unravel_index(abs(actual-expected).argmax(),actual.shape)
            raise ValueError(f'{tick} strength {strength} at {x[j]},{y[j]}: centre {centre[j]}, '
                             f'range {lo[j]} to {hi[j]}, expected {expected[j]} got {actual[j]}, '
                             f'overshoot={np.sum((actual<lo)|(actual>hi))} mismatch={np.sum(abs(actual-expected)>.501)}')
    return rendered[...,2::-1], (y,x), measurements


def evaluate(lab,program,dest):
    dest.mkdir(exist_ok=False)
    rows={}
    previous=None
    for tick in range(63,80):
        if tick==63:
            # High-contrast touching owners, a one-pixel hole and a blank exterior.
            rgb=np.zeros((H,W,3),'u1')
            ids=np.zeros((H,W),'u1')
            ids[270:810,480:960]=1
            ids[270:810,960:1440]=2
            rgb[ids==1]=(250,128,33)
            rgb[ids==2]=(10,22,144)
            rgb[520:550,957:960]=215
            ids[527,958]=0
            control=rgb
            valid=ids!=0
        else:
            rgb,ids,control,valid,visible=detail_frame(lab,tick)
        # A fresh process for timing avoids retaining another view's allocations.
        with tempfile.TemporaryDirectory(dir=dest) as tmp:
            work=Path(tmp)
            views,(y,x),times=check_detail(program,work,tick,rgb,ids,101,3 if tick in (64,69) else 1)
            if tick in (63,64,69):
                alt,_,_=check_detail(program,work,tick,rgb,ids,110,1)
                if not np.array_equal(views,alt):
                    raise ValueError('Device levels disagree')
        if tick==63:
            print('Owner boundary, hole, hard step and clear control passed on both device levels.',flush=True)
            continue
        if len(x)<100 or np.array_equal(views[0],views[-1]):
            raise ValueError('No eligible detail')
        keep=valid[y,x]
        current=views[:,y[keep],x[keep]].astype('f4')
        errors=current-control[y[keep],x[keep]].astype('f4')
        row=dict(eligible=len(x),visible=visible,
                 changed=(np.abs(current-current[0])>1).any(-1).sum(1).tolist(),
                 error=np.abs(errors).mean((1,2),dtype='f8').tolist(),
                 peak_change=np.abs(current-current[0]).max((1,2)).tolist())
        if tick in (65,66,67,70,71,72,73):
            # Motion residual subtracts the same view change in the 200% control.
            prior,base,old=previous
            yy,xx=y[keep],x[keep]
            joint=old[yy,xx]
            motion=errors[:,joint]-(prior[:,yy[joint],xx[joint]].astype('f4')-base[yy[joint],xx[joint]])
            row['motion']=np.sqrt((motion**2).mean((1,2),dtype='f8')).tolist()
        interior=np.zeros_like(valid)
        interior[y[keep],x[keep]]=True
        previous=views,control,interior
        if times:
            metrics=np.array(times)
            row['filter_ms']=np.percentile(metrics[:,0],(50,95)).tolist()
            row['peak_mib']=float(metrics[:,2].max()/2**20)
            row['extra_mib']=float((metrics[:,2]-metrics[:,1]).max()/2**20)
            np.savetxt(dest/f'timing-{tick}.csv',metrics,delimiter=',',fmt='%.7f')
        rows[tick]=row
        print(tick, len(x), np.round(row['error'],3), row.get('filter_ms',''),flush=True)
    (dest/'score.json').write_text(json.dumps(rows,indent=2))
    for key in ('changed','error','motion'):
        print(key,np.round(np.mean([r[key] for r in rows.values() if key in r],0),4))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lab',type=Path)
    parser.add_argument('program',type=Path)
    parser.add_argument('results',type=Path)
    args=parser.parse_args()
    evaluate(args.lab,args.program.resolve(),args.results)

"""Score repeatability, oblique detail and moving-view error in the 5.8 lab."""
import json
import argparse
from collections import defaultdict

import numpy as np

from qualify_ship_surfaces import LAB, BASE, SETTINGS, frame
from check_smaa import native, read_input

W,H=1920,1080
OFFSETS=np.array([(1,-3),(-1,3),(5,1),(-3,-5),(-5,5),(-7,-1),(3,7),(7,-7)])


def anchors(tick):
    # Every centre tested belongs to a full, same-owner source footprint at
    # both scales. No background colours or ID interpolation in the metric.
    ref=read_input(BASE,150,tick)
    first=frame(LAB/'neutral-1',tick)
    if not np.array_equal(ref[:,::2],first[:,::2]):
        raise ValueError('Motion checkout changed')
    cover,control=native(BASE/'smaa-results'/f'200-{tick}-off.bin')
    count,_=native(BASE/'smaa-results'/f'150-{tick}-depth.bin')
    y,x=np.nonzero((cover==255)&(count==8))
    for scale in (150,200):
        size=W*scale//100
        ids=read_input(BASE,scale,tick)
        links=np.full(size*H*scale//100,-1,np.int32)
        links[ids[:,0]&0xffffff]=np.arange(len(ids),dtype='i4')
        u=(16*x[:,None]+8+OFFSETS[None,:,0])*scale//1600
        v=(16*y[:,None]+8+OFFSETS[None,:,1])*scale//1600
        source=links[u+v*size]
        owners=ids[source,0]>>24
        z=ids[:,2].view('<f4')[source]
        same=(source.min(1)>=0)&(owners.min(1)==owners.max(1))&(z.min(1)>0)&(z.max(1)<1.01*z.min(1))
        if scale==150:
            points,who=source[same],owners[same,0]
        else:
            same &= who==owners[:,0]
            points=points[same]
        y,x=y[same],x[same]
    return y,x,points,control[y,x].astype('f4')


def reduce_pixels(folder,tick,points):
    records=frame(folder,tick)
    bgra=records[:,1].copy().view('u1').reshape(-1,4)
    return bgra[points,...][...,2::-1].mean(1,dtype='f4')


def rms(v):
    return float(np.sqrt((v*v).mean(dtype='f8')))


def assess(names):
    repeats=range(1,4)
    rows={name:defaultdict(list) for name in names}
    previous={}
    first=None
    for name in names:
        timings=[]
        for i in repeats:
            path=LAB/f'{name}-{i}'
            stats=json.loads((path/'case.json').read_text())
            if first is None:first=stats['inputs']
            if stats['inputs']!=first:
                raise ValueError('Shading inputs differ')
            timings.extend(json.loads((path/'still-lighting.json').read_text())['capture_gpu_ms'][16:])
            rows[name]['dedicated'].append(stats['vram']['peak_bytes']/2**20)
        rows[name]['gpu_ms']=np.percentile(timings,[50,95]).tolist()
    for tick in range(64,80):
        y,x,points,control=anchors(tick)
        series={}
        for name in names:
            series[name]=np.stack([reduce_pixels(LAB/f'{name}-{n}',tick,points) for n in repeats])
        baseline=series['neutral'].mean(0)
        for name,shots in series.items():
            r=rows[name]
            mean=shots.mean(0)
            delta=mean-control
            region='close' if tick<=68 else 'fleet'
            r[region+'_mae'].append(float(np.abs(delta).mean()))
            r[region+'_difference'].append(float(np.abs(mean-baseline).mean()))
            r[region+'_scatter'].append(rms(shots-mean))
            if tick<68:
                # This oblique camera sees the lettering aft of the bridge.
                letters=(x>=1180)&(x<1295)&(y>=655)&(y<698)
                bridge=(x>=1050)&(x<1215)&(y>=640)&(y<700)
                r['lettering_mae'].append(float(np.abs(delta[letters]).mean()))
                r['lettering_contrast'].append(float(mean[letters].mean(1).std()))
                r['bridge_scatter'].append(rms(shots[:,bridge]-mean[bridge]))
                r['bridge_change'].append(float(np.abs(mean[bridge]-baseline[bridge]).mean()))
            key=y*W+x
            if tick in (65,66,67,70,71,72,73):
                old,d=previous[name]
                _,a,b=np.intersect1d(key,old,assume_unique=True,return_indices=True)
                r['motion_error'].append(rms(delta[a]-d[b]))
            previous[name]=(key,delta)
        print('frame',tick,len(x),flush=True)
    results={}
    for name,row in rows.items():
        values={k:round(float(np.mean(v)),5) for k,v in row.items() if k not in ('gpu_ms','dedicated')}
        values['gpu_ms']=[round(t,4) for t in row['gpu_ms']]
        values['peak_mib']=round(max(row['dedicated']),2)
        results[name]=values
        print(name,values,flush=True)
    return dict(averages=results,measurements=rows,inputs=first)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cases',nargs='+',choices=SETTINGS)
    p.add_argument('--report',default='surfaces')
    args=p.parse_args()
    cases=args.cases or list(SETTINGS)
    if 'neutral' not in cases:cases=['neutral',*cases]
    if not args.report.replace('-','').isalnum():
        raise ValueError('Report name')
    result=assess(cases)
    (LAB/(args.report+'.json')).write_text(json.dumps(result,indent=2,allow_nan=False))

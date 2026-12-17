"""Standalone fleet and receiver-normalization test. No game or live outputs."""
import hashlib
import json
import struct
import sys
from time import perf_counter
import numpy as np
from atlas_probe import ROOT,b,c,charts
from atlas_lookup import pack
from atlas_conforming import feathered,pigment_bounds
from atlas_mesh import placement,grid

ART=256*256*3*16
WIDTH,HEIGHT=1920,1080
GRIDS=((1,1),(6,3),(12,6))


def metrics(name,masks):
    with np.load(ROOT/(name+'.npz')) as m:
        region=int(m['region'])
        tex=b.rc.q.sample(masks,grid(256,256)/256,region)
        timings={}
        for mode in (1,4):
            elapsed=[]
            for i in range(4):
                start=perf_counter()
                if mode==1:
                    chart,_=charts(m['xyz'],m['uv'],region,m['cuts'],float(m['tile']),None,True)
                    pack(chart)
                else:
                    feathered(m,pigment_bounds(tex),spatial=True)
                elapsed.append((perf_counter()-start)*1000)
            timings[mode]=[elapsed[0],float(np.median(elapsed[1:]))]
    return timings


def settings():
    return {str(p.relative_to(b.OUT.parent)):hashlib.sha256(p.read_bytes()).hexdigest()
            for folder in ('appearance/profiles','curved-layouts')
            for p in sorted((b.OUT.parent/folder).glob('*.json'))}


def prepare(reverse=False,shift=False):
    snapshot=settings()
    if not all(any(k.startswith(folder) for k in snapshot) for folder in ('appearance/profiles','curved-layouts')):
        raise ValueError('Missing settings snapshot')
    (ROOT/'fleet-settings.json').write_text(json.dumps(snapshot))
    geo=np.load(c.OUT/'geometry.npz')
    masks=np.load(ROOT/'masks.npy')
    jobs=[]
    with (ROOT/'fleet.bin').open('wb') as stream:
        stream.write(struct.pack('<II',0x3148534d,0))
        with (ROOT/'mesh.bin').open('rb') as f:
            f.seek(8)
            pixels=f.read(ART)
            if len(pixels)!=ART:
                raise ValueError('Truncated mesh artwork')
            stream.write(pixels)
        for name in ('fca52','fca152'):
            timings=metrics(name,masks)
            _,chart,(hull,atlas,direct)=next(placement(name,geo['xyz'],geo['labels'],masks))
            # Restore metres before packing complete hulls into equal cells.
            with np.load(ROOT/(name+'.npz')) as m:
                span=float(m['tile'])*.67/2
            center=(hull[:,:,:2].max((0,1))+hull[:,:,:2].min((0,1)))/2
            for cols,rows,cold in ([(1,1,True)] if name=='fca52' else [])+[(x,y,False) for x,y in GRIDS]:
                ratio=WIDTH*rows/(HEIGHT*cols)
                extent=np.ptp(hull[:,:,:2],axis=(0,1))*span
                size=max(extent[0]/ratio,extent[1])*.54
                for mode in ((1,4) if (name=='fca52')!=reverse else (4,1)):
                    data=np.concatenate([hull,atlas if mode==1 else direct])
                    data[:,:,:2]=(data[:,:,:2]-center)*span/[size*ratio,size]
                    if shift:
                        data[:,:,1]+=rows/HEIGHT
                    if np.max(abs(data[:,:,:2]))>=1 or np.max(data[:,:,3])>=16384:
                        raise ValueError('Instance escaped cell or face range')
                    layout=chart if mode==1 else np.zeros((1,1,4),'<u2')
                    if cold:
                        # Same geometry and owner; disable only the pigment in this diagnostic input.
                        if mode==1:
                            layout=layout.copy()
                            layout[:,:,2]=0
                        else:
                            data[len(hull):,:,6]=0
                    stream.write(struct.pack('<8I',layout.shape[1],len(layout),len(hull),len(data),mode,cols*rows,cols,rows))
                    stream.write(layout.tobytes())
                    stream.write(data.tobytes())
                    jobs.append(dict(case=name,cold=cold,mode=mode,reverse=reverse,shift=shift,cols=cols,rows=rows,ships=cols*rows,
                                     prep_ms=timings[mode],faces=len(data)-len(hull),
                                     payload=layout.nbytes+data.nbytes+ART))
        stream.seek(4)
        stream.write(struct.pack('<I',len(jobs)))
    (ROOT/'fleet.json').write_text(json.dumps(jobs,indent=2))
    print(len(jobs),'jobs')


def timing(samples):
    if samples.shape!=(159,2) or not np.all(samples[:,1]>samples[:,0]):
        raise ValueError('Invalid GPU timestamps')
    # D3D12 RQT_AbsoluteTime returns microseconds.
    return (samples[:,1]-samples[:,0])/1000


def verify_owners(rows,mask,owner,cols,lines):
    np.testing.assert_array_equal(owner.view('<u4'),np.where(mask,1001+17*rows,0))
    y,x=np.nonzero(mask)
    # Clip-space Y increases upwards, readback rows increase downwards.
    np.testing.assert_array_equal(rows[mask],(HEIGHT-1-y)*lines//HEIGHT*cols+x*cols//WIDTH)


def check():
    jobs=json.loads((ROOT/'fleet.json').read_bytes())
    if settings()!=json.loads((ROOT/'fleet-settings.json').read_text()):
        raise ValueError('Settings or active layouts changed')
    paired={}
    blank={}
    for i,j in enumerate(jobs):
        path=ROOT/f'fleet-{i}.bin'
        if path.stat().st_mtime_ns<(ROOT/'fleet.bin').stat().st_mtime_ns:
            raise ValueError('Stale output')
        ticks=np.fromfile(path,'<u8',count=318).reshape(-1,2)
        durations=timing(ticks)
        j['samples_ms']=durations.tolist()
        j['first_ms']=float(durations[0])
        j['gpu_ms']=np.percentile(durations[39:],[50,95,99,100]).tolist()
        raw=np.memmap(path,'<f4','r',offset=ticks.nbytes,shape=(WIDTH*HEIGHT*10,))
        tail=np.fromfile(path,'<u8',offset=ticks.nbytes+raw.nbytes)
        if len(tail)!=139 or not tail[0]:
            raise ValueError('Missing normalization frequency')
        events=tail[1:].reshape(-1,2)
        if not np.all(events[:,1]>events[:,0]):
            raise ValueError('Invalid normalization timestamps')
        times=(events[:,1]-events[:,0])*1000/tail[0]
        j['normalize_ms']=np.percentile(times[9:],[50,95,99,100]).tolist()
        ref=raw[:WIDTH*HEIGHT*4].reshape(HEIGHT,WIDTH,4)
        src,linear,idx,color,depth,owner=raw[WIDTH*HEIGHT*4:].reshape(6,HEIGHT,WIDTH)
        mask=ref[:,:,2]>0
        rows=np.floor(ref[:,:,2]/16384)
        np.testing.assert_array_equal(idx,rows)
        verify_owners(rows,mask,owner,j['cols'],j['rows'])
        np.testing.assert_array_equal(color.view('<u4'),src.view('<u4'))
        rgba=color.view('u1').reshape(HEIGHT,WIDTH,4)[:,:,[2,1,0,3]]
        expected=np.dstack([ref[:,:,:2],np.zeros_like(rows),mask])
        if abs(rgba.astype(float)-np.rint(255*expected)).max()>1:
            raise ValueError('Unexpected colour')
        np.testing.assert_allclose(depth,np.where(mask,ref[:,:,3],-1234),rtol=0,atol=2e-6)
        np.testing.assert_allclose(linear,np.where(mask,1/(1-ref[:,:,3]),0),rtol=1e-6)
        if j['cold']:
            if np.any(ref[:,:,:2]) or not mask.any():
                raise ValueError('Expected clean hull')
            blank[j['mode']]=ref
            continue
        if j['ships']==1 and j['case']=='fca52':
            np.testing.assert_array_equal(blank[j['mode']][:,:,2:],ref[:,:,2:])
        if len(np.unique(rows[ref[:,:,0]>0]))!=j['ships']:
            raise ValueError('Missing painted ship')
        key=j['case'],j['ships']
        if key in paired:
            prev=paired.pop(key)
            np.testing.assert_array_equal(ref[:,:,2:],prev[:,:,2:])
            reference=ref if j['mode']==1 else prev
            delta=abs(ref[:,:,:2]-prev[:,:,:2])
            j['relative_error']=(delta.sum((0,1),dtype=float)/reference[:,:,:2].sum((0,1),dtype=float)).tolist()
            j['outliers']=int((delta[:,:,0]>.1).sum())
        else:
            paired[key]=ref
        j['covered']=int(mask.sum())
        print(j['case'],j['mode'],j['ships'],j['covered'],j['gpu_ms'],j.get('relative_error'))
    if paired or len(jobs)!=14 or len(blank)!=2:
        raise ValueError('Missing method pair')
    label='shifted' if jobs[0]['shift'] else 'reverse' if jobs[0]['reverse'] else 'forward'
    (ROOT/f'fleet-warm-{label}.json').write_text(json.dumps(jobs,indent=2))


def summarize():
    rows=[]
    for name in ('forward','reverse','shifted'):
        series=json.loads((ROOT/f'fleet-warm-{name}.json').read_bytes())
        selected=[r for r in series if not r['cold']]
        expected={(case,n*m,mode) for case in ('fca52','fca152') for n,m in GRIDS for mode in (1,4)}
        if len(selected)!=len(expected) or {(r['case'],r['ships'],r['mode']) for r in selected}!=expected:
            raise ValueError('Missing paired fixtures')
        if any(r['reverse']!=(name=='reverse') or r['shift']!=(name=='shifted') for r in selected):
            raise ValueError('Mismatched control')
        rows.extend(selected)
    summary=[]
    for cols,lines in GRIDS:
        for mode in (1,4):
            jobs=[r for r in rows if r['ships']==cols*lines and r['mode']==mode]
            warm=[r['samples_ms'][39:] for r in jobs]
            if any(len(v)!=120 for v in warm):
                raise ValueError('Incomplete steady sample')
            summary.append(dict(ships=cols*lines,mode=mode,
                gpu_ms=np.percentile(warm,[50,95,99,100]).tolist(),
                normalizer_median_ms=float(np.median([r['normalize_ms'][0] for r in jobs])),
                preparation_first_repeat_ms=np.median([r['prep_ms'] for r in jobs],axis=0).tolist(),
                upload_bytes=sorted({r['payload'] for r in jobs}),
                additional_visibility_bytes=WIDTH*HEIGHT*16 if mode==4 else 0))
    (ROOT/'fleet-summary.json').write_text(json.dumps(summary,indent=2))
    for row in summary:
        print(row['ships'],row['mode'],row['gpu_ms'])


if __name__=='__main__':
    if sys.argv[1:]==['--summary']:
        summarize()
    elif sys.argv[1:]==['--check']:
        check()
    else:
        prepare('--reverse' in sys.argv,'--shift' in sys.argv)

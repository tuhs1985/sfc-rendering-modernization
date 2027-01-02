"""Independent sample oracle for paired_layers.cpp. Synthetic data, no SFC or UE."""
from itertools import product
import hashlib
import json
from pathlib import Path
import struct
import sys

KINDS=('pre','solid','native','exposed','ordered','wrong','recovery')
CASES=tuple(product((False,True),(0,1),KINDS))
SAMPLES=tuple(product(range(6),range(16),range(8)))
PIXEL=struct.Struct('<4Bf')


def expected(small,history,kind,y,x,sample,shift=0,missing=False):
    # An independent result table, not a sequence of API draw calls. Alpha
    # stays opaque. The sky and both versions of the additive effects write no Z.
    sky=(0,48,96,255,1.)
    if not (2<=x<14 and 2<=y<4 if small else 1<=x<15 and 1<=y<5):
        return sky
    if x<3:
        return (32,48,48,255,.125)
    if kind=='pre':
        return sky
    hull=kind in ('solid','native','recovery')
    if 9<=x<12 and 2<=y<4:
        return (24,60,120,255,.25)  # a second, closer native model
    local=x-shift
    covered=hull and (2<=local<12 or (local in (12,13) and sample%2==local%2))
    back=(0,0,0,255,.5) if covered else sky
    if kind=='solid':
        return back
    if 3<=x<5:
        return back if covered or missing else (144 if history else 48,48,96,255,1.)
    if 5<=x<7:
        if covered:
            return (64,0,0,255,.5)
        return (64,32,64,255,1.) if history else (64,48,96,255,1.)
    if 7<=x<9:
        # Depth-independent native UI. Reversing the last two draws tints it.
        return (40 if kind=='wrong' else 16,32,64,255,back[-1])
    if 9<=x<12:
        return (42,42,0,255,.5) if covered else (42,90,96,255,1.)
    if x in (12,13) and not covered and sample%2==0:
        return (96,48,96,255,1.)
    return back


def reference(small,history,kind):
    if kind not in KINDS:
        raise ValueError('Unknown reference')
    return {s:expected(small,history,kind,*s) for s in SAMPLES}


def decode(raw):
    if len(raw)!=len(CASES)*len(SAMPLES)*PIXEL.size:
        raise ValueError('Incomplete or oversized native fixture')
    pixels=PIXEL.iter_unpack(raw)
    return {key:{s:next(pixels) for s in SAMPLES} for key in CASES}


def verify(frames):
    if set(frames)!=set(CASES):
        raise ValueError('Unmatched native controls')
    for key in CASES:
        truth=reference(*key)
        if frames[key]!=truth:
            at=next((s for s in SAMPLES if frames[key].get(s)!=truth[s]),None)
            raise ValueError(f'{key} sample {at} expected {truth.get(at)}, got {frames[key].get(at)}')
    result=[]
    for small in (False,True):
        def compare(k,left,right,after=None):
            a=frames[small,left,k]
            b=frames[small,right,after or k]
            return sum(a[s]!=b[s] for s in SAMPLES)
        if any(compare(k,0,1) for k in ('pre','solid','native')):
            raise ValueError('Native histories are distinguishable')
        hidden=compare('exposed',0,1)
        order=compare('ordered',0,0,'wrong')
        if not hidden or not order:
            raise ValueError('Missing negative control')
        for history in (0,1):
            if compare('ordered',history,history,'exposed') or compare('native',history,history,'recovery'):
                raise ValueError('Reconstruction or restoration mismatch')
            def column(kind,x):
                samples=frames[small,history,kind]
                return sorted(samples[2,x,i] for i in range(8))
            if column('solid',12)!=column('solid',13) or column('native',12)==column('native',13):
                raise ValueError('Expected a sample-coverage counterexample')
        result.append(dict(view='inset' if small else 'full',hidden_differences=hidden,
                           wrong_order_per_history=order,reconstruction_errors=0,recovery_errors=0))
    return dict(matching_complete_sources=len(result),frames=len(frames),samples=len(frames)*len(SAMPLES),
                views=result,scope='Synthetic native MSAA. No live capture or replacement.')


BRANCHES=tuple(product((0,1),(0,1),(0,1,2,-1,-2),(0,1),(0,1)))
STAMP=struct.Struct('<IIIi4I')


def branch_samples(inset,history,shift,omit,missing):
    kind='exposed' if omit else 'native'
    return {s:expected(inset,history,kind,*s,shift,missing) for s in SAMPLES}


def verify_branch(raw):
    block=PIXEL.size*len(SAMPLES)
    if len(raw)!=len(BRANCHES)*(STAMP.size+3*block):
        raise ValueError('Wrong mirror trace length')
    offset=invisible=exposed=rejected=0
    for seq,(small,history,shift,omit,missing) in enumerate(BRANCHES,1):
        stamp=STAMP.unpack_from(raw,offset)
        offset+=STAMP.size
        mask=1023-(16 if missing else 0)
        if stamp!=(seq,small,history,shift,omit,mask,10-3*omit-missing,1-missing):
            raise ValueError(f'Wrong identity, draw mask or decision on mirror {seq}')
        original=branch_samples(small,history,shift,False,False)
        branch=branch_samples(small,history,shift,omit,missing)
        selected=original if missing else branch
        for name,truth in [('original',original),('branch',branch),('selected',selected)]:
            for s in SAMPLES:
                if PIXEL.unpack_from(raw,offset)!=truth[s]:
                    raise ValueError(f'Mirror {seq} {name} sample {s} differs from reference')
                offset+=PIXEL.size
        if missing:
            rejected+=1
            if not omit and original==branch:
                invisible+=1
            if omit:
                complete=branch_samples(small,history,shift,True,False)
                if complete==branch:
                    raise ValueError('Missing hidden-draw control')
                exposed+=1
        elif omit and original==branch:
            raise ValueError('No exposed region')
    if not 0<invisible<exposed:
        raise ValueError('Missing visible or invisible negative control')
    return dict(branches=len(BRANCHES),sample_pairs=len(BRANCHES)*3*len(SAMPLES),
                rejected=rejected,invisible_omissions=invisible,exposed_omissions=exposed,
                failed_recoveries=0,scope='Known synthetic immediate-context draws only')


EVENT=struct.Struct('<9I')


def sdk_manifest():
    """Expected public notifications for the D3D11 test, including the private target."""
    for inset,history,shift,omit,missing in BRANCHES:
        width,height=(12,2) if inset else (14,4)
        yield (5,1,0,0,0,0,0,0,0)
        yield (6,1,0,0,0,0,0,0,0)
        draws=[
            (1,3,255,32,48,48,1), # opaque prefix
            (2+shift,12+shift,255,0,0,0,4),
            (12+shift,13+shift,85,0,0,0,4),
            (13+shift,14+shift,170,0,0,0,4),
            (9,12,255,24,60,120,2),
            (3,5,255,144 if history else 48,0,0,6),
            (5,7,255,192 if history else 64,0,0,2),
            (9,12,255,42,42,0,3),
            (12,14,85,96,0,0,6),
            (7,9,255,24,0,0,2),
            (7,9,255,16,32,64,8)]
        for i,(left,right,mask,r,g,b,z) in enumerate(draws):
            yield (3,1,r,g,b,85 if history and i==6 else 255,z,0,0)
            top,bottom=(2,4) if i==4 else (1,5)
            kind=2 if i<=4 else 1
            yield (kind,1,mask,left,right,top,bottom,width,height)
            if i==0:
                for j in (1,2):
                    yield (4,j,j+2,0,0,0,0,0,0)
            elif not ((omit and i<=3) or (missing and i==5)):
                yield (kind,2,mask,left,right,top,bottom,width,height)
        for j in (1,2):
            yield (4,j if missing else j+2,j+4,0,0,0,0,0,0)


def sdk_check(raw,versions,callback_mirror=False):
    if len(raw)%EVENT.size:
        raise ValueError('Partial draw callback')
    actual=list(EVENT.iter_unpack(raw))
    reference=list(sdk_manifest())
    if len(actual)!=len(reference):
        raise ValueError('Unexpected callback count')
    version=struct.Struct('<8f')
    updates=0
    for n,(want,got) in enumerate(zip(reference,actual)):
        if want[0]==3:
            # The pinned runtime reports zero length for this whole buffer
            # write. Validate the actual bound GPU version at the next draw.
            start=updates*version.size
            updates+=1
            payload=version.pack(*(v/255 for v in want[2:6]),want[6]/8,0,0,0)
            if versions[start:start+version.size]!=payload:
                raise ValueError(f'Different or missing draw constants at update {updates}')
            want=(3,1,0,0,0,0,updates,0,0)
        elif callback_mirror and want[0] in (1,2) and want[1]==2:
            # Private submissions must be distinguished from application calls.
            want=(want[0]+6,)+want[1:]
        if want!=got:
            raise ValueError(f'Draw trace at event {n} expected {want}, observed {got} in {len(actual)} events')
    if updates*version.size!=len(versions):
        raise ValueError('Unmatched buffer version')
    kinds=[q[0] for q in actual]
    private=kinds.count(7)+kinds.count(8)
    return dict(callbacks=len(actual)-private,private_draws=private,
                indexed=kinds.count(2),draw=kinds.count(1),updates=kinds.count(3),
                unsized_updates=updates,gpu_version_bytes=len(versions),
                versions_sha256=hashlib.sha256(versions).hexdigest(),
                copies=kinds.count(4),clears=kinds.count(5)+kinds.count(6),
                sha256=hashlib.sha256(raw).hexdigest(),scope='Listed D3D11 calls on synthetic targets only')


if __name__=='__main__':
    private=len(sys.argv)==6 and sys.argv[-1]=='--callback-mirror'
    if not private and len(sys.argv) not in (2,3,5):
        raise SystemExit('Expected samples.bin [mirror.bin [events.bin versions.bin [--callback-mirror]]]')
    path=Path(sys.argv[1])
    data=path.read_bytes()
    report=verify(decode(data))
    report['sha256']=hashlib.sha256(data).hexdigest()
    if len(sys.argv)>=3:
        mirror=Path(sys.argv[2]).read_bytes()
        report['mirror']=dict(verify_branch(mirror),sha256=hashlib.sha256(mirror).hexdigest())
    if len(sys.argv)>=5:
        report['sdk']=sdk_check(Path(sys.argv[3]).read_bytes(),Path(sys.argv[4]).read_bytes(),private)
    print(json.dumps(report,indent=2))

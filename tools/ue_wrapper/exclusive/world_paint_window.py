"""Find the first guarded paint opportunity in the sealed CONTACT-003 trace.

A source event is evidence of *ordering*, never evidence that a pixel changed.
No device, native target contents or live process is accessed by this reader.
"""
from pathlib import Path
import json
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from world_encounter import RUN,SOURCE,C,world,require

FIRST=764
COUNT=4875
RECEIPT='a61a207bf81b347b3463a7a967cb821bebe48b0dff41c5fdc3c54c29fade387e'


def bounds(seq,order):
    require(len(order)>1 and all(np.array_equal(seq[index],seq[order[0]]) for index in order[1:])
            and all((a<b).all() for a,b in zip(order,order[1:])),'Unexpected display sequence')


def timing(a,b,hz):
    # Only the low 32 bits of QPC are recorded at the auxiliary call sites.
    usec=((b.astype(np.int64)-a.astype(np.int64))&0xffffffff)*(1.e6/hz)
    require((usec<1.e6).all(),'Unexpected or reversed counter interval')
    return {k:round(float(n),2) for k,n in zip(('min','median','p95','max'),
                                              np.percentile(usec,[0,50,95,100]))}


def check(a,first,count,hz):
    require(a.dtype==np.dtype('<u4') and a.ndim==2 and a.shape[1]==10 and
            first>0 and count>0 and hz>0,'Unexpected contact rows')
    seq=a[:,0]
    name=a[:,1]
    method=a[:,2]
    use=(seq>=first)&(seq<first+count)
    need=np.arange(first,first+count)
    def collect(kind):
        return np.flatnonzero(use&(name==C.NAMES.index(kind)))
    def full(indices):
        require(np.array_equal(seq[indices],need),'Missing, duplicated or unordered event')
        return indices
    def idx(indices):
        return seq[indices]-first
    opens,closed=map(full,(collect('open'),collect('closed')))
    g=collect('gate')
    # POST_SCENE and DRAW_UI are entry observations. DeviceEnd, GuardIn,
    # GuardOut and FlipFull report returns. Closed is the manager return.
    order=(49,44,1,47,45,50,57,55,56,48,53,24,23,58,46)
    gates={site:full(g[method[g]==site]) for site in order}
    require(len(g)==count*len(order) and not len(collect('image')),'Unexpected display or rebind')
    guard,end=gates[55],gates[56]
    lock,release=guard+1,end-1
    require(lock.max()<len(a) and release.min()>=0,'Missing lock boundary')
    bounds(seq,[opens,*[gates[s] for s in order[:8]],lock,release,end,closed,
                *[gates[s] for s in order[9:]]])
    require((a[closed,2]==1).all() and (a[gates[1],3]==1).all() and
            (a[gates[23],3]==1).all() and all((a[gates[s],3]==0).all() for s in (44,45,53)),
            'Failed device, scene or display call')
    image=a[lock,4]
    generation=a[lock,5]
    require((image>0).all() and (generation>0).all() and
            (np.diff(generation.astype(np.int64))>0).all() and
            all(np.array_equal(a[gates[s],4],image) for s in (44,45,50,55,56,53)) and
            np.array_equal(a[closed,9],image),'Inconsistent image or mapping epoch')
    surfaces=collect('surface')
    outer=surfaces[(surfaces>guard[idx(surfaces)])&(surfaces<end[idx(surfaces)])]
    require((a[lock,1:4]==[C.NAMES.index('surface'),14,2]).all() and
            (a[lock,6:]==[0,1,3840,1]).all() and
            (a[release,1:4]==[C.NAMES.index('surface'),15,2]).all() and
            (a[release,6:]==[1,0,0,1]).all(),'Expected guarded 565 back access')
    scope=idx(outer)
    before=a[outer,6].astype(np.int64)
    after=a[outer,7].astype(np.int64)
    require((a[outer,3]==2).all() and (a[outer,4]==image[scope]).all() and
            (a[outer,5]==generation[scope]).all() and (a[outer,9]==1).all() and
            np.isin(method[outer],[14,15]).all() and
            np.array_equal(after-before,np.where(method[outer]==14,1,-1)) and
            np.array_equal(before[1:],after[:-1]) and
            np.array_equal(outer[before==0],lock) and np.array_equal(outer[after==0],release) and
            np.array_equal(a[outer,8],np.where(after,3840,0)),'Changed or broken paint mapping')
    devices,results=collect('device'),collect('result')
    require(len(devices)==len(results) and (seq[devices]==seq[results]).all() and
            (a[devices,2:4]==a[results,2:4]).all() and (devices<results).all() and
            (results<gates[45][idx(results)]).all() and (devices>gates[44][idx(devices)]).all() and
            (a[results,4]==0).all(),'Unmatched or late device work')
    glyph,unlocated=collect('glyph'),collect('glyph_miss')
    for writes in (glyph,unlocated):
        require(((writes>lock[idx(writes)])&(writes<release[idx(writes)])).all(),'Ink outside paint')
    require((a[glyph,2:4]==[28,2]).all() and (a[glyph,4]==image[idx(glyph)]).all()
            and (a[glyph,5]==generation[idx(glyph)]).all(),'Different glyph surface')
    cursor=collect('cursor')
    require(len(cursor)==4*count,'Incomplete cursor access')
    c0,c1,c2,c3=cursor.reshape(count,4).T
    bounds(seq,[gates[48],c0,c1,gates[53],gates[23],c2,c3,gates[58]])
    for ids,m,r,t in ((c0,21,2,0),(c1,21,2,1),(c2,22,1,0),(c3,22,1,1)):
        require((a[ids,2:4]==[m,r]).all() and (a[ids,4]==image).all() and
                (a[ids,6:8]==[0,t]).all(),'Unexpected cursor target or order')
    outside=surfaces[(surfaces<guard[idx(surfaces)])|(surfaces>end[idx(surfaces)])]
    copies=outside[(outside>c0[idx(outside)])&(outside<c1[idx(outside)])]
    tail=outside[outside>gates[58][idx(outside)]]
    require(len(copies)+len(tail)==len(outside) and (a[copies,3]==2).all() and
            (a[tail,3]==1).all() and (seq[tail]==need[-1]).all(),
            'Other surface work before paint or after cursor')
    writers=collect('writer')
    latest=writers[writers>gates[58][idx(writers)]]
    active=writers[writers<=gates[58][idx(writers)]]
    require((method[latest]==18).all() and (seq[latest]==need[-1]).all() and
            (a[latest,3]==1).all() and len(latest)%2==0,'Unrecognized exit writes')
    require(len(tail)==len(latest) and np.array_equal(a[latest,7],np.tile([0,1],len(latest)//2))
            and (a[latest[1::2],8]==1).all() and (latest[::2]<tail[::2]).all()
            and (tail[1::2]<latest[1::2]).all() and (latest<gates[46][-1]).all()
            and np.array_equal(method[tail],np.tile([14,15],len(tail)//2)),'Unmatched front tail')
    require(len(active)%2==0,'Unpaired write')
    opening,returned=active[::2],active[1::2]
    frames=idx(opening)
    require((opening>c0[frames]).all() and (returned<c1[frames]).all() and
            (seq[opening]==seq[returned]).all() and len(set(frames))==len(frames) and
            (a[active,2:4]==[19,2]).all() and (a[active,4]==image[idx(active)]).all()
            and (a[opening,7]==0).all() and (a[returned,7:9]==[1,1]).all(),
            'Other, failed or misplaced surface write')
    return dict(tactical=count,first=int(need[0]),last=int(need[-1]),device_results=len(results),
                guarded_surface_events=len(outer),cursor_surface_events=len(copies),front_tail_accesses=len(tail),
                max_nesting=int(after.max()),matched_pens=len(glyph),unknown_pens=len(unlocated),
                cursor_copies=len(opening),without_cursor_copy=count-len(opening),
                front_tail_pairs=len(latest)//2,guarded_back_paint=True,
                us={label:timing(a[gates[l],5],a[gates[r],5],hz) for label,l,r in (
                    ('device_start_to_guard',44,55),('device_end_to_guard',45,55),
                    ('guarded_paint',55,56),('guard_end_to_flip',56,53))})


def recover():
    root=world.RUN.parent/RUN
    proof=world.LAB/'sample-007'/'results.json'
    require(proof.resolve()==proof and world.sha(proof)==RECEIPT,'Unverified independent world')
    original=json.loads(proof.read_bytes())
    path=root/'source-ops.z'
    meta=root/'source-ops.json'
    require(original['source']==RUN and path.resolve()==path and meta.resolve()==meta and
            world.sha(meta)==original['inputs'][meta.name] and world.sha(path)==SOURCE,'Changed recording')
    info=json.loads(meta.read_bytes())
    require(not info['other_thread'] and info['version']==74,'Unexpected recording')
    data=C.decode(path.read_bytes(),info)
    return check(np.frombuffer(data,'<u4').reshape(-1,10),FIRST,COUNT,info['hz'])


if __name__=='__main__':
    print(json.dumps(recover(),indent=2))

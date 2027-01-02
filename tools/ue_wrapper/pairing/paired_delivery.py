"""Offline audit for the opt-in native/paired presentation experiment.

Only a bounded number of primary-button release times and frame counters are
recorded. Durations are CPU observations, never input contents or scanout.
"""
import bisect
import hashlib
import json
import struct
from collections import Counter
from pairing_timing import LIMIT, ROW, dist, summarize

FLAG = 32
HEAD = struct.Struct('<4I3Q4IQ')
DETAIL = struct.Struct('<8Q')
ACTION = struct.Struct('<4Q')
ACTION_LIMIT = 1024
NATIVE = HEAD.size + LIMIT*DETAIL.size
HOST = NATIVE + ACTION_LIMIT*ACTION.size
TOTAL = HOST + ACTION_LIMIT*ACTION.size


def initialize(token,hz,fixture):
    return HEAD.pack(0x31545053,1,LIMIT,ACTION_LIMIT,hz,int(token[:16],16),int(token[16:],16),
                     0,0,0,int(fixture),0)


def analyze(raw,blob,state,hz,token=None):
    if len(blob)!=TOTAL or len(raw)>ROW.size*LIMIT or len(raw)%ROW.size or hz<=0:
        raise ValueError('Bad delivery trace extent or clock')
    head=HEAD.unpack_from(blob)
    session=f'{head[5]:016x}{head[6]:016x}'
    n,r,faults,fixture,reserved=head[7:]
    if (session=='0'*32 or (token is not None and session!=token) or reserved or
        fixture>1 or head[:7]!=HEAD.unpack(initialize(session,hz,fixture))[:7]):
        raise ValueError('Wrong delivery trace header or binding')
    native=state.get('native_only',False)
    base=summarize(raw,state,hz)
    ms=1000/hz
    errors=Counter()
    if not base['complete']:
        errors['source_trace']+=1
    if faults:
        errors['writer_faults']+=faults
    if max(n,r)>ACTION_LIMIT or (native and r):
        errors['release_count']+=1
    def actions(offset,count):
        values=[]
        for j in range(min(count,ACTION_LIMIT)):
            a,b,prior,shown=ACTION.unpack_from(blob,offset+j*ACTION.size)
            if (not 0<a<=b or (values and a<values[-1][0]) or
                prior>len(raw)//ROW.size or shown>prior):
                errors['release_order']+=1
            values.append((a,b,prior,shown))
        return values
    clicks=actions(NATIVE,n)
    routed=actions(HOST,r)
    priors=[a[2] for a in clicks]
    previous=[0,0,0]
    source_ids=[]
    starts=[]
    present=[]
    native_returns=[]
    frame=markers=0
    stages={k:[] for k in ('native_call','native_effects','after_overlay','ue_queue',
                            'ue_present','age','post_overlay_age')}
    worst=[]
    for index,row in enumerate(ROW.iter_unpack(raw)):
        start,copied,observed,imported,submitted,queued,i,serial=row
        enter,returned,ue,begin,end,slot,epoch,mark=DETAIL.unpack_from(blob,HEAD.size+index*DETAIL.size)
        if not 0<enter<=start<=max(start,copied)<=returned or (native_returns and enter<native_returns[-1]):
            errors['native_span']+=1
        native_returns.append(returned)
        stages['native_call'].append((returned-enter)*ms)
        stages['native_effects'].append((start-enter)*ms)
        stages['after_overlay'].append((returned-start)*ms)
        if serial:
            if slot not in (1,2) or epoch!=previous[slot]+1:
                errors['slot_epoch']+=1
            else:
                previous[slot]=epoch
        elif slot or epoch:
            errors['unused_slot']+=1
        if not queued:
            if any((ue,begin,end,mark)):
                errors['unpaired_present']+=1
            if not native:
                continue
            end=returned
        else:
            if not (frame<ue and max(queued,submitted)<=begin<=end):
                errors['present_span']+=1
            frame=ue
            stages['ue_queue'].append((begin-queued)*ms)
            stages['ue_present'].append((end-begin)*ms)
            if fixture:
                # D3D11 fixture writes RGBA at the end of its effect. The
                # packaged host reads the corresponding pixel after the pass.
                expected=0xff000000 | i | ((bisect.bisect_left(priors,i)&255)<<16)
                if mark==expected:
                    markers+=1
                else:
                    errors['wrong_pixel']+=1
            elif mark:
                errors['unexpected_pixel']+=1
        if present and end<=present[-1]:
            errors['presentation_order']+=1
        age=(end-enter)*ms
        worst.append((age,i))
        stages['age'].append(age)
        stages['post_overlay_age'].append((end-start)*ms)
        source_ids.append(i)
        starts.append(enter)
        present.append(end)
    if any(blob[HEAD.size+len(raw):NATIVE]):
        errors['extra_source']+=1
    # No attempt to match unrelated or missing input by nearest timestamps.
    # A route is usable only when both streams agree one-for-one and in order.
    valid_pair=(not native and r==n and all(a[0]<=b[0] for a,b in zip(routed,clicks)))
    unmatched=0 if native or valid_pair else max(n,r)
    dispatch=[]
    response=[]
    observed=[]
    unresolved=0
    for j,(a,b,prior,_) in enumerate(clicks):
        if valid_pair:
            dispatch.append((a-routed[j][0])*ms)
        # Ignore any source already in flight when the release was received.
        pos=max(bisect.bisect_right(source_ids,prior),bisect.bisect_left(starts,a))
        if pos>=len(starts):
            unresolved+=1
            continue
        observed.append((present[pos]-a)*ms)
        if valid_pair or native:
            response.append((present[pos]-(a if native else routed[j][0]))*ms)
    if fixture and not native and (unmatched or not response or not markers):
        errors['input_proof']+=1
    intervals=[(b-a)*ms for a,b in zip(present,present[1:])]
    return dict(complete=bool(present) and not errors,errors=dict(errors),fixture=bool(fixture),
                frequency=hz,mode='native' if native else 'paired',
                trace_sha256=hashlib.sha256(raw).hexdigest(),delivery_sha256=hashlib.sha256(blob).hexdigest(),
                unique=len(present),markers=markers,repeats=base['repeats'],drops=base['dropped'],
                pending=base['pending'],native_releases=n,host_releases=r,unmatched=unmatched,
                unresolved=unresolved,route_to_native_ms=dist(dispatch),
                input_to_present_ms=dist(response),native_to_present_ms=dist(observed),
                present_intervals_ms=dist(intervals),intervals_over_33ms=sum(t>1000/30 for t in intervals),
                age_over_33ms=sum(t>1000/30 for t in stages['age']),
                age_over_50ms=sum(t>50 for t in stages['age']),
                slowest=[dict(source=i,age_ms=t) for t,i in sorted(worst,reverse=True)[:8]],
                **{name+'_ms':dist(values) for name,values in stages.items()},
                note='CPU QPC. Native present callback entry to unique output present return. '
                'Left release to next distinct source is a proxy, not visible response or scanout. '
                '33 1/3 and 50 ms are reference budgets only. No ship deadline is enforced in B/C.')


def verify(folder,state,hz,original):
    timing=(folder/'image-timing.bin').read_bytes()
    binary=folder/'delivery.bin'
    if binary.stat().st_size!=TOTAL:
        raise ValueError('Invalid delivery recording length')
    report=analyze(timing,binary.read_bytes(),state,hz)
    if report!=original or report!=json.loads((folder/'delivery.json').read_bytes()):
        raise ValueError('Presentation evidence mismatch')
    return report

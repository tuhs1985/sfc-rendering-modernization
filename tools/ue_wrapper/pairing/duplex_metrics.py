"""Join each native simulator decision to its own final UE return, even on a miss."""
import csv
import json
import struct
from collections import Counter
from paired_delivery import DETAIL
from pairing_timing import ROW, dist


def joined(data,hz,delivery):
    """A has no presentation marker. D preserves the receiver's absolute deadline."""
    if hz<=0 or (delivery is not None and len(delivery)>len(data)):
        raise ValueError('Unmatched final image trace')
    frame=present=serial=0
    ue=-1  # First UE render frame can be zero, even with complete Present markers.
    epochs={1:0,2:0}
    results=[]
    for i,r in enumerate(data,1):
        start,finish,deadline,offered,source=map(int,(r['start'],r['finish'],r['deadline'],r['offered'],r['frame']))
        if not (finish>=start>0 and source>frame):
            raise ValueError('Invalid source ordering')
        frame=source
        def ms(t):return t*1000/hz
        result=dict(frame=frame,pose=int(r['pose']),elapsed_ms=float(r['elapsed_ms']),origin=start,
                    deadline=deadline,offered=offered,outcome=int(r['outcome']),
                    inserted=int(r['outcome'])==2 and int(r['members'])==2,
                    decision_ms=ms(finish-start),age_ms=None,extra_ms=None,late=None,end=None,
                    display='unmeasured' if delivery is None else 'unbound')
        results.append(result)
        if delivery is None or i>len(delivery):
            continue
        row,detail=delivery[i-1]
        if not any(row) and not any(detail):
            continue
        t,copy,seen,imported,submitted,queued,idx,seq=row
        _,_,tag,begin,end,slot,epoch,marker=detail
        if t!=finish or i!=idx or marker or detail[0] or detail[1]:
            raise ValueError('Simulator frame/boundary mismatch')
        if not seq:
            if any(row[1:6]) or any(detail):
                raise ValueError('Busy frame reused a presentation')
            result.update(display='busy')
            continue
        if seq!=serial+1 or slot not in epochs or epochs[slot]+1!=epoch or copy<t:
            raise ValueError('Wrong slot, epoch or sequence')
        epochs[slot]=epoch
        serial=seq
        if seen and not imported and submitted:
            if not copy<=seen<=submitted or queued or any(detail[:5]):
                raise ValueError('Invalid superseded slot release')
            result.update(display='superseded')
            continue
        if not end:
            result.update(display='pending')
            continue
        if not (copy<=seen<=imported<=min(queued,submitted) and
                max(queued,submitted)<=begin<=end and present<end and ue<tag):
            raise ValueError('Incorrect cross-process timing order')
        result.update(display='returned',end=end,age_ms=ms(end-start),extra_ms=ms(end-finish),
                      late=end>deadline if offered else None,resolve_ms=ms(copy-t),
                      poll_ms=ms(seen-copy),queue_ms=ms(begin-seen),call_ms=ms(end-begin))
        ue=tag
        present=end
    return results


def summarize(rows,hz):
    ready=[r for r in rows if r['display']=='returned']
    end=[r['end'] for r in ready]
    return dict(frames=len(rows),outcomes=dict(Counter(r['outcome'] for r in rows)),
                inserted=sum(r['inserted'] for r in rows),
                display=dict(Counter(r['display'] for r in rows)),
                display_over_budget=sum(r['late'] is True for r in ready),
                timely_enhanced=sum(r['inserted'] and r['late'] is False for r in ready),
                interval_ms=dist([(b-a)*1000/hz for a,b in zip(end,end[1:])]),
                **{k:dist([r[k] for r in rows if r.get(k) is not None]) for k in
                   ('decision_ms','age_ms','extra_ms','resolve_ms','poll_ms','queue_ms','call_ms')})


def after_exit(rows,hz,exit_ns):
    tail=[r for r in rows if r['origin']*1_000_000_000>exit_ns*hz]
    if (not exit_ns or len(tail)<10 or
        any(r['inserted'] or r['outcome']!=4 or r['display']!='unbound' for r in tail)):
        raise ValueError('No sustained disconnected native fallback after host loss')
    return dict(continued=len(tail),first=tail[0]['frame'],last=tail[-1]['frame'],
                span_ms=(tail[-1]['origin']-tail[0]['origin'])*1000/hz)


def source_departure(state,receipt):
    # Both channels observe the source process handle. If the scene reader
    # polls first, TickRegistry exits normally before the display tick can
    # record PeerGone (9). Neither path permits an ordinary stop signal.
    elapsed=(receipt['end']-receipt['start'])/1e6
    if (not 0<=elapsed<=3000 or receipt['code']!=0 or state['error'] not in (0,9) or
        receipt.get('without_stop') is not True or receipt['prior'] is not None or
        state['consumerAlive']!=-3 or not 0<state['shown']<=state['nativeEvents'] or
        any(state[k] for k in ('stop','invalid','held','controlReady','inputEvents'))):
        raise ValueError('Host did not independently release after producer departure')
    reason='PeerGone' if state['error']==9 else 'CleanExitAfterLoss'
    return dict(observed_exit_ms=elapsed,reason=reason,released=True)


def require_delivery(state,rows):
    if ((state['hostPlaced'],state['width'],state['height'])!=(2,1920,1080) or
        state['nativeEvents']!=state['published']+state['busy'] or
        not 0<state['shown']<=state['published'] or
        any(state[k] for k in ('invalid','error','controlReady','held','inputEvents')) or
        not any(r['display']=='returned' and r['late'] is not None for r in rows)):
        raise ValueError('Missing or invalid isolated fullscreen delivery')


def split_ready(delivery,samples,hz,first,last):
    """Use the earlier CPU observation as an upper bound on fence readiness."""
    measured={}
    for seq,stamp,value in samples:
        if seq!=len(measured)+1 or value<seq or stamp<=0:
            raise ValueError('Incorrect fence-stamp sequence')
        measured[seq]=stamp
    before=0
    upper=[]
    lower=[]
    missed=0
    for row,detail in delivery:
        _,copied,seen,_,_,_,idx,seq=row
        if not first<=idx<=last or not detail[4]:
            continue
        if seq not in measured:
            missed+=1
            continue
        observed=measured[seq]
        if observed<row[0] or seen<copied:
            raise ValueError('Observation predates the simulated resolve')
        before+=observed<=seen
        boundary=max(copied,min(observed,seen))
        upper.append((boundary-copied)*1000/hz)
        lower.append((seen-boundary)*1000/hz)
    return dict(paired=len(lower),missing=missed,observed_before_ue=before,
                to_ready_upper_bound_ms=dist(upper),after_ready_lower_bound_ms=dist(lower))


def disruption(rows,events):
    (a,first),(b,last)=events
    x,y=first['nativeEvents'],last['nativeEvents']
    lost=last['busy']-first['busy']
    if (b-a<.39 or y-x<3 or first['shown']!=last['shown'] or lost<=0 or
        not any(r['inserted'] for r in rows[x:y]) or
        not any(r['display']=='returned' and r['inserted'] for r in rows[y:])):
        raise ValueError('Did not exercise or recover from stalled presentation')
    return dict(hold_ms=1000*(b-a),advanced=y-x,busy=lost,
                inserted=sum(r['inserted'] for r in rows[x:y]),
                late_after_hold=sum(r['late'] is True for r in rows[x:y]),
                superseded=sum(r['display']=='superseded' for r in rows[x:y]),
                max_age_ms=max((r['age_ms'] or 0 for r in rows[x:y]),default=None))


def verify_skips(state,rows,current_only):
    count=sum(r['display']=='superseded' for r in rows)
    if state['skipped']!=count or (count and not current_only):
        raise ValueError('Unaccounted or unexpected superseded frames')


def pump_stats(calls,rows,hz):
    """Intervals at the Slate render callback, including repeated images."""
    if (not calls or hz<=0 or not rows or any(
            a>=b or y<x or j<i or j>i+1 for (a,x,i),(b,y,j) in zip(calls,calls[1:]))):
        raise ValueError('Invalid callback timing')
    last=max((r['end'] or r['origin']) for r in rows)
    times=[t for t,_,_ in calls if rows[0]['origin']<=t<=last]
    if len(times)<2:
        raise ValueError('Missing measured callbacks')
    return dict(calls=len(times),interval_ms=dist([(b-a)*1000/hz for a,b in zip(times,times[1:])]))


def review(folder):
    with (folder/'2/frames.csv').open() as f:
        data=list(csv.DictReader(f))
    hz=json.loads((folder/'2/result.json').read_bytes())['frequency']
    session=json.loads((folder/'trial.json').read_bytes())
    delivery=None
    if session['role']=='D':
        if session['frequency']!=hz:
            raise ValueError('Mismatched source frequency')
        delivery=list(zip(ROW.iter_unpack((folder/'image-timing.bin').read_bytes()),
                          DETAIL.iter_unpack((folder/'host-timing.bin').read_bytes()),strict=True))
    results=joined(data,hz,delivery)
    if delivery and session.get('schedule') and session['fault']!='exit':
        verify_skips(session['final'],results,session['current_only'])
    stats=dict(warmup=summarize([r for r in results if r['elapsed_ms']<0],hz),
               measured=summarize([r for r in results if r['elapsed_ms']>=0],hz))
    if delivery and session.get('fence'):
        with (folder/'final-fence.csv').open() as f:
            samples=[tuple(map(int,(r['sequence'],r['observed'],r['completed']))) for r in csv.DictReader(f)]
        first=next(i for i,r in enumerate(results,1) if r['elapsed_ms']>=0)
        stats['fence']=split_ready(delivery,samples,hz,first,len(results))
    if delivery and session.get('intervals'):
        calls=list(struct.iter_unpack('<QQQ',(folder/'pair-pump.bin').read_bytes()))
        stats['pump']=pump_stats(calls,[r for r in results if r['elapsed_ms']>=0],hz)
    return results,stats

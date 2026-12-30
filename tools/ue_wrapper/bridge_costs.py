"""Offline accounting for the isolated simulator. All wall timestamps are QPC."""
from collections import Counter, defaultdict
from contextlib import contextmanager
import csv
import json
import math
import time
from statistics import median


@contextmanager
def observe_pack(module,rows):
    """Only in the isolated CLI process, while its own service workers exist."""
    if rows is None:
        yield
        return
    original=module.card_header
    def measured(directory,ref,planes):
        started=time.perf_counter_ns()
        cpu=time.thread_time_ns()
        success=False
        try:
            value=original(directory,ref,planes)
            success=True
            return value
        finally:
            if len(rows)<1024:
                record=dict(elapsed_ns=time.perf_counter_ns()-started,
                            cpu_ns=time.thread_time_ns()-cpu,success=success)
                if success:
                    record['pack']=ref
                    try:record['bytes']=(directory/(ref+'.pack')).stat().st_size
                    except OSError:pass
                rows.append(record)
    module.card_header=measured
    try:yield
    finally:module.card_header=original


def p95(values):
    return sorted(values)[math.ceil(.95*len(values))-1]


def utilization(samples,frequency,start,end,attempts):
    # Use only complete intervals inside the timed window. Process CPU counts
    # all its threads; simultaneous GPU engines are reported independently.
    rows=[s for s in samples if start<=s['begin']<=s['end']<=end]
    if (len(rows)<2 or frequency<=0 or attempts<=0 or end<=start
            or any(a['end']>=b['begin'] for a,b in zip(rows,rows[1:]))):
        raise ValueError('Invalid or missing process clock series')
    span=rows[-1]['begin']-rows[0]['begin']
    if span/(end-start)<.8 or max(b['begin']-a['begin'] for a,b in zip(rows,rows[1:]))>frequency*.5:
        raise ValueError('Insufficient sampling coverage')
    elapsed=span/frequency
    ticks=elapsed*1e7   # Kernel CPU times and Windows GPU engine time, 100 ns
    roles={}
    for name in set().union(*(r['counters'] for r in rows)):
        values=[r['counters'].get(name) for r in rows]
        if any(v is None for v in values) or len({(v['pid'],v['created']) for v in values})!=1:
            raise ValueError(f'Lost or changed process {name}')
        cpu=[v['cpu'] for v in values]
        if any(b<a for a,b in zip(cpu,cpu[1:])):
            raise ValueError('CPU counter reset')
        cores=(cpu[-1]-cpu[0])/ticks
        result=dict(cores=cores,cpu_ms_per_attempt=cores*(end-start)*1000/frequency/attempts)
        for counter in ('engines','threads'):
            valid={}
            invalid=[]
            for key in sorted(set().union(*(v[counter] for v in values))):
                series=[v[counter].get(key) for v in values]
                if None in series or any(b<a for a,b in zip(series,series[1:])):
                    invalid.append(key)
                elif series[-1]>series[0]:
                    valid[key]=100*(series[-1]-series[0])/ticks
            result[counter+'_pct']=valid
            result['invalid_'+counter]=invalid
        roles[name]=result
    return dict(roles=roles,intervals=len(rows)-1,span_ms=elapsed*1000,
                fraction=span/(end-start),sample_p95_ms=p95([(r['end']-r['begin'])*1000/frequency for r in rows]))


def stages(frames,receiver,frequency,owners):
    index={}
    for row in receiver:
        if row[:3] in index:
            raise ValueError('Ambiguous receiver identity')
        index[row[:3]]=row
    seen=set()
    late=Counter()
    measurements={'full':defaultdict(list),'timeouts':defaultdict(list),'other':defaultdict(list)}
    joined=missing=0
    budgets=[]
    for r in frames:
        key=(r['frame'],r['sequence'],r['hash'])
        if key in seen:
            raise ValueError('Duplicate source identity')
        seen.add(key)
        limit=r['deadline']
        ticks=limit-r['start']
        # ExtraFrame is two 60 Hz periods with existing adaptive headroom.
        if not (frequency*2+59)//60<=ticks<=frequency*40//1000:
            raise ValueError('Outside unchanged adaptive deadline bounds')
        budgets.append(ticks*1000/frequency)
        timeout=r['outcome']==3
        full=r['outcome']==2 and r['members']==owners
        target=measurements['timeouts' if timeout else 'full' if full else 'other']

        def add(name,a,b):
            if a and b and b>=a:
                target[name].append((b-a)*1000/frequency)

        add('start_to_offer',r['start'],r['offered'])
        add('offer_to_gate',r['offered'],r['entered'])
        add('ready_to_insert',r['ready'],r['inserted'])
        add('insert_to_present',r['inserted'],r['presented'])
        if key not in index:
            if timeout:late['unmatched']+=1
            continue
        _,_,_,source,received,fence,ack,pool,_=index[key]
        offered=r['offered']
        if ((source and offered!=source) or not 0<offered<=received<=ack<=pool
                or (fence and not received<=fence<=ack)):
            raise ValueError('Incompatible receiver clock or offer')
        joined+=1
        if not fence:missing+=1
        add('offer_to_receive',offered,received)
        add('fence_wait',received,fence)
        add('offer_to_fence',offered,fence)
        add('fence_to_ack',fence,ack)
        add('ack_to_pool',ack,pool)
        add('offer_to_pool',offered,pool)
        if timeout:
            stages_seen=[('received',received),('fence_observed',fence),
                         ('ack' if fence else 'ack_without_fence',ack),('pool',pool)]
            late[next((name for name,t in stages_seen if t>limit),'pool_within_budget')]+=1
    result={k:{n:dict(samples=len(x),median=median(x),p95=p95(x)) for n,x in v.items()}
            for k,v in measurements.items()}
    return dict(result,joined=joined,missing_fences=missing,first_late=dict(late),
                budget_ms=[min(budgets),max(budgets)])


def damage_groups(frames,owners):
    groups={name:dict(attempts=0,timeouts=0,full=0) for name in ('none','some','all')}
    for r in frames:
        changes=int(r['damage_changes'])
        if not 0<=changes<=owners:raise ValueError('Impossible damage transition count')
        group=groups['none' if not changes else 'all' if changes==owners else 'some']
        group['attempts']+=1
        group['timeouts']+=int(r['outcome'])==3
        group['full']+=int(r['outcome'])==2 and int(r['members'])==owners
    return groups


def applied_bursts(frames,events,owners):
    """Bracket fleet-wide changes using only complete, unique UE events."""
    index=defaultdict(list)
    for event in events:
        index[event['frame'],event['sequence']].append(event)
    spans=[]
    offered=misses=0
    for frame in frames:
        if int(frame['damage_changes'])!=len(owners):continue
        offered+=1
        misses+=int(frame['outcome'])==3
        rows=index[int(frame['frame']),int(frame['sequence'])]
        if len(rows)!=len(owners) or {(r['owner'],r['revision']) for r in rows}!=owners:continue
        stamps=[r['observed_seconds'] for r in rows]
        if not all(map(math.isfinite,stamps)) or stamps!=sorted(stamps):continue
        spans.append(1000*(stamps[-1]-stamps[0]))
    return dict(offered=offered,matched=len(spans),unknown=offered-len(spans),
                median_span_ms=median(spans) if spans else None,misses=misses)


def damage_cycle(frames,events,owners,plan):
    """Strict equal-work check for the first complete, settled 120-request grid cycle."""
    count=len(owners)
    if (not count or len(set(owners))!=count or len(frames)<120 or len(plan)!=120*count
            or not set(plan)<={2,3}):
        raise ValueError('Need a complete medium/heavy grid cycle')
    window=frames[:120]
    expected={}
    prior=bytes([2])*count  # The simulator warms up every owner at medium.
    for i,row in enumerate(window):
        levels=plan[i*count:(i+1)*count]
        changed=0
        for owner,old,new in zip(owners,prior,levels):
            if old!=new:
                expected[int(row['frame']),int(row['sequence']),owner]=new-1
                changed+=1
        if int(row['damage_changes'])!=changed:
            raise ValueError('Source changes differ from plan')
        if (int(row['damage_medium'])!=levels.count(2) or int(row['damage_heavy'])!=levels.count(3)):
            raise ValueError('Source tiers differ from plan')
        prior=levels
    def binding(event):
        if (not event['qualified'] or event['native_fixed_heavy'] or event['family']!=0
                or event['applied_family']!=0 or event['library_generation']<=0
                or not event['surface_bound'] or not event['surface_layout_key']):
            raise ValueError('Expected a prepared hull with a qualified damage family')
        return event['library_generation'],event['surface_layout_key']
    def warm_bindings(warm):
        if set(warm)!=set(owners) or any(x['applied_tier']!=1 for x in warm.values()):
            raise ValueError('Not all owners warmed up at medium')
        return {key:binding(x) for key,x in warm.items()}
    warm={}
    bindings=None
    writes=[]
    for e in events:
        owner=e['owner'],e['revision']
        if e['frame']<int(window[0]['frame']):
            if bindings is not None:raise ValueError('Out of order warmup event')
            warm[owner]=e
            continue
        if bindings is None:bindings=warm_bindings(warm)
        if e['frame']>int(window[-1]['frame']):continue
        tier=expected.pop((e['frame'],e['sequence'],owner),None)
        if tier is None or e['applied_tier']!=tier:
            raise ValueError('Missing, duplicate or incorrect applied tier')
        if bindings[owner]!=binding(e):
            raise ValueError('Binding changed in the measured cycle')
        n=e.get('materials_updated')
        if n is not None and (type(n)!=int or n<0):
            raise ValueError('Invalid material count')
        writes.append(n)
    if expected:raise ValueError('Missing damage updates during cycle')
    if bindings is None:warm_bindings(warm)
    return dict(matched=len(writes),materials_updated=sum(writes) if writes and None not in writes else None,
                incomplete=sum(int(r['outcome'])!=2 or int(r['members'])!=count for r in window),
                misses=sum(int(r['outcome'])==3 for r in window))


def cycle_intervals(frames,readings,frequency,owners):
    """Compare CPU cycles in the first 12 ms of an offer, never CPU seconds."""
    from bisect import bisect_left
    times=[r[0] for r in readings]
    if (any(r[0]>r[1] for r in readings) or any(a[1]>=b[0] or a[2]>b[2] or a[3]>b[3]
            for a,b in zip(readings,readings[1:]))):
        raise ValueError('Invalid cycle series')
    counts=Counter()
    observed=defaultdict(list)
    for r in frames:
        group='timeouts' if r['outcome']==3 else 'full' if r['outcome']==2 and r['members']==owners else 'other'
        counts[group]+=1
        a=r['offered']
        end=a+frequency*.012
        rows=readings[bisect_left(times,a):bisect_left(times,end)]
        while rows and rows[-1][1]>end:rows.pop()
        if len(rows)<2:continue
        first,last=rows[0],rows[-1]
        span=(last[0]-first[0])*1000/frequency
        if span<8:continue
        observed[group].append((span,last[2]-first[2],last[3]-first[3]))
    result={}
    for name,n in counts.items():
        items=observed[name]
        summary=dict(observed=len(items),unknown=n-len(items))
        if items:
            summary.update(zip(('span_ms','process_cycles','thread_cycles'),map(median,zip(*items))))
        result[name]=summary
    return result


def export_stages(frames,receiver,events,frequency,owners):
    """Sampled Writing is between UE's reservation and RHI publication.

    Never infer the exact time of a transition or the absence of a short one.
    Use only samples within the matching receipt, including its output ID.
    """
    from export_watch import bounds
    grouped=defaultdict(list)
    for row in events:
        grouped[row[3:]].append(row)
    receipts={r[:3]:r for r in receiver}
    groups=defaultdict(list)
    for r in frames:
        key=(r['frame'],r['sequence'],r['hash'])
        group='timeouts' if r['outcome']==3 else 'full' if r['outcome']==2 and r['members']==owners else 'other'
        receipt=receipts.get(key)
        phase=None
        if receipt:
            identity=key+(receipt[8],)
            phase=bounds(grouped.get(identity,()),identity,r['offered'],receipt[4]).get(1)
        groups[group].append((r,phase))
    result={}
    for name,observations in groups.items():
        known=[(r,a,b) for r,q in observations if q for a,b in [q]]
        def ms(values):
            return median(values)*1000/frequency if known else None
        result[name]=dict(observed_writing=len(known),unknown=len(observations)-len(known),
                          writing_after_deadline=sum(b>r['deadline'] for r,a,b in known),
                          first_seen_ms=ms([a-r['offered'] for r,a,b in known]),
                          observed_span_ms=ms([b-a for r,a,b in known]),
                          last_seen_ms=ms([b-r['offered'] for r,a,b in known]))
    return result


def gpu_spans(frames,queries):
    """D3D11 timeline spans can include bubbles. Never substitute a CPU clock."""
    wanted=set(frames)
    samples=[]
    seen=set()
    for frame,frequency,start,end,disjoint in queries:
        if frame in seen or frame not in wanted:
            raise ValueError('GPU frame mismatch')
        seen.add(frame)
        if not disjoint and frequency>0 and 0<start<end:
            samples.append((end-start)*1000/frequency)
    return dict(valid=len(samples),invalid=len(seen)-len(samples),missing=len(wanted-seen),
                median_ms=median(samples) if samples else None,p95_ms=p95(samples) if samples else None)


def split_commits(full,commits,owners):
    first,later=[],[]
    for frame,hz,a,b,invalid,_,_,n,mark in commits:
        if frame not in full or invalid or not hz or not 0<a<b:continue
        if n!=owners or not a<=mark<=b:
            raise ValueError('Invalid owner boundary')
        first.append(1000*(mark-a)/hz)
        if n>1:later.append(1000*(b-mark)/hz/(n-1))
    return dict(first_ms=median(first) if first else None,
                later_per_owner_ms=median(later) if later else None,valid=len(first))


def analyze(output,window,frequency,owners):
    """Recompute the report from either a fresh work directory or retained files."""
    native=output/'native' if (output/'native').is_dir() else output
    frames=[{k:int(v) for k,v in r.items() if k not in ('elapsed_ms','cost_ms')} for r in window]
    start,end=frames[0]['begin'],frames[-1]['finish']
    with (output/'receiver-timing.csv').open() as stream:
        if int(next(stream))!=frequency:
            raise ValueError('Receiver QPC frequency mismatch')
        receiver=[tuple(map(int,row)) for row in csv.reader(stream)]
        timeline=stages(frames,receiver,frequency,owners)
    if (output/'export.csv').is_file():
        with (output/'export.csv').open() as stream:
            events=[tuple(map(int,row)) for row in csv.reader(stream)]
        timeline['export']=export_stages(frames,receiver,events,frequency,owners)
    with (output/'counters.jsonl').open() as stream:
        samples=[json.loads(line) for line in stream]
    cpu=utilization(samples,frequency,start,end,len(frames))
    if set(cpu['roles'])-{'observer'}!={'native','coordinator','ue','receiver'}:
        raise ValueError('Missing simulator processes')
    if (output/'cycles.csv').is_file():
        with (output/'cycles.csv').open() as stream:
            pid,tid,creation=map(int,next(stream).split(','))
            if not any(s['counters']['ue']['pid']==pid and any(k.endswith(f'#{tid}@{creation}')
                       for k in s['counters']['ue']['threads']) for s in samples):
                raise ValueError('Unverified UE cycle thread')
            timeline['cycles']=cycle_intervals(frames,[tuple(map(int,row)) for row in csv.reader(stream)],frequency,owners)
    clocks=[d['graphics_mhz'] for s in samples if start<=s['begin']<=s['end']<=end
            for d in s['devices'] if 'graphics_mhz' in d]
    full={r['frame'] for r in frames if r['members']==owners and r['outcome']==2}
    with (native/'commit.csv').open() as stream:
        commits=[tuple(map(int,row)) for row in csv.reader(stream)]
    spans=gpu_spans(full,[r[:5] for r in commits if r[0] in full])
    wall=[(b-a)*1000/frequency for frame,_,_,_,_,a,b,n,*_ in commits if frame in full and n==owners and b>=a]
    split=split_commits(full,commits,owners) if commits and len(commits[0])==9 else None
    if len(wall)!=len(full) or not spans['valid'] or not timeline['joined']:
        raise ValueError('Missing insertion or receiver timing')
    return dict(stages=timeline,processes=cpu,commit_gpu=spans,owner_gpu=split,
                commit_wall_ms=dict(median=median(wall),p95=p95(wall)),
                graphics_mhz=[min(clocks),median(clocks),max(clocks)] if clocks else None)


def review(folder,*,verify_cycle=False):
    """Recompute a retained measurement without any UE installation or GPU."""
    import struct
    report=json.loads((folder/'report.json').read_text())
    with (folder/'frames.csv').open() as stream:
        window=[r for r in csv.DictReader(stream) if float(r['elapsed_ms'])>=0]
    ordered=[(r[1],r[7]) for r in struct.iter_unpack('<96I',(folder/'rows.bin').read_bytes())]
    owners=set(ordered)
    if not owners or len(owners)!=len(ordered) or len(owners)!=report['seen_owners']:
        raise ValueError('Missing source identities')
    result=analyze(folder,window,report['frequency'],len(owners))
    if result!=report['costs']:
        raise ValueError('Retained cost report does not reproduce')
    if 'damage_changes' in window[0]:
        result['damage_groups']=damage_groups(window,len(owners))
        if (folder/'applied-damage.jsonl').is_file():
            with (folder/'applied-damage.jsonl').open(encoding='utf-8-sig') as stream:
                result['applied_bursts']=applied_bursts(window,map(json.loads,stream),owners)
    if verify_cycle:
        if json.loads((folder/'damage-summary.json').read_text(encoding='utf-8-sig'))['dropped']:
            raise ValueError('Incomplete damage telemetry')
        with (folder/'applied-damage.jsonl').open(encoding='utf-8-sig') as stream:
            result['cycle']=damage_cycle(window,map(json.loads,stream),ordered,(folder/'damage-plan.bin').read_bytes())
    return result


if __name__=='__main__':
    from argparse import ArgumentParser
    from pathlib import Path
    parser=ArgumentParser(description='Check one retained --costs case and report complete UE damage bursts.')
    parser.add_argument('case',type=Path)
    parser.add_argument('--verify-cycle',action='store_true',help='Require exact per-owner damage on a settled grid cycle')
    args=parser.parse_args()
    print(json.dumps(review(args.case,verify_cycle=args.verify_cycle),indent=2))

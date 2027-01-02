"""Read-only B/C comparison. Retain partial runs without promoting them."""
import argparse
import json
from pathlib import Path

import paired_delivery as delivery
import paired_review as review
from pairing_timing import ROW,read_window_stop


def obj(folder,name):
    return json.loads((folder/name).read_bytes())


def contract(b,c):
    if (b.get('presenter_trial'),c.get('presenter_trial'))!=('B','C'):
        raise ValueError('Supply the B control followed by the C trial')
    for key in ('accepted_critical_before','copied_critical_before','copied_sfc_protected_sha256',
                'launcher_settings_before','source_compatibility','full_support_qualification',
                'build_hashes','gate_build_hashes','pipeline_policy','control_addon'):
        if not b.get(key) or b[key]!=c.get(key):
            raise ValueError('Missing or changed control field '+key)
    for key in ('observer','component','extent','timing_check','tactical_pose_capture'):
        if not b['paired_control'].get(key) or b['paired_control'][key]!=c['paired_control'].get(key):
            raise ValueError('Incompatible trial control '+key)
    if (not c['paired_control'].get('transition_check') or
        any(m['paired_control'].get('pointer_check') or m.get('native_output') is not False or
            m.get('original_suppressed') is not False for m in (b,c))):
        raise ValueError('Expected the native-only timing controls')


def focus_intersections(times,windows):
    return [(max(x,a),min(y,b)) for x,y in times for a,b in windows if x<b and a<y]


def phase_end(samples,last,hz,final):
    after=[(review.stamp(s,hz)-last,s['zoom']['foreground']) for s in samples if review.stamp(s,hz)>last]
    first=next((ticks for ticks,role in after if role=='other'),None)
    return dict(unresolved_waits=final['transitionCount']-final['transitionResumed'],
                pending_phase=final['transitionPhase'],retired_source=final['retiredSource'],
                presenter_error=final['error'],post_stop_draw=final['postStopDraw'],
                first_external_focus_ms=first*1000/hz if first is not None else None)


def window_tail(images,state,blob,rows,hz):
    """The enclosing reader checks the full delivery file before this join."""
    if len(blob)<delivery.HEAD.size or hz<=0:
        raise ValueError('Missing delivery clock')
    header=delivery.HEAD.unpack_from(blob)
    token=f'{header[5]:016x}{header[6]:016x}'
    if header[4]!=hz:
        raise ValueError('Stop and delivery clocks differ')
    observed=read_window_stop(images,token,state.get('native_pid'),state.get('host_pid'),state['final'])
    if observed!=state.get('window_stop'):
        raise ValueError('Window stop differs from the supervisor record')
    if not observed:
        return None
    started=[row[0] for row in rows if row[6]==observed['source']]
    if len(started)!=1 or observed['when']<started[0]:
        raise ValueError('Stop cannot be joined to the displayed source')
    return dict(observed,after_source_ms=(observed['when']-started[0])*1000/hz)


def burden(periods,hz,native):
    """Sum simultaneous CPU and memory, never independent percentile values.
    Windows process engine counters measure scheduled work, not GPU wall time.
    """
    roles=('sfc',) if native else ('sfc','ue')
    cpu_time=work=engine=eng_time=0.
    peak=[]
    count=0
    for group in periods:
        for sample in group:
            procs=[sample['processes'].get(k) or {} for k in roles]
            if all(p.get('working_set_bytes') is not None for p in procs):
                peak.append(sum(p['working_set_bytes'] for p in procs))
            count+=1
        for a,b in zip(group,group[1:]):
            dt=(review.stamp(b,hz)-review.stamp(a,hz))/hz
            if not 0<dt<=1/3:
                continue
            def identities(s):
                return [(p.get('pid'),p.get('creation_ticks')) for p in
                        (s['processes'].get(k) or {} for k in roles)]
            ids=identities(a)
            if not all(pid and start for pid,start in ids) or ids!=identities(b):
                continue
            cores=[(b['processes'][k].get('cpu') or {}).get('core_percent') for k in roles]
            if None not in cores:
                cpu_time+=dt
                work+=sum(cores)/100*dt
            def busy(s,k):
                return (s['zoom']['processes'].get(k) or {}).get('running_3d_100ns')
            counters=[(busy(a,k),busy(b,k)) for k in roles]
            if all(x is not None and y is not None and y>=x for x,y in counters):
                engine+=sum(y-x for x,y in counters)/10000
                eng_time+=dt
    return dict(samples=count,core_equivalents=work/cpu_time if cpu_time else None,cpu_observed_s=cpu_time,
                engine_ms_per_second=engine/eng_time if eng_time else None,engine_observed_s=eng_time,
                peak_combined_working_set=max(peak,default=None),**review.resources(periods,native))


def report(folder):
    manifest=obj(folder,'manifest.json')
    result=obj(folder,'result.json')
    state=obj(folder,'presentation.json')
    native=manifest['presenter_trial']=='B'
    if (result['paired_control']!=manifest['paired_control'] or result['presenter_trial']!=manifest['presenter_trial']
            or any(result.get(k) is not True for k in ('original_critical_unchanged','launcher_settings_unchanged',
                                                        'broad_proxy_restored','normal_game_exit'))):
        raise ValueError('Inconsistent trial or incomplete restoration')
    checked=review.read(folder)
    if checked['roster_truncated']:
        raise ValueError('Bounded roster trace truncated')
    images=folder if native else folder/'presentation'
    blob=(images/'delivery.bin').read_bytes()
    rows=list(ROW.iter_unpack((images/'image-timing.bin').read_bytes()))
    hz=state['timing']['frequency']
    samples=[json.loads(line) for line in (folder/'performance/samples.jsonl').read_bytes().splitlines()]
    poses=list(review.read_trace(folder).values())
    focused=review.focus_windows(samples,'sfc' if native else 'ue',hz)
    segments=review.timeline(poses)
    active=focus_intersections(segments,focused)
    def measure(spans):
        groups=[[s for s in samples if x<=review.stamp(s,hz)<=y] for x,y in spans]
        out=review.delivery_window(spans,rows,blob,hz,native)
        out['resources']=burden(groups,hz,native)
        return out
    tactical=measure(active)
    timeline=[measure(focus_intersections([span],focused)) for span in segments]
    views=review.view_spans(poses,focused)
    zoom={k:measure(v) for k,v in views.items() if k.endswith('| maximum')}
    gaps=[dict(before=a[6],after=b[6],ms=(b[0]-a[0])*1000/hz) for a,b in zip(rows,rows[1:]) if b[0]-a[0]>hz/4]
    return dict(run=folder.name,role=checked['role'],disposition=checked['disposition'],
                roster=checked['roster'],poses=len(poses),timing=state['timing'],
                outside_or_boundary_sources=len(rows)-tactical['source'],gaps=gaps,
                focus_tail=phase_end(samples,rows[-1][0],hz,state['final']),
                window_stop=None if native else window_tail(images,state,blob,rows,hz),
                transition=checked['transition'],delivery=checked['delivery'],tactical=tactical,segments=timeline,
                maximum=zoom,views=checked['views'],after_last=checked.get('source_tail'))


def compare(b,c):
    contract(obj(b,'manifest.json'),obj(c,'manifest.json'))
    left,right=report(b),report(c)
    common=sorted(set(left['views']) & set(right['views']))
    def delta(key):
        a,d=left['tactical'][key],right['tactical'][key]
        if a and d:
            return {k:d[k]-a[k] for k in ('median','p95','p99','worst')}
    return dict(B=left,C=right,matched_view_bands=common,
                tactical_age_delta_ms=delta('age_ms'),tactical_interval_delta_ms=delta('present_intervals_ms'),
                note='Each run keeps its original disposition. These are observed differences, not an adoption verdict. '
                     'Camera bands do not establish identical transforms. Input is release to next fresh return. '
                     'Process 3D counters may overlap. Board clocks, utilization and VRAM include other tasks.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('native',type=Path)
    p.add_argument('paired',type=Path)
    args=p.parse_args()
    print(json.dumps(compare(args.native,args.paired),indent=2))

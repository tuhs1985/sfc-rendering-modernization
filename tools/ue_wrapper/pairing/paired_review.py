"""Read-only pairing review. A focus sample brackets a period, not an individual Present."""
import argparse
import json
import re
from pathlib import Path

from audit_zoom import read_trace
from pairing_timing import dist, ROW, summarize
import paired_delivery


def stamp(sample, hz):
    # The performance worker and native observer use Windows QPC in different units.
    return sample['zoom']['begin_ns']*hz//1_000_000_000


def focus_windows(samples, role, hz):
    """Interpolate only between two samples with the same focus. Omit sparse gaps."""
    spans=[]
    for a,b in zip(samples,samples[1:]):
        start,end=stamp(a,hz),stamp(b,hz)
        if end<=start:
            raise ValueError('Non-increasing sampled performance clock')
        if end-start>hz//3 or a['zoom']['foreground']!=role or b['zoom']['foreground']!=role:
            continue
        if spans and spans[-1][1]==start:
            spans[-1]=(spans[-1][0],end)
        else:
            spans.append((start,end))
    return spans


def timeline(poses):
    """Contiguous captured frame IDs only. No inference of mission boundaries."""
    spans=[]
    for i,row in enumerate(poses):
        if not i or row['frame']!=poses[i-1]['frame']+1:
            spans.append((row['offered'],row['offered']))
        else:
            spans[-1]=(spans[-1][0],row['offered'])
    return spans


def owner_sets(poses):
    return sorted([list(p) for p in {(o['owner_epoch'],o['revision']) for r in poses for o in r['instances']}])


def resources(periods,native):
    def collect(getter):
        return dist([v for period in periods for a in period if (v:=getter(a)) is not None])
    report={}
    for role in ('sfc','ue'):
        def process(a):
            return {} if native and role=='ue' else (a['processes'].get(role) or {})
        def engine(a):
            if native and role=='ue':
                return None
            return a['zoom']['processes'].get(role,{}).get('running_3d_100ns')
        ticks=[]
        for period in periods:
            for a,b in zip(period,period[1:]):
                start,end=engine(a),engine(b)
                if start is not None and end is not None and end>=start:
                    ticks.append(end-start)
        report[role]=dict(cpu_core_percent=collect(lambda a:(process(a).get('cpu') or {}).get('core_percent')),
                          working_set_bytes=collect(lambda a:process(a).get('working_set_bytes')),
                          engine_3d_ms=sum(ticks)/10000 if ticks else None,engine_3d_pairs=len(ticks))
    for key in ('graphics_mhz','gpu_percent','vram_used_bytes'):
        report[key]=collect(lambda a:a['gpus'][0].get(key) if len(a['gpus'])==1 else None)
    return report


def window_report(poses,rows,samples,hz,role,native=False):
    """No extrapolation across a focus or missing-pose interval."""
    windows=focus_windows(samples,role,hz)
    spans=[(max(x,a),min(y,b)) for x,y in timeline(poses) for a,b in windows if x<=b and a<=y]
    ms=1000/hz
    sources=[]
    unique=[]
    offers=[]
    ages=[]
    measured=[]
    source_count=shown=lost=pose_count=0
    def periods(values):
        return [(b-a)*ms for a,b in zip(values,values[1:])]
    for start,end in spans:
        frames=[r for r in rows if start<=r[0]<=end]
        available=[r for r in frames if r[7] and r[5] and r[5]<=end]
        active=[r['offered'] for r in poses if start<=r['offered']<=end]
        sources.extend(periods([r[0] for r in frames]))
        unique.extend(periods([r[5] for r in available]))
        offers.extend(periods(active))
        ages.extend((r[5]-r[0])*ms for r in available)
        measured.append([r for r in samples if start<=stamp(r,hz)<=end])
        source_count+=len(frames)
        shown+=len(available)
        pose_count+=len(active)
        if not native:
            lost+=sum(not r[7] for r in frames)
    return dict(focus=role,spans=len(spans),duration_s=sum(b-a for a,b in spans)/hz,
                tactical_poses=pose_count,source_images=source_count,unique_images=shown,
                full_slots=lost,leaving_or_unobserved=source_count-shown-lost if not native else None,
                pose_ms=dist(offers),source_ms=dist(sources),unique_ms=dist(unique),
                over_33_3ms=sum(t>33.3 for t in unique) if unique else None,age_ms=dist(ages),
                resources=resources(measured,native))


def startup_activity(samples,rows,hz,native_pid,host_pid):
    """One-image startup only. Measure SFC separately after the first native return."""
    if len(rows)!=1 or not native_pid or not host_pid or native_pid==host_pid:
        return None
    # Keep first-frame initialization out of the wait. Clip at the first
    # change of foreground, including an unrelated window or an empty queue.
    since=rows[0][0]+hz//2
    phases={'waiting':[],'native_return':[]}
    role='ue'
    previous=None
    identities={}
    for point in samples:
        t=stamp(point,hz)
        if t<since:
            continue
        focus=point['zoom']['foreground']
        if role=='ue' and focus=='sfc':
            role='sfc'
            since=t
            previous=None
        if focus!=role or (role=='sfc' and t-since>4*hz):
            break
        owners={'sfc':native_pid,'ue':host_pid} if role=='ue' else {'sfc':native_pid}
        for key,pid in owners.items():
            proc=point['processes'].get(key) or {}
            created=proc.get('creation_ticks')
            if proc.get('pid')!=pid or not created or identities.setdefault(key,created)!=created:
                break
        else:
            spans=phases['waiting' if role=='ue' else 'native_return']
            if previous is None or t-previous>hz//3:
                spans.append([])
            elif t<=previous:
                raise ValueError('Non-increasing startup sample clock')
            spans[-1].append(point)
            previous=t
            continue
        break  # A changed process identity ends the observation.

    def measure(spans,native):
        periods=[s for s in spans if len(s)>=2]
        if not periods:
            return None
        elapsed=sum(stamp(s[-1],hz)-stamp(s[0],hz) for s in periods)
        data=resources(periods,native)
        keys=('sfc',) if native else ('sfc','ue')
        return dict(sampled_ms=round(1000*elapsed/hz,3),sample_pairs=sum(len(s)-1 for s in periods),
                    **{k:data[k] for k in keys})
    waiting=measure(phases['waiting'],False)
    if waiting:
        return dict(waiting=waiting,native_return=measure(phases['native_return'],True),
                    note='Sampled process CPU and cumulative 3D counter deltas. Excludes the first 500 ms, '
                         'sparse intervals and focus transitions. Native return covers up to four seconds.')


def source_tail(samples,rows,hz,result,doc):
    """Measure how long the original SFC process was sampled after its last source.

    This is a lower bound on process lifetime. Recording can stop while SFC
    continues running, so this cannot establish a quit request or excuse a stall.
    """
    pid=result.get('target_pid')
    if len(rows)<2 or not pid or doc.get('native_pid',pid)!=pid:
        return None
    end=rows[-1][0]  # Count the last native offer even if UE had no free slot.
    previous=identity=None
    count=0
    for sample in samples:
        t=stamp(sample,hz)
        current=sample['processes'].get('sfc') or {}
        created=current.get('creation_ticks') if current.get('pid')==pid else None
        if t<=end:
            if count:
                raise ValueError('Non-increasing end sample clock')
            previous,identity=t,created
            continue
        if previous is None or not identity:
            return None
        if created!=identity or not 0<t-previous<=hz//3:
            break
        count+=1
        previous=t
    if not count:
        return None
    final=doc['final']
    return dict(last_observed_sfc_ms=round((previous-end)*1000/hz,3),samples_after_source=count,
                normal_game_exit=result.get('normal_game_exit'),
                watchdog_after_input=bool(doc.get('requested') and final.get('command')==1 and final['error']==8),
                note='Last contiguous sample of SFC after last recorded native image. Quit time unknown.')


def startup_log(path):
    """The client can draw after recovery. Native markers never count as paired images."""
    result=dict(second_attempt=None,second_present=None,app_notice_delivered=False,brief_return=None)
    if not path.is_file():
        return result
    pattern=re.compile(r'SFC paired second Present (entered|returned) gap_ms=(\d+) stopped=([01]) '
                       r'native_foreground=([01]) recovery_attempt_ms=(-1|\d+)$')
    hits={'entered':[],'returned':[]}
    notices=0
    offered=[]
    with path.open(encoding='utf-8',errors='replace') as stream:
        for line in stream:
            if 'SFC paired' not in line:
                continue
            if 'SFC paired application activation notice delivered, UE foreground.' in line:
                notices+=1
            grant=re.search(r'SFC paired brief focus second return after_ms=(\d+) offered=([01])$',line.rstrip())
            if grant:
                offered.append(dict(after_ms=int(grant[1]),offered=grant[2]=='1'))
            found=pattern.search(line.rstrip())
            if found:
                hits[found[1]].append(found.groups()[1:])
    result['app_notice_delivered']=notices==1
    if len(offered)==1:
        result['brief_return']=offered[0]
    for phase,key in [('entered','second_attempt'),('returned','second_present')]:
        # Ambiguous, missing and historical records remain explicitly unknown.
        if len(hits[phase])!=1:
            continue
        gap,stopped,foreground,attempt=map(int,hits[phase][0])
        result[key]=dict(gap_ms=gap,stopped=bool(stopped),native_foreground=bool(foreground),
                         recovery_attempt_ms=attempt if attempt>=0 else None)
    return result


def transition_report(doc,control,rows,hz):
    """Recheck the last observed wait against the raw native and UE timestamps."""
    enabled=doc.get('transition_check',False)
    final=doc['final']
    count=final.get('transitionCount',0)
    resumed=final.get('transitionResumed',0)
    panels=final.get('transitionPanels',0)
    phase=final.get('transitionPhase',0)
    if type(enabled) is not bool or enabled is not control.get('transition_check',False):
        raise ValueError('Inconsistent transition policy')
    if (phase not in range(4) or min(count,resumed,panels)<0 or count-resumed!=int(bool(phase))
            or (not enabled and (count or panels)) or (panels and not count)):
        raise ValueError('Inconsistent transition counters')
    if not enabled:
        return None
    report=dict(waits=count,resumed=resumed,panels=panels,last=None,events=doc.get('transition_events',[]))
    if not count:
        return report
    last,first,second=(final.get('transition'+k,0) for k in ('Last','First','Second'))
    if (not 0<last<=len(rows) or not rows[last-1][5] or
            (first and (not last<first<=len(rows) or not rows[first-1][5])) or
            (second and (not first<second<=len(rows) or not rows[second-1][5])) or
            bool(second)!=(phase==0) or bool(first)!=(phase in (0,3))):
        raise ValueError('Invalid native sources at transition')
    first_ms=(rows[first-1][0]-rows[last-1][0])*1000/hz if first else None
    second_ms=(rows[second-1][5]-rows[last-1][5])*1000/hz if second else None
    if second and final.get('transitionResumedAt')!=final.get('transitionBlockedAt'):
        raise ValueError('Routed input changed while the transition was disarmed')
    report['last']=dict(before=last,first=first or None,second=second or None,
                        native_gap_ms=first_ms,to_second_output_ms=second_ms,
                        hint_ms=final.get('transitionActionMs'),wait_start_ms=final.get('transitionStartMs'))
    return report


def view_spans(poses,windows):
    """Only group continuously observed poses with the same viewport, hull
    count and distance to the on-axis target. Never guess the ship by slot.
    """
    grouped={}
    previous=first=last=None
    def finish():
        if previous is None or first==last:
            return
        for a,b in windows:
            if max(first,a)<min(last,b):
                grouped.setdefault(previous,[]).append((max(first,a),min(last,b)))
    prior_frame=None
    for pose in poses:
        view,_,rect=pose['camera']
        choices=[]
        for owner in pose['instances']:
            x,y,z=(sum(c*m[3] for c,m in zip(row,owner['model'])) for row in view[:3])
            if z<0:
                choices.append(((x*x+y*y)/(z*z),-z))
        band='no target'
        if choices:
            offset,depth=min(choices)
            band='maximum' if abs(depth-10)<=.001 else str(5*round(depth/5))
            if offset>.01:
                band+=' off axis'
        x,y,w,h=map(int,rect[:4])
        count=len(pose['instances'])
        key=f"{count} {'hull' if count==1 else 'hulls'} | {x},{y} {w}x{h} | {band}"
        if previous!=key or prior_frame is None or pose['frame']!=prior_frame+1:
            finish()
            first=pose['offered']
            previous=key
        prior_frame=pose['frame']
        last=pose['offered']
    finish()
    return grouped


def delivery_window(spans,rows,blob,hz,native):
    """Measure real call boundaries on both sides. An image outside the
    sampled focus interval cannot fill in a missing presentation.
    """
    scale=1000/hz
    intervals=[]
    ages=[]
    calls=[]
    queue=[]
    effects=[]
    ready=[]
    source=shown=lost=longest=0
    offset=0
    for a,b in spans:
        streak=0
        prior=None
        while offset<len(rows):
            entered,returned,_,begin,end,*_=paired_delivery.DETAIL.unpack_from(
                blob,paired_delivery.HEAD.size+offset*paired_delivery.DETAIL.size)
            if entered>b:
                break
            start,copied,observed,imported,submitted,queued,identity,serial=rows[offset]
            offset+=1
            if entered<a:
                continue
            source+=1
            effects.append((start-entered)*scale)
            if native:
                begin,end=entered,returned
            elif not serial:
                lost+=1
                streak+=1
                longest=max(streak,longest)
                continue
            streak=0
            if not end or end>b:
                continue
            shown+=1
            if prior is not None:
                intervals.append((end-prior)*scale)
            prior=end
            ages.append((end-entered)*scale)
            calls.append((end-begin)*scale)
            if not native:
                queue.append((begin-queued)*scale)
                ready.append((observed-copied)*scale)
    return dict(duration_s=sum(b-a for a,b in spans)/hz,source=source,unique=shown,
                full_slots=lost,max_drop_streak=longest,leaving=source-lost-shown,
                present_intervals_ms=dist(intervals),age_ms=dist(ages),effects_ms=dist(effects),
                present_call_ms=dist(calls),queue_ms=dist(queue),copy_to_observation_ms=dist(ready),
                intervals_over_33ms=sum(t>1000/30 for t in intervals),
                age_over_33ms=sum(t>1000/30 for t in ages),age_over_50ms=sum(t>50 for t in ages))


def delivery_summary(folder,doc,control,native,poses,rows,samples,hz):
    if not control.get('timing_check'):
        if 'delivery' in doc:
            raise ValueError('Unexpected timing extension')
        return {}
    if not control.get('timing_receipt') or control.get('pointer_check') or not control.get('tactical_pose_capture'):
        raise ValueError('Unqualified timing configuration')
    evidence=folder if native else folder/'presentation'
    summary=paired_delivery.verify(evidence,dict(doc['final'],native_only=native),hz,doc['delivery'])
    if summary['fixture'] or not summary['complete']:
        raise ValueError('Partial or synthetic delivery evidence')
    blob=(evidence/'delivery.bin').read_bytes()
    focus=focus_windows(samples,'sfc' if native else 'ue',hz)
    spans=[(max(x,a),min(y,b)) for x,y in timeline(poses) for a,b in focus if x<b and a<y]
    def measure(periods):
        return delivery_window(periods,rows,blob,hz,native)
    motion=view_spans(poses,focus)
    roster=json.loads((folder/'zoom-poses.json').read_bytes())
    return dict(delivery=summary,tactical=measure(spans),
                views={key:measure(periods) for key,periods in motion.items()},
                transition=transition_report(doc,control,rows,hz),roster=roster.get('roster',[]),
                roster_truncated=roster.get('roster_limit_reached'),task_switch=doc.get('task_switch'),
                shutdown_focus=doc.get('shutdown_focus'),focus_violations=doc.get('focus_violations'))


def read(folder):
    def obj(file):
        return json.loads((folder/file).read_bytes())
    result=obj('result.json')
    doc=obj('presentation.json')
    role=result['presenter_trial']
    if role not in ('B','C') or not result.get('final_report_complete') or result['presenter_counters']!=doc['final']:
        raise ValueError('Incomplete trial or inconsistent session counters')
    native=role=='B'
    raw=(folder/('image-timing.bin' if native else 'presentation/image-timing.bin')).read_bytes()
    hz=doc['timing']['frequency']
    counts=summarize(raw,dict(doc['final'],native_only=native),hz)
    if not counts['complete'] or doc['timing']!=dict(counts,frequency=hz):
        raise ValueError('Retained timing did not match the original report')
    rows=list(ROW.iter_unpack(raw))
    # Only a matching display-only trial can omit the passive camera.
    control=result.get('paired_control',{})
    if control.get('tactical_pose_capture') is False:
        if control.get('timing_check') or 'delivery' in doc:
            raise ValueError('Timing comparison requires pose capture')
        if native or control.get('ue_first') is not True or doc.get('ue_first') is not True:
            raise ValueError('Unexpected trial without camera capture')
        final=doc['final']
        loading=doc.get('loading_check',False)
        if (type(loading) is not bool or loading is not control.get('loading_check',False) or
                (not loading and final.get('skipped',0))):
            raise ValueError('Inconsistent loading policy')
        app=doc.get('app_active_check',False)
        if type(app) is not bool or app is not control.get('app_active_check',False) or (app and not loading):
            raise ValueError('Inconsistent application activation policy')
        brief=doc.get('brief_focus_check',False)
        if type(brief) is not bool or brief is not control.get('brief_focus_check',False) or (brief and not app):
            raise ValueError('Inconsistent brief focus policy')
        transition=transition_report(doc,control,rows,hz)
        if transition is not None and not brief:
            raise ValueError('Transition check requires the brief focus comparison')
        activity=tail=None
        perf=folder/'performance/samples.jsonl'
        if perf.is_file():
            with perf.open(encoding='utf-8') as source:
                samples=(json.loads(line) for line in source)
                if len(rows)==1:
                    activity=startup_activity(samples,rows,hz,doc.get('native_pid'),doc.get('host_pid'))
                else:
                    tail=source_tail(samples,rows,hz,result,doc)
        return dict(run=folder.name,role=role,disposition=result['result'],error=final['error'],
                    startup_activity=activity,source_tail=tail,transition=transition,
                    brief_focus_check=brief,focus_events=doc.get('focus_events'),
                    brief_grants=doc.get('brief_grants',0),focus_interval_ms=doc.get('focus_interval_ms'),
                    resume_after=doc.get('resume_after'),focus_stages_ms=doc.get('focus_stages_ms'),
                    loading_check=loading,loading_outputs=counts.get('loading_outputs',0),
                    startup_timeout_s=doc.get('startup_timeout_s'),
                    app_active_check=app,**startup_log(folder/'ReShade.full-support.log'),
                    events=counts['source'],unique_images=counts['unique'],repeats=counts['repeats'],
                    drops=counts['dropped'],total_poses=None,
                    first_gap_ms=(rows[1][0]-rows[0][0])*1000/hz if len(rows)>1 else None,
                    input_enabled=bool(doc.get('requested') and final['command']==1 and counts['unique']>=2),
                    input_events=final['inputEvents'],focus_violations=doc.get('focus_violations'),
                    last_native_focus_ms=doc.get('last_native_focus_ms'),focus_stop=doc.get('focus_stop'),
                    shutdown_focus=doc.get('shutdown_focus'),task_switch=doc.get('task_switch'),
                    startup_observed_ms=doc.get('startup_observed_ms',{}),
                    note='UE-first image and input counters only. Check physical clicks separately.')
    samples=[json.loads(line) for line in (folder/'performance/samples.jsonl').read_bytes().splitlines()]
    poses=list(read_trace(folder).values())
    return dict(run=folder.name,role=role,disposition=result['result'],error=doc['final']['error'],
                **delivery_summary(folder,doc,control,native,poses,rows,samples,hz),
                source_tail=source_tail(samples,rows,hz,result,doc),
                events=counts['source'],drops=counts['dropped'],repeats=counts['repeats'],
                total_poses=len(poses),owners=owner_sets(poses),
                first_last_pose_s=[(r['offered']-rows[0][0])/hz for r in poses[::max(len(poses)-1,1)]],
                focus={r:window_report(poses,rows,samples,hz,r,native) for r in (('sfc',) if native else ('sfc','ue'))},
                note='Same sampled focus on both sides, contiguous pose IDs. GPU engine activity is sampled. '
                     'No exact pose to Present identity, GPU frame duration, photon latency or second-mission conclusion.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('runs',nargs='+',type=Path)
    print(json.dumps([read(f) for f in p.parse_args().runs],indent=2))

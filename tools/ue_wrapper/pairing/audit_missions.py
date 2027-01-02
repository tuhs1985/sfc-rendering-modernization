"""Read the opt-in two-mission trial without affecting admission or presentation."""
import argparse
import hashlib
import json
from pathlib import Path

from audit_zoom import join,ordered,read_trace,record,stats


def intact(epoch):
    return 0<epoch<0x80000000


def boundaries(poses,trace,hz):
    """Require an observed teardown and fresh owners. A gap alone is ambiguous."""
    events=trace.get('roster',[])
    if hz<=0 or trace.get('roster_limit_reached') is not False or [e.get('kind') for e in events] not in (
            ['first intact','empty','first intact'],['first intact','empty','first intact','empty']):
        raise ValueError('Need two starts and the intervening roster retirement')
    a,empty,b=events[:3]
    cut=empty['retired_frame']
    old=empty['last_epoch']
    if not (intact(a['epoch']) and a['epoch']<=old<b['epoch'] and intact(b['epoch']) and
            0<a['frame']<=cut<b['frame']):
        raise ValueError('No fresh intact cohort')
    for start in a,b:
        pose=poses.get(start['frame'])
        if (not pose or pose['offered']!=start['offered'] or
                start['epoch'] not in {i['owner_epoch'] for i in pose['instances']}):
            raise ValueError('Roster start does not match a recorded pose')
    observed=sorted(poses.values(),key=lambda p:p['frame'])
    ordered(observed,('frame','sequence','offered'))
    for p in observed:
        first=p['frame']<=cut
        if any((i['owner_epoch']<=old)!=first for i in p['instances'] if intact(i['owner_epoch'])):
            raise ValueError('Intact owner crossed a roster boundary')
    last=max(p['offered'] for p in observed if p['frame']<=cut)
    new=min(p['offered'] for p in observed if p['frame']>cut)
    if new-last<hz:
        raise ValueError('No one-second interruption between the rosters')
    if len(events)==4 and (events[3]['retired_frame']<observed[-1]['frame'] or events[3]['last_epoch']<b['epoch']):
        raise ValueError('Inconsistent final retirement')
    return dict(retired_frame=cut,last_epoch=old,first_intact_frames=[a['frame'],b['frame']],
                pose_gap_ms=1000*(new-last)/hz,enhanced_reset=None)


def budgets(poses,trace,offers,hz,*,native=None):
    result=boundaries(poses,trace,hz)
    ordered(offers,('frame','sequence','start','offered','presented'))
    cut=result['retired_frame']
    # The ticket identifies the first native draw asking for the cohort. The
    # pose lists only prepared members. Keep those facts independent of which
    # members actually rendered. Never add a later pose to an earlier frame.
    pending={}
    if native and native.get('status')=='observed' and native.get('omitted')==0:
        pending={(o['owner_epoch'],o['revision']):o['last_frame'] for o in native['owners']
                 if o.get('status')=='observed' and o.get('unavailable',0)>0}
    first_seen={}
    for frame in sorted(poses):
        for item in poses[frame]['instances']:
            first_seen.setdefault(item['owner_epoch'],(frame,item['revision']))
    split=sum(r['frame']<=cut for r in offers)
    if not 0<split<len(offers) or offers[split]['start']-offers[split-1]['start']<hz:
        raise ValueError('Need separate intervals of counted requests')
    missions=[]
    valid=True
    for index,rows in enumerate((offers[:split],offers[split:])):
        if not intact(rows[0]['owner']):
            raise ValueError('The first counted request must be an intact ship')
        end=rows[0]['offered']+hz
        early=sum(r['offered']<end for r in rows)
        if early==len(rows):
            raise ValueError('The steady phase was not observed')
        missing=0
        before_pose=[]
        mismatches=[]
        joined=0
        for r in rows:
            if (r['policy']!=2 or r['start']>r['offered'] or r['offered']>r['presented'] or
                    (intact(r['owner']) and (r['owner']>result['last_epoch'])!=bool(index))):
                raise ValueError('Wrong admission policy, clock or ship epoch')
            pose=join(r,poses)
            if not pose:
                missing+=1
            elif (r['owner'],r['revision']) not in {(i['owner_epoch'],i['revision']) for i in pose['instances']}:
                owner,revision=r['owner'],r['revision']
                first,observed=first_seen.get(owner,(0,None))
                if (not intact(owner) or not joined or not pose['instances'] or observed!=revision or
                        first<=r['frame'] or (first>cut)!=bool(index) or
                        pending.get((owner,revision),0)<r['frame']):
                    raise ValueError('Unexpected owner or revision')
                before_pose.append(dict(frame=r['frame'],owner=owner,revision=revision,first_pose=first))
            elif intact(r['owner']):
                joined+=1
            expected=50000 if r['offered']<end else 33333
            if r['adaptive_budget_us']!=expected:
                mismatches.append(r['frame'])
        if not joined:
            raise ValueError('No counter to camera join for an intact ship')
        if mismatches:
            valid=False
        def fallbacks(segment):
            return sum(r['outcome']!=2 for r in segment)
        intervals=[1000*(v['presented']-u['presented'])/hz for u,v in zip(rows,rows[1:])]
        missions.append(dict(first_frame=rows[0]['frame'],startup_offers=early,startup_fallbacks=fallbacks(rows[:early]),
                   steady_frame=rows[early]['frame'],steady_offers=len(rows)-early,steady_fallbacks=fallbacks(rows[early:]),
                   unmatched_poses=missing,requesters_before_pose=before_pose,
                   wrong_budget_count=len(mismatches),wrong_budget_frames=mismatches[:12],
                   pre_effects_intervals_ms=stats(intervals)))
    result.update(missions=missions,enhanced_reset=valid)
    return result


def counted(raw,h,n):
    if not n or len(raw)!=128*n or n!=h['written'] or n!=h['read']:
        raise ValueError('Incomplete native gate trace')
    all_rows=[record(raw[i:i+128]) for i in range(0,len(raw),128)]
    ordered(all_rows,('frame','start'))
    offers=[row for row in all_rows if row['offered']]
    if not offers or len(offers)!=h['requests']:
        raise ValueError('Missing counted offers')
    return offers


def delivery(rows,poses,labels,hz):
    """Admission results. Missing requests and frame gaps never form a streak."""
    zoom={}
    previous=first=0
    longest=[0]
    entered=None
    for row in rows:
        f=row['frame']
        if row['outcome']==2:
            if entered is None:
                entered=f
            previous=0
        else:
            if not previous or f!=previous+1:
                first=f
            if f-first+1>longest[0]:
                longest=[f-first+1,first,f]
            previous=f
        pose=join(row,poses)
        if not pose:
            continue
        view=pose['camera'][0]
        for owner in pose['instances']:
            key=owner['owner_epoch'],owner['revision']
            if not intact(key[0]):
                continue
            x,y,z=(sum(c*m[3] for c,m in zip(r,owner['model'])) for r in view[:3])
            if abs(z+10)<=.001 and x*x+y*y<=.01*z*z:
                zoom.setdefault(key,[]).append(row)
    def tally(series):
        return dict(offers=len(series),misses=sum(q['outcome']!=2 for q in series))
    close=[dict(epoch=k[0],revision=k[1],model=labels.get(k),**tally(v)) for k,v in sorted(zoom.items())]
    return dict(first_inserted_frame=entered,worst_fallback_streak=longest,maximum_on_axis=close,
                first_five_seconds=tally([q for q in rows if q['offered']-rows[0]['offered']<5*hz]))


def match_samples(samples,targets,h):
    from paired_review import stamp
    if targets['sfc']!=h['pid'] or targets['sfc']==targets['ue'] or not targets['ue']:
        raise ValueError('Unrelated performance process')
    previous=0
    live=set()
    for sample in samples:
        when=stamp(sample,h['frequency'])
        if when<=previous:
            raise ValueError('Unordered performance clock')
        previous=when
        for role in ('sfc','ue'):
            process=sample['processes'].get(role)
            if process:
                if process['pid']!=targets[role]:
                    raise ValueError('Different process during performance trace')
                live.add(role)
    if len(live)!=2:
        raise ValueError('Missing performance process')


def match_summary(launcher,saved,size,n):
    if (launcher!=dict(saved,helper_exit=0,helper_error=None) or saved['schema']!='sfc.performance.v1' or
            saved['error'] or saved['stop_reason']!='stop' or saved['bytes']!=size or saved['samples']!=n):
        raise ValueError('Incomplete performance trace')


def details(folder,doc,h,offers,poses,missions):
    """Keep display and ship admission evidence separate. Never approximate display from offers."""
    from paired_review import focus_windows,resources,stamp,timeline
    source=doc['source_inspection']
    labels={(r['owner_epoch'],r['revision']):r['model'] for r in source['native_owner_counters']['owners']}
    profile=(folder/'ue-source/appearance-profile.json').read_bytes()
    quality={key:v for key,v in json.loads(profile)['values'].items() if key.startswith('quality_')}
    perf=folder/'performance'
    raw=(perf/'samples.jsonl').read_bytes()
    samples=[json.loads(s) for s in raw.splitlines()]
    meta=json.loads((perf/'summary.json').read_bytes())
    match_summary(doc['performance_monitor'],meta,len(raw),len(samples))
    match_samples(samples,json.loads((perf/'targets.json').read_bytes()),h)
    hz=h['frequency']
    focus=focus_windows(samples,'sfc',hz)
    for mission in missions:
        start=mission['first_frame']
        rows=[r for r in offers if r['frame']>=start][:mission['startup_offers']+mission['steady_offers']]
        relevant=[poses[r['frame']] for r in rows if r['frame'] in poses]
        spans=[(max(x,a),min(y,b)) for x,y in timeline(relevant) for a,b in focus if max(x,a)<min(y,b)]
        periods=[[s for s in samples if begin<=stamp(s,hz)<=end] for begin,end in spans]
        mission.update(delivery(rows,poses,labels,hz),focused_resources=resources(periods,False),
                       focused_seconds=sum(y-x for x,y in spans)/hz)
    return dict(requested=quality,packed=source['packed_images'],presentation=source['ue_presentation'],
                profile_sha256=hashlib.sha256(profile).hexdigest(),
                scope='A only. Miss counts belong to cohort offers, not individual ships or displayed flashes.')


def audit(folder):
    def obj(name):
        return json.loads((folder/name).read_bytes())
    doc=obj('result.json')
    manifest=obj('manifest.json')
    trace=obj('zoom-poses.json')
    poses=read_trace(folder)
    trial=doc.get('presenter_trial')
    if trial in ('B','C'):
        from paired_review import read
        verified=read(folder)
        result=boundaries(poses,trace,obj('presentation.json')['timing']['frequency'])
        return dict(result,trial=trial,disposition=verified['disposition'])
    meta=obj('NATIVE-GATE-001.json')
    h=meta['header']
    if (doc.get('probe')!='UE-COHORT-REPLACEMENT-001' or doc.get('error') or
            any(doc.get(k) is not True for k in ('normal_game_exit','original_critical_unchanged',
                'launcher_settings_unchanged','broad_proxy_restored','native_output','final_report_complete')) or
            manifest.get('mission_timing') is not True or manifest.get('performance_monitor',{}).get('zoom') is not True or
            h!=doc['native_gate']['header'] or h['pid']!=doc['target_pid'] or h['policy']!=2 or
            h['error'] or h['dropped'] or h['invalid'] or h['partial'] or h['active']):
        raise ValueError('Need an intact, restored enhanced zoom session')
    raw=(folder/'NATIVE-GATE-001.bin').read_bytes()
    n=meta['raw_records']
    if n!=doc['native_gate']['raw_records']:
        raise ValueError('Inconsistent saved gate count')
    offers=counted(raw,h,n)
    native=doc.get('source_inspection',{}).get('native_owner_counters')
    result=budgets(poses,trace,offers,h['frequency'],native=native)
    try:
        result['quality']=details(folder,doc,h,offers,poses,result['missions'])
    except (OSError,ValueError,KeyError,TypeError) as exc:
        # Ancillary clock or quality evidence cannot change the recorded gate policy.
        result['incomplete_delivery_review']=str(exc)
    return dict(result,trial='A',disposition=doc['result'])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    answer=audit(cli.parse_args().folder)
    print(json.dumps(answer,indent=2))
    if answer['enhanced_reset'] is False:
        raise SystemExit('A measured mission budget differs from policy')

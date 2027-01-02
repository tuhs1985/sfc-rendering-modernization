"""Read-only comparison of independent offscreen decision and paired display traces."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
from statistics import median

from duplex_metrics import review,require_delivery
from pairing_timing import dist
from paired_compare import burden
from paired_review import stamp


def read(path):
    return json.loads(path.read_bytes())


def compare_poses(a,d):
    shared=sorted(set(a)&set(d))
    delta=[median(d[f])-median(a[f]) for f in shared]
    return dict(common=len(shared),only_a=sorted(set(a)-set(d)),only_d=sorted(set(d)-set(a)),
                decision_delta_ms=dist(delta),faster_d=sum(x<0 for x in delta))


def match(a,d):
    if (a['role']!='A' or d['role']!='D' or
        any(s['fault']!='none' or not all(s.get(k) for k in
            ('standalone','completed_workload','verified','unchanged','inputs')) for s in [a,d]) or
        any(a[k]!=d[k] for k in ('first','last','level','inputs')) or
        any(a.get(k)!=d.get(k) for k in ('latency','fence','current_only','target_hz','intervals','hide_preview','present_first'))):
        raise ValueError('A and D need matching complete standalone workloads without faults')
    if 'hide_preview' in d and d.get('preview')!=f'1 {int(d["hide_preview"])}':
        raise ValueError('Missing covered preview receipt')
    if 'present_first' in d:
        from duplex_replay import verify_order
        verify_order(d['present_first'],d.get('order',''))
    if 'effective_mode' in a or 'effective_mode' in d:
        from duplex_replay import cadence,effective_mode,verify_schedule
        for s in (a,d):
            mode=effective_mode(s['role'],s['latency'])
            if s.get('effective_mode')!=mode:
                raise ValueError('Changed offscreen control or wrong presenter schedule')
            verify_schedule(mode,s.get('schedule',''))
            if s.get('effective_hz',360)!=cadence(s['role'],s.get('target_hz',360)):
                raise ValueError('Mismatched pacing')


def collect(paths,role):
    poses=defaultdict(list)
    samples=[]
    clocks=[]
    fields=defaultdict(list)
    counts=Counter()
    outcomes=Counter()
    delivery=Counter()
    early=Counter()
    start=Counter()
    warm_tails=[]
    costs=defaultdict(list)
    session_medians=[]
    for directory in paths:
        s=read(directory/'trial.json')
        report=read(directory/'2/report.json')
        pace=directory/'2/offscreen-pacing.txt'
        if pace.read_text().split()[-1]!='effective='+str(s.get('effective_hz',360)):
            raise ValueError('Unverified UE tick limit')
        hz=report['frequency']
        if (not read(directory/'metrics.json').get('trace_verified') or s['role']!=role or
            report['service']['ue_presentation']!=('synthetic-duplex' if role=='D' else 'offscreen') or
            report['service']['ue_exit']!=0 or s['case']['steady_aa_bypass']):
            raise ValueError('Missing session verification')
        data,summary=review(directory)
        rows=[r for r in data if r['elapsed_ms']>=0]
        if role=='D':
            require_delivery(s['final'],rows)
            if s.get('inactive_samples') or not s.get('active_samples'):
                raise ValueError('Lost fullscreen focus')
            counts.update(session_repeats=s['final']['repeats'],session_images=s['final']['shown'])
        if len(rows)!=s['case']['frames']:
            raise ValueError('Changed frame count')
        counts['verified']+=s['verified']['poses_verified']
        start.update(s['case']['mission_budgets'])
        counts['measured']+=len(rows)
        early.update(summary['warmup']['display'])
        counts['warmup_aa_bypass']+=s['case']['warm_aa_bypass']
        fields['first_full_ms'].append(s['case']['first_full_ms'])
        warm_tails.append((directory.name,summary['warmup']['display_over_budget']))
        running=[json.loads(line) for line in (directory/'performance/samples.jsonl').read_bytes().splitlines()]
        run=[a for a in running if rows[0]['origin']<=stamp(a,hz)<=(rows[-1]['end'] or rows[-1]['origin'])]
        samples.append(run)
        clocks.extend(g['graphics_mhz'] for a in run for g in a['gpus'] if g.get('graphics_mhz'))
        ends=[r['end'] for r in rows if r['end']]
        fields['unique_interval_ms'].extend((a-b)*1000/hz for a,b in zip(ends[1:],ends))
        fields['start_interval_ms'].extend((a['origin']-b['origin'])*1000/hz for a,b in zip(rows[1:],rows))
        for r in rows:
            frame=s['first']+r['pose']
            if not s['first']<=frame<=s['last']:
                raise ValueError('Outside pose range')
            poses[frame].append(r['decision_ms'])
            outcomes[r['outcome']]+=1
            delivery[r['display']]+=1
            counts['late']+=r['late'] is True
            counts['timely_enhanced']+=r['late'] is False and r['inserted']
            counts['inserted']+=r['inserted']
            counts['inserted_late']+=r['late'] is True and r['inserted']
            for field in ('decision_ms','age_ms','extra_ms','resolve_ms','poll_ms','queue_ms','call_ms'):
                if r.get(field) is not None:
                    fields[field].append(r[field])
        sc=report['costs']
        for name,group in sc['stages']['full'].items():
            if group and group.get('median') is not None:
                costs[name].append(group['median'])
        if sc['commit_gpu'].get('median_ms') is not None:
            costs['commit_gpu'].append(sc['commit_gpu']['median_ms'])
        session_medians.append(dict(run=directory.name,samples=len(rows),measured=summary['measured']))
    return dict(sessions=session_medians,counts=dict(counts),poses=len(poses),outcomes=dict(outcomes),
                warmup_display=dict(early),warmup_late=warm_tails,budgets=dict(start),delivery=dict(delivery),
                stats={k:dist(v) for k,v in fields.items()},median_of_segment_medians_ms={k:median(x) for k,x in costs.items()},
                resources=burden(samples,hz,False),clocks_mhz=dist(clocks)),poses


def compare(directories):
    pairs=defaultdict(dict)
    inputs=None
    level=None
    for path in directories:
        s=read(path/'trial.json')
        controls=(s['inputs'],s.get('fence'),s.get('latency'),s.get('current_only'),
                  s.get('target_hz'),s.get('intervals'),s.get('hide_preview'),s.get('present_first'))
        if inputs is not None and (controls!=inputs or s['level']!=level):
            raise ValueError('Different inputs within sweep')
        inputs,level=controls,s['level']
        pair=pairs[(s['first'],s['last'])]
        if s['role'] in pair:
            raise ValueError('Duplicate role in interval')
        pair[s['role']]=path
    ordered=[]
    previous=None
    for (first,last),p in sorted(pairs.items()):
        if set(p)!={'A','D'} or (previous is not None and first<=previous):
            raise ValueError('Incomplete or overlapping interval')
        previous=last
        match(read(p['A']/'trial.json'),read(p['D']/'trial.json'))
        ordered.append('AD' if p['A'].name<p['D'].name else 'DA')
    if not pairs:
        raise ValueError('No A/D pairs')
    a,left=collect([p['A'] for p in pairs.values()],'A')
    d,right=collect([p['D'] for p in pairs.values()],'D')
    return dict(order=ordered,scheduled=sum(b-a+1 for a,b in pairs),level=level,A=a,D=d,
                matched=compare_poses(left,right),note='A measures the native insertion decision only. '
                'D additionally measures the paired CPU Present return, never scanout. '
                'Repeat counters are whole-session and include waiting. Intervals never span runs.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('runs',nargs='+',type=Path)
    print(json.dumps(compare(p.parse_args().runs),indent=2))

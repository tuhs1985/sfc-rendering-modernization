"""Read the v65 source and v52 translated counters without changing either proof.

A draw callback describes attempted work. Counts, even equal counts, cannot
attest to individual models, CPU ink, GPU execution or the absence of a hidden
target. This reviewer has no game entry point and issues no graphics calls.
"""
from bisect import bisect_left
from collections import Counter
import argparse
import hashlib
import json
import re

import observation as outer
import draw_visibility as dv
import review_delivery as delivery
from review_observation import audit
from verify_replay import ROOT,LAB,expect


KINDS={dv.PRIMARY:'primary',dv.SECONDARY:'second_pass',dv.ALTERNATE:'alternate',
       dv.UNRESOLVED:'additional'}
FIELDS=('draws','indexed','copies','resolves','maps','scene_checks')


def account(rows,stamps,entries,hz):
    expect(hz>0 and rows and len(stamps)==len(rows)+1,'Incomplete display clock')
    ends=[]
    for i,r in enumerate(rows):
        expect(r.ordinal==i+1 and stamps[i]<r.end<=stamps[i+1] and
               (not r.first or stamps[i]<r.first<=r.end) and
               r.indexed<=r.draws and r.scene_checks<=r.draws,'Mixed display interval')
        ends.append(r.end)
    intervals=Counter()
    source=Counter()
    observed=Counter()
    converted=Counter()
    counts=Counter()
    flags=Counter()
    outside=Counter()
    coverage={}
    first_others=[]
    previous=0
    kinds=Counter()
    for f,ids,cameras,calls,staged,seal in entries:
        expect(f.seq==previous+1 and f.wrappers==len(calls) and f.start<=f.finish and
               f.primary==sum(c.kind==dv.PRIMARY for c in calls),'Broken source stream')
        previous=f.seq
        i=bisect_left(ends,f.finish)
        expect(i<len(rows) and i not in coverage and stamps[i]<f.start,
               'Missing, duplicate or crossed display')
        r=rows[i]
        label='primary' if f.primary else 'other_models' if calls else 'no_models'
        if calls:
            expect(r.matched and r.stage==10 and delivery.survey.paired(r) and not f.faults
                   and f.start<=r.first<=f.finish<=r.resolve and cameras['end'] is not None,
                   f'Incomplete model route at {f.seq}')
            first=0
            for c in calls:
                expect(c.kind in KINDS and c.ordinal==first+1 and
                       f.start<=c.tick<=f.finish,'Mismatched wrapper submission')
                first=c.ordinal
                source[KINDS[c.kind]]+=1
            if f.primary:
                expect(r.first<=f.draw<=f.finish and cameras['begin']==cameras['draw']==cameras['end'],
                       'Unverified primary view')
            elif len(first_others)<16:
                first_others.append([f.seq,r.ordinal,f.frame])
        coverage[i]=(label,f.wrappers)
    delta=[]
    span=[]
    targets=[]
    outside_examples=[]
    extra=0
    for i,r in enumerate(rows):
        label,wrappers=coverage.get(i,('no_scene',0))
        intervals[label]+=1
        observed['presents']+=1
        observed.update({name:getattr(r,name) for name in FIELDS})
        paired=delivery.survey.paired(r) and r.matched and r.stage==10
        if not paired:
            converted['outside_pair']+=r.draws
            if r.errors:
                outside[str(r.errors)]+=1
                if len(outside_examples)<12:
                    outside_examples.append([r.ordinal,r.errors])
            extra+=delivery.interstitial(r)
            continue
        expect(wrappers>0,'A fully paired transfer had no observed model source')
        # This signature proves two conversion quads. It says nothing about
        # the meaning, target or CPU dependencies of the preceding commands.
        converted['mapped_round_trips']+=1
        converted['draws_before_pack']+=r.draws-2
        converted['pack_and_unpack']+=2
        flags[str(r.scene_flags)]+=1
        span.append((r.write-r.read)*1000/hz)
        if label=='primary':
            counts['same' if wrappers==r.draws-2 else 'different']+=1
            counts['unattributed']+=1
            delta.append(r.draws-2-wrappers)
            if r.scene_flags:
                counts['target_risk']+=1
                if len(targets)<16:
                    targets.append(r.ordinal)
        kinds[label]+=1
    expect(observed['draws']==sum(converted[k] for k in
           ('outside_pair','draws_before_pack','pack_and_unpack')) and
           kinds['primary']==intervals['primary'] and kinds['other_models']==intervals['other_models'],
           'Unaccounted display operations')
    return dict(intervals=dict(intervals),observed=dict(observed),conversion=dict(converted),
                source=dict(source),interstitial=extra,primary_counts=dict(counts),
                other_model_examples=first_others,target_examples=targets,paired_target_flags=dict(flags),
                errors_outside_pairs=dict(outside),error_examples=outside_examples,
                translated_minus_wrappers=[min(delta),max(delta)] if delta else None,
                cpu_map_gap_ms=delivery.timing.dist(span),executed_gpu_draws=None,
                world_isolated=False,suppression_allowed=False,
                missing=['operation order and result','all output and input versions','surface write intent',
                         'clears, readback and query coverage','per-operation classification','GPU execution'])


def review(folder):
    checked=audit(folder)
    report=checked['outer']
    raw=outer.storage.load(folder,'outer-scenes')
    owners=outer.storage.load(folder,'owner-draws')
    routes=(folder/'layer-route.bin').read_bytes()
    timing=(folder/'image-timing.bin').read_bytes()
    for name,data in [('layer-route',routes),('image-timing',timing)]:
        expect(hashlib.sha256(data).hexdigest()==checked['display']['hashes'][name+'.bin'],
               'Different display evidence')
    rows=[delivery.survey.Packet(*r) for r in delivery.survey.ROW.iter_unpack(routes)]
    stamps=[s[0] for s in delivery.timing.ROW.iter_unpack(timing)]
    result=account(rows,stamps,dv.journal(raw,owners),report['hz'])
    expect(result['intervals']['primary']==checked['display']['linked_scenes'] and
           result['source']['primary']==report['draws']['primaries'] and
           result['source'].get('alternate',0)+result['source'].get('additional',0)
           ==report['models']['calls'],'Model or display count mismatch')
    result.update(run=folder.name,clock=checked['display']['hashes'],source_digest=report['sha256'])
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('runs',nargs='+')
    args=parser.parse_args()
    for name in args.runs:
        expect(re.fullmatch(r'\d{8}-\d{6}-\d{6}-in-game',name),'Invalid capture name')
        result=review(ROOT/'artifacts/remix-runtime/runs'/name)
        dst=LAB/'fleet-review'/name
        dst.mkdir(parents=True,exist_ok=True)
        (dst/'operations.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
        print(name,result['intervals'],result['primary_counts'],flush=True)

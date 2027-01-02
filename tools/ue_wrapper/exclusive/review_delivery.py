"""Reconcile a passive scene journal with the original SFC present and timing streams.

The paired controls require one route per frame. This experiment additionally
has independent begin/end stamps. Never rewrite its routes or create a pose
from a display. Keep the frozen 5.1 reviewer and its receipts unchanged.
"""
from bisect import bisect_left
from collections import Counter
import hashlib
import json

import observation as outer
from draw_visibility import require
import layer_survey as survey
import pairing_timing as timing


def interstitial(row):
    # Narrow observed signature. No inference of the pixels or meaning of this
    # single unindexed operation. It remains in the operation inventory.
    return (0<row.first<=row.resolve<=row.end and not (row.read or row.write or row.unpack)
            and row[6:21]==(1,0,1,2,2,1,0,1920,1080,8,27,0,0,0,0)
            and (row.scene_checks,row.scene_flags)==(1,66))


def delivery(rows,stamps,scenes,poses,hz):
    require(hz>0 and len(stamps)==len(rows)+1 and poses,'Missing timing or offers')
    for i,row in enumerate(rows,1):
        require(row.ordinal==i and stamps[i-1]<row.end<=stamps[i] and
                (not row.first or stamps[i-1]<row.first<=row.end),'Unpaired route or timestamp')
    ends=[p.end for p in rows]
    indices={}
    between=[]
    flags=Counter()
    previous=None
    initial=final=None
    intervals=[]
    extra_intervals=0
    for f,_,camera in scenes:
        if not f.primary:
            if previous: final=f
            continue
        require(not final and not f.faults and camera['begin'] is not None and
                camera['begin']==camera['draw']==camera['end'],'Incomplete ship scene')
        i=bisect_left(ends,f.finish)
        require(i<len(rows),'Missing display boundary')
        r=rows[i]
        require(stamps[i]<f.start<=r.first<=f.draw<=f.finish<=r.resolve and
                survey.paired(r) and r.stage==10 and r.matched and r.scene_checks,
                'Display and primary scene do not coincide')
        if previous:
            last,j=previous
            require(f.seq==last.seq+1 and f.frame==last.frame+1 and f.epoch==last.epoch
                    and j<i,'Broken tactical sequence or device generation')
            extra_intervals+=i>j+1
            for k in range(j+1,i):
                require(last.finish<rows[k].first and stamps[k+1]<f.start and
                        interstitial(rows[k]),'Unexplained display between tactical frames')
                between.append(rows[k].ordinal)
            intervals.append((stamps[i+1]-stamps[j+1])*1000/hz)
        else:
            initial=i
        flags[r.scene_flags]+=1
        indices[f.frame]=(i,f)
        previous=(f,i)
    require(previous and len(indices)+len(between)==previous[1]-initial+1,
            'Unaccounted route or duplicate tactical frame')
    last=0
    for p in poses:
        number=p['frame']
        require(number>last and number in indices,'Duplicate, stale or unknown tactical offer')
        i,f=indices[number]
        require(rows[i].first<=p['offered']<=f.finish,'Offer outside the matching scene')
        last=number
    return dict(linked_scenes=len(indices),numbered=len(indices)-int(0 in indices),
                linked_poses=len(poses),first_ordinal=initial+1,last_ordinal=previous[1]+1,
                between_scenes=between,scene_flags=dict(flags),can_replace=False,
                with_extra_presents=extra_intervals,
                post_effect_interval_ms=timing.dist(intervals),
                scope='Ship scenes with independently timed presentation. No GPU or UI classification.')


def review(folder,probe_id,trial_label):
    # Match the original layer proof requirements, including the saved receipts
    # and all post-effect rows. Use the independent scene clock for this join.
    def read(stem):
        return json.loads((folder/(stem+'.json')).read_bytes())
    def digest(name):
        return hashlib.sha256((folder/name).read_bytes()).hexdigest()
    meta,result=read('manifest'),read('result')
    info,route,present=read('zoom-poses'),read('layer-route'),read('presentation')
    summary=read('outer-scenes')
    pid=result['target_pid']
    control=meta['layer_observer']
    require(all(x['probe']==probe_id and x['presenter_trial']==trial_label and
                not x['native_output'] and not x['original_suppressed'] for x in (meta,result))
            and pid and pid==route['pid']==result['final']['gamePid']==summary['pid']
            and result['layer_observer']==control and not control['replacement'] and not result['can_replace']
            and control['addon']==digest('SFCRemixReturn.dll')==meta['build_hashes']['SFCRemixReturn.dll'].lower()
            and not meta['ue_executable'] and result['result']=='LAYER_REVIEW_REQUIRED'
            and result['final_report_complete'] and result['final']['startupRestored']
            and result['final']['startupVerified'] and not result['final']['error']
            and result['normal_game_exit'] and result['broad_proxy_restored'] and not result['error']
            and not result['gate_controller_left_running'] and not result['renderer_exit']
            and result['launcher_settings_unchanged'] and result['original_critical_unchanged'],
            'Incomplete native session, presentation or recovery')
    data=(folder/'layer-route.bin').read_bytes()
    images=(folder/'image-timing.bin').read_bytes()
    poses=list(outer.read_poses(folder/'zoom-poses.bin'))
    hz=route['hz']
    state=present['final']
    require(route==result['layer_route'] and not route['fixture'] and not route['other_thread_events']
            and route['thread'] and route['thread']==summary['thread'] and not route['discarded']
            and not info['dropped'] and not info['errors'] and not info['roster_limit_reached']
            and info['records']==len(poses) and info['bytes']==(folder/'zoom-poses.bin').stat().st_size
            and state==result['presenter_counters'] and not state['error'] and not state['shown']
            and not state['held'] and not state['inputEvents'] and hz==result['final']['qpcFrequency']==summary['hz']
            and not any(summary[k] for k in ('dropped','abandoned','orphans','sequence_gaps')),
            'Unusable observer stream or unexpected output')
    original=survey.analyze(data,[p['offered'] for p in poses],hz)
    clock=timing.summarize(images,dict(state,native_only=True),hz)
    require(all(route[k]==v for k,v in json.loads(json.dumps(original)).items()) and
            clock['complete'] and dict(clock,frequency=hz)==present['timing']==result['observed_image_timing'],
            'Source summary changed')
    routes=[survey.Packet(*r) for r in survey.ROW.iter_unpack(data)]
    stamps=[r[0] for r in timing.ROW.iter_unpack(images)]
    raw=outer.storage.load(folder,'outer-scenes')
    missions=meta.get('scene_missions',1)
    require(type(missions) is int and missions in (1,2) and
            meta.get('scene_missions')==result.get('scene_missions'),
            'Inconsistent passive mission request')
    if missions==2:
        from draw_visibility import journal
        from review_turnover import turnover
        require(probe_id=='EXCLUSIVE-SCENE-005' and raw.startswith(outer.storage.CURRENT),
                'Two missions require the origin recorder')
        report=turnover(routes,stamps,journal(raw,outer.storage.load(folder,'owner-draws')),
                        outer.storage.load(folder,'model-draws'),poses,info,hz)
    else:
        report=delivery(routes,stamps,outer.rows(raw),poses,hz)
    report['hashes']={name:digest(name) for name in ('layer-route.bin','zoom-poses.bin','image-timing.bin')}
    return report

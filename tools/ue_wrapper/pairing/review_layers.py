"""Offline B-layers review. Verify the recorded session, never enable rendering."""
import argparse
from bisect import bisect_left
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import layer_survey as survey
import pairing_timing as timing

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from zoom_timing import read_poses


def projected_centres(pose):
    """Model origins in normalized coordinates. This is not a visibility test."""
    def transform(matrix,point):
        return [sum(a*b for a,b in zip(row,point)) for row in matrix]
    view,lens,_=pose['camera']
    result=[]
    for instance in pose.get('instances',()):
        centre=[row[3] for row in instance['model']]
        x,y,_,w=transform(lens,transform(view,centre))
        result.append((instance['owner_epoch'],x/w if w>0 else None,y/w if w>0 else None))
    return result


def timeline(rows,poses,stamps,hz,*,segments=False):
    """Require continuity unless explicitly reporting separate aligned spans."""
    if (not poses or hz<=0 or len(stamps)!=len(rows)+1 or
            any(a>=b for a,b in zip(stamps,stamps[1:]))):
        raise ValueError('Missing warmup, non-monotonic clock or incomplete observation')
    for i,row in enumerate(rows,1):
        # The layer callback runs at Present. The independent post-effects
        # callback for that image follows it. First Present binds the observer.
        if (row.ordinal!=i or not stamps[i-1]<row.end<=stamps[i] or
                (row.first and not stamps[i-1]<row.first<=row.end)):
            raise ValueError('Route and post-effects streams do not align')
    ends=[x.end for x in rows]
    selected=[]
    spans=[]
    gaps=[]
    for pose in poses:
        i=bisect_left(ends,pose['offered'])
        if i==len(rows) or not 0<rows[i].first<=pose['offered']:
            raise ValueError('Outside draw interval')
        if selected:
            previous,last_pose=selected[-1]
            step=rows[i].ordinal-previous.ordinal
            if step<=0 or step!=pose['frame']-last_pose['frame'] or (step!=1 and not segments):
                raise ValueError('Duplicate pose or non-contiguous mission')
            if step>1:
                # Both indices independently bound the hole. Never synthesize
                # its camera, count its latency or join controls across it.
                gaps.append(dict(first_frame=last_pose['frame']+1,last_frame=pose['frame']-1,
                                 first_ordinal=previous.ordinal+1,last_ordinal=rows[i].ordinal-1))
                spans.append(_window(selected,stamps,hz))
                selected=[]
        selected.append((rows[i],pose))
    if not segments:
        return _window(selected,stamps,hz)
    spans.append(_window(selected,stamps,hz))
    return dict(combat=len(poses),segments=spans,gaps=gaps,can_replace=False,
                scope='Independent contiguous camera spans only. Missing poses excluded.')


def _window(selected,stamps,hz):
    scale=1000/hz
    first=selected[0][0].first
    viewports=Counter()
    tests=Counter()
    exceptions=[]
    changes=through=simple=0
    last=None
    times=[]
    centres={}
    read_gaps=[]
    cpu_gaps=[]
    for row,pose in selected:
        viewport=tuple(pose['camera'][2][:4])
        viewports[viewport]+=1
        changed=last is not None and last!=viewport
        changes+=int(changed)
        last=viewport
        times.append(stamps[row.ordinal])
        for owner,x,y in projected_centres(pose):
            if x is not None and (abs(x)>1 or abs(y)>1):
                centres.setdefault(owner,[]).append((pose['frame'],x,y))
        tests[row.scene_checks]+=1
        has_pair=survey.paired(row)
        done=bool(has_pair and row.stage==10 and row.resolves>=2 and row.matched)
        if has_pair:
            read_gaps.append((row.read-row.resolve)*scale)
            cpu_gaps.append((row.write-row.read)*scale)
        through+=int(done)
        if done and row.scene_checks and not row.scene_flags:
            simple+=1
        else:
            exceptions.append(dict(frame=pose['frame'],ordinal=row.ordinal,
                elapsed_s=round((row.end-first)/hz,4),viewport=viewport,viewport_changed=changed,
                scene_flags=row.scene_flags,checks=row.scene_checks,draws=row.draws,
                indexed=row.indexed,stage=row.stage,errors=row.errors,to_buffer=done))
    intervals=[(b-a)*scale for a,b in zip(times,times[1:])]
    outside=[]
    for owner,points in centres.items():
        outside.append(dict(owner=owner,count=len(points),first_frame=points[0][0],last_frame=points[-1][0],
                            min_x=min(p[1] for p in points),max_x=max(p[1] for p in points)))
    return dict(centres_outside=outside,combat=len(selected),first_frame=selected[0][1]['frame'],last_frame=selected[-1][1]['frame'],
            first_ordinal=selected[0][0].ordinal,last_ordinal=selected[-1][0].ordinal,
            seconds=(times[-1]-times[0])/hz,through_buffer=through,single_scene=simple,
            scene_checks=dict(tests),viewport_changes=changes,unique_viewports=len(viewports),
            frequent_viewports=viewports.most_common(3),exceptions=exceptions,
            native_intervals_ms=timing.dist(intervals),over_33_333_ms=sum(t>1000/30 for t in intervals),
            resolve_to_read_ms=timing.dist(read_gaps),read_to_write_ms=timing.dist(cpu_gaps),
            can_replace=False,scope='Native callback intervals only. No scanout, UI semantics or owner proof.')


def review(folder,*,probe_id='PAIRED-LAYERS-001',trial_label='B-layers',segments=False):
    def read(stem):
        return json.loads((folder/(stem+'.json')).read_bytes())
    def sha(name):
        return hashlib.sha256((folder/name).read_bytes()).hexdigest()
    meta,result=read('manifest'),read('result')
    poses_info,route,present=read('zoom-poses'),read('layer-route'),read('presentation')
    pid=result['target_pid']
    control=meta['layer_observer']
    if (any(x['probe']!=probe_id or x['presenter_trial']!=trial_label
            or x['native_output'] or x['original_suppressed'] for x in (meta,result)) or
            not pid or pid!=route['pid'] or pid!=result['final']['gamePid'] or
            result['layer_observer']!=control or control['replacement'] or result['can_replace']
            or control['addon']!=sha('SFCRemixReturn.dll')
            or control['addon']!=meta['build_hashes']['SFCRemixReturn.dll'].lower()
            or meta['ue_executable'] or result['result']!='LAYER_REVIEW_REQUIRED'
            or not result['final_report_complete'] or not result['final']['startupRestored']
            or not result['final']['startupVerified'] or result['final']['error']
            or not result['normal_game_exit'] or not result['broad_proxy_restored'] or result['error']
            or result['gate_controller_left_running'] or result['renderer_exit']
            or not result['launcher_settings_unchanged'] or not result['original_critical_unchanged']):
        raise ValueError('Not a complete native layer trial with verified recovery')
    data=(folder/'layer-route.bin').read_bytes()
    images=(folder/'image-timing.bin').read_bytes()
    poses=list(read_poses(folder/'zoom-poses.bin'))
    hz=route['hz']
    state=present['final']
    if (route!=result['layer_route'] or route['fixture'] or route['other_thread_events']
            or not route['thread'] or route['discarded'] or poses_info['dropped'] or poses_info['errors']
            or poses_info['records']!=len(poses) or poses_info['roster_limit_reached']
            or poses_info['bytes']!=(folder/'zoom-poses.bin').stat().st_size
            or state!=result['presenter_counters'] or state['error'] or state['shown']
            or state['held'] or state['inputEvents'] or hz!=result['final']['qpcFrequency']):
        raise ValueError('Unusable trace or unexpected output')
    summary=survey.analyze(data,[pose['offered'] for pose in poses],hz)
    clock=timing.summarize(images,dict(state,native_only=True),hz)
    if (any(route[k]!=v for k,v in json.loads(json.dumps(summary)).items()) or
            not clock['complete'] or dict(clock,frequency=hz)!=present['timing']
            or present['timing']!=result['observed_image_timing']):
        raise ValueError('Original summary mismatch')
    rows=[survey.Packet(*v) for v in survey.ROW.iter_unpack(data)]
    stamps=[v[0] for v in timing.ROW.iter_unpack(images)]
    report=timeline(rows,poses,stamps,hz,segments=segments)
    report['hashes']={name:sha(name) for name in ('layer-route.bin','zoom-poses.bin','image-timing.bin')}
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    print(json.dumps(review(parser.parse_args().folder),indent=2))

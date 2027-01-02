"""Replay only. No game or coordinator dependencies beyond the closed binary layouts."""
from array import array
from bisect import bisect_left
from collections import Counter
import hashlib
import json
import math
import struct

from .primary import placements, survey
from .recording import require
import operation_trace as op
import work_join

PROBE = 'EXCLUSIVE-WORK-001'
TRIAL = 'B-passive-work'
PAGE = 32
NO_SINGLE_VIEW = 1 | 2 | 32  # Unknown context, deferred context or viewport count other than one.


def verify_trial(manifest, result, route, files):
    """Admission is stricter than simply encountering files named graphics-ops."""
    for source in manifest, result:
        require(source['probe']==PROBE and source['presenter_trial']==TRIAL
                and source['scene_missions']==1 and source['native_output'] is False
                and source['original_suppressed'] is False)
    control = manifest['layer_observer']
    final = result['final']
    require(control==result['layer_observer'] and not control['replacement']
            and not control['suppression'] and control['version']==op.Work.version
            and control['scene']==manifest['passive_scene']==result['scene_observer']
            and control['scene']['schema']==5 and control['scene']['suppression'] is False
            and result['visibility_proven'] is False and result['suppression_allowed'] is False
            and result['outer_scenes']==json.loads(files['outer-scenes.json'])
            and final['qpcFrequency']==route['hz']
            and not manifest['ue_executable'] and result['can_replace'] is False
            and result['result']=='LAYER_REVIEW_REQUIRED'
            and result['outer_status']=='SCENE_REVIEW_REQUIRED'
            and not (result['error'] or result['renderer_exit'] or result['gate_controller_left_running'])
            and final['startupRestored'] and final['startupVerified'] and not final['error']
            and final['gamePid']==result['target_pid']==route['pid'] and not route['fixture'])


def retirement(closed,tail,frames):
    """A separate observation-only audit. Never change the frozen display validator.

    A buffer can be mapped across Presents. The recorder attaches on an existing
    device, so a first unmap with no recorded creation has unknown initial state.
    It cannot stand in for any later map. Every terminal close must have its own
    witnessed open and a later, unique resource destruction.
    """
    stride = op.EVENT.size
    require(closed and tail and not len(closed)%stride and not len(tail)%stride)
    last = op.Event(*op.EVENT.unpack_from(closed,len(closed)-stride))
    require(last.frame==frames and op.OPS[last.op]=='present')
    opened,initial,created,dead,seen = {},set(),set(),set(),set()
    create,destroy,bmap,unmap = (op.OPS.index(k) for k in
                                ('create','destroy','buffer_map','buffer_unmap'))
    # op.analyze already checked the ordering, ranges and display boundaries.
    for row in op.EVENT.iter_unpack(closed):
        kind,key = row[2],row[3]
        if kind==bmap:
            require(key and key not in opened and key not in dead and row[4] and not any(row[5:]))
            seen.add(key)
            opened[key] = (row[0],row[1],row[4])
        elif kind==unmap:
            require(key and key not in dead and not any(row[4:]))
            if opened.pop(key,None) is None:
                require(key not in seen and key not in created)
                initial.add(key)
                seen.add(key)
        elif kind==create:
            require(key and key not in dead and key not in created and key not in seen)
            created.add(key)
        elif kind==destroy:
            require(key and key not in dead and key not in opened)
            dead.add(key)
    require(opened and initial.issubset(opened))
    counts,closures = Counter(),{}
    tick = last.tick
    for row in op.EVENT.iter_unpack(tail):
        stamp,frame,kind,key = row[:4]
        require(frame==frames+1 and stamp>=tick and key and key not in dead and not any(row[4:]))
        tick = stamp
        if kind==unmap:
            require(key in opened and key not in closures)
            start,interval,access = opened.pop(key)
            require(0<start<=last.tick and access==2)
            closures[key] = dict(buffer=key,last_map_interval=interval,last_map_qpc=start,
                                 unmap_qpc=tick,access=access)
        else:
            require(kind==destroy and key not in opened)
            dead.add(key)
            if key in closures:
                closures[key]['destroy_qpc'] = tick
        counts[op.OPS[kind]] += 1
    require(not opened and closures and closures.keys()<=dead)
    return dict(counts),dict(strict_review_passed=False,suppression_allowed=False,
              scope='Offline only. Initial mappings before the first recorded unmap are unknown.',
              last_present_qpc=last.tick,unwitnessed_initial_maps=sorted(initial)[:PAGE],
              initial_count=len(initial),retired_count=len(closures),closures=list(closures.values())[:PAGE])


def open_trace(files, route, receipt, *, retired_buffers=False):
    """Decode the caller's sealed bytes once. Leave v68 and the original probes untouched."""
    meta = json.loads(files['graphics-ops.json'])
    packed = files['graphics-ops.z']
    raw = files['layer-route.bin']
    require(meta==receipt and meta['version']==op.Work.version and meta['capacity']==op.LIMIT
            and 0<meta['peak_pending']<=op.LIMIT and not meta['discarded'] and not meta['other']
            and all(meta[k] and meta[k]==route[k] for k in ('pid','thread','hz'))
            and not route['discarded'] and not route['other_thread_events']
            and 0<route['records']<=survey.LIMIT and len(raw)==route['records']*survey.ROW.size
            and hashlib.sha256(raw).hexdigest()==route['sha256']
            and len(packed)==meta['compressed'])
    data = op.unpack(packed,meta['bytes'])
    end = meta['closed']
    require(hashlib.sha256(data).hexdigest()==meta['sha256']
            and type(end) is int and 0<end<=len(data) and end%op.EVENT.size==0)
    closed = memoryview(data)[:end]
    packets = [survey.Packet(*r) for r in survey.ROW.iter_unpack(raw)]
    stats = op.analyze(closed,packets,ranges=True)
    tail = memoryview(data)[end:]
    if retired_buffers:
        require(not route['fixture'])
        stats['after_present'],stats['retirement'] = retirement(closed,tail,len(packets))
    else:
        stats['after_present'] = op.review_tail(closed,tail,len(packets),route['fixture'])
    return closed,packets,stats


def axis(pose):
    # A change of viewing direction is measurable independently of translation or roll.
    vector = pose[8:11]
    length = math.hypot(*vector)
    if math.isfinite(length) and length>0:
        return tuple(v/length for v in vector)


def camera_summary(fleet,hz):
    """Summarize continuous measurements. A gap or another instance breaks a hold."""
    windows,tracks,previous = [],{},None
    changes = missing = repeated = 0
    initial = turn = None
    for frame,row in fleet.views.items():
        if not row['native_interval'] or not row['pose']:
            previous = None
            continue
        view = list(row['pose'][32:36])
        interval = row['native_interval']['ordinal']
        if view!=previous:
            changes += previous is not None
            if len(windows)<PAGE:
                windows.append(dict(frame=frame,interval=interval,viewport=view))
        previous = view
        direction = axis(row['pose'])
        if direction:
            if initial is None:
                initial = direction
                turn = dict(first_frame=frame,max_degrees=0,max_frame=frame)
            cosine = sum(a*b for a,b in zip(direction,initial))
            angle = round(math.degrees(math.acos(min(1,max(-1,cosine)))),4)
            if angle>turn['max_degrees']:
                turn.update(max_degrees=angle,max_frame=frame)
        measured = list(placements(fleet,row))
        counts = Counter(owner for owner,*_ in measured)
        for owner,revision,_,_,distance,_ in measured:
            if distance is None:
                missing += 1
            elif counts[owner]!=1 or not revision:
                repeated += 1
            else:
                track = tracks.setdefault((owner,revision),[])
                track.append((frame,interval,row['tick'],distance,view))
    summary = []
    for (owner,revision),points in sorted(tracks.items(),key=lambda item:-len(item[1]))[:PAGE]:
        nearest = min(points,key=lambda x:x[3])
        # Longest contiguous stretch within one percent of this owner's observed
        # minimum. Never cross a missing observation or a paused capture clock.
        begin = last = None
        start = stop = nearest
        for point in points:
            f,i,t,d,bounds = point
            if d>nearest[3]*1.01:
                last = None
                continue
            if (last is None or f!=last[0]+1 or i!=last[1]+1 or bounds!=last[4]
                    or not 0<t-last[2]<=hz/4):
                begin = point
            if t-begin[2]>stop[2]-start[2]:
                start,stop = begin,point
            last = point
        summary.append(dict(owner=owner,revision=revision,samples=len(points),
                        first_distance=points[0][3],last_distance=points[-1][3],
                        nearest_distance=nearest[3],nearest_frame=nearest[0],
                        near_span_ms=round((stop[2]-start[2])*1000/hz,3),
                        near_start=start[0],near_end=stop[0]))
    return dict(input=None,views=windows,viewport_changes=changes,view_turn=turn,ranges=summary,
                total_tracks=len(tracks),missing=missing,ambiguous_or_unready=repeated,
                scope='SFC distance to model origins, per unique owner and revision. '
                      'Near means within 1% of observed minimum. No inferred actions or zoom limit.')


def viewport(event):
    values = struct.unpack('<6f',struct.pack('<6I',*event[4:10]))
    if event.a==1 and all(map(math.isfinite,values)) and min(values[2:4])>0:
        return list(values[:4])


def entry(e, prior, view):
    kind = op.OPS[e.op]
    item = dict(operation=kind,qpc=e.tick,flags=e.flags)
    if kind in ('draw','indexed'):
        item.update(color=e.a,depth=e.b,second=e.c,texture_slots_0_1=[e.d,e.e],
                    count=e.f,instances=e.g,first_element=prior.a,first_instance=prior.c,
                    base_vertex=prior.b-(1<<32) if prior.b>=1<<31 else prior.b,
                    viewport=None if e.flags&NO_SINGLE_VIEW else view,owner=None)
    elif kind=='viewport':
        item.update(viewport=view)
    elif kind in ('copy','buffer_copy','region','resolve'):
        item.update(source_resource=e.a,destination_resource=e.b)
    elif kind in ('map','buffer_map'):
        item.update(resource=e.a,access=e.b)
    elif kind=='present':
        item.update(target=e.a)
    else:
        item.update(fields=list(e[3:10]))
    return item


class WorkLog:
    """Keep just the sealed stream and a small index. Decode one page per request."""
    def __init__(self, files, route, receipt, fleet, *, retired_buffers=False):
        self.data,packets,stats = open_trace(files,route,receipt,retired_buffers=retired_buffers)
        self.fleet = fleet
        self.by_interval = {}
        self.index = {}
        for f,row in fleet.views.items():
            if row['native_interval']:
                i = row['native_interval']['ordinal']
                require(1<=i<=len(packets) and i not in self.by_interval)
                self.by_interval[i] = f
        start = 0
        self.viewports = array('I')
        converted = 0
        for events,packet in zip(op.frames(self.data),packets,strict=True):
            i = packet.ordinal
            require(i==len(self.index)+1 and events[-1].frame==i)
            pair = work_join.check_pair(events,packet)
            converted += bool(pair)
            self.index[i] = (start,len(events),bool(pair))
            self.viewports.extend(start+j for j,e in enumerate(events) if op.OPS[e.op]=='viewport')
            start += len(events)
        require(start==stats['events'] and converted==stats['routes'])
        self.summary = {k:stats[k] for k in ('frames','events','counts','draw_ranges','routes',
              'route_failures','different_target_draws','unsupported','after_present','sha256',
              'verified_gpu_execution','suppression_allowed','scope')}
        if retired_buffers:
            self.summary['retirement'] = stats['retirement']
        self.summary.update(primary_intervals=len(self.by_interval),camera=camera_summary(fleet,route['hz']))

    def query(self, args):
        interval = args.get('interval')
        frame = args.get('frame')
        missing = dict(status='unavailable',reason='Select one measured frame or native interval.')
        if (interval is None)==(frame is None):
            return missing
        if frame is not None:
            bound = self.fleet.views.get(frame,{}).get('native_interval')
            if not bound:
                return missing
            interval = bound['ordinal']
        if interval not in self.index:
            return missing
        start,n,paired = self.index[interval]
        offset = args.get('offset',0)
        if not 0<=offset<n:
            return dict(status='unavailable',reason='Page outside the native interval.')
        frame = self.by_interval.get(interval)
        camera = None
        if frame is not None:
            row = self.fleet.views[frame]
            camera = dict(viewport=list(row['pose'][32:36]),qpc=row['tick'])
        # A page can start on a draw whose range and viewport are on earlier pages.
        # Keep just the last preceding viewport update and range.
        stride = op.EVENT.size
        def read(i):
            return op.Event(*op.EVENT.unpack_from(self.data,i*stride))
        cursor = bisect_left(self.viewports,start+offset)
        view = viewport(read(self.viewports[cursor-1])) if cursor else None
        prior = read(start+offset-1) if offset else None
        items = []
        stop = min(n,offset+PAGE)
        for j in range(offset,stop):
            event = read(start+j)
            if op.OPS[event.op]=='viewport':
                view = viewport(event)
            items.append(entry(event,prior,view))
            prior = event
        return dict(status='observed',interval=interval,frame=frame,mission=1 if frame is not None else None,
                    stage='translated native attempts',conversion_matched=paired,camera=camera,
                    first_qpc=read(start).tick,present_qpc=read(start+n-1).tick,total=n,offset=offset,
                    items=items,next_offset=stop if stop<n else None,verified_gpu_execution=False,
                    suppression_allowed=False)

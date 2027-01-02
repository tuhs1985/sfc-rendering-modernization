"""Standalone D control. One Shipping process renders and presents. Never runs SFC."""
import argparse
from contextlib import ExitStack,redirect_stdout
import csv
import ctypes
from datetime import datetime,timezone
from functools import partial
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import bridge_simulator as simulator
import qualify_native_gate as gate
import deferred_library
from performance_monitor import Observer
from zoom_timing import ZoomTrace,read_poses
from experiment_storage import preflight
from stage_host import ROOT,DUPLEX,APP,PRIVATE,inventory,duplex_link
from proof import Bus,header,delivery_trace,TRANSITION_OFFSET,ROW,SIZE,LIMIT,freeze
from duplex_metrics import review,after_exit,disruption,require_delivery,source_departure

LIVE=ROOT/'artifacts/remix-runtime/runs/20261230-204600-307606-in-game'
TRACK=LIVE/'zoom-poses.bin'
PROFILE=LIVE/'ue-source/appearance-profile.json'
LAB=simulator.LAB/'zoom51/pair'
LIBRARY=simulator.LAB/'transfer52'
PACK=LIBRARY/'fleet-warm.json'
SOURCES=[LAB/'kff-source.json',LAB/'fca-source.json']
FIXTURE=DUPLEX/'bin/simulator.exe'
PACKAGE=DUPLEX/'package/Windows'
RENDERER=PACKAGE/APP
PINS={TRACK:'85fe3b387a9354e8546f544c36c01edf29fc377d2ea4cec354dfbc78352cf72d',
      PROFILE:'b958bd6889f1e0be3e39cf6ffa49ae3c0f70b8cc6c83a439e97058eeea7c60e7',
      SOURCES[0]:'fb55b440093948909088851dc6a5aeea40a94fad0ec239d7d987759be2fe0e02',
      SOURCES[1]:'bb25c047f19f209177574d725a6e4cc4f91b0ec7ba252919a40322d4e404cf96',
      PACK:'f2c4c486f26798841aa9461cfdac117e71611b3ec608503982267dbab0de78be'}
# Keep the ten original segments separate and replay their time offsets.
SEGMENTS=((333,420),(421,509),(510,606),(607,680),(681,749),(750,819),
          (820,924),(925,1007),(1008,1088),(1089,1168))


def read(path):
    return json.loads(path.read_bytes())


def check_inputs():
    for f,h in PINS.items():
        if simulator.sha(f)!=h:
            raise ValueError('Recorded workload changed: '+f.name)
    packets=[]
    for f in SOURCES:
        spec=read(f)
        packet=ROOT/spec['source_packet']
        if packet.resolve().parent!=LIVE/'gate' or simulator.sha(packet)!=spec['source_packet_sha256']:
            raise ValueError('Wrong packet')
        packets.extend([packet,packet.with_suffix('.json')])
    build=DUPLEX/'build-receipt.json'
    key=read(build)['duplex_proof']
    if len(key)!=64 or any(c not in '0123456789abcdef' for c in key):
        raise ValueError('Bad proof receipt')
    record=read(DUPLEX/'receipts'/(key+'.json'))
    if (hashlib.sha256(json.dumps(record,sort_keys=True).encode()).hexdigest()!=key or
        inventory([f for f in PACKAGE.rglob('*') if f.is_file() and 'Saved' not in f.parts],PACKAGE)!=record['package'] or
        read(build)['renderer_sha256']!=record['package'][APP.as_posix()] or
        read(build)['image_pack_version']!=1):
        raise ValueError('Changed diagnostic package')
    link=duplex_link((HERE/'paired_link.h').read_text()).replace('\n','\r\n')
    if hashlib.sha256(link.encode()).hexdigest()!=record['source']['src/ue_wrapper/'+PRIVATE.as_posix()+'/paired_link.h']:
        raise ValueError('Unexpected link version')
    return inventory([*PINS,*packets,build,RENDERER,FIXTURE,ROOT/'artifacts/rim28/flash.json',
                      simulator.UE/'Shipping/build-receipt.json',
                      simulator.UE/'gpu-exchange/ue_output_receiver.exe',
                      *gate.QUALIFICATION.parent.glob('*qualification.json'),
                      HERE/'paired_producer.h',HERE/'PairedProbeSchedule.h',HERE/'stage_host.py',Path(__file__).resolve(),
                      ROOT/'tests/ue_bridge_simulator.cpp',ROOT/'tests/paired_duplex.h',
                      ROOT/'tests/paired_fence_observer.h'],ROOT)


def host_arguments(args,paired):
    if any(args.count(x)!=1 for x in ('-RenderOffscreen','-SFCPaceOffscreen','-SFCNativeReplacement',
                                        '-SFCNativeCohort','-windowed')) or '-SFCDuplexProof' in args:
        raise ValueError('Invalid paired simulator invocation')
    if not paired:
        return list(args)
    keep=[a for a in args if a not in ('-RenderOffscreen','-windowed') and not a.startswith(('-ResX=','-ResY='))]
    return keep+['-fullscreen','-ForceRes','-ResX=1920','-ResY=1080','-vsync','-SFCDuplexProof']


class ImageBus(Bus):
    """Private paired proof flag. Neither game observer accepts this binding."""
    def __init__(self):
        super().__init__(timed=True,delivery=True)
        self.hz=ctypes.c_int64()
        if not ctypes.windll.kernel32.QueryPerformanceFrequency(ctypes.byref(self.hz)):
            raise OSError('QPC unavailable')

    def connect(self,producer,consumer):
        hz=self.hz.value
        self.write(TRANSITION_OFFSET+64,delivery_trace.initialize(self.token,hz,False))
        self.write(0,header(self.token,producer,consumer,hz,3|delivery_trace.FLAG))
        self.set('controlPid',os.getpid())
        self.set('phase',1)

    def save(self,folder,session):
        state=self.status()
        n=state['nativeEvents']
        if not 0<=n<=LIMIT:
            raise ValueError('Invalid simulator trace size')
        session.update(final=state,frequency=self.hz.value)
        (folder/'image-timing.bin').write_bytes(self.read(SIZE,n*ROW.size))
        offset=TRANSITION_OFFSET+64+delivery_trace.HEAD.size
        (folder/'host-timing.bin').write_bytes(self.read(offset,n*delivery_trace.DETAIL.size))


def track(row,snapshot,epoch):
    model,=[v['model'] for v in snapshot['instances'] if v['owner_epoch']==epoch]
    data=list(row)
    view,projection,viewport=snapshot['camera']
    for ix,items in ((8,model),(49,view),(66,projection),(83,[viewport])):
        words=[simulator.word(c) for line in items for c in line]
        data[ix:ix+len(words)]=words
    if len(data)!=96:
        raise ValueError('Wrong simulator row length')
    return data


def prepare_tracks(trial,output,rows,frames,level):
    if [r[1] for r in rows]!=[1,2] or [r[7] for r in rows]!=[1,2]:
        raise ValueError('Incorrect recorded owner or revision')
    trial.plan=bytes([0,level])*120
    (output/'damage-plan.bin').write_bytes(trial.plan)
    for owner,row in enumerate(rows,1):
        # Keep both owners on-screen during the pixel check before the replay.
        values=struct.unpack('<96f',struct.pack('<96I',*row))
        pos=(10 if owner==1 else -10,0,-80)
        for j in range(3):
            row[11+j*4]=simulator.word(sum(values[49+k*4+j]*(pos[k]-values[52+k*4]) for k in range(3)))
        path=output/('motion.bin' if owner==1 else 'second.bin')
        timeline=[(round((s['offered']-frames[0]['offered'])/10000),track(row,s,owner)) for s in frames]
        with path.open('xb') as stream:
            for stamp,data in timeline:
                stream.write(struct.pack('<97I',stamp,*data))
        if owner==1:
            trial.poses=timeline


def verify_output(folder,frames,summary,level,hz=360):
    path=folder/'2'
    with (path/'frames.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if float(r['elapsed_ms'])>=0]
    poses={p['frame']:p for p in read_poses(folder/'zoom-poses.bin')}
    checks=0
    for row in rows:
        p=poses.get(int(row['frame']))
        expected=frames[int(row['pose'])]
        if p is None:
            continue
        def instances(frame):return sorted(frame['instances'],key=lambda e:e['owner_epoch'])
        if (instances(p)!=instances(expected) or p['camera']!=expected['camera'] or
            p['cohort_hash']!=int(row['hash']) or p['offered']!=int(row['offered'])):
            raise ValueError('Different camera, geometry or request')
        checks+=1
    report=read(path/'report.json')
    service=report['service']
    if (not report['interior_applied'] or report['interior_mode']!=1 or
            not report['triangle_draws'] or report['triangle_init_errors'] or
            (path/'offscreen-pacing.txt').read_text().split()[-1]!=f'effective={hz}'):
        raise ValueError('AA or renderer pacing changed')
    if (checks<.98*len(rows) or summary['steady_aa_bypass'] or
        not service['packed_images'] or service['ue_exit']!=0):
        raise ValueError(f'Incomplete proof: {checks}/{len(rows)}, host exit {service["ue_exit"]}')
    def surfaces(d):
        return {r['owner']:r for r in map(json.loads,(d/'applied-damage.jsonl').read_text().splitlines())
                if r['surface_bound']}
    source=surfaces(LIVE/'ue-source')
    actual=surfaces(path)
    if set(actual)!={1,2} or any(
        row['surface_layout_key']!=source[owner]['surface_layout_key'] or
        row['applied_tier']!=(level-1 if owner==2 else -1) for owner,row in actual.items()):
        raise ValueError('Unmatched damage layout')
    return dict(poses_verified=checks,measured=len(rows),packed_images=True,layouts_verified=True)


MODES=('default','no-lag','no-wait','combined')
LIMITS=(180,240,300,360,450,480,540,600,720)


def cadence(role,hz):
    if hz not in LIMITS:
        raise ValueError('Unsupported trial cadence')
    return 360 if role=='A' else hz


def verify_order(present_first,text):
    enabled,requests,posted=map(int,text.split())
    if enabled!=int(present_first) or requests<=0 or posted!=(requests if enabled else 0):
        raise ValueError('Missing or late post-Slate work')


def effective_mode(role,latency):
    # The experimental settings apply only to the window owner. Keep A stock.
    return latency if role=='D' else 'default'


def verify_schedule(latency,text):
    mode=MODES.index(latency)
    expected=(mode,1,0,0 if mode&1 else 1,-1 if mode&2 else 0)
    if tuple(map(int,text.split()))!=expected:
        raise ValueError('Unverified engine timing controls')


def replay(role,first,last,level=0,fault='none',fence=False,latency='default',current_only=False,
           hz=360,intervals=False,hide_preview=False,present_first=False):
    if role not in ('A','D') or fault not in ('none','hold','pause','exit','departure') or (role=='A' and fault!='none'):
        raise ValueError('Only the paired synthetic host supports fault injection')
    if level not in (0,1,2,3) or not 333<=first<last<=1168:
        raise ValueError('Outside recorded range')
    poses={p['frame']:p for p in read_poses(TRACK)}
    frames=[poses[i] for i in range(first,last+1)]
    if len(frames)>512 or frames[-1]['offered']-frames[0]['offered']>100000000:
        raise ValueError('Use a shorter source interval')
    before=check_inputs()
    stamp=datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    variant=f'{latency}-{"current" if current_only else "all"}-{hz}-{"hidden" if hide_preview else "stock"}'
    variant+='-post' if present_first else '-pre'
    folder=DUPLEX/'runs'/f'{stamp}-{role}-{first}-{last}-{level}-{fault}-{variant}'
    folder.mkdir(parents=True)
    print('Trial',folder.name,flush=True)
    session=dict(role=role,first=first,last=last,level=level,fault=fault,inputs=before,
                 standalone=True,events=[],completed_workload=False,fence=fence,latency=latency,current_only=current_only)
    session['effective_mode']=effective_mode(role,latency)
    session.update(target_hz=hz,effective_hz=cadence(role,hz),intervals=intervals,hide_preview=hide_preview,
                   present_first=present_first)
    marker=LIBRARY/'data/curved-layouts/v2-check/selected.json'
    selection=SimpleNamespace(damage=read(PACK),library=SimpleNamespace(marker=marker))
    bus=ImageBus() if role=='D' else None
    current=gate.cohort_environment

    def environment(env,**kw):
        values=current(env,**kw)
        values.pop('SFC_SIM_DEPART_SOURCE',None)
        if bus:
            values['SFC_PAIR_LINK']=bus.name
            if fault=='departure':
                values['SFC_SIM_DEPART_SOURCE']='1'
            if fault=='pause':
                values['SFC_SIM_PAUSE_SOURCE']='1'
            if fence:
                values['SFC_SIM_OBSERVE_FENCE']='1'
        return values

    class Service(gate.CohortSourceService):
        def arguments(self):
            args=host_arguments(super().arguments(),bool(bus))
            if any(a.startswith('-UserDir') for a in args):
                raise ValueError('Unexpected user folder in simulator')
            args.extend([f'-UserDir={folder/"ue-user"}','-unattended','-nosplash','-NoCrashDialog','-dx12'])
            args.append(f'-SFCPairSchedule={MODES.index(session["effective_mode"])}')
            if bus and current_only:
                args.append('-SFCPairCurrent')
            if bus:
                args.append(f'-SFCPairHz={hz}')
                if hide_preview:
                    args.append('-SFCPairHidePreview')
                if present_first:
                    args.append('-SFCPairPresentFirst')
                if intervals:
                    args.append('-SFCPairIntervals')
            session['arguments']=args
            return args

        def summary(self):
            data=super().summary()
            if bus and '-SFCDuplexProof' in session['arguments']:
                data['ue_presentation']='synthetic-duplex'
            return data

        def stop(self):
            tick=time.perf_counter_ns()
            before=self.process.poll() if self.process else None
            state=bus.status() if bus else {}
            try:
                try:
                    if fault=='departure' and self.process and 'departure' not in session:
                        # The gate has observed the fixture process finish.
                        # Allow the host to detect peer loss with no coordinator
                        # stop bit. Always restore normal cleanup on failure.
                        code=self.process.wait(timeout=3)
                        session['departure']=dict(start=tick,end=time.perf_counter_ns(),code=code,prior=before)
                        session['independent_exit']=bus.status()
                finally:
                    super().stop()
            finally:
                session.setdefault('service_stop',[]).append(dict(start=tick,prior=before,
                    end=time.perf_counter_ns(),after=self.process.poll() if self.process else None,
                    consumer=state.get('consumerAlive'),error=state.get('error')))

        def poll(self):
            try:
                return super().poll()
            except RuntimeError:
                # In this single negative control keep observing the isolated
                # native gate after the deliberately stopped host has exited.
                if fault!='exit' or not session['events'] or self.process.poll()!=0:
                    raise
                session.setdefault('host_gone_at_ns',time.perf_counter_ns())

    class Trial(simulator.Trial):
        duplex_proof=bool(bus)

        def prepare(self,output,rows):
            prepare_tracks(self,output,rows,frames,level)

        def start(self,output,native,ue):
            self.begin=None
            self.admitted=output/'native/warm'
            if bus:
                bus.connect(native,ue)
            self.trace=ZoomTrace()
            self.monitor=Observer(folder/'performance')
            self.monitor.zoom=self.monitor.startup=True
            self.monitor.targets(coordinator=os.getpid(),sfc=native,ue=ue)
            self.monitor.start()
            session.update(native=native,ue=ue)
            super().start(output,native,ue)

        def observe(self,service,now):
            self.trace.observe(service.last)
            if bus:
                state=bus.status()
                if state['hostActive']:
                    session['active_samples']=session.get('active_samples',0)+1
                if state['hostReady'] and not state['hostActive']:
                    session['inactive_samples']=session.get('inactive_samples',0)+1
                if fault in ('hold','exit') and service.last and state['shown']>0 and (
                        self.begin is not None or self.admitted.is_file()):
                    if self.begin is None:
                        self.begin=now
                    elapsed=now-self.begin
                    events=session['events']
                    if fault=='hold' and not events and elapsed>2:
                        bus.set('command',-1)
                        events.append([now,state])
                    elif fault=='hold' and len(events)==1 and now-events[0][0]>.4:
                        bus.set('command',0)
                        events.append([now,state])
                    elif fault=='exit' and not events and elapsed>2:
                        bus.set('stop',1)
                        events.append([now,state])
            super().observe(service,now)

        def stop(self):
            try:
                super().stop()
            finally:
                if getattr(self,'monitor',None):
                    monitor,self.monitor=self.monitor,None
                    session['monitor']=monitor.stop().get('stop_reason')
                    session['boundaries']=self.trace.save(folder/'zoom-poses.bin')

        def finish(self,output,report):
            if bool(report.get('departure_without_stop'))!=(fault=='departure'):
                raise ValueError('Wrong source termination mode')
            if fault=='departure':
                session['departure']['without_stop']=report['departure_without_stop']
                source_departure(session['independent_exit'],session['departure'])
            session['schedule']=(output/'pair-schedule.txt').read_text(encoding='utf-8-sig')
            verify_schedule(session['effective_mode'],session['schedule'])
            if bus:
                session['order']=(output/'pair-order.txt').read_text(encoding='utf-8-sig')
                verify_order(present_first,session['order'])
                session['preview']=(output/'pair-preview.txt').read_text(encoding='utf-8-sig')
                if tuple(map(int,session['preview'].split()))!=(1,int(hide_preview)):
                    raise ValueError('Invalid isolated preview control')
            if bus and intervals:
                (folder/'pair-pump.bin').write_bytes((output/'pair-pump.bin').read_bytes())
                (folder/'pair-stages.bin').write_bytes((output/'pair-stages.bin').read_bytes())
            if bus and fence:
                (folder/'final-fence.csv').write_bytes((output/'native/final-fence.csv').read_bytes())
            for path in output.rglob('receiver-decisions.csv'):
                (folder/path.name).write_bytes(path.read_bytes())
            if fault=='exit':
                # Process-running CPU counters have no valid endpoint after
                # deliberate host loss. Verify continued native decisions instead.
                if not session.get('host_gone_at_ns') or report['service']['ue_exit']!=0:
                    raise ValueError('The host did not exit within the fault window')
                with (output/'native/frames.csv').open() as stream:
                    budgets=simulator.mission_budgets(list(csv.DictReader(stream)),report['frequency'])
                return dict(mission_budgets=budgets,missing_peer=True),report
            return super().finish(output,report)

    class Library(deferred_library.DeferredLibrary):
        def __init__(self,profile,folder=None,*args,**kwargs):
            super().__init__(profile,folder,selection=selection)

    # The simulator imports plain modules in its private Python process.
    # Scope all adapters to this one run. No change to the real session.
    try:
        with ExitStack() as stack:
            for module,name,value in ((simulator,'Trial',Trial),(gate,'CohortSourceService',Service),
                                      (gate,'cohort_environment',environment),(deferred_library,'DeferredLibrary',Library),
                                      (gate,'run',partial(gate.run,secondary_scene=SOURCES[1]))):
                stack.enter_context(patch.object(module,name,value))
            with (folder/'run.log').open('x') as log,redirect_stdout(log):
                case=simulator.run_case(folder,'2',PROFILE,SOURCES[0],FIXTURE,costs=True,
                                        watch_export=True,settle=1,renderer=RENDERER)
            session['case']=case
            if fault!='exit':
                session['verified']=verify_output(folder,frames,case,level,session['effective_hz'])
            session['completed_workload']=True
    finally:
        if bus:
            try:
                bus.save(folder,session)
            finally:
                bus.close()
        session['unchanged']=before==check_inputs()
        freeze(folder/'trial.json',session)
        if not session['unchanged']:
            raise ValueError('Protected simulator inputs changed')
    results,stats=review(folder)
    if fault=='departure':
        stats['failure']=source_departure(session['final'],session['departure'])
    if bus and fault not in ('exit','departure'):
        require_delivery(session['final'],[r for r in results if r['elapsed_ms']>=0])
        if not session.get('active_samples') or session.get('inactive_samples'):
            raise ValueError('Lost foreground during isolated D measurement')
    if fault=='exit':
        stats['failure']=after_exit(results,session['frequency'],session['host_gone_at_ns'])
    if fault=='hold':
        stats['failure']=disruption(results,session['events'])
    if fault=='pause':
        at=max(range(1,len(results)),key=lambda i:results[i]['origin']-results[i-1]['origin'])
        gap=1000*(results[at]['origin']-results[at-1]['origin'])/session['frequency']
        if gap<400 or not any(r['inserted'] and r['end'] for r in results[at:]):
            raise ValueError('Native pause did not resume delivery')
        stats['failure']=dict(gap_ms=gap,first_back=results[at]['frame'])
    stats['trace_verified']=True
    freeze(folder/'metrics.json',stats)
    r=stats['measured']
    print('Measured',r['inserted'],'of',r['frames'],'inserted,',r['display'],
          ('late '+str(r['display_over_budget'])+' timely enhanced '+str(r['timely_enhanced'])) if bus else 'decision only',
          'decision p95',round(r['decision_ms']['p95'],3),flush=True)
    return folder


def schedule(roles,segment):
    if segment is not None:
        return [(roles,SEGMENTS[segment-1])]
    if roles not in ('AD','DA'):
        raise ValueError('Use AD or DA for all segments')
    return [(roles if i%2==0 else roles[::-1],pair) for i,pair in enumerate(SEGMENTS)]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--roles',choices=('A','D','AD','DA'),default='D')
    parser.add_argument('--fault',choices=('none','hold','pause','exit','departure'),default='none')
    parser.add_argument('--segment',type=int,choices=range(1,11),default=3)
    parser.add_argument('--all-segments',action='store_true',help='All 836 poses, alternate AD/DA')
    parser.add_argument('--level',type=int,choices=range(4),default=0)
    parser.add_argument('--observe-fence',action='store_true')
    parser.add_argument('--latency',choices=MODES,default='default')
    parser.add_argument('--current-only',action='store_true')
    parser.add_argument('--presenter-hz',type=int,choices=LIMITS,default=360)
    parser.add_argument('--intervals',action='store_true',help='Record bounded Slate callback times for D')
    parser.add_argument('--hide-preview',action='store_true',help='Skip the hidden inspection widget in D only')
    parser.add_argument('--present-first',action='store_true',help='Submit D ship capture after Slate on the same tick')
    args=parser.parse_args()
    if args.all_segments and args.fault!='none':
        parser.error('Use one interval for a negative control')
    plan=schedule(args.roles,None if args.all_segments else args.segment)
    preflight((544+8*len(plan))*1024**2)
    for roles,segment in plan:
        for role in roles:
            replay(role,*segment,args.level,args.fault,args.observe_fence,args.latency,args.current_only,
                   args.presenter_hz,args.intervals,args.hide_preview,args.present_first)


if __name__=='__main__':
    main()

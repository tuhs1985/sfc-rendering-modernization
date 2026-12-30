"""Standalone replay of a captured KCL breakup with a controlled viewport transition."""
import argparse
import csv
import ctypes
import hashlib
import json
import time
import struct
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import bridge_simulator as sim
import qualify_native_gate as gate
from break_membership import BreakTrace
from experiment_storage import preflight


def compact_inputs(folder):
    """Keep one immutable copy of each simulator-generated input and its digest."""
    import shutil
    import stat
    base=sim.LAB/'sequential'
    if (folder.parent.parent!=base or not folder.parent.name.isalnum() or folder.name!='trial'
            or folder.resolve()!=folder or not (folder/'sequence.json').is_file()):
        raise ValueError('Not a completed sequence trial')
    cache=base/'inputs-by-hash'
    cache.mkdir(exist_ok=True)
    definitions=folder/'service/definitions'
    if cache.resolve()!=cache or definitions.resolve()!=definitions:
        raise ValueError('Linked sequence folder')
    copies={}
    for path in definitions.iterdir():
        if path.suffix not in ('.surfacebin','.sfcimg'):continue
        info=path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or path.resolve()!=path:
            raise ValueError('Unsafe sequence input')
        target=cache/(sim.sha(path)+path.suffix)
        if not target.exists():
            with target.open('xb') as dst,path.open('rb') as src:
                shutil.copyfileobj(src,dst)
        if target.resolve()!=target or sim.sha(target)!=target.stem or sim.sha(path)!=target.stem:
            raise ValueError('Invalid cached input')
        copies[path.name]=target.name
    if copies:
        with (folder/'inputs.json').open('x') as manifest:
            json.dump(copies,manifest,indent=2)
        for name,target in copies.items():
            path=definitions/name
            if path.resolve()!=path or sim.sha(path)!=Path(target).stem:
                raise ValueError('Input changed')
            path.unlink()


def ui_widths(ui=None):
    if ui=='parent-first':
        # 20261230-053313, source frames 1763 through 1770.
        return (1920,1920,1917,1910,1900,1887,1871,1852)
    # Live 20261229-225455, frames 1570-1577. Only the last two cameras
    # were saved. Use the first piece view and adjust horizontal projection.
    return (1720,1722,1729,1744,1770,1810,1867,1920)


def parent_slot(fleet,ui):
    if ui and fleet!=3:raise ValueError('UI replay requires KFF, KCA and KCL')
    if ui=='parent-first':return 0
    return 2 if ui else 1


def fragment_order(fleet):
    return {3:(2,1,4,3,0),5:(2,4,1,0,3)}[fleet]


def source_count(step,fleet,keep_kfts):
    intact=fleet if step<10 else fleet-1
    if step>=11 and not keep_kfts:
        intact=2
    return intact+min(5,max(0,step-10))


def timeline(folder,fleet=3,keep_kfts=False):
    """Correlate offers, UE members and actual commits. Never infer delivery from admission."""
    trace=json.loads((folder/'break-membership.json').read_bytes())
    if trace['error'] or trace['limit_reached']:
        raise ValueError('Incomplete fragment trace')
    members={(o['frame'],o['sequence'],o['hash']):o['members'] for o in trace['outputs']}
    with (folder/'receiver-timing.csv').open() as stream:
        rows=csv.reader(stream)
        frequency,=map(int,next(rows))
        timing={tuple(v[:3]):v for v in (list(map(int,row)) for row in rows)}
    decisions={}
    log=folder/'receiver-decisions.csv'
    if log.exists():
        with log.open() as stream:
            for row in csv.DictReader(stream):
                key=tuple(int(row[k]) for k in ('frame','sequence','hash'))
                if key in decisions:raise ValueError('Repeated receiver decision')
                decisions[key]=row
    owners={}
    coverage={}
    for line in (folder/'native.log').read_text().splitlines():
        if line.startswith('BREAK '):
            step,frame,count,outcome,*ids=map(int,line.split()[1:])
            owners[step]=(frame,count,outcome,ids)
        elif line.startswith('COVERAGE '):
            step,enabled=map(int,line.split()[1:])
            coverage[step]=bool(enabled)
    result=[]
    with (folder/'native/frames.csv').open() as stream:
        for row in csv.DictReader(stream):
            step=int(row['pose'])
            if not 11<=step<=25:continue
            key=tuple(int(row[k]) for k in ('frame','sequence','hash'))
            frame,count,outcome,ids=owners[step]
            if (key[0]!=frame or outcome!=int(row['outcome']) or len(ids)!=int(row['members'])
                or count!=source_count(step,fleet,keep_kfts)):
                raise ValueError('Native sequence mismatch')
            times=timing.get(key)
            decision=decisions.get(key,{})
            def stage(name):
                tick=int(decision.get(name,0))
                return round((tick-int(row['offered']))*1000/frequency,3) if tick else None
            def elapsed(index):
                return round((times[index]-int(row['offered']))*1000/frequency,3) if times else None
            result.append(dict(step=step,frame=frame,source_count=count,returned=members.get(key),
                inserted=ids,geometry_aa=coverage.get(step) if ids else None,
                decision=decision.get('result'),failed_check=decision.get('failed_check') or None,
                **{field:int(decision[field]) if decision.get('failed_check') and decision.get(field) else None
                   for field in ('expected_owner','owner_slot','observed_owner')},
                admitted_ms=stage('admitted'),submitted_ms=stage('submitted'),
                receive_ms=stage('received') if decision else elapsed(4),
                render_ready_ms=stage('ready') if decision else elapsed(5),pool_ms=elapsed(7),outcome=outcome))
    if [x['step'] for x in result]!=list(range(11,26)):
        raise ValueError('Missing sequence samples')
    return result


class Sequence(sim.Trial):
    def __init__(self, run, resize, prewarm, projection_only, fleet=3, keep_kfts=False, ui=None):
        self.ui=ui
        self.fleet=fleet
        self.keep_kfts=keep_kfts
        super().__init__(fleet+5, [], costs=True, watch_export=True, settle=2 if fleet==5 or ui else 0)
        self.resize = resize
        self.prewarm = prewarm
        self.projection_only = projection_only
        self.trace = BreakTrace()
        self.scenes = []
        self.packets = []
        for rev in range(1,fleet+6):
            path = run/f'gate/LIVE-SCENE-001-asset-{rev}.bin'
            data = json.loads(next((run/'ue-source/definitions').glob(f'*-{rev}.json')).read_bytes())
            mesh, refs = path.read_bytes(), path.with_suffix('.json').read_bytes()
            owner = data['owner_epoch']
            if ui:
                models=('kcl','kca','kff') if ui=='parent-first' else ('kff','kca','kcl')
                expected=models[rev-1] if rev<=3 else 'kcl_brk'
                if Path(json.loads(refs)['model_filename']).stem.lower()!=expected:
                    raise ValueError('Different UI encounter')
            if fleet==5:
                expected=('kca','kcl','kdd','kft','kft')[rev-1] if rev<=5 else 'kcl_brk'
                if Path(json.loads(refs)['model_filename']).stem.lower()!=expected:
                    raise ValueError('Unexpected five-ship model')
            if rev <= fleet:
                mesh,refs = gate.fixture_damage_bounds(mesh,refs)
            else:
                piece = json.loads(refs)['break_piece']
                if piece['parent_owner_epoch']!=self.packets[parent_slot(fleet,ui)][2] or piece['index']!=fragment_order(fleet)[rev-fleet-1]:
                    raise ValueError('Different fragment series')
            self.packets.append((mesh,refs,owner,rev))
            data.update(source_packet=str(path.resolve()),source_packet_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            self.scenes.append(data)
        poses = [d['frames'][0] for d in self.scenes]
        if ([p['source_frame']-poses[fleet]['source_frame'] for p in poses[fleet:]] != list(range(5))
            or (ui=='parent-first' and [p['viewport'] for p in poses[3:]]!=
                [[1920-w,30,w,1020] for w in ui_widths(ui)[:5]])
            or (ui and ui!='parent-first' and [p["viewport"] for p in poses[3:]]!=[[53,30,1867,1020]]+[[0,30,1920,1020]]*4)
            or (fleet==3 and not ui and [p['viewport'][3] for p in poses[3:]] != [940,940,940,980,980])
            or (fleet==5 and any(p['viewport']!=[0,30,1920,1020] for p in poses[fleet:]))):
            raise ValueError('Different pose or viewport sequence')
        # The intact ships only have startup poses. Place the controls
        # beside the recorded explosion and restore the parent to its location.
        camera=poses[fleet]
        offsets=[-19,19,0] if ui else [-19,0,19,-34,34]
        if ui=='parent-first':offsets=[0,-19,19]
        for pose,dx in zip(poses[:fleet],offsets):
            for i in range(3):
                pose['model'][i][3]=camera['model'][i][3]+camera['view'][0][i]*dx

    def prepare(self,output,rows):
        for i,d in enumerate(self.scenes):
            rows[i][:]=gate.source_row(d,d['frames'][0],1,1,i)
        if self.ui:
            with (output/'ui-views.bin').open('xb') as stream:
                for index,width in enumerate(ui_widths(self.ui)):
                    if self.ui=='fixed':width=1920
                    saved=index if self.ui=='parent-first' and index<5 else 0
                    pose=deepcopy(self.scenes[3+saved]['frames'][0])
                    previous=pose['viewport'][2]
                    pose['viewport']=[1920-width,30,width,1020]
                    pose['projection'][0][0]*=previous/width
                    stream.write(struct.pack('<96I',*gate.source_row(self.scenes[3],pose,1,1,0)))
        if self.ui=='parent-first':
            (output/'parent-first').touch()
            if self.late_owner:(output/'late-owner').touch()
        (output/'damage-plan.bin').touch()
        (output/'motion.bin').touch()
        (output/'break-sequence.txt').write_text(f'{self.resize} {int(self.prewarm)} {int(self.projection_only)} {int(self.keep_kfts)}')

    def finish(self,output,report):
        self.trace.save(output/'break-membership.json')
        (output/'summary.json').write_text(json.dumps(report,default=str))
        sequence=timeline(output,self.fleet,self.keep_kfts)
        (output/'sequence.json').write_text(json.dumps(sequence,indent=2))
        if any(row['returned'] is None and row['decision'] in (None,'published') for row in sequence[:5]):
            raise ValueError('Incomplete UE membership evidence at fragment arrival')
        if self.ui=='parent-first' and self.late_owner:
            rejected=sequence[1]
            if (rejected['failed_check'],rejected['expected_owner'],rejected['owner_slot'])!=('owner_empty',self.packets[4][2],3):
                raise ValueError('Negative control did not reach the missing-owner check')
        for row in sequence:
            if row['step']<=16 or row['step']==self.resize:
                print(row['step'],row['outcome'],len(row['inserted']),row['pool_ms'])
        print((output/'break-preload.txt').read_text())
        compact_inputs(output)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path)
    parser.add_argument('label')
    parser.add_argument('--receiver',type=Path,help='Standalone diagnostic receiver for the installed renderer')
    parser.add_argument('--candidate',type=Path,help='Isolated Shipping build with paired receiver')
    parser.add_argument('--before-poll',action='store_true',help='Expose packets just before service poll instead of just after')
    parser.add_argument('--cadence',choices=('fixture','session','burst','event'),default='fixture')
    parser.add_argument('--late-owner',action='store_true',help='Withhold the second owner row for one frame')
    parser.add_argument('--ui',choices=('moving','fixed','parent-first'),help='KFF/KCA/KCL UI transition capture')
    parser.add_argument('--five-ship',action='store_true')
    parser.add_argument('--keep-kfts',action='store_true')
    parser.add_argument('--arrival-jitter',action='store_true',
                        help='Model measured excess publication lag for the recorded KCL')
    parser.add_argument('--resize-at',type=int,choices=[0,14,24])
    parser.add_argument('--prewarm',action='store_true')
    parser.add_argument('--retain-extent',action='store_true')
    parser.add_argument('--projection-only',action='store_true')
    args=parser.parse_args()
    if not args.label.isalnum():parser.error('Use an unused alphanumeric label')
    preflight()
    exe=(args.candidate or sim.UE/'Shipping')/'package/Windows/SFCUEWrapper.exe'
    receiver=args.receiver or (args.candidate or sim.UE/'gpu-exchange')/'ue_output_receiver.exe'
    if not exe.is_file() or not receiver.is_file():
        parser.error('Missing Shipping executable or paired receiver')
    if args.late_owner and args.ui!='parent-first':parser.error('--late-owner requires --ui parent-first')
    if args.ui and (args.five_ship or args.resize_at or args.projection_only or args.prewarm):
        parser.error('UI replay controls its own layout')
    if args.arrival_jitter and not (args.five_ship or args.ui):
        parser.error('--arrival-jitter requires --five-ship or --ui')
    if args.keep_kfts and not args.five_ship:
        parser.error('--keep-kfts requires --five-ship')
    if args.five_ship and (args.prewarm or args.projection_only or args.resize_at):
        parser.error('Five-ship capture has a fixed viewport')
    resize=(0 if args.five_ship or args.ui else 14) if args.resize_at is None else args.resize_at
    trial=Sequence(args.run,resize,args.prewarm,args.projection_only,5 if args.five_ship else 3,args.keep_kfts,args.ui)
    lab=sim.LAB/'transfer52'
    selection=SimpleNamespace(damage=json.loads((lab/'fleet-warm.json').read_bytes()),
        library=SimpleNamespace(marker=lab/'data/curved-layouts/v2-check/selected.json'))
    trial.late_owner=args.late_owner
    events={}
    class FixtureClock:
        # Only the standalone fixture loop uses this proxy. Keep its real clocks.
        interval=.001
        def __getattr__(self,name):return getattr(time,name)
        def sleep(self,seconds):
            interval=self.interval
            if args.cadence=='event' and seconds==.001 and active_feed is not None:
                active_feed.channel.wait_fragment(interval)
                return
            # Feed runs after poll. Include the very first wait after exposure.
            if args.cadence=='burst' and any('feed' in e and 'published' not in e for e in events.values()):
                interval=.0005
            time.sleep(interval if seconds==.001 else seconds)
    clock=FixtureClock()
    active_feed=None
    class Feed(gate.FixtureFeed):
        def __init__(self,channel,pending,streaming,late_revision):
            super().__init__(channel,trial.packets[:trial.fleet],True,None)
            nonlocal active_feed
            active_feed=self
            self.last_generation=[0]*4
            self.next=trial.fleet
            self.release_ns=None
            self.second_sealed=False
        def __call__(self):
            if not args.before_poll:self.expose()
        def expose(self):
            while self.next<len(trial.packets):
                row=self.channel.sample_owner(self.next-1-(2 if trial.fleet==5 and not trial.keep_kfts else 0))
                # In the negative control the sealed snapshot, independent of
                # the withheld owner slot, triggers the packet transfer.
                sealed=args.late_owner and self.next==4 and self.second_sealed
                if not sealed and (not row or row[1]!=trial.packets[self.next][2]):break
                event=events.setdefault(self.next+1,{})
                event.setdefault('owner',time.perf_counter_ns())
                if args.arrival_jitter:
                    # Excess vs warm replay, in arrival order. Continue polling
                    # all services while the fixture withholds the packet.
                    now=time.perf_counter_ns()
                    if self.release_ns is None:
                        delay=(5,8,0,0,0) if args.ui else (8,2,9,0,11)
                        self.release_ns=now+delay[self.next-trial.fleet]*1_000_000
                    if now<self.release_ns:break
                    self.release_ns=None
                event['feed']=time.perf_counter_ns()
                self.pending.append(trial.packets[self.next])
                self.next+=1
            super().__call__()
            if args.cadence=='event':
                for slot in range(4):
                    generation,ack,_,_,owner=struct.unpack('<5I',self.channel.read(256+slot*64,20))
                    if generation!=self.last_generation[slot] and generation!=ack and owner&0x80000000:
                        if not self.channel.k.SetEvent(ctypes.c_void_p(self.channel.fragment_event)):
                            raise ctypes.WinError(ctypes.get_last_error())
                    self.last_generation[slot]=generation
    original=gate.CohortSourceService.poll
    arguments=gate.CohortSourceService.arguments
    def options(service):
        result=arguments(service)
        if args.retain_extent:
            result = result+['-ForceDPCVars=r.SceneRenderTargetResizeMethod=2,r.SceneRenderTargetResizeMethodForceOverride=1']
        return result
    def poll(service):
        if service.surfaces:service.surfaces.library.selection=selection
        if args.before_poll and active_feed is not None:active_feed.expose()
        original(service)
        if args.late_owner and active_feed is not None:
            active_feed.second_sealed=trial.packets[4][2] in service.reader._definition_observations
        now=time.perf_counter_ns()
        for rev,event in events.items():
            if 'published' in event:continue
            if rev in service.reader.revisions:event.setdefault('decoded',now)
            if rev in service.definition_jobs.pending:event.setdefault('pending',now)
            if rev in service.published:event['published']=now
        if args.cadence!='fixture':
            clock.interval=service.poll_interval()
        trial.trace.observe(service)
    folder=sim.LAB/'sequential'/args.label
    folder.mkdir(parents=True,exist_ok=False)
    (folder/'controls.json').write_text(json.dumps(dict(fleet=trial.fleet,keep_kfts=args.keep_kfts,
        ui=args.ui,late_owner=args.late_owner,before_poll=args.before_poll,cadence=args.cadence,arrival_jitter=args.arrival_jitter,resize=resize,run=args.run.name)))
    scene=folder/'parent.json'
    scene.write_text(json.dumps(trial.scenes[0]))
    try:
        with patch.object(gate,'time',clock),patch.object(gate,'FixtureFeed',Feed),patch.object(gate.CohortSourceService,'poll',poll),patch.object(gate.CohortSourceService,'arguments',options):
            gate.run(exe,scene,receiver,sim.LAB/'sequence-bin/simulator.exe',
                folder/'trial',cohort=True,replacement=True,owners=len(trial.packets),no_main_view=True,
                break_models=True,mapped_fixture=True,simulation=trial,
                appearance_profile=args.run/'ue-source/appearance-profile.json')
    finally:
        trial.stop()
        if active_feed is not None:
            (folder/'wake-count.txt').write_text(str(active_feed.channel.fragment_wakes))
        (folder/'activation-polls.json').write_text(json.dumps(events,indent=2))

if __name__=='__main__':
    main()

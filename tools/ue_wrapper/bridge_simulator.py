"""Developer-only recorded FCA playback and shared-geometry scale sweep."""
import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path
import statistics
import struct

ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/'artifacts/bridge-simulator'
UE=ROOT/'artifacts/ue-foundation'
COUNTS=(1,2,4,8,16,32,64)
DAMAGE_MODES=('legacy','medium','synchronized','staggered')
CAPTURE=ROOT/'artifacts/remix-runtime/runs/20261023-205121-223108-in-game/gate'
PACKET=CAPTURE/'LIVE-SCENE-001-asset-4.bin'
UPDATES=CAPTURE/'LIVE-SCENE-001-updates.jsonl'
PINS={PACKET:'bbc89dd571e1b097d9748bc815c10a40686bab75e98b00d6caeb137c39db2609',
      PACKET.with_suffix('.json'):'fc6abadb2fdd45dfcc6385de71985c2d0aaf5c23905bc3d665426fc75445fd78',
      UPDATES:'d12e8f7e79bf314588b943e05a022864c8e59f31f8138d9592159f3a50fec3d6'}


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def candidate_renderer(name):
    """Run a separate local Shipping package without promoting it or issuing a qualification."""
    if not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}',name):
        raise ValueError('Choose a local simulator build name')
    root=LAB/'builds'/name
    receipt=root/'build-receipt.json'
    exe=root/'package/Windows/SFCUEWrapper/Binaries/Win64/SFCUEWrapper-Win64-Shipping.exe'
    if any(p.resolve()!=LAB.resolve()/p.relative_to(LAB) for p in (exe,receipt)):
        raise ValueError('Unexpected simulator build location')
    build=json.loads(receipt.read_text(encoding='utf-8-sig'))
    if (build.get('configuration')!='Shipping' or build.get('image_pack_version')!=1
            or build.get('renderer_sha256')!=sha(exe)):
        raise ValueError('Expected a matching packed Shipping build receipt')
    return exe.resolve()


def word(v):
    return struct.unpack('<I',struct.pack('<f',v))[0]


def timeline(rows,identity):
    result=[]
    for row in rows:
        if len(row)!=96 or any(type(v)!=int or not 0<=v<=0xffffffff for v in row):
            raise ValueError('Invalid update record')
        if row[4]!=1 or (row[1],row[7],row[5],row[6])!=identity:
            raise ValueError('Wrong owner, asset or binding')
        v=struct.unpack('<96f',struct.pack('<96I',*row))
        if not all(math.isfinite(x) for x in v[8:24]+v[49:65]+v[66:82]+v[83:89]):
            raise ValueError('Nonfinite transform')
        if not (0<=v[83]<v[83]+v[85]<=1920 and 0<=v[84]<v[84]+v[86]<=1080):
            raise ValueError('Invalid viewport')
        if result and (row[2]<=result[-1][1][2] or row[3]<=result[-1][1][3]):
            raise ValueError('Frame or time regressed')
        result.append((row[3]-rows[0][3],row))
    if not 2<=len(result)<=512 or result[-1][0]>10000:
        raise ValueError('Replay outside bounded interval')
    return result


def capture():
    for path,digest in PINS.items():
        if sha(path)!=digest:
            raise ValueError(f'Changed recorded input {path.name}')
    header=struct.unpack_from('<64I',PACKET.read_bytes())
    with UPDATES.open() as f:
        selected=[r for r in map(json.loads,f) if r[7]==4 and 1571<=r[2]<=1800]
    return timeline(selected,(header[4],4,header[10],header[12]))


def grid(rows,matched=False):
    """Keep size constant by default. The area control targets 16 FCAs at depth 310."""
    if len(rows) not in COUNTS:
        raise ValueError('Unsupported grid')
    cols=math.ceil(math.sqrt(len(rows)))
    height=math.ceil(len(rows)/cols)
    depth=310*math.sqrt(len(rows)/16) if matched else 310
    for i,row in enumerate(rows):
        v=struct.unpack('<96f',struct.pack('<96I',*row))
        pos=((i%cols-(cols-1)/2)*20,(i//cols-(height-1)/2)*20,-depth)
        for j in range(3):
            row[11+j*4]=word(sum(v[49+k*4+j]*(pos[k]-v[52+k*4]) for k in range(3)))


def damage_plan(owners,mode):
    """120 source requests per cycle. 2 = medium, 3 = heavy, no render changes."""
    # Recorded breakups own their schedule and can have non-grid fleet sizes.
    if mode=='legacy' and type(owners) is int and 1<=owners<=64:return b''
    if mode not in DAMAGE_MODES or owners not in COUNTS:
        raise ValueError('Unsupported damage schedule')
    if mode=='medium':return bytes([2])*(120*owners)
    offsets=[i*60//owners if mode=='staggered' else 0 for i in range(owners)]
    return bytes(3 if (frame-offset)%120<60 else 2 for frame in range(120) for offset in offsets)


def metrics(samples,count,poses):
    # elapsed ms, pose index, native outcome, committed members, fixture cost ms
    full=[r[4] for r in samples if r[2]==2 and r[3]==count]
    if not full:
        raise ValueError('No full fleet frames')
    indices=[r[1] for r in samples]
    if indices!=sorted(indices) or min(indices)<0 or max(indices)>=poses:
        raise ValueError('Invalid pose sequence')
    return dict(frames=len(samples),full=len(full),timeouts=sum(r[2]==3 for r in samples),
                incomplete=len(samples)-len(full),median_ms=statistics.median(full),
                p95_ms=sorted(full)[math.ceil(.95*len(full))-1],maximum_ms=max(full),
                skipped=poses-len(set(indices)),repeats=len(samples)-len(set(indices)))


def visible(log,expected):
    checks=re.findall(r'^NATIVE_COHORT_PIXELS owners_with_pixels=(\d+) seen_owners=(\d+)$',log,re.M)
    if checks!=[(str(expected),str(expected))]:
        raise ValueError(f'Expected {expected} visible owners at verification, got {checks}')
    return expected


def mission_budgets(rows,frequency):
    """Check every actual single-mission offer, including warmup before sampling."""
    first=None
    counts=dict(startup=0,startup_timeouts=0,steady=0,steady_timeouts=0)
    for row in rows:
        offered=int(row['offered'])
        if not offered:
            continue
        if first is None:
            first=offered
        startup=offered-first<frequency
        expected=(frequency+19)//20 if startup else (frequency*2+59)//60
        if offered<first or int(row['deadline'])-int(row['start'])!=expected:
            raise ValueError(f"Unexpected mission budget at offer {offered}")
        phase='startup' if startup else 'steady'
        counts[phase]+=1
        counts[phase+'_timeouts']+=int(row['outcome'])==3
    if first is None:
        raise ValueError('No mission requests recorded')
    return counts


class Trial:
    def __init__(self,owners,poses,*,matched=False,costs=False,settle=0,watch_export=False,
                 damage_log=True,damage='legacy'):
        if poses and damage!='legacy':
            raise ValueError('Synthetic damage schedules require a grid')
        self.plan=damage_plan(owners,damage)
        self.damage_log=damage_log
        if watch_export and not costs:
            raise ValueError('Export phase sampling requires --costs')
        self.watch_export=watch_export
        self.watch=None
        if type(settle)!=int or not 0<=settle<=30:
            raise ValueError('Unsupported settle duration')
        self.settle=settle
        if poses and matched:
            raise ValueError('Matched area is synthetic only')
        self.owners=owners
        self.poses=poses
        self.matched=matched
        self.costs=costs
        self.observer=None
        self.next_sample=0
        self.work=[]

    def observe(self,service,now):
        if now<self.next_sample:return
        self.next_sample=now+.2
        import ctypes,sys,threading
        stamp=ctypes.c_int64()
        ctypes.windll.kernel32.QueryPerformanceCounter(ctypes.byref(stamp))
        active=sys._current_frames()
        workers={}
        for t in threading.enumerate():
            f=active.get(t.ident)
            if f and t is not threading.current_thread():
                workers[t.native_id]=[t.name,f.f_code.co_name,f.f_back.f_code.co_name if f.f_back else '']
        surface=service.surfaces
        self.work.append(dict(qpc=stamp.value,workers=workers,definitions=len(service.published),
            surface_notified=surface.notified if surface else 0,
            library_pending=len(surface.library.jobs.pending)+len(surface.library.queue) if surface else 0,
            library_hits=surface.library.hits if surface else 0,
            surface_pending=len(surface.jobs.pending)+len(surface.queue)+len(surface.upgrades) if surface else 0))

    def start(self,output,native,ue):
        import os,subprocess,sys
        args=[sys.executable,'-B',str(Path(__file__).with_name('bridge_sampler.py')),
              str(output/'counters.jsonl'),str(os.getpid()),str(native),str(ue),str(int(self.watch_export))]
        with (output/'observer.log').open('xb') as log:
            self.observer=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT,
                                           creationflags=subprocess.CREATE_NO_WINDOW)
        if self.watch_export:
            from run_export_watch import start_watch
            self.watch_folder=output
            self.watch=start_watch(ue,output)

    def stop(self):
        import subprocess
        try:
            self.stop_sampler()
        finally:
            if self.watch is not None:
                child,self.watch=self.watch,None
                (self.watch_folder/'export.stop').touch()
                try:
                    if child.wait(timeout=4)!=0:
                        raise RuntimeError('Export observer failed, see export-watch.log')
                except subprocess.TimeoutExpired:
                    child.terminate()
                    child.wait(timeout=4)
                    raise RuntimeError('Export observer did not drain')

    def stop_sampler(self):
        import subprocess
        if self.observer is None:return
        child,self.observer=self.observer,None
        try:
            if child.wait(timeout=3)!=0:
                raise RuntimeError('Cost sampler failed, see observer.log')
        except subprocess.TimeoutExpired:
            child.terminate()
            child.wait(timeout=3)
            raise RuntimeError('Cost sampler did not drain')

    def prepare(self,output,rows):
        if self.poses:
            if self.owners!=1:
                raise ValueError('Recorded playback needs a single owner')
        else:
            grid(rows,self.matched)
        (output/'damage-plan.bin').write_bytes(self.plan)
        with (output/'motion.bin').open('xb') as f:
            for ms,row in self.poses:
                f.write(struct.pack('<97I',ms,*row))

    def finish(self,output,report):
        native=output/'native' if (output/'native').is_dir() else output
        with (native/'frames.csv').open() as f:
            data=list(csv.DictReader(f))
        window=[r for r in data if float(r['elapsed_ms'])>=0]
        samples=[[float(r['elapsed_ms']),int(r['pose']),int(r['outcome']),int(r['members']),
                  float(r['cost_ms'])] for r in window]
        summary=metrics(samples,self.owners,len(self.poses) or 1)
        summary['mission_budgets']=mission_budgets(data,report['frequency'])
        if 'damage_changes' in window[0]:
            from bridge_costs import damage_groups
            summary['damage_groups']=damage_groups(window,self.owners)
            if self.plan:
                for i,r in enumerate(window):
                    start=(i%120)*self.owners
                    expected=self.plan[start:start+self.owners]
                    if (int(r['damage_heavy'])!=expected.count(3)
                            or int(r['damage_medium'])!=expected.count(2)):
                        raise ValueError('Simulated damage does not match the plan')
        elif self.plan:
            raise ValueError('Rebuild the simulator for damage controls')
        log=(output/'native.log').read_text()
        summary['visible_at_check']=visible(log,self.owners)
        summary['covered_pixels']=int(re.search(r'NATIVE_GATE_PIXELS mismatches=0 covered=(\d+)',log)[1])
        if self.costs:
            from bridge_costs import analyze
            if self.work:
                (output/'workers.json').write_text(json.dumps(self.work))
            report['costs']=analyze(output,window,report['frequency'],self.owners)
            if self.watch_export and not report['costs']['stages'].get('export'):
                raise ValueError('Missing export observations')
        summary.update(warm_aa_bypass=report['warm_aa_bypass'],steady_aa_bypass=report['steady_aa_bypass'])
        span=samples[-1][0]-samples[0][0]
        summary.update(span_ms=span,hz=(len(samples)-1)*1000/span if span else None)
        for a,b in [('start','entered'),('entered','ready'),('ready','inserted')]:
            times=[(int(r[b])-int(r[a]))*1000/report['frequency'] for r in window
                   if int(r['outcome'])==2 and int(r['members'])==self.owners and 0<int(r[a])<=int(r[b])]
            summary[a+'_to_'+b+'_median_ms']=statistics.median(times) if times else None
        if self.poses:
            import bisect
            offsets=[ms for ms,_ in self.poses]
            for r in window:
                idx=int(r['pose'])
                if int(r['source_ms'])!=offsets[idx] or bisect.bisect_right(offsets,float(r['elapsed_ms']))-1!=idx:
                    raise ValueError('Replay timing mismatch')
            if samples[-1][1]!=len(offsets)-1:
                raise ValueError('Replay truncated')
            summary['source_updates']=len(offsets)
        else:
            for field in ('skipped','repeats'):
                del summary[field]
        summary.update(first_full_ms=report['first_full_ms'],owners=report['seen_owners'],
                       warmup_timeouts=sum(int(r['outcome'])==3 for r in data if float(r['elapsed_ms'])<0),
                       distinct_geometry=report['service']['assets'])
        return summary,report


def run_case(folder,case,profile,scene,fixture,*,costs=False,matched=False,settle=0,watch_export=False,
             damage_log=True,damage='legacy',renderer=None):
    import tempfile
    import shutil
    import qualify_native_gate as gate
    from bridge_costs import observe_pack
    import damage_lookup
    trial=Trial(1 if case=='replay' else int(case),capture() if case=='replay' else [],
                costs=costs,matched=matched,settle=settle,watch_export=watch_export,damage_log=damage_log,damage=damage)
    evidence=folder/case
    evidence.mkdir()
    with tempfile.TemporaryDirectory(dir=evidence,prefix='work-') as tmp:
        out=Path(tmp)/'trial'
        pack_reads=[] if costs else None
        try:
            with observe_pack(damage_lookup,pack_reads):
                summary,report=gate.run(renderer or UE/'Shipping/package/Windows/SFCUEWrapper.exe',scene,
                    UE/'gpu-exchange/ue_output_receiver.exe',fixture,out,cohort=True,replacement=True,
                    owners=trial.owners,no_main_view=True,appearance_profile=profile,
                    break_models=True,mapped_fixture=True,simulation=trial)
            (evidence/'report.json').write_text(json.dumps(report,indent=2))
            return summary
        finally:
            if costs:
                (evidence/'pack-reads.json').write_text(json.dumps(pack_reads))
            if trial.observer or trial.watch:
                try:trial.stop()
                except RuntimeError as exc:
                    (out/'observer-exit.txt').write_text(str(exc))
            for name in ('native/frames.csv','native.log','failure.json','registry-admission.json',
                         'native/commit.csv','counters.jsonl','observer.log','observer-exit.txt','receiver-timing.csv','workers.json',
                         'export-watch.log','export.csv','export-qpc.bin','cycles.csv',
                         'applied-damage.jsonl','damage-summary.json','damage-plan.bin',
                         'offscreen-pacing.txt','native/result.json','rows.bin','motion.bin'):
                if (out/name).is_file():
                    shutil.copyfile(out/name,evidence/Path(name).name)


def main():
    import qualify_native_gate as gate
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label',type=str)
    parser.add_argument('--profile',type=Path,required=True)
    parser.add_argument('--candidate',metavar='NAME',help='Isolated Shipping build in artifacts/bridge-simulator/builds/NAME')
    parser.add_argument('--case',choices=['replay',*map(str,COUNTS)],action='append')
    parser.add_argument('--costs',action='store_true',help='Measure CPU, GPU and receiver stages')
    parser.add_argument('--watch-export',action='store_true',help='Also sample UE export reservation phases read-only')
    parser.add_argument('--no-damage-log',dest='damage_log',action='store_false',
                        help='Omit only the optional UE diagnostic event log. Keep all damage rendering.')
    parser.add_argument('--damage',choices=DAMAGE_MODES,default='legacy',
                        help='Use inherited draw-count stress or a synthetic source-paced control')
    parser.add_argument('--matched-area',action='store_true',help='Target aggregate area of 16 standard ships')
    parser.add_argument('--settle',type=int,choices=range(31),default=0,metavar='SECONDS',
                        help='Render for 0–30 extra seconds before sampling. Per-frame policy stays fixed.')
    args=parser.parse_args()
    if args.watch_export and not args.costs:
        parser.error('--watch-export requires --costs')
    synthetic=args.matched_area or args.damage!='legacy'
    cases=args.case or ([] if synthetic else ['replay'])+list(map(str,COUNTS))
    if synthetic and 'replay' in cases:
        parser.error('Area and damage controls require a synthetic grid')
    if not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}',args.label) or len(set(cases))!=len(cases):
        parser.error('Choose a fresh short run name and unique cases')
    profile=args.profile.resolve(strict=True)
    fixture=LAB/'bin/simulator.exe'
    scene=UE/'source-reader/fca-input/scene.json'
    doc=json.loads(scene.read_text(encoding='utf-8-sig'))
    if ((ROOT/doc['source_packet']).resolve()!=PACKET.resolve() or doc['owner_epoch']!=3
        or doc['asset']['revision']!=4 or doc['source_packet_sha256']!=PINS[PACKET]):
        raise ValueError('Unexpected captured scene')
    capture()
    folder=LAB/'runs'/args.label
    watched=[profile,scene,fixture,*PINS,UE/'Shipping/build-receipt.json',
             gate.runtime_exe(UE/'Shipping/package/Windows/SFCUEWrapper.exe'),
             UE/'gpu-exchange/ue_output_receiver.exe',*gate.QUALIFICATION.parent.glob('*qualification.json')]
    renderer=None
    if args.candidate is not None:
        renderer=candidate_renderer(args.candidate)
        watched.extend([renderer,LAB/'builds'/args.candidate/'build-receipt.json'])
    before={str(path):sha(path) for path in watched}
    from experiment_storage import preflight
    preflight()
    folder.mkdir(parents=True,exist_ok=False)
    result={'scope':'Standalone UE bridge at 1920x1080, excluding SFC draw and simulation costs',
            'inputs':before,'candidate':args.candidate,'costs':args.costs,'matched_area':args.matched_area,'settle':args.settle,
            'watch_export':args.watch_export,'damage_log':args.damage_log,'damage':args.damage,'cases':{}}
    for case in cases:
        try:
            row=run_case(folder,case,profile,scene,fixture,costs=args.costs,matched=args.matched_area,
                         settle=args.settle,watch_export=args.watch_export,damage_log=args.damage_log,damage=args.damage,
                         renderer=renderer)
        except Exception as exc:
            row={'failed':str(exc)[-1000:]}
        result['cases'][case]=row
        result['unchanged']=all(sha(path)==digest for path,digest in before.items())
        (folder/'summary.json').write_text(json.dumps(result,indent=2))
        print(case,row,flush=True)
        if not result['unchanged']:
            raise RuntimeError('Protected input changed')
    if any('failed' in r for r in result['cases'].values()):
        raise SystemExit(1)


if __name__=='__main__':
    main()

"""Replay an intact ship then one actual child. No game launch, settings or active library changes."""
import argparse
import contextlib
import hashlib
import json
from pathlib import Path
import tempfile
import time
from unittest.mock import patch

import damage_selection as selection
import break_preload
import deferred_library as library
import qualify_native_gate as gate
import check_progressive_gpu as gpu


def trial(run, profile, folder, revision, warm, *, renderer=None, arrival_fixture=None):
    base=selection.prep.ROOT/'artifacts/ue-foundation'
    definitions=run/'ue-source/definitions'
    packet=run/f'gate/LIVE-SCENE-001-asset-{revision}.bin'
    relation=json.loads(packet.with_suffix('.json').read_bytes())['break_piece']
    root=relation['parent_owner_epoch']
    parent,=[f for f in definitions.glob(f'*-{root}-*.json') if '.surface.' not in f.name]
    parent_rev=json.loads(parent.read_bytes())['asset']['revision']
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        dest=Path(tmp)
        out=dest/'gpu'

        def scene(index):
            path=run/f'gate/LIVE-SCENE-001-asset-{index}.bin'
            data=json.loads(next(definitions.glob(f'*-{index}.json')).read_bytes())
            # A distant PF may cover only one pixel. Reframe the fixture camera only.
            if index==parent_rev:
                frame=data['frames'][0]
                center=[row[3] for row in frame['model']]
                if abs(sum(a*b for a,b in zip(frame['view'][2],center)))>120:
                    for axis,row in enumerate(frame['view'][:3]):
                        row[3]=(-20. if axis==2 else 0.)-sum(a*b for a,b in zip(row[:3],center))
            data.update(source_packet=str(path.resolve()),source_packet_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            target=dest/f'{index}.json'
            target.write_text(json.dumps(data),encoding='utf8')
            return target

        class Wait(gpu.FirstApplied):
            def __call__(self):
                if not super().__call__():
                    return False
                if not warm:
                    return True
                try:
                    return (out/'break-preload.txt').read_text(encoding='utf-8-sig').split()[0]==f"built={relation['piece_count']}"
                except (OSError,IndexError):
                    return False

        times={}
        original=gate.FixtureFeed.__call__
        if arrival_fixture:
            from break_membership import BreakTrace
            trace=BreakTrace()
            offered={}
            poll=gate.CohortSourceService.poll
            def observe_return(service):
                # The slot can be written midway through a previous frame.
                # Deny the decoder that head start until the child pose exists.
                if 'release' in times and 'pose' not in times:
                    row=service.receiver.channel.sample_owner(1)
                    if not row or row[1]!=relation['owner_epoch']:
                        return
                    times['pose']=row[2]
                poll(service)
                if service.last:
                    offered[service.last['frame']]=service.last['offered']
                trace.observe(service)
        else:
            observe_return=gate.CohortSourceService.poll
        def observe(feed):
            if 'start' not in times:
                times['start']=time.perf_counter()
            original(feed)
            if not feed.pending and 'release' not in times:
                times['release']=time.perf_counter()
            if 'child' in times:
                return
            try:
                for line in (out/'applied-damage.jsonl').read_text(encoding='utf-8-sig').splitlines():
                    event=json.loads(line)
                    times.setdefault('parent' if event['owner']==root else 'child',time.perf_counter())
            except (OSError,ValueError):
                pass

        with (patch.object(gate.CohortSourceService,'pace_offscreen',bool(arrival_fixture)),
              patch.object(gate.CohortSourceService,'poll',observe_return),
              patch.object(library,'directory_for_session',return_value=folder),
              patch.object(gpu,'FirstApplied',Wait),
              patch.object(gate.FixtureFeed,'__call__',observe),
              patch.object(break_preload,'publish',break_preload.publish if warm else lambda *a:[]),
              (dest/'log').open('w') as log,contextlib.redirect_stdout(log)):
            gate.run(renderer or base/'Shipping/package/Windows/SFCUEWrapper.exe',scene(parent_rev),
                     base/'gpu-exchange/ue_output_receiver.exe',arrival_fixture or base/'gpu-exchange/ue_native_gate_fixture.exe',
                     out,cohort=True,replacement=True,owners=2,damage_check=True,break_models=True,
                     secondary_scene=scene(revision),late_member=True,appearance_profile=profile)
        report=json.loads((out/'qualified.json').read_bytes())
        events=[json.loads(line) for line in (out/'applied-damage.jsonl').read_text(encoding='utf-8-sig').splitlines()]
        first=next(e for e in events if e['owner']==relation['owner_epoch'])
        counts=(out/'break-preload.txt').read_text(encoding='utf-8-sig')
        assert first['surface_bound'] and first['applied_tier']==2
        assert f'hits={int(warm)} misses={int(not warm)}' in counts
        assert report['commits'] and not report['partial'] and not report['invalid']
        admission={}
        if arrival_fixture:
            child=relation['owner_epoch']
            desc,=[json.loads(f.read_bytes()) for f in (out/'service/definitions').glob(f'*-{child}-*.json')
                   if not f.name.endswith('.surface.json')]
            frame=desc['frames'][0]['source_frame']
            assert frame==times['pose'],(frame,times['pose'])
            member=(child,desc['asset']['revision'])
            receipt,=[line for line in (out/'native.log').read_text().splitlines() if line.startswith('BRK_FIRST ')]
            native_frame,sequence,checksum,insertions,outcome=map(int,receipt.split()[1:])
            assert native_frame==frame
            returned={row['frame']:row['members'] for row in trace.outputs
                      if row['frame']!=frame or (row['sequence'],row['hash'])==(sequence,checksum)}
            assert not trace.error and frame in returned,(trace.error,frame,sorted(returned))
            joined=min(k for k,v in returned.items() if member in v)
            stamp=trace.fragments[member[1]]
            from ctypes import windll,c_longlong,byref
            freq=c_longlong()
            assert windll.kernel32.QueryPerformanceFrequency(byref(freq))
            def age(ns):
                return round(ns/1e6-offered[frame]*1000/freq.value,2)
            admission=dict(insertions=insertions,outcome=outcome,decode_ms=age(stamp['observed_ns']),catalog_ms=age(stamp['published_ns']),
                           output_ms=age(next(row['observed_ns'] for row in trace.outputs if row['frame']==frame)),
                           source=frame,joined=joined,delay=joined-frame,first_members=returned[frame],
                           misses_after_first=report['misses_after_first'])
        return dict(**admission,piece=relation['index'],warm=warm,cache=counts,commits=report['commits'],
                    intact_frame=events[0]['frame'],first_commit_ms=report['first_commit_ms'],
                    intact_ms=round((times['parent']-times['start'])*1000,1),
                    fragment_ms=round((times['child']-times['release'])*1000,1),
                    fragment_frames=first['frame']-report['late_member_release']['frame'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path)
    parser.add_argument('--profile',required=True,type=Path)
    parser.add_argument('--label',required=True)
    parser.add_argument('--pieces',type=int,nargs='+',required=True)
    parser.add_argument('--arrival-fixture',type=Path,help='Dedicated SFC_TEST_FRAGMENT_ARRIVAL fixture')
    parser.add_argument('--renderer',type=Path,help='Isolated candidate Shipping launcher')
    args=parser.parse_args()
    if args.label=='library':
        parser.error('Use a separate proof selection')
    for i,rev in enumerate(args.pieces):
        for enabled in ((False,True) if i%2==0 else (True,False)):
            result=trial(args.run,args.profile.resolve(),selection.prep.output(args.label),rev,enabled,
                         renderer=args.renderer,arrival_fixture=args.arrival_fixture)
            print(json.dumps(result),flush=True)
            if args.arrival_fixture and enabled and (result['delay'] or result['insertions']!=2 or result['outcome']!=2):
                raise RuntimeError('Warm fragment missed the first source frame')

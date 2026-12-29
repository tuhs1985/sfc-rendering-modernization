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
CAPTURE=ROOT/'artifacts/remix-runtime/runs/20261023-205121-223108-in-game/gate'
PACKET=CAPTURE/'LIVE-SCENE-001-asset-4.bin'
UPDATES=CAPTURE/'LIVE-SCENE-001-updates.jsonl'
PINS={PACKET:'bbc89dd571e1b097d9748bc815c10a40686bab75e98b00d6caeb137c39db2609',
      PACKET.with_suffix('.json'):'fc6abadb2fdd45dfcc6385de71985c2d0aaf5c23905bc3d665426fc75445fd78',
      UPDATES:'d12e8f7e79bf314588b943e05a022864c8e59f31f8138d9592159f3a50fec3d6'}


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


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


def grid(rows):
    """Separate owners in camera space at constant depth and apparent size."""
    if len(rows) not in COUNTS:
        raise ValueError('Unsupported grid')
    cols=math.ceil(math.sqrt(len(rows)))
    height=math.ceil(len(rows)/cols)
    for i,row in enumerate(rows):
        v=struct.unpack('<96f',struct.pack('<96I',*row))
        pos=((i%cols-(cols-1)/2)*20,(i//cols-(height-1)/2)*20,-310)
        for j in range(3):
            row[11+j*4]=word(sum(v[49+k*4+j]*(pos[k]-v[52+k*4]) for k in range(3)))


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


class Trial:
    def __init__(self,owners,poses):
        self.owners=owners
        self.poses=poses

    def prepare(self,output,rows):
        if self.poses:
            if self.owners!=1:
                raise ValueError('Recorded playback needs a single owner')
        else:
            grid(rows)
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
        summary['visible_at_check']=visible((output/'native.log').read_text(),self.owners)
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


def run_case(folder,case,profile,scene,fixture):
    import tempfile
    import shutil
    import qualify_native_gate as gate
    trial=Trial(1,capture()) if case=='replay' else Trial(int(case),[])
    evidence=folder/case
    evidence.mkdir()
    with tempfile.TemporaryDirectory(dir=evidence,prefix='work-') as tmp:
        out=Path(tmp)/'trial'
        try:
            summary,report=gate.run(UE/'Shipping/package/Windows/SFCUEWrapper.exe',scene,
                UE/'gpu-exchange/ue_output_receiver.exe',fixture,out,cohort=True,replacement=True,
                owners=trial.owners,no_main_view=True,appearance_profile=profile,
                break_models=True,mapped_fixture=True,simulation=trial)
            (evidence/'report.json').write_text(json.dumps(report,indent=2))
            return summary
        finally:
            for name in ('native/frames.csv','native.log','failure.json','registry-admission.json',
                         'offscreen-pacing.txt','native/result.json','rows.bin','motion.bin'):
                if (out/name).is_file():
                    shutil.copyfile(out/name,evidence/Path(name).name)


def main():
    import qualify_native_gate as gate
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label',type=str)
    parser.add_argument('--profile',type=Path,required=True)
    parser.add_argument('--case',choices=['replay',*map(str,COUNTS)],action='append')
    args=parser.parse_args()
    cases=args.case or ['replay',*map(str,COUNTS)]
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
             UE/'gpu-exchange/ue_output_receiver.exe',*gate.QUALIFICATION.parent.glob('*qualification.json')]
    before={str(path):sha(path) for path in watched}
    folder.mkdir(parents=True,exist_ok=False)
    result={'scope':'Standalone UE bridge at 1920x1080, excluding SFC draw and simulation costs',
            'inputs':before,'cases':{}}
    for case in cases:
        try:
            row=run_case(folder,case,profile,scene,fixture)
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

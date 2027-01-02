"""Run a native gate counterfactual. Never read native-only poses as real offers."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from audit_missions import audit,read_trace
from pairing_timing import ROW

ROOT=Path(__file__).resolve().parents[3]
EXE=ROOT/'artifacts/engine-pairing/bin/paired-missions-32.exe'


def scenarios(stamps,hz):
    """All timestamps between the last and next roster are observations of Present only."""
    if hz<2 or any(b<=a for a,b in zip(stamps,stamps[1:])):
        raise ValueError('Invalid transition clock')
    breaks=[i for i in range(1,len(stamps)-2) if stamps[i+1]-stamps[i]>=hz]
    if len(breaks)!=1 or stamps[1]-stamps[0]>=hz or stamps[-1]-stamps[-2]>=hz:
        raise ValueError('Need one bracketed gap in native image timestamps')
    index=breaks[0]
    menu=stamps[1:-1]
    dense=[]
    for a,b in zip(stamps,stamps[1:]):
        dense.extend(range(a+hz//2,b,hz//2))
        if b!=stamps[-1]:
            dense.append(b)
    return dict(drained=[(x,1) for x in menu],
                only_before=[(x,int(x==stamps[index])) for x in menu],
                only_after=[(x,int(x==stamps[index+1])) for x in menu],
                not_seen=[(x,0) for x in menu],continuous=[(x,1) for x in dense])


def measured_windows(poses,rows,hz):
    starts=[]
    first=None
    if len(poses)!=len(rows) or not rows:
        raise ValueError('Incomplete replay')
    for p,(frame,offered,budget,duration) in zip(poses.values(),rows):
        if frame!=p['frame'] or offered!=p['offered']:
            raise ValueError('Frame identity changed')
        if budget==50000 and (first is None or offered>=first+hz):
            starts.append(frame)
            first=offered
        early=first is not None and offered<first+hz
        if budget!=(50000 if early else 33333) or duration!=((hz+19)//20 if early else (2*hz+59)//60):
            raise ValueError('Wrong frame-start deadline')
    return starts


def run(folder):
    report=audit(folder)
    if report['trial'] not in ('B','C'):
        raise ValueError('Supply the native-only control B or C')
    hz=json.loads((folder/'presentation.json').read_bytes())['timing']['frequency']
    poses=read_trace(folder)
    start,next_start=report['first_intact_frames']
    if next(iter(poses))!=start:
        raise ValueError('Unmatched initial camera')
    last=poses[report['retired_frame']]['offered']
    following=poses[next_start]['offered']
    images=folder if report['trial']=='B' else folder/'presentation'
    frames=(images/'image-timing.bin').read_bytes()
    between=[r[0] for r in ROW.iter_unpack(frames) if last<r[0]<following]
    stamps=[last,*between,following]
    observed=[(p['offered'],p['frame'],p['instances'][0]['owner_epoch'],0) for p in poses.values()]
    outcomes={}
    for name,gap in scenarios(stamps,hz).items():
        stream=sorted(observed+[(t,0,0,empty) for t,empty in gap])
        lines=[str(hz)]+[' '.join(map(str,q)) for q in stream]
        result=subprocess.run([str(EXE)],text=True,input='\n'.join(lines)+'\n',
                              check=True,capture_output=True,timeout=10)
        rows=[tuple(map(int,line.split())) for line in result.stdout.splitlines()]
        starts=measured_windows(poses,rows,hz)
        if starts!=([start,next_start] if name in ('drained','only_after') else [start]):
            raise ValueError('Unexpected window starts for '+name)
        outcomes[name]=dict(start_frames=starts,startup_offers=sum(row[2]==50000 for row in rows))
    return dict(trial=report['trial'],source=folder.name,modeled_offer_count=len(poses),
                observed_images_between=len(between),longest_image_gap_ms=max(b-a for a,b in zip(stamps,stamps[1:]))*1000/hz,
                scenarios=outcomes,fixture=hashlib.sha256(EXE.read_bytes()).hexdigest(),
                scope='Hypothetical scene and empty flags at image times. No game admission or live reset verification.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('captures',nargs='+',type=Path)
    print(json.dumps([run(p) for p in parser.parse_args().captures],indent=2))

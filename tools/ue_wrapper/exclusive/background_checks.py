"""Exercise the packaged receiver using only marked synthetic frames, never SFC."""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import time

from background_window import Background,ROOT,proof
from stage_operations import freeze,sha,preflight
from operation_trace import demand

DROPS={'shutdown':(0,[0,0]),'producer':(9,[0,1]),'consumer':(0,[1,7])}
CASES=('rgba','bgra','msaa','stale','session','adapter','handle','device',
       'resize','recreate',*DROPS,'recovered')
SIZE=(640,360)


def quiet(state):
    demand(not any(state[k] for k in ('interaction','inputEvents','held','inputError','hostActive','nativeActive')),
           'Unexpected foreground or input state')


def held(state):
    quiet(state)
    demand((state['published'],state['busy'],state['generation'])==(2,1,1) and
           state['hostWindow'] and state['outputs']>=3 and
           not any(state[k] for k in ('error','stop','shown','ack','latestShown','invalid')),
           'Expected two queued frames and no delivered image')


def check_drop(case,state,exits):
    quiet(state)
    code,expected=DROPS[case]
    demand(state['error']==code and exits==expected and
           not any(state[k] for k in ('shown','latestShown','ack','invalid')),
           'Unexpected output or exit after interruption')


def until(bus,children,predicate,timeout=30):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        state=bus.status()
        quiet(state)
        if predicate(state):
            return state
        if state['error'] or any(child.poll() is not None for child in children):
            break
        time.sleep(.005)
    raise ValueError('Peer or transfer did not reach expected checkpoint '+str(bus.status()))


def test(case,isolated,receipt,producer):
    demand(case in CASES and sha(proof.PRODUCER)==producer,'Wrong synthetic source')
    mode='msaa' if case=='recovered' else 'rgba' if case in DROPS else case
    folder=ROOT/'proof'/(datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')+'-'+mode)
    folder.mkdir(parents=True)
    bus=proof.Bus()
    children=[]
    trial=dict(mode=case,receipt=receipt,producer=producer,extent=SIZE,passed=False,private_window=True)
    print(folder.name,case,flush=True)
    try:
        bus.set('command',-1)
        env={k:v for k,v in os.environ.items() if not k.upper().startswith('SFC_')}
        env['SFC_PAIR_LINK']=bus.name
        source=proof.child([str(proof.PRODUCER),mode,*map(str,SIZE)],env,folder,hidden=True)
        children.append(source)
        host=isolated.start(folder,bus.name,*SIZE)
        children.append(host)
        bus.bind(source.pid,host.pid)
        initial=until(bus,children,lambda s:s['generation'] and s['outputs']>=3)
        trial['held']=initial
        held(initial)
        if case in DROPS:
            if case=='consumer':
                host.terminate()
                host.wait(5)
                source.wait(timeout=5)
            elif case=='producer':
                source.terminate()
                source.wait(timeout=5)
                until(bus,[host],lambda s:s['error']==9,5)
            else:
                bus.set('stop',1)
        else:
            bus.set('command',1)
            until(bus,children,lambda s:s['error'] or s['ack']==4)
        trial['state']=bus.status()
    finally:
        bus.set('stop',1)
        trial['exits']=proof.close_owned(children)
        trial['final']=bus.status()
        bus.close()
        freeze(folder/'raw.json',trial)
    trial['captures']=check(folder,trial)
    trial['passed']=True
    freeze(folder/'confirmed.json',trial)
    return folder


def check(folder,trial):
    case=trial['mode']
    initial,state,final=trial['held'],trial['state'],trial['final']
    held(initial)
    quiet(state)
    quiet(final)
    demand(final['stop'] and final['shown']==state['shown'] and final['ack']==state['ack']
           and final['error']==state['error'],'Late acknowledgement or changed recovery outcome')
    if case in DROPS:
        check_drop(case,state,trial['exits'])
        count=0
    else:
        err=proof.EXPECTED['msaa' if case=='recovered' else case]
        count=4 if not err else 2 if case in ('resize','recreate') else 0
        demand(trial['exits']==[0,0] and state['error']==err and
               state['shown']==state['ack']==state['latestShown']==count,
               'Incorrect final display or exit')
    demand(sorted(p.name for p in folder.glob('frame-*.bgra'))==
           [f'frame-{i+1}.bgra' for i in range(count)],'Missing or extra captured frame')
    return [proof.verify(folder/f'frame-{i+1}.bgra',*SIZE,i%2,case in ('msaa','recovered'))
            for i in range(count)]


def run(cases):
    preflight(len(cases)*16*1024**2)
    receipt=proof.verify_package()
    producer=sha(proof.PRODUCER)
    runs=[]
    with Background() as isolated:
        for case in cases:
            folder=test(case,isolated,receipt,producer)
            trial=json.loads((folder/'confirmed.json').read_bytes())
            demand(trial['captures']==check(folder,trial) and trial['passed'],'Evidence changed')
            runs.append(dict(case=case,result=folder.name,shown=trial['state']['shown'],
                             error=trial['state']['error'],exits=trial['exits'],
                             pixels=sum(c['pixels'] for c in trial['captures'])))
    demand(sha(proof.PRODUCER)==producer and proof.verify_package()==receipt,'Package changed')
    summary=ROOT/(runs[0]['result']+'-series.json')
    freeze(summary,dict(trials=runs,receipt=receipt,producer=producer,live=False))
    print(summary.name,len(runs),'passed',sum(r['pixels'] for r in runs),'pixels')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--only',nargs='+',choices=CASES)
    run(parser.parse_args().only or CASES)

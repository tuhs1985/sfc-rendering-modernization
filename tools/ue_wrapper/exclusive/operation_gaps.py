"""Where is time spent before the CPU can touch the converted surface?"""
from collections import defaultdict
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from statistics import correlation
import struct

import operation_load as load
import operation_trace as op
import review_operations
from operation_trace import demand
from operation_cost import elapsed,summary
from stage_operations import freeze,sha,preflight

BIN=load.BIN.parent/'arrival'
REC=struct.Struct('<4I6Q6I17Q')
DELAYS=(0,3,7,12)


def split(r,prior,hz):
    times=(prior,r.first,r.resolve,r.read,r.write,r.unpack,r.end)
    demand(hz>0 and prior>0 and all(a<=b for a,b in zip(times,times[1:])),
           'Missing or backward witness clock')
    labels=('between','scene','until_cpu_read','cpu_surface','upload','to_present')
    spans={name:(b-a)*1000/hz for name,a,b in zip(labels,times,times[1:])}
    spans.update(display=(r.end-prior)*1000/hz,early=(r.resolve-prior)*1000/hz,
                 cpu_ready=(r.read-prior)*1000/hz)
    return spans


def control(folder):
    # Preserve the actual v52 counts and clocks. No interpolation across a gap.
    checked=review_operations.review(folder)
    data=(folder/'layer-route.bin').read_bytes()
    hz=json.loads((folder/'layer-route.json').read_bytes())['hz']
    rows=[op.layers.Packet(*v) for v in op.layers.ROW.iter_unpack(data)]
    demand(hashlib.sha256(data).hexdigest()==checked['clock']['layer-route.bin'],
           'Control changed')
    blocked=defaultdict(list)
    calls=[]
    for prior,r in zip(rows,rows[1:]):
        if all(op.layers.paired(x) and x.matched and x.stage==10 for x in (prior,r)):
            measures=split(r,prior.end,hz)
            for name,v in measures.items():
                blocked[name].append(v)
            calls.append(r.draws)
    early=blocked['early']
    pending=blocked['until_cpu_read']
    # Show where the far tail and cadence affect interpretation. Always retain
    # full distributions and report how much is included in the cadence check.
    typical=[(a,b) for a,b,d in zip(early,pending,blocked['display']) if 15<=d<=18.5]
    demand(len(typical)>1,'No contiguous nominal intervals')
    return dict(run=folder.name,contiguous=len(calls),ms=summary(blocked),
                draw_scene_correlation=round(correlation(calls,blocked['scene']),4),
                prior_to_resolve_vs_wait=round(correlation(early,pending),4),
                nominal_intervals=len(typical),nominal_only=round(correlation(*zip(*typical)),4),
                hash=checked['clock']['layer-route.bin'])


def hold(location,cpu,start,lock,hz):
    entry,end,a,b=cpu
    demand(hz>0 and 0<entry<=a<=b<=lock<=end and
           ((location==0 and b<=start<=lock) or (location==1 and entry<=start<=a)),
           'Wrong arrival boundary')
    return (b-a)*1000/hz,(end-entry)*1000/hz


def review(folder):
    demand(folder.resolve()==folder and folder.parent==BIN and
           sha(folder/'Split.addon32')==sha(load.ships.BIN/'Split.addon32') and
           sha(folder/'translated.exe')==sha(BIN/'translated.exe'),'Wrong instrument')
    q=json.loads((folder/'route.json').read_bytes())
    report=op.read(folder,q)
    demand(report['frames']==report['routes']==672 and not report['flags'] and
           q['fixture'] and not report['unsupported'] and not report['different_target_draws'],
           'Instrument changed submission')
    raw=(folder/'load.bin').read_bytes()
    demand(len(raw)==8+672*REC.size and raw[:8]==b'SFCBGAP1','Incomplete timing format')
    rows=op.layers.ROW.iter_unpack((folder/'layer-route.bin').read_bytes())
    stats=set()
    samples=defaultdict(lambda:defaultdict(list))
    for i,((g,which),r,y) in enumerate(zip(load.sequence(),REC.iter_unpack(raw[8:]),rows,strict=True)):
        phase=op.layers.Packet(*y)
        demand(r[:4]==(g,123,i//8,2) and r[10:13]==(0,0,1) and r[15]==123 and
               phase.draws==125 and phase.indexed==123 and phase.ordinal==i+1 and
               r[18]<=r[16]<r[19]<=phase.resolve<=phase.read<=r[20]<=r[21]==r[30] and
               r[17]==q['hz'] and not load.hal.divergences(738,738,r[4],r[5],r[8],True),
               'Wrong delay order or source work')
        stats.add(r[4:10])
        timing=elapsed(r[17:29])
        waited,whole=hold(which-1,r[29:],r[18],r[19],r[17])
        demand(waited+0.4>=DELAYS[g],'Missing injected delay')
        timing.update(inserted=waited,wall=whole,wall_less_delay=whole-waited,
                      cpu_available=(phase.read-phase.resolve)*1000/r[17],
                      before_resolve=(phase.resolve-r[18])*1000/r[17])
        if i>=32:
            for name,value in timing.items():
                samples[('inside' if which==2 else 'before')+str(DELAYS[g])][name].append(value)
    demand(len(stats)==1 and len(samples)==8 and all(len(v['wall'])==80 for v in samples.values()),
           'Work or exposure changed between groups')
    return dict(ms={k:summary(v) for k,v in samples.items()},rows=672,samples_per_group=80,
                graphics=report['sha256'],scope='Synthetic 125 calls. The gap is injected in the test only.')


def write(path,data):
    if not path.exists():
        freeze(path,data)
    demand(json.loads(path.read_bytes())==data,'Different interval evidence')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=('stage','run','review','controls'))
    p.add_argument('folder',type=Path,nargs='?')
    args=p.parse_args()
    if args.action=='controls':
        for item in (load.ships.RUN,load.FLEET,load.FLEET.parent/'20270101-050325-518376-in-game'):
            data=control(item)
            write(BIN.parent/(item.name+'-gaps.json'),data)
            print(item.name,data['contiguous'],data['prior_to_resolve_vs_wait'],data['ms']['until_cpu_read'])
    elif args.action=='stage':
        load.proof.verify()
        preflight(96*1024**2)
        demand(BIN.resolve()==BIN,'Wrong private location')
        BIN.mkdir(exist_ok=True)
        parent=load.ships.BIN/'Split.addon32'
        if not (BIN/parent.name).exists():
            shutil.copyfile(parent,BIN/parent.name)
        demand(sha(BIN/parent.name)==sha(parent),'Reference mismatch')
    else:
        if args.action=='run':
            load.proof.verify()
            demand(sha(BIN/'Split.addon32')==sha(load.ships.BIN/'Split.addon32'),'Instrument changed')
            folder=load.hal.fixture(BIN,{},struct.pack('<4I',*([125]*4)),timed=True)
        else:
            folder=args.folder.resolve()
        result=review(folder)
        output=folder/'arrival.json'
        if args.action=='run':
            write(output,result)
        demand(result==json.loads(output.read_bytes()),'Different arrival timings')
        for k,t in result['ms'].items():
            print(k,*(round(t[i]['median_ms'],3) for i in ('inserted','wall','lock','cpu_available','readback')))

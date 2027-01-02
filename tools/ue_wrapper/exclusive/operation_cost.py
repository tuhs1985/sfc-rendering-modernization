"""Paired playback of the same eight hardware views, separate from correctness."""
from collections import defaultdict
import json
import math
from statistics import median
import struct

import recorded_operations as source
from operation_trace import demand,read,unpack,frames
from hardware_operations import fixture,divergences,freeze

ORIGINAL=struct.Struct('<12I6Q7I9Q')
COST=struct.Struct('<12I6Q7I12Q')
TOTAL=8*84
ROLES=('native','ui','filtered')


def order(seed):
    return [((i+seed)%3,1+((i+seed)%6)//3) for i in range(6)]


def elapsed(raw):
    hz,start,lock,ready,end,freq,a,b,c,*parts=raw
    demand(hz>0 and 0<start<=lock<ready<=end and freq>0 and 0<a<b<c,'Invalid or disjoint clocks')
    result=dict(elapsed=(end-start)*1e3/hz,lock=(ready-lock)*1e3/hz,
                prefix=(b-a)*1e3/freq,conversion=(c-b)*1e3/freq,total=(c-a)*1e3/freq)
    if parts:
        packed,upload,unpack=parts
        demand(b<=packed<=upload<=unpack<=c,'Invalid conversion order')
        for k,left,right in zip(('pack','readback','upload','unpack'),(b,*parts),(*parts,c)):
            result[k]=(right-left)*1e3/freq
    return result


def summary(points):
    return {k:{'median_ms':round(median(v),5),'p95_ms':round(sorted(v)[math.ceil(.95*len(v))-1],5)}
            for k,v in points.items()}


def report(raw,views,events=None):
    record={b'SFCBTIM1':ORIGINAL,b'SFCBTIM2':COST}.get(raw[:8])
    demand(record is not None and len(raw)==8+record.size*TOTAL and
           len(views)==8 and all('frame' in v for v in views),'Invalid timing capture')
    pairs=defaultdict(dict)
    clocks=set()
    results=defaultdict(lambda:defaultdict(list))
    for i,rec in enumerate(record.iter_unpack(raw[8:])):
        j,trial=divmod(i,84)
        cycle,slot=divmod(trial,6)
        mode,monitor=order(j+cycle)[slot]
        owner=views[j]
        initial=24+sum(v['vertices'] for v in owner['owners'])
        demand(rec[:4]==(owner['frame'],owner['mission'],mode,i+1) and rec[24]==monitor and
               rec[7]==(18 if mode else initial) and rec[8]==(initial-18 if mode==2 else 0)
               and rec[9]==rec[10]==int(mode==2) and rec[11]==4760 and rec[15]>0 and
               rec[18:21]==(0,0,1),'Timing rows do not match trial order or workload')
        observed=rec[7]
        if events is not None and monitor==2:
            commands=next(events,[])
            observed=sum(e.f for e in commands if e.op==2)
            demand(sum(e.op==2 for e in commands)==rec[23],'Mismatch in instrumented calls')
        demand(not divergences(rec[7],observed,rec[12],rec[13],rec[16],True),'Wrong timed workload')
        clocks.add((rec[21],rec[22],rec[25]))
        values=elapsed(rec[25:])
        if cycle<2:
            continue
        key=ROLES[mode]+(' observed' if monitor==2 else '')
        pairs[(j,cycle)][key]=values
        for metric,value in values.items():
            results[key][metric].append(value)
    demand((events is None or not next(events,[])) and len(clocks)==1 and len(pairs)==96 and
           all(len(batch)==6 for batch in pairs.values()),'Missing comparison or changed device')
    for a,b in [('filtered','native'),('ui','filtered'),*((k+' observed',k) for k in ROLES)]:
        for batch in pairs.values():
            for metric,value in batch[a].items():
                results[a+' minus '+b][metric].append(value-batch[b][metric])
    return dict(ms={k:summary(v) for k,v in results.items()},pairs=len(pairs),rows=TOTAL,
                warmup_skipped=TOTAL-6*len(pairs),gpu_and_cpu_clock=list(next(iter(clocks))),
                scope='Offscreen elapsed intervals. Conversion includes waiting on synchronous CPU surface work. '
                      'Only the ordered journal and layer observer are toggled. No UE, SFC or frame-rate claim.')


def verify(folder,payload,views):
    demand((folder/'ships.bin').read_bytes()==payload,'Timed input changed')
    route=json.loads((folder/'route.json').read_bytes())
    r=read(folder,route)
    demand(r['routes']==r['frames']==TOTAL//2 and not r['flags'] and
           not r['unsupported'] and not r['different_target_draws'] and not r['extra_written_dependencies']
           and not r['to_display'] and route['fixture'],'Unverified timed observation')
    m=json.loads((folder/'graphics-ops.json').read_bytes())
    raw=unpack((folder/'graphics-ops.z').read_bytes(),m['bytes'])
    result=report((folder/'cost.bin').read_bytes(),views,frames(raw[:m['closed']]))
    result['callback_events']=r['events']
    return result


if __name__=='__main__':
    payload,views=source.recorded()
    folder=fixture(source.BIN,source.includes(),payload,timed=True)
    result=verify(folder,payload,views)
    freeze(folder/'cost.json',result)
    print(json.dumps(result['ms']['filtered minus native']))

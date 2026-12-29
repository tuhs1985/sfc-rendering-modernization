"""Bounded receiver fence observations. QPC intervals, not GPU timestamp queries."""
import csv
import math
from statistics import median

def summarize(rows,frequency,gate=None):
    index={(x['frame'],x['sequence'],x['hash']):x for x in gate or ()}
    samples={key:[] for key in ('source_to_receiver','receiver_to_render_ready',
        'render_ready_to_ack','ack_to_pool','source_to_pool','pool_to_insert','insert_to_present')}
    joined=0
    def add(key,a,b):
        if a and b>=a:
            samples[key].append((b-a)*1000/frequency)
    for frame,seq,checksum,offered,received,ready,ack,pool,_ in rows:
        hit=index.get((frame,seq,checksum))
        if hit and offered and offered!=hit['offered']:
            continue
        if hit:
            offered=hit['offered']
        if gate is not None and not hit:
            continue
        joined+=1
        add('source_to_receiver',offered,received)
        add('receiver_to_render_ready',received,ready)
        add('render_ready_to_ack',ready,ack)
        add('ack_to_pool',ack,pool)
        add('source_to_pool',offered,pool)
        if hit:
            add('pool_to_insert',pool,hit['inserted'])
            add('insert_to_present',hit['inserted'],hit['presented'])
    return dict(joined=joined,**{k:dict(samples=len(v),median=median(v),
        p95=sorted(v)[math.ceil(.95*len(v))-1]) if v else dict(samples=0) for k,v in samples.items()})

def report(folder,gate=None):
    if gate is None and (folder/'native/stages.csv').is_file():
        with (folder/'native/stages.csv').open() as stream:
            gate=[dict(zip(('frame','sequence','hash','offered','inserted','presented','step'),map(int,row)))
                  for row in csv.reader(stream)]
    elif gate is None and (folder/'NATIVE-GATE-001.bin').is_file():
        from native_gate import record
        with (folder/'NATIVE-GATE-001.bin').open('rb') as stream:
            gate=[record(row) for row in iter(lambda:stream.read(128),b'')]
    with (folder/'receiver-timing.csv').open() as stream:
        frequency=int(next(stream))
        rows=[tuple(map(int,row)) for row in csv.reader(stream)]
    result=summarize(rows,frequency,gate)
    result['receiver_rows']=len(rows)
    return result

"""Join CONTACT-003's existing game and translation clocks. No live polling."""
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import world_paint_window as paint
from world_session import sealed
from world_paint_window import C,world,require,FIRST,COUNT,RUN
from contact_replay import extend
import work_join
import layer_survey as layer


def timeline(f,last,packet,gate,closed):
    device,enter,leave,flip=[extend(int(gate[i]),f.start) for i in (45,55,56,53)]
    require(f.start<=f.last<=f.finish and f.start<=f.draw<=last.tick<=f.finish and
            f.finish<=device<=enter<=packet.resolve<=packet.read<=leave<=closed<=
            packet.write<=packet.unpack<=packet.end<=flip<f.start+(1<<32),
            'Different surface or clock order in scene '+str(f.seq))
    return dict(last_setter_to_close=f.finish-f.last,
                entry_to_close=f.finish-f.start,
                first_primary_to_close=f.finish-f.draw,
                last_model_to_close=f.finish-last.tick,
                close_to_guard=enter-f.finish,
                guard_to_resolve=packet.resolve-enter,
                resolve_to_read=packet.read-packet.resolve,
                guard_to_read=packet.read-enter,
                close_to_read=packet.read-f.finish,
                read_to_leave=leave-packet.read,
                leave_to_write=packet.write-leave,
                write_to_flip=flip-packet.write,
                start_to_flip=flip-f.start)


def metrics(samples,hz):
    require(samples and hz>0,'Missing observations')
    summary={}
    for k in samples[0]:
        v=np.array([e[k] for e in samples],dtype=np.float64)*1000/hz
        summary[k]=np.percentile(v,[0,50,95,99,100]).round(4).tolist()
    return summary


def read():
    root=world.RUN.parent/RUN
    ref=world.LAB/'sample-007'/'results.json'
    require(ref.resolve()==ref and world.sha(ref)==paint.RECEIPT,'Different replay receipt')
    evidence=json.loads(ref.read_bytes())
    names=('layer-route.bin','layer-route.json','source-ops.z','source-ops.json',
           'outer-scenes.bin.z','outer-scenes.json','owner-draws.bin.z','fleet-storage.json')
    pins={k:evidence['inputs'][k] for k in names}
    require(evidence['source']==RUN and pins['source-ops.z']==paint.SOURCE and
            sealed(root,names)==pins,'Changed timing sources')
    info=json.loads((root/'source-ops.json').read_bytes())
    route=json.loads((root/'layer-route.json').read_bytes())
    hz=info['hz']
    require(all(info[k]==route[k] and info[k]>0 for k in ('hz','pid','thread')) and
            not info['other_thread'] and info['version']==74 and not route['discarded'] and
            not route['other_thread_events'],'Unbound timing source')
    data=C.decode((root/'source-ops.z').read_bytes(),info)
    a=np.frombuffer(data,'<u4').reshape(-1,10)
    paint.check(a,FIRST,COUNT,hz)
    gate=a[(a[:,1]==C.NAMES.index('gate'))&(a[:,0]>=FIRST)&(a[:,0]<FIRST+COUNT)]
    gates={k:gate[gate[:,2]==k,5] for k in (45,55,56,53)}
    close=a[(a[:,1]==C.NAMES.index('closed'))&(a[:,0]>=FIRST)&(a[:,0]<FIRST+COUNT)]
    rows=[layer.Packet(*fields) for fields in layer.ROW.iter_unpack((root/'layer-route.bin').read_bytes())]
    require(len(rows)==route['records'] and pins['layer-route.bin']==route['sha256'],
            'Unverified translated callback rows')
    scenes=list(C.journal(C.storage.load(root,'outer-scenes'),C.storage.load(root,'owner-draws')))
    match=work_join.correlate(rows,scenes)
    indices={entry.seq:i for i,entry in match.items()}
    observations=[]
    extents={}
    equal={k:0 for k in ('begin','first','last','end')}
    changes=[]
    prior=None
    for pos in range(COUNT):
        seq=FIRST+pos
        f,_,cameras,calls,_,_=scenes[seq-1]
        i=indices[seq]
        packet=rows[i]
        require(f.seq==int(close[pos,0])==seq and calls and packet.ordinal==i+1 and
                layer.paired(packet) and (not pos or indices[seq-1]+1==i),
                'Unmatched translated route '+str(seq))
        require(not f.faults and cameras['draw'] and f.primary and f.sets,
                'Unverified tactical camera '+str(seq))
        for key in equal:
            equal[key]+=int(cameras[key]==cameras['draw'])
        viewport=tuple(cameras['draw'][-6:-2])
        if viewport!=prior:
            changes.append((seq,f.frame,viewport))
            prior=viewport
        g={k:v[pos] for k,v in gates.items()}
        end=int(close[pos,7])+(int(close[pos,8])<<32)
        sample=timeline(f,calls[-1],packet,g,end)
        observations.append(sample)
        extents.setdefault(viewport,[]).append(sample)
    require(world.sha(ref)==paint.RECEIPT and sealed(root,names)==pins,'Timing evidence changed')
    return dict(source=RUN,scenes=COUNT,unit='milliseconds, min / p50 / p95 / p99 / max',
                start_display=indices[FIRST]+1,end_display=indices[FIRST+COUNT-1]+1,
                matches_primary=equal,changes=changes,
                summary=metrics(observations,hz),views=[
                    dict(viewport=v,scenes=len(entries),summary=metrics(entries,hz))
                    for v,entries in extents.items()],
                note='Map callbacks follow D3D11 Map. No native Lock return, UE or suppressed run measured.')


if __name__=='__main__':
    print(json.dumps(read(),indent=2))

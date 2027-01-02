"""Reconstruct fixture timing from the absolute gate and presentation markers."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import struct

from duplex_metrics import review
from pairing_timing import ROW, dist


def interleave(rows,samples,stages,hz):
    """Join the previous image's observed pickup to the *next* ship export."""
    obs={}
    for at,frame in samples:
        if frame in obs:
            raise ValueError('Repeated final image')
        obs[frame]=at
    sent={}
    for at,stage,frame in stages:
        if stage!=7:
            continue
        if frame in sent:
            raise ValueError('Duplicate UE export')
        sent[frame]=at
    offsets=[]
    for i,row in enumerate(rows):
        if row['display']!='returned':
            continue
        seen=obs.get(row['frame'])
        if seen is None or not row['origin']<=seen<=row['end']:
            raise ValueError('Inconsistent final image')
        if i+1==len(rows):
            continue
        nxt=rows[i+1]
        submit=sent.get(nxt['frame'])
        if submit is not None:
            if submit<nxt['origin']:
                raise ValueError('Next export predates its source')
            offsets.append((submit-seen)*1000/hz)
    return dict(matched=len(offsets),unmatched=max(len(rows)-1,0)-len(offsets),
                taken_before_next_submit=sum(x>0 for x in offsets),lead_ms=dist(offsets))


def service(rows,hz,paired):
    """Count a late or absent paired return once, including its insertion miss."""
    buckets=defaultdict(list)
    for row in rows:
        if not row['offered']:
            buckets['no_offer'].append(row)
            continue
        budget=row['deadline']-row['origin']
        if abs(budget-hz/20)<=1:
            phase='startup'
        elif abs(budget-hz/30)<=1:
            phase='steady'
        else:
            raise ValueError('Unexpected absolute budget')
        buckets[phase].append(row)
        if row['elapsed_ms']>=0:
            buckets['measured'].append(row)
    result={}
    for key,group in buckets.items():
        missed=absent=length=longest=insert=0
        for row in group:
            missing=paired and row['display']!='returned'
            absent+=missing
            if key=='no_offer':
                continue
            insert+=not row['inserted']
            failed=not row['inserted'] or missing or (paired and row['late'] is not False)
            missed+=failed
            length=length+1 if failed else 0
            longest=max(longest,length)
        result[key]=dict(total=len(group),without_return=absent,insertion_misses=insert,
                         final_only=missed-insert,missed=missed,longest=longest)
    return result


def audit(folder):
    session=json.loads((folder/'trial.json').read_bytes())
    if not (session['unchanged'] and session['completed_workload'] and
            json.loads((folder/'metrics.json').read_bytes())['trace_verified']):
        raise ValueError('Unverified workload')
    rows,_=review(folder)
    hz=json.loads((folder/'2/result.json').read_bytes())['frequency']
    result=service(rows,hz,session['role']=='D')
    if (folder/'pair-stages.bin').exists():
        stamps=list(struct.iter_unpack('<QQQ',(folder/'pair-stages.bin').read_bytes()))
        images=ROW.iter_unpack((folder/'image-timing.bin').read_bytes())
        obs=[(record[2],r['frame']) for r,record in zip(rows,images) if r['display']=='returned']
        measured=[r for r in rows if r['elapsed_ms']>=0]
        result['order']=interleave(measured,obs,stamps,hz)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directories',type=Path,nargs='+')
    for folder in parser.parse_args().directories:
        print(json.dumps({'run':folder.name,**audit(folder)},sort_keys=True))

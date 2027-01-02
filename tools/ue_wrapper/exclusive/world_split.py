"""Closed-file rehearsal of an OP scene split. No omission or live producer.

Compare native and translated command boundaries. Class labels are evidence
about topology and provenance only. A run cannot confer drawing permission.
"""
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from world_paint_window import C,world,require,RUN,FIRST,COUNT,RECEIPT,SOURCE,check
from world_session import sealed
from world_encounter import d,commands
import contact_replay

KINDS={1:'linked_hull',2:'unlinked_hull',3:'alternate',4:'unresolved_model',
       **commands.TAGS,20:'unknown_points',21:'unknown_lines',22:'unknown_quads'}
UNKNOWN=20


def join(keys,source):
    """One earlier producer for every consumption, in the same scene."""
    require(len(source)>0 and (source[1:]>source[:-1]).all(),'Repeated or reordered producer')
    pos=np.searchsorted(source,keys)
    require((pos<len(source)).all() and np.array_equal(source[pos],keys),'Missing producer')
    return pos


def key(rows):
    return (rows[:,0].astype(np.int64)<<32)|rows[:,2]


def label(rows):
    seq=rows[:,0]
    def match(name):
        return np.flatnonzero((seq>=FIRST)&(seq<FIRST+COUNT)&(rows[:,1]==C.NAMES.index(name)))
    placed,immediate,ranges,device,applied=map(match,('placed','immediate','accepted','device','applied'))
    accepted=rows[ranges]
    tags=np.zeros(len(accepted),dtype=np.uint8)
    is_list=(accepted[:,8]&256)!=0
    ids=key(accepted)
    links=placed[join(ids[is_list],key(rows[placed]))]
    require((links<ranges[is_list]).all() and (accepted[is_list,9]==1).all() and
            (accepted[is_list,3]>0).all(),'List order or route mismatch')
    kind=rows[links,4]
    linked=rows[links,5]>0
    known=(kind==d.PRIMARY)&linked
    require((~linked|known).all() and (rows[links,6].astype(bool)==linked).all() and
            (rows[links,7]==0).all() and ((rows[links,9]>rows[links,8])==linked).all(),
            'Partial or invalid placement')
    tags[is_list]=np.select([known,kind==d.PRIMARY,kind==d.ALTERNATE,kind==d.UNRESOLVED],[1,2,3,4])
    direct=~is_list
    origins=immediate[join(ids[direct],key(rows[immediate]))]
    types=rows[origins,4]
    route=accepted[direct,9]
    require((origins<ranges[direct]).all() and (accepted[direct,3]==0).all() and
            np.array_equal(rows[origins,3],route),'Primitive origin mismatch')
    tags[direct]=np.select([route==0,*[route==k for k in commands.TAGS]],
                           [np.select([types==0,types==2,types==7],[20,21,22]),*commands.TAGS])
    require((tags!=0).all(),'Unknown primitive type')
    begins=np.flatnonzero(accepted[:,4]==0)
    require(len(begins)==len(device)==len(applied)>0 and begins[0]==0 and
            np.array_equal(rows[device,2],rows[applied,2]) and (applied>device).all() and
            np.array_equal(seq[device],seq[applied]) and (rows[applied,5]&1).all(),
            'Lost device or applied state')
    parents=np.cumsum(accepted[:,4]==0,dtype=np.int64)-1
    submit=device[parents]
    mode=rows[submit,4]
    ends=np.cumsum(accepted[:,5],dtype=np.int64)
    calls=np.where(rows[device,4]==4,rows[device,6],rows[device,5])
    require((accepted[:,5]>0).all() and (submit>ranges).all() and
            (applied[:-1]<ranges[begins[1:]]).all() and (rows[device,9]==1).all() and
            np.array_equal(seq[submit],seq[ranges]) and
            np.array_equal(ends,np.cumsum(calls,dtype=np.int64)[parents]-
                           calls[parents]+accepted[:,4]+accepted[:,5]),
            'Missing, overlapping or deferred span')
    require(np.array_equal(mode,np.where(tags==20,1,np.where((tags==9)|(tags==21),2,4))) and
            np.all(accepted[:,5]%np.where(mode==4,3,mode)==0),'Changed topology')
    return accepted,tags,calls,seq[device],rows[applied,6][parents]


def packets(lengths,widths,tags):
    """Score overlapping spans on the same ordered element axis."""
    end=np.cumsum(lengths,dtype=np.int64)
    cuts=np.cumsum(widths,dtype=np.int64)
    require(len(lengths)==len(tags)>0 and len(widths)>0 and np.all(lengths>0) and np.all(widths>0)
            and end[-1]==cuts[-1],'Unequal work on the two sides')
    lo=np.searchsorted(end,cuts-widths,side='right')
    hi=np.searchsorted(end,cuts,side='left')
    def mixed(codes):
        jumps=np.cumsum(np.r_[False,codes[:-1]!=codes[1:]],dtype=np.int64)
        return int((jumps[lo]!=jumps[hi]).sum())
    classes={}
    for label in np.unique(tags):
        # A packet containing more than one class counts once for each
        # affected class, never twice in the total or the mixed count.
        counts=np.r_[0,np.cumsum(tags==label,dtype=np.int64)]
        classes[KINDS[label]]=int((counts[hi+1]!=counts[lo]).sum())
    require(sum(classes.values())>=len(widths)+mixed(tags) and
            (mixed(tags)>0 or sum(classes.values())==len(widths)),'Inconsistent packet attribution')
    return dict(total=len(widths),contributors=classes,mixed=mixed(tags),
                lists_and_primitives=mixed(tags<=4),
                unknown_direct_and_other=mixed(tags>=UNKNOWN),
                pause_and_other=mixed(tags==12))


class Capture:
    def __init__(self):
        self.frames=[]

    def interval(self,seq,native,translated):
        if FIRST<=seq<FIRST+COUNT:
            require(seq==FIRST+len(self.frames) and sum(native)==sum(translated)>0,
                    'Mismatched contact frame')
            self.frames.append((native,translated))

    def widths(self,scenes,device):
        require(len(self.frames)==COUNT,'Incomplete scene coverage')
        native=np.concatenate([x for x,_ in self.frames])
        indices=np.repeat(np.arange(FIRST,FIRST+COUNT),[len(x) for x,_ in self.frames])
        require(np.array_equal(device,native) and np.array_equal(scenes,indices),'Unmatched device cuts')
        return np.concatenate([y for _,y in self.frames])


def report(accepted,tags,calls,outputs,handles,*,count=COUNT):
    sizes=accepted[:,5]
    scenes=accepted[:,0]
    def counts(who):
        return dict(ranges=int(who.sum()),elements=int(sizes[who].sum()),scenes=len(np.unique(scenes[who])))
    order=np.arange(len(tags))
    start=np.full(count,len(tags),dtype=np.int64)
    last=np.full(count,-1,dtype=np.int64)
    hull=(tags==1)|(tags==2)
    np.minimum.at(start,scenes[hull]-FIRST,order[hull])
    np.maximum.at(last,scenes[hull]-FIRST,order[hull])
    require((last>=start).all(),'Missing primary intervals')
    early=order<start[scenes-FIRST]
    late=order>last[scenes-FIRST]
    unknown=tags>=UNKNOWN
    groups={}
    for label in np.unique(tags):
        who=tags==label
        groups[KINDS[label]]=dict(**counts(who),before=int((who&early).sum()),
                                 between=int((who&~(early|late)).sum()),after=int((who&late).sum()))
    def immediate_sites(which):
        return {str(h):counts(which&(handles==h)) for h in np.unique(handles[which])}
    return dict(groups=groups,unknown=counts(unknown),
                early_quads=immediate_sites((tags==22)&early),
                late_quads=immediate_sites((tags==22)&late),
                unresolved_state_or_origin=counts(unknown|(tags==2)|(tags==4)),
                unknown_handles=immediate_sites(unknown),
                native=packets(sizes,calls,tags),translated=packets(sizes,outputs,tags),
                verified_suppression=0,suppression_allowed=False)


def run():
    root=world.RUN.parent/RUN
    ref=world.LAB/'sample-007/results.json'
    require(ref.resolve()==ref and world.sha(ref)==RECEIPT,'Changed replay receipt')
    evidence=json.loads(ref.read_bytes())
    names=('layer-route.bin','layer-route.json','source-ops.z','source-ops.json','graphics-ops.json',
           'outer-scenes.bin.z','outer-scenes.json','owner-draws.bin.z','fleet-storage.json')
    pins={k:evidence['inputs'][k] for k in names}
    require(evidence['source']==RUN and pins['source-ops.z']==SOURCE and
            sealed(root,names)==pins,'Changed inputs')
    route=json.loads((root/'layer-route.json').read_bytes())
    info=json.loads((root/'source-ops.json').read_bytes())
    require(info['version']==74 and not info['other_thread'] and not info['outstanding'] and
            all(info[k]==route[k] and info[k]>0 for k in ('pid','thread','hz')),'Changed source control')
    raw=C.decode((root/'source-ops.z').read_bytes(),info)
    rows=np.frombuffer(raw,'<u4').reshape(-1,10)
    surface=check(rows,FIRST,COUNT,info['hz'])
    accepted,tags,widths,scenes,handles=label(rows)
    capture=Capture()
    def pair(route_rows,closed,initial,tail):
        stream=C.journal(C.storage.load(root,'outer-scenes'),C.storage.load(root,'owner-draws'))
        return contact_replay.replay(route_rows,closed,initial,tail,C.ROW.iter_unpack(raw),stream,
                                     interval=capture.interval)
    audit=C.graphics.inspect(root,route,replay=pair)['replay']
    require(not audit['suppression_allowed'] and sealed(root,names)==pins and
            world.sha(ref)==RECEIPT,'Changed proof or evidence')
    result=report(accepted,tags,widths,capture.widths(scenes,widths),handles)
    return dict(source=RUN,split=result,preparations=audit['roles'],unassigned=audit['unassigned_leading_draws'],
                native_guarded_surface_events=surface['guarded_surface_events'],
                note='Tactical spans only. Texture handles describe observations, never identity or pixel contents.')


if __name__=='__main__':
    print(json.dumps(run(),indent=2))

"""Developer-only evidence. Keep renderer admission separate from native draws."""
from collections import Counter, defaultdict, namedtuple
import hashlib
import json
import math
import struct

import observation as outer
from zoom_timing import ZoomTrace

DETAIL=struct.Struct('<8I3Q68sI')
Event=namedtuple('Event','scene frame kind owner revision ordinal outcome flags tick sequence checksum pose spare')
PRIMARY,SECONDARY,ALTERNATE,UNRESOLVED,ROSTER,SEAL=range(1,7)
NO_BATCH,STAGED,PUBLISHED=range(3)
EMPTY=bytes(68)
REASONS=('none','no_alternate','alternate_manager','alternate_count','alternate_list',
         'alternate_mode','alternate_caller','rejected_scope')


def require(condition,message):
    if not condition:
        raise ValueError(message)


def model(raw):
    # Only the affine byte is retained. Reject unstable or degenerate evidence.
    values=struct.unpack('<16fI',raw)
    if (values[16] not in (0,256) or values[12:16]!=(0.,0.,0.,1.) or
            not all(map(math.isfinite,values[:16]))):
        return None
    a,b,c,_,d,e,f,_,g,h,i=values[:11]
    if abs(a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g))<1.e-12:
        return None
    return values[:16]


def journal(data,raw):
    """Require one complete close per scene, including scenes before the ship clock."""
    require(0<len(raw)<=outer.Observation.detail_limit*DETAIL.size and len(raw)%DETAIL.size==0,
            'Incomplete draw journal')
    capacity=outer.owner_limit(data)
    events=map(lambda fields:Event(*fields),DETAIL.iter_unpack(raw))
    last=0
    for f,ids,cameras in outer.rows(data):
        require(f.seq==last+1,'Incomplete outer scene')
        last=f.seq
        calls=[]
        staged={}
        tick=f.start
        while True:
            item=next(events,None)
            require(item and (item.scene,item.frame)==(f.seq,f.frame) and not item.spare and
                    f.start<=item.tick<=f.finish,'Wrong scene or draw stamp')
            if item.kind==SEAL:
                require(item.flags<=255 and item.pose==EMPTY and item.ordinal==len(staged) and
                        item.outcome<=PUBLISHED and bool(item.outcome)==bool(staged),'Bad draw close')
                if item.outcome==PUBLISHED:
                    require(item.owner in staged and staged[item.owner].revision==item.revision and
                            item.sequence and item.checksum and f.frame and
                            item.tick<=staged[item.owner].tick,'Invalid published owner or offer')
                else:
                    require(not any((item.owner,item.revision,item.sequence,item.checksum)),
                            'Unexpected publication')
                break
            if item.kind==PRIMARY and item.flags&8:
                require(data.startswith(outer.storage.CURRENT) and not item.revision and
                        not item.flags&1 and 0<(item.sequence&0xffffffff)<=65536 and
                        0<(item.sequence>>32)<=65536 and item.checksum,
                        'Bad pending geometry evidence')
            else:
                require(not item.sequence and not item.checksum,'Unexpected frame key')
            if item.kind==ROSTER:
                require(item.owner and item.revision and item.owner not in staged and f.frame and
                        len(staged)<capacity and item.ordinal==len(staged)+1 and not item.flags and
                        not item.outcome and (not staged or item.tick==next(iter(staged.values())).tick),
                        'Duplicate, incomplete or conflicting registry row')
                staged[item.owner]=item
                continue
            require(not staged and item.ordinal==len(calls)+1 and item.tick>=tick and
                    item.kind in (PRIMARY,SECONDARY,ALTERNATE,UNRESOLVED),'Draw order changed')
            if item.kind in (PRIMARY,SECONDARY):
                require(item.owner in ids and ids[item.owner] & (4 if item.kind==PRIMARY else 8) and
                        item.outcome==item.kind,'Inconsistent ship draw')
            else:
                require(not item.owner and 3<=item.outcome<=7 and (item.kind!=ALTERNATE or item.outcome==3),
                        'Inconsistent unbound draw')
            if item.kind!=PRIMARY:
                require(not item.revision and item.pose==EMPTY and
                        (0<item.flags<len(REASONS) if item.kind==UNRESOLVED else not item.flags),
                        'Unexpected pose or unclassified route')
            else:
                reason=item.flags&~9
                require((not reason or (capacity>32 and reason in (2,4) and not item.revision))
                        and (not item.flags&1 or item.pose==EMPTY),
                        'Partial native transform')
            tick=item.tick
            calls.append(item)
        require(len(calls)==f.wrappers and sum(not x.owner for x in calls)==f.unbound and
                sum(x.kind==PRIMARY for x in calls)==f.primary and
                {x.owner for x in calls if x.kind==PRIMARY}=={i for i,v in ids.items() if v&4} and
                {x.owner for x in calls if x.kind==SECONDARY}=={i for i,v in ids.items() if v&8},
                'Missing or invented dispatch')
        yield f,ids,cameras,calls,staged,item
    require(next(events,None) is None,'Trailing draw data')


def admission(p,staged,waiting,camera):
    ready={}
    for x in p['instances']:
        i=x['owner_epoch']
        require(i not in ready and i not in waiting and i in staged and
                staged[i].revision==x['revision'] and
                model(staged[i].pose)==tuple(v for row in x['model'] for v in row),
                'Prepared pose differs from publication')
        ready[i]=x['revision']
    require(all(i in staged and staged[i].revision==r for i,r in waiting.items()),
            'Stale waiting owner or revision')
    a,b,v=p['camera']
    require(tuple(k for mat in (a,b) for row in mat for k in row)+tuple(v)==camera,
            'Offer does not have the same tactical camera')
    return ready


def reconcile(data,raw,poses,waiting):
    """Join by outer scene, native frame, anchor sequence, checksum and exact offer tick.

    The registry includes ships outside the camera. A wrapper indicates submission,
    never GPU execution. Keep all absences distinct and never invent an empty scene.
    """
    remaining={}
    for p in poses:
        key=(p['frame'],p['sequence'],p['cohort_hash'])
        require(key not in remaining,'Duplicate reader packet')
        remaining[key]=p
    pending=defaultdict(dict)
    require(len(waiting)<=8192,'Unbounded readiness records')
    for w in waiting:
        require(len(w)==5 and all(type(i) is int and i>0 for i in w),'Invalid readiness record')
        k=tuple(w[:3])
        require(k in remaining and w[3] not in pending[k],'Stale or duplicate preparation sample')
        pending[k][w[3]]=w[4]
    count=Counter(dict.fromkeys((
        'primary_pose_valid','primary_pose_invalid','pose_equal','pose_changed','revision_mismatch',
        'missing_revision','raw_not_drawn','duplicate_primary','unknown_calls','alternate_calls',
        'waiting_draws','ready_draws','unpublished_draws','no_batch_draws','unsampled_draws',
        'absent_draws','after_seal_draws','unaccounted_draws','unaccounted_rows','issues',
        'published','staged_only','polled','scenes','primaries','preclock_draws'),0))
    if outer.owner_limit(data)>32:
        count.update(capture_slot_used=0,capture_failed=0)
    first={}
    first_ready={}
    examples={}
    causes=Counter()
    unknown=Counter()
    timeline=[]
    published=set()
    for f,ids,cameras,calls,staged,end in journal(data,raw):
        count['scenes']+=1
        count['issues']+=bool(f.faults or end.flags)
        if end.flags:
            causes[str(end.flags)]+=1
        count['alternate_calls']+=sum(x.kind==ALTERNATE for x in calls)
        count['unknown_calls']+=sum(x.kind==UNRESOLVED for x in calls)
        unknown.update(REASONS[x.flags] for x in calls if x.kind==UNRESOLVED)
        ready={}
        held={}
        received=False
        if end.outcome==PUBLISHED:
            require(f.frame not in published,'Duplicate published frame')
            published.add(f.frame)
            count['published']+=1
            key=f.frame,end.sequence,end.checksum
            p=remaining.pop(key,None)
            if p:
                require(p['offered']==end.tick,'Offer stamp changed')
                held=pending.pop(key,{})
                ready=admission(p,staged,held,cameras['draw'])
                received=True
                count['polled']+=1
                count['unaccounted_rows']+=len(staged)-len(ready)-len(held)
                for i in ready:
                    first_ready.setdefault(str(i),f.frame)
        elif end.outcome==STAGED:
            count['staged_only']+=1
        seen=set()
        for x in calls:
            if x.kind!=PRIMARY:
                continue
            count['primaries']+=1
            count['duplicate_primary']+=x.owner in seen
            seen.add(x.owner)
            pose=model(x.pose)
            count['primary_pose_invalid' if pose is None else 'primary_pose_valid']+=1
            count['missing_revision']+=not x.revision
            if x.flags&2: count['capture_slot_used']+=1
            if x.flags&4: count['capture_failed']+=1
            count['preclock_draws']+=not f.frame
            row=staged.get(x.owner)
            if row:
                count['revision_mismatch']+=bool(x.revision and row.revision!=x.revision)
                same=pose is not None and pose==model(row.pose)
                count['pose_equal' if same else 'pose_changed']+=1
            if not staged:
                state='no_batch'
            elif not row:
                state='after_seal' if x.tick>next(iter(staged.values())).tick else 'absent'
            elif end.outcome==STAGED:
                state='unpublished'
            elif not received:
                state='unsampled'
            elif x.owner in held:
                state='waiting'
            elif x.owner in ready:
                state='ready'
            else:
                state='unaccounted'
            count[state+'_draws']+=1
            sample=dict(scene=f.seq,frame=f.frame,owner=x.owner,revision=x.revision,
                        state=state,pose_valid=pose is not None)
            if len(timeline)<40:
                timeline.append([f.seq,f.frame,x.owner,x.revision,state])
            first.setdefault(str(x.owner),sample)
            examples.setdefault(state,sample)
        count['raw_not_drawn']+=len(set(staged)-seen)
    require(not remaining and not pending,'Reader sample without its exact source publication')
    return dict(count,events=len(raw)//DETAIL.size,first_draws=first,first_ready=first_ready,
                examples=examples,scope_flags=dict(causes),unresolved_reasons=dict(unknown),
                opening_draws=timeline,sha256=hashlib.sha256(raw).hexdigest(),
                waiting_sha256=hashlib.sha256(json.dumps(waiting,separators=(',',':')).encode()).hexdigest(),
                visibility_proven=False,suppression_allowed=False)


class ReadinessTrace(ZoomTrace):
    """Retain only validated, current unprepared IDs. Never submit poses or wait."""
    def __init__(self,reader,waiting_limit=8192):
        super().__init__(limit=outer.storage.POSE_BYTES)
        self.reader=reader
        self.waiting_limit=waiting_limit
        self.waiting=[]
        self.waiting_dropped=0

    def observe(self,snapshot):
        count=self.records
        super().observe(snapshot)
        if self.records==count:
            return
        # The owner table can retain a previous sample while an asset is built.
        # Only accept the snapshot from this exact session, producer and offer.
        for owner,(context,revision,*_) in self.reader._definition_observations.items():
            if all(context[k]==snapshot[k] for k in ('sequence','frame','session','source_pid',
                                                      'anchor','anchor_revision')):
                if len(self.waiting)>=self.waiting_limit:
                    self.waiting_dropped+=1
                else:
                    self.waiting.append([*self.previous,owner,revision])

    def save(self,path):
        return dict(super().save(path),waiting=self.waiting,waiting_dropped=self.waiting_dropped)

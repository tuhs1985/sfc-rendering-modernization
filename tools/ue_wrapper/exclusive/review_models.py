"""Cross-check every ownerless submission after SFC has exited.

This suffix describes a single submission. Neither the visual path, the list
size, a model basename nor a repeated transform is a simulation entity ID.
"""
from collections import Counter
import hashlib
import re
import struct

import observation as outer
from draw_visibility import journal,model,require,ALTERNATE,UNRESOLVED,EMPTY

ROW=struct.Struct('<6IQ68s68s')
ROUTES=('unclassified','manager_visual','second_visual','other_visual','alternate','indexed','overlay')
CHAIN,SOURCE,NAMED,MATRIX,VIEW,SAME_VIEW=(1,2,4,8,16,32)
BASENAME=re.compile(rb'[a-z0-9_+-][a-z0-9_+ .-]{0,62}\.mod')


ORIGIN=struct.Struct('<6IQQ')
SIGNED=64


def provenance(payload,count,route):
    vertices,total,parent,piece,first,pieces,digest,epoch=ORIGIN.unpack_from(payload)
    require(0<vertices<=65536 and digest and not any(payload[ORIGIN.size:]),
            'Invalid geometry evidence')
    if route==4:
        require(total==count and not any((parent,piece,first,pieces,epoch)),
                'Indexed data on alternate camera')
    else:
        require(parent and epoch and 0<=piece<pieces<=256 and
                (first==0)==(piece==0) and 0<count<=total<=8192 and first+count<=total and
                (first+count==total)==(piece+1==pieces) and first>=piece and
                total-first-count>=pieces-piece-1,'Invalid indexed range')
    return vertices,total,parent,piece,first,pieces,digest,epoch


class Origins:
    def __init__(self):
        self.children={}
        self.counts=Counter(dict.fromkeys(('alternate','indexed','overlay','matched_pairs'),0))
        self.previous=None

    def observe(self,payload,route,scene,ordinal,count,pose):
        proof=provenance(payload,count,route)
        epoch=proof[-1]
        if route==4:
            self.counts['alternate']+=1
            return
        identity=(proof,count)
        require(self.children.setdefault(epoch,identity)==identity,
                'Fragment changed parent, range or geometry')
        self.counts['indexed' if route==5 else 'overlay']+=1
        if route==6 and model(pose) and self.previous==(scene,ordinal-1,identity,pose):
            self.counts['matched_pairs']+=1
        self.previous=(scene,ordinal,identity,pose) if route==5 else None


def compare(data,details,raw):
    require(len(raw)%ROW.size==0 and len(raw)<=outer.Observation.model_limit*ROW.size,
            'Unexpected model evidence length')
    samples=ROW.iter_unpack(raw)
    current=data.startswith(outer.storage.CURRENT)
    origins=Origins()
    counts=Counter(dict.fromkeys(('calls','scenes','peak_per_scene','alternate','unnamed',
            'unmatched','other_view','missing_view','missing_pose','invalid_pose','named_same_view'),0))
    names=Counter()
    routes=Counter()
    flags=Counter()
    examples={}
    intervals=[]
    interval_count=0
    previous=None
    for f,_,cameras,calls,_,_ in journal(data,details):
        number=0
        group=Counter()
        other=0
        for d in calls:
            if d.kind not in (ALTERNATE,UNRESOLVED):
                continue
            item=next(samples,None)
            require(item is not None,'Missing model sample')
            scene,frame,ordinal,route,count,bits,tick,pose,label=item
            require((scene,frame,ordinal,tick)==(d.scene,d.frame,d.ordinal,d.tick) and
                    route<(len(ROUTES) if current else 5) and count<=65536 and bits<(128 if current else 64) and
                    (route==4)==(d.kind==ALTERNATE),'Wrong model provenance')
            require(bool(route)==bool(bits&CHAIN) and
                    (not bits&CHAIN or (count and d.outcome==3)) and
                    (not bits&SOURCE or (bits&CHAIN and route in (1,2,3))) and
                    (not bits&NAMED or bits&SOURCE) and (route!=4 or bits&CHAIN) and
                    (not bits&SAME_VIEW or (bits&VIEW and cameras['begin'] is not None)),
                    'Inconsistent model observations')
            name=None
            require(route<5 or bits&SIGNED,'Unsigned fragment')
            if bits&SIGNED:
                require(route in (4,5,6) and bits&CHAIN and not bits&(NAMED|SOURCE),
                        'Wrong origin type')
                origins.observe(label,route,scene,ordinal,count,pose)
            elif bits&NAMED:
                base,end,rest=label.partition(b'\0')
                require(end and not any(rest) and BASENAME.fullmatch(base),'Invalid model label')
                name=base.decode('ascii')
                names[name]+=1
            else:
                require(label==EMPTY,'Unexpected unverified model name')
            require(bits&MATRIX or pose==EMPTY,'Unexpected unverified transform')
            valid=model(pose) if bits&MATRIX else None
            if route!=4:
                if name: group[name]+=1
                else: other+=1
            counts['calls']+=1
            counts['alternate']+=route==4
            counts['unmatched']+=not bits&CHAIN
            counts['unnamed']+=route!=4 and not name
            counts['other_view']+=bool(bits&VIEW and not bits&SAME_VIEW)
            counts['missing_view']+=not bits&VIEW
            counts['missing_pose']+=not bits&MATRIX
            counts['invalid_pose']+=bool(bits&MATRIX and valid is None)
            counts['named_same_view']+=bool(name and bits&SAME_VIEW and valid)
            number+=1
            flags[str(bits)]+=1
            routes[ROUTES[route]]+=1
            key=(ROUTES[route],name,count,bits)
            if len(examples)<64 and key not in examples:
                examples[key]=dict(scene=scene,frame=frame,ordinal=ordinal,route=ROUTES[route],
                                   polygons=count,flags=bits,name=name,
                                   position=list(valid[3:12:4]) if valid else None)
        # Aggregate only adjacent scenes with the same observed multiplicities.
        # Never infer that a particular instance survived from frame to frame.
        if group or other:
            signature=(dict(group),other,f.epoch)
            if previous and previous[:3]==signature and previous[3]+1==f.frame:
                if interval_count<=64: intervals[-1]['last']=f.frame
            else:
                interval_count+=1
                if interval_count<=64:
                    intervals.append(dict(first=f.frame,last=f.frame,names=dict(group),unnamed=other))
            previous=(*signature,f.frame)
        else:
            previous=None
        counts['scenes']+=bool(number)
        counts['peak_per_scene']=max(counts['peak_per_scene'],number)
    require(next(samples,None) is None,'Trailing model evidence')
    if current:
        counts['origins']=dict(origins.counts,children=len(origins.children))
    return dict(counts,sha256=hashlib.sha256(raw).hexdigest(),routes=dict(routes),
                intervals=intervals,interval_count=interval_count,intervals_truncated=interval_count>64,
                basenames=dict(names),observations=dict(flags),examples=list(examples.values()),
                visibility_proven=False,suppression_allowed=False)

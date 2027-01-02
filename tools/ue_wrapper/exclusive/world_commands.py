"""Private offline renderer inputs. Only derived counts may leave this reader.

The existing contact reader still verifies scene identity, active surfaces,
accepted spans, device accounting and successful restoration. These extra
commands cannot authorize suppression. Glyph keys are *not* anonymized text.
"""
from collections import Counter
import math
import struct

from operation_trace import demand
from contact_origins import LABELS

TAGS={9:'grid',10:'shield',11:'drone',12:'pause'}
# 200 retains an unrecognized caller. No semantic role is inferred from
# the texture handle or the file associated with an atlas lead.
DIRECT={k:'site_'+str(k) for k in LABELS if k not in TAGS}
DIRECT[200]='unidentified'
TRIGGERS={10,11,12,125,131,149,152,153}
POINT=struct.Struct('<I3fI3f')
WORDS=struct.Struct('<8I')


def fingerprint(data):
    key=14695981039346656037
    for v in data:
        key=((key^v)*1099511628211)&0xffffffffffffffff
    return key


def signed(word):
    return word-2**32 if word>=2**31 else word


def lookup(faces):
    # Identical masks in different fonts are interchangeable for this one
    # already-positioned operation. Different masks with one key are unsafe.
    result={}
    for face in faces.values():
        for _,_,_,w,h,mask in face:
            if not w or not h:
                continue
            k=w,h,fingerprint(mask)
            demand(len(mask)==w*h and result.setdefault(k,mask)==mask,'Ambiguous coverage key')
    return result


class Samples:
    def __init__(self,*,effects=False):
        self.effects=effects
        self.tags={**TAGS,**DIRECT} if effects else TAGS
        self.triggers=TRIGGERS if effects else {10,11,12}
        self.origins=Counter()
        self.direct={}
        self.effect_binding=None
        self.cues=self.mixed=0
        self.items={}
        self.rejected=Counter()
        self.shapes=Counter()
        self.order=self.letters=self.vertices=0
        self.reset(0)

    def reset(self,seq):
        self.seq=seq
        self.main=self.ended=self.closed=False
        self.draw=self.glyph=self.pending=self.spans=self.applied=None
        self.remaining=self.limit=self.n=self.pen_count=0
        self.lines=self.pens=False
        self.anchor=None
        self.active=None
        self.last_placement=None
        self.producers={}
        self.crossing=False

    def observe_binding(self,name,a):
        # The native observer updates its slot only on BOTH the wrapper and
        # the underlying device success. Keep it across scene boundaries.
        # Save no pixel provenance claim. The full translated replay checks
        # the state transition, resource birth and upload history separately.
        if name=='image' or (name=='retire' and a[0]==30):
            self.effect_binding=None
        elif name=='texture':
            if a[3]==0:
                self.effect_binding=a if a[4] and not a[5] else None
            elif a[3]>1 and not a[2]:
                self.effect_binding=None
        elif self.effect_binding:
            b=self.effect_binding
            if ((name=='retire' and a[0]==29 and a[1]==b[1]) or
                (name=='content' and a[1]==b[1] and (a[2],a[4])!=(b[6],b[7]))):
                self.effect_binding=None

    def recorded_binding(self):
        b=self.effect_binding
        if (b and b[0]==self.draw[5] and self.applied[3]&1 and
            b[1]==self.applied[4] and bool(b[1])==bool(b[6]) and (b[1] or not b[7])):
            return tuple(b[6:])
        return None

    def incoming(self,seq,name,a):
        self.order+=1
        extra=name.startswith('world_')
        demand(not self.remaining or name=='world_point','Interrupted projected primitive')
        demand(not self.glyph or name=='world_letter','Missing sampled ink')
        if name=='open':
            demand(not self.pending,'Incomplete geometry in previous scene')
            self.reset(seq)
        if extra:
            demand(seq==self.seq and seq and not self.ended,'Sample outside its source scene')
        if self.effects and name in ('image','texture','content','retire'):
            self.observe_binding(name,a)
        previous=self.last_placement
        self.last_placement=a if name=='placed' else None
        if name=='world_cue':
            demand(self.effects and not self.closed and previous and previous==[a[0],1,1,0,0,0,0,0]
                   and a[0]>0 and not any(a[1:]),'Unexpected primary sampling cue')
            self.main=True
            self.cues+=1
        elif name=='immediate' and self.effects:
            demand(a[0] and a[0] not in self.producers and (not a[1] or a[1] in LABELS)
                   and a[2]<=9 and not any(a[3:]),'Unknown or repeated immediate origin')
            self.producers[a[0]]=a[1]
            self.origins[str(a[1])]+=1
        elif name=='placed' and a[1:3]==[1,1] and a[3] and a[4] and a[7]>a[6] and not a[5]:
            self.main=True
        elif name=='closed':
            self.closed=True
        elif name=='cursor' or (name=='gate' and a[0] in (23,24,25,26)):
            self.ended=True
        elif name=='accepted':
            direct=not a[6]&256
            if self.effects and direct:
                demand(self.producers.get(a[0])==a[7],'Changed or missing direct producer')
            tag=(a[7] or 200) if self.effects and direct else a[7] if direct and a[7] in TAGS else 0
            if self.effects:
                if direct:
                    self.direct.setdefault(tag,Counter())['ranges']+=1
                if self.spans is not None and tag!=self.spans and not self.crossing:
                    self.crossing=True
                    self.mixed+=1
            self.spans=tag if self.spans is None or self.spans==tag else 0
        elif name=='device':
            self.draw=a
            self.anchor=self.spans
            self.crossing=False
            self.spans=self.applied=None
        elif name=='applied':
            self.applied=a
        elif name=='world_start':
            serial,tag,candidate,reason,*reserved=a
            demand(0<serial<=96 and serial==len(self.items)+1 and seq not in self.items
                   and candidate>=serial and reason in (1,2,3) and not any(reserved)
                   and (reason!=2 or tag in self.triggers)
                   and not self.closed and (self.main or tag==9 or (self.effects and tag==119 and self.draw and self.draw[2]==1))
                   and ((tag==0 and reason!=2) or (tag in self.tags and tag==self.anchor and self.applied)),
                   'Invalid sample start')
            self.active=dict(scene=seq,trigger=tag,reason=reason,operations=[],misses=Counter())
            self.items[seq]=self.active
        elif name=='glyph':
            if self.active and self.main and not self.ended and not self.pens:
                self.glyph=a
        elif name=='glyph_miss' and self.active and self.main and not self.ended:
            self.reject('destination')
        elif name=='world_letter':
            self.letter(a)
        elif name=='world_draw':
            self.geometry(a)
        elif name=='world_point':
            self.point(a)
        elif name=='result':
            if self.effects and self.anchor:
                demand(self.draw and a[0:2]==self.draw[:2],'Changed direct result')
                counts=self.direct[self.anchor]
                counts['requests']+=1
                counts['failed' if a[2]&0x80000000 else 'returned']+=1
            if self.pending:
                demand(self.draw and seq==self.seq and a[0:2]==self.draw[:2] and
                       not self.remaining,'Sample result out of sequence')
                if a[2]&0x80000000:
                    self.reject('failed_draw')
                else:
                    self.active['operations'].append(self.pending)
                    self.shapes[self.pending['kind']]+=1
                    if self.effects:
                        counts=self.direct[self.anchor]
                        counts['sampled']+=1
                        counts['vertices']+=len(self.pending['points'])
                        if self.pending['binding'] is None:
                            counts['unresolved_binding']+=1
                self.pending=None
            self.draw=self.applied=self.anchor=None
        elif extra:
            raise ValueError('Unrecognized world command')

    def reject(self,reason):
        self.rejected[reason]+=1
        self.active['misses'][reason]+=1

    def letter(self,a):
        demand(self.glyph and self.active and not self.pens,'Orphaned HUD ink')
        mode,role,image,generation,x,y,w,h=self.glyph
        self.glyph=None
        self.pen_count+=1
        error,colour,left,top,right,bottom,lo,hi=a
        if error:
            demand(error in (1,2,3,4) and not any(a[1:]) and
                   (error==1)==(self.pen_count==1025),'Invalid ink rejection')
            self.reject('ink_'+str(error))
            self.pens=error==1
            return
        demand(mode in (27,28) and role in (1,2) and image and generation and
               self.pen_count<=1024 and colour<=65535 and 0<w<=128 and 0<h<=128 and
               w*h<=4096 and left<=right<=16384 and top<=bottom<=16384,'Bad sampled pen')
        self.active['operations'].append(dict(kind='letter',order=self.order,mode=mode,role=role,
                image=image,generation=generation,x=signed(x),y=signed(y),w=w,h=h,
                colour=colour,clip=(left,top,right,bottom),key=lo|(hi<<32)))
        self.letters+=1

    def geometry(self,a):
        req,tag,n,error,*reserved=a
        demand(self.active and self.draw and self.applied and not self.pending and not self.closed
               and not self.lines and not any(reserved) and tag in self.tags and self.anchor==tag and
               (tag==9 or self.main or (self.effects and tag in DIRECT)) and req==self.applied[0]==self.draw[0] and self.draw[7],
               'Unbound sample draw')
        if error:
            demand(1<=error<=5 and not n,'Bad rejected geometry')
            self.reject('geometry_'+str(error))
            self.lines=error==2
            return
        _,site,mode,count,length,*_=self.draw
        demand((tag!=119 or mode==1) and (
               ((tag==9 or tag in DIRECT) and site==5 and mode==2 and n==count==2 and not length) or
               (tag in DIRECT and mode==1 and 0<n==count<=216 and not length) or
               (tag!=9 and mode==4 and 0<count<=216 and 0<n==length<=216 and n%3==0)),
               'Wrong primitive shape')
        self.n+=n
        demand(self.n<=(4096 if self.effects else 2048),'Unbounded sample')
        self.limit=count
        self.remaining=n
        self.pending=dict(kind=self.tags[tag],order=self.order,request=req,stage=self.applied[3:6],points=[])
        if self.effects:
            self.pending.update(origin=tag,topology=mode,binding=self.recorded_binding())

    def point(self,a):
        demand(self.pending and self.remaining and a[0]<self.limit,'Invalid sampled vertex')
        index,x,y,z,colour,rhw,u,v=POINT.unpack(WORDS.pack(*a))
        demand(all(map(math.isfinite,(x,y,z,rhw,u,v))),'Non-finite projected vertex')
        points=self.pending['points']
        if self.pending['kind']=='grid' or self.pending.get('topology') in (1,2):
            demand(index==len(points) and not any(a[5:]),'Unexpected grid attributes')
        points.append((index,x,y,z,colour,rhw,u,v))
        self.remaining-=1
        self.vertices+=1

    def report(self):
        demand(not self.pending and not self.remaining and not self.glyph,'Unfinished sample')
        return dict(samples=len(self.items),letters=self.letters,geometry=self.shapes,
                    vertices=self.vertices,rejections=self.rejected,
                    **(dict(direct_origins=self.origins,local_cues=self.cues,
                            mixed_batches=self.mixed,producers={
                                str(tag):dict(unit=LABELS[tag][0] if tag in LABELS else None,
                                              atlas='reviewed' if tag in LABELS and LABELS[tag][1] else
                                                    'lead' if tag in LABELS else 'unidentified',**values)
                                for tag,values in sorted(self.direct.items())}) if self.effects else {}))

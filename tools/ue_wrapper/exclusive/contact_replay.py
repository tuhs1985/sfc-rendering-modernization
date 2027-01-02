"""One-pass correlation of native device ranges with translated drawing attempts.

The streams do not contain translated vertex/index values. Even a unique
clock, state and length fit cannot prove payload equality or GPU execution.
Keep every gap and the leading, unclaimed draw. Never select work to omit.
"""
from collections import Counter, namedtuple

import operation_trace as op
from operation_trace import demand
from contact_trace import NAMES
import surface_routes
import work_join


Call=namedtuple('Call','end mode binding birth content ranges')
PERIOD=1<<32


def extend(low,begin):
    """The return stores the low QPC word. Never pick a different scene."""
    return begin+((low-begin)%PERIOD)


def source_scenes(events):
    """Recover the observed slot, including inherited state, in record order.

    Keep only one scene in memory. An ordinal names a particular list within
    a scene. Direct primitives can reuse that number and carry no owner.
    """
    seq=last=serial=0
    bind=state=waiting=None
    uploads={}
    objects={}
    for row in events:
        s,k,*a=row
        kind=NAMES[k]
        if kind=='open':
            demand(not seq and s and not waiting,'Overlapping source scenes')
            seq=s
            begin=previous=a[2]+(a[3]<<32)
            calls=[]
            pending=[]
            placements={}
        elif kind=='image' or (kind=='retire' and a[0]==30):
            bind=state=None
        elif kind=='content' and a[0]==13:
            # The producer advances content on a locked copy *attempt*.
            # Do not infer the success of the copy from the upload return.
            if a[6] and a[7]:
                demand(a[1] and a[2] and a[3] and a[4],'Missing native upload identity')
                uploads[a[2]]=(a[1],a[3],a[4])
        elif kind=='state':
            demand(not state and a[0] in (10,11),'Ambiguous source state')
            state=a
        elif kind=='texture':
            serial+=1
            demand(state and a[0]==serial and
                   (a[1],a[2],a[3],a[4],a[5])==(state[3],state[4],state[1],1,state[2]) and
                   not a[2] and not a[3] and not a[5] and bool(a[1])==bool(a[6]) and
                   ((state[0]==10)==(not a[1])),'Unproven slot-zero transition')
            if a[1]:
                demand(state[5] and objects.setdefault(a[6],state[5])==state[5],
                       'Texture object changed within a birth')
                if a[7]:
                    demand(uploads.get(a[6])==(a[1],state[5],a[7]),
                           'Bind disagrees with recorded upload')
                else:
                    demand(a[6] not in uploads,'Lost native texture content')
            else:
                demand(not state[5] and not a[7],'Unexpected texture on null bind')
            bind=a
            state=None
        elif kind=='placed':
            demand(s==seq and a[0] not in placements,'Repeated source placement')
            # Preserve alternative projections and unlinked same-view lists.
            linked=bool(a[3] and a[4] and a[7]>a[6])
            label=('owner',a[3],a[4],a[5]) if linked else ('unlinked',a[2],a[0])
            placements[a[0]]=label
        elif kind=='accepted':
            demand(s==seq and not waiting and a[3],'Bad accepted range')
            if a[6]&256:
                demand(a[0] in placements,'Missing source placement')
                label=placements[a[0]]
            else:
                label=('primitive',)
            pending.append((a[2],a[3],label))
        elif kind=='device':
            last+=1
            demand(s==seq and seq and not waiting and pending and a[0]==last and a[7] and
                   not state and bind and a[5]==bind[0],'Unbound device request')
            waiting=a
            applied=False
        elif kind=='applied':
            demand(s==seq and waiting and not applied and a[0]==last and
                   a[3]&1 and a[4]==bind[1],'Missing effective slot zero')
            applied=True
        elif kind=='result':
            demand(s==seq and waiting and applied and (a[0],a[1])==(last,waiting[1]) and
                   a[2]==0,'Failed or unpaired device result')
            end=extend(a[3],previous)
            mode=waiting[2]
            size=waiting[4] if mode==4 else waiting[3]
            demand(mode in (1,2,4) and pending[-1][0]+pending[-1][1]==size,'Bad device extent')
            cursor=0
            for start,n,_ in pending:
                demand(start==cursor and not n%{1:1,2:2,4:3}[mode],'Broken primitive span')
                cursor+=n
            calls.append(Call(end,mode,bind[0],bind[6],bind[7],pending))
            previous=end
            waiting=None
            pending=[]
        elif kind=='closed':
            end=a[5]+(a[6]<<32)
            demand(s==seq and seq and not pending and not waiting and a[1]==len(calls) and
                   begin<=previous<=end<begin+PERIOD,'Unsealed device interval')
            yield seq,begin,end,calls
            seq=0
    demand(not seq and not waiting and not state,'Unclosed source clock')


class Alignment:
    """Intersect ordered submitted spans. Validate independent cut clocks.

    The complete draw can trail a native return (deferred flush). A split
    must occur *during* the affected call. No crossing the next return,
    binding change, primitive boundary, scene, or recorded display.
    """
    def __init__(self):
        self.stats=Counter()
        self.origins=Counter()
        self.births={}
        self.inputs={}
        self.versions={}
        self.no_input=None

    def texture(self,call,draw,version):
        if not call.birth:
            demand(not call.content and version is None,'Unbound input matched a texture')
            if self.no_input is None:
                self.no_input=draw.d
            demand(draw.d==self.no_input and draw.d not in self.inputs,'Changing null placeholder')
            return
        demand(version is not None and draw.d!=self.no_input and
               self.births.setdefault(call.birth,draw.d)==draw.d and
               self.inputs.setdefault(draw.d,call.birth)==call.birth,'Texture lifetime differs')
        key=(draw.d,version)
        demand(self.versions.setdefault(key,call.content)==call.content,
               'Native content changed without preparation')

    def check(self,calls,draws,begin,end):
        demand(calls and draws,'Missing submission side')
        i=p=used=0
        previous=begin
        for e,version in draws:
            demand(i<len(calls) and e.f and e.g==1 and not e.flags and e.b and not e.c
                   and begin<=e.tick<=end,'Extra or invalid translated draw')
            first=i
            ref=calls[i]
            demand(e.op==(2 if ref.mode==4 else 1),'Indexed mode changed')
            self.texture(ref,e,version)
            remaining=e.f
            labels=set()
            while remaining:
                demand(i<len(calls),'Extra translated work')
                call=calls[i]
                demand(call[1:5]==ref[1:5],'Crossed mode or texture binding')
                _,n,label=call.ranges[p]
                part=min(remaining,n-used)
                demand(not part%{1:1,2:2,4:3}[call.mode],'Cut through primitive')
                labels.add(label)
                remaining-=part
                used+=part
                if used==n:
                    used=0
                    p+=1
                    if p==len(call.ranges):
                        self.stats['source_calls']+=1
                        if any(r[2][0]=='owner' for r in call.ranges):
                            self.stats['primary_calls']+=1
                        previous=call.end
                        p=0
                        i+=1
            demand(previous<=e.tick and (i==len(calls) or e.tick<=calls[i].end),
                   'Translated cut outside device return interval')
            self.stats['merged_draws']+=i+bool(used or p)-first>1
            self.stats['interior_cuts']+=bool(used or p)
            self.stats['elements']+=e.f
            self.stats['candidate_draws']+=1
            self.stats['mixed_primary_draws']+=len(labels)>1 and any(x[0]=='owner' for x in labels)
            self.origins['mixed' if len(labels)>1 else next(iter(labels))[0]]+=1
        demand(i==len(calls) and not p and not used,'Missing translated work')
        self.stats['matched_intervals']+=1

    def report(self):
        return dict(self.stats,origins=self.origins,texture_lifetimes=len(self.births),
                    texture_versions=len(self.versions),
                    unknown_native_content=sum(not c for c in self.versions.values()),
                    verified_owner_spans=0,verified_gpu_execution=False,suppression_allowed=False)


def replay(rows,data,prefix,tail,source,scenes,*,interval=None):
    """Pair clocks before examining lengths. No search for a favourable fit."""
    labels=work_join.correlate(rows,scenes)
    native=source_scenes(source)
    book=surface_routes.Targets(versioned=True)
    match=Alignment()
    exceptions=[]
    roles=Counter()
    for pos,words in enumerate(op.EVENT.iter_unpack(prefix),1):
        book.observe(op.Event(*words),pos,'initial')
    for index,(packet,events) in enumerate(zip(rows,op.frames(data),strict=True)):
        paired=work_join.check_pair(events,packet)
        main=next((e.a for e in events if e.op==6),0) if paired else 0
        if not paired:
            exceptions.append(dict(ordinal=packet.ordinal,draws=packet.draws,errors=packet.errors))
        draws=[]
        for pos,e in enumerate(events,1):
            role='other'
            if e.op in (1,2):
                if not paired:
                    role='exception'
                elif id(e) in paired:
                    role='conversion'
                elif e.a!=main:
                    role='texture'
                else:
                    role='main'
                    version=book.outputs.get(e.d)
                    draws.append((e,version and version['version']))
                roles[role]+=1
            book.observe(e,pos,role)
        scene=labels.get(index)
        if scene:
            item=next(native,None)
            demand(item and item[0]==scene.seq,'Source/display identity differs')
            _,begin,end,calls=item
            demand(scene.start<=begin<=scene.finish<=end<=packet.end,
                   'Source crosses display '+str(packet.ordinal))
        else:
            calls=[]
        if draws or calls:
            demand(scene and paired and draws and calls and scene.ticks and
                   scene.start<=packet.first<=scene.finish<=packet.resolve,
                   'Missing scene or drawing route at '+str(packet.ordinal))
            # A six-vertex, untextured preamble precedes the first return.
            # Its owner is not inferred, even when all other lengths fit.
            lead=draws[0][0]
            demand(lead.op==1 and lead[4:10]==(lead.b,0,0,0,6,1) and lead.b and not lead.flags
                   and begin<=lead.tick<=calls[0].end,'Unrecognized leading draw')
            match.check(calls,draws[1:],begin,end)
            if interval is not None:
                # Closed-file experiments can compare the verified cuts. Do
                # not expose mutable calls or include the unclaimed preamble.
                interval(scene.seq,tuple(sum(n for _,n,_ in c.ranges) for c in calls),
                         tuple(e.f for e,_ in draws[1:]))
    demand(next(native,None) is None,'Extra native scene')
    for pos,words in enumerate(op.EVENT.iter_unpack(tail),1):
        if words[2]!=31:  # independently checked v69 device_end
            book.observe(op.Event(*words),pos,'shutdown')
    summary=book.report()
    versions=summary.pop('versions')
    demand({(v['target'],v['version']) for v in versions}==match.versions.keys(),
           'Preparation missing a correlated input')
    summary.update(slots=sum((r['slots'] for r in versions),Counter()),
                   first_use_verified=len(versions),
                   versions_matched=len(match.versions))
    return dict(roles=roles,exceptions=exceptions,textures=summary,
                unassigned_leading_draws=match.stats['matched_intervals'],
                fit=match.report(),suppression_allowed=False)

"""Compare actual 8-sample Device3 edges where packed values alone cannot identify UI."""
import argparse
import json
import struct


import stage_source_hal as parent
from stage_source_hal import hal,op,demand,once,sha

BUILD=parent.BUILD.parent/'equality'
EVENT=struct.Struct('<14I')
AREA=tuple(y*64+x for y in range(16,21) for x in range(28,36))


def sources():
    app=parent.APP.read_text('utf8')
    app=once(app,'#include "hal_helpers.inc"',
             '#include "exclusive_source_equality.h"\n#include "hal_helpers.inc"')
    app=once(app,'    unsigned epoch=0;',
             '    equality_test::Audit audit;audit.open();\n    unsigned epoch=0;')
    app=once(app,'        const Mode mode=Mode(m);','        const Mode mode=Full;')
    app=once(app,'colors[style],1,0)','m<6?colors[style]:0xff062d91,1,0)')
    app=once(app,'        const Face ship={1.f+viewCase*4,4,49,36,.65f,0xffa01808};',
             '''        // Complementary coverage. Both halves share the identical edge.
        const float x=32.f+(int(viewCase)-1)*.25f;
        const Face ship={m%2?x:1.f,4,m%2?63.f-x:x-1.f,36,.65f,
                         m<6?0xffa01808u:0xff18b041u};''')
    app=once(app,'        check(image->Lock(nullptr,&mapped,DDLOCK_WAIT,nullptr),"HUD lock");',
             '        const auto hr=image->Lock(nullptr,&mapped,DDLOCK_WAIT,nullptr);check(hr,"HUD lock");')
    opening=app.index('        TranslatedCheck::Edit edit{};')
    end=app.index('        observe(after);')
    app=app[:opening]+'        audit.draw(base,mapped,hr,serial,m);\n'+app[end:]
    app=once(app,'        check(image->Unlock(nullptr),"HUD unlock");',
             '        const auto result=image->Unlock(nullptr);audit.unlock(result);check(result,"HUD unlock");')
    app=once(app,'    test.close();','    test.close();\n    audit.save();')
    return dict(hal.includes(),**{'hardware.cpp':app})


def lifecycle(data):
    demand(len(data)==EVENT.size*(2+5*hal.TRIALS),'Wrong lock count')
    events=list(EVENT.iter_unpack(data))
    demand(events[0]==(1,1,0,0,0,0,0,0,0,0,0,64,48,565),'Missing initial surface')
    for i in range(hal.TRIALS):
        seq=i+1
        actual=events[1+5*i:6+5*i]
        pitch=actual[0][8]
        demand(128<=pitch<=65536 and pitch%2==0,'Pitch')
        def row(phase,writer,depth,clip=(0,0,0,0),flag=0):
            return (1,1,phase,writer,0,0,depth,seq,pitch,*clip,flag)
        demand(actual==[row(1,0,1,flag=1),row(1,0,2),row(2,1,2,(28,16,36,21)),
                        row(3,0,1),row(3,0,0,flag=1)],'Loss, wrong level or stale lock')
    demand(events[-1]==row(7,0,0),'No surface retirement')



def reference(old,ink,a):
    def channel(shift,mask):
        return (round((old>>shift&mask)*(255-a)/255)+round((ink>>shift&mask)*a/255))<<shift
    return channel(0,31)|channel(5,63)|channel(11,31)


def check(folder,*,build=BUILD,generate=sources):
    demand(folder.resolve()==folder and folder.parent==build and folder.name.startswith('test-')
           and sha(folder/'Split.addon32')==sha(parent.baseline()/'Split.addon32') and
           sha(folder/'translated.exe')==sha(build/'translated.exe'),'Wrong private observer')
    for name,text in generate().items():
        demand((build/name).read_text('utf8')==text,'Changed equal-word fixture')
    lifecycle((folder/'lifetime.bin').read_bytes())
    route=json.loads((folder/'route.json').read_bytes())
    review=op.read(folder,route)
    demand(route['fixture'] and review['frames']==review['routes']==route['paired_route']==hal.TRIALS and
           not any(review[name] for name in ('flags','unsupported','extra_written_dependencies',
                                            'different_target_draws','no_depth_draws','to_display')),
           'Unexpected hardware route')
    raw=hal.unpack_results((folder/'hal.z').read_bytes())
    frames=hal.results(raw)
    def planes(i):
        r,b=frames[i]
        demand(r[6:11]==(6,42,0,0,0) and r[12:14]==(50,18) and r[16]==18 and
               r[18:21]==(0,0,1) and r[21]>=0xa100 and r[22] not in (0,0x1414),'Partial or software frame')
        return (b[:hal.PLANE].cast('H'),b[hal.PLANE:2*hal.PLANE].cast('H'),
                b[2*hal.PLANE:-hal.SAMPLES].cast('Q'),b[-hal.SAMPLES:].cast('Q'))
    equal=different=unchanged=stored=opaque=blended=0
    distinct=[]
    for base in range(0,hal.TRIALS,10):
        left,right=planes(base),planes(base+1)
        for p in AREA:
            frag=slice(8*p,8*p+8)
            if left[0][p]==right[0][p] and left[2][frag]!=right[2][frag]:
                equal+=1
                # Compare colour independently of the per-sample depth.
                if any((a^b)&0xffffffff for a,b in zip(left[2][frag],right[2][frag])):
                    different+=1
                    demand(left[3][frag]!=right[3][frag],'Different subpixel backgrounds became identical')
        for m in range(10):
            pre,post,before,after=planes(base+m)
            prior=right if m%2 else left
            ink=prior[0]
            alpha=(0,255,128,255,128)[m//2]
            expected=list(pre)
            for p in AREA:
                expected[p]=reference(pre[p],ink[p],alpha)
                frag=slice(8*p,8*p+8)
                if pre[p]==post[p]:
                    unchanged+=1
                    demand(before[frag]==after[frag],'Different samples despite unchanged packing')
                else:
                    demand(any((a^b)&0xffffffff for a,b in zip(before[frag],after[frag])),
                           'New ink missing on actual output')
                    stored+=1
                    if m<8:
                        opaque+=1
                    else:
                        blended+=1
            demand(list(post)==expected and sum(x!=y for x,y in zip(pre,post))==frames[base+m][0][11],
                   'Incorrect clip, writer or padding')
            demand(all((a>>32)==(b>>32) for a,b in zip(before,after)),'HUD changed depth')
            if m<6:
                demand(pre==post==ink and before==after==prior[3],'Same-colour stroke changed the result')
        for side in (0,1):
            p=planes(base+6+side)
            q=planes(base+8+side)
            demand(p[0]==q[0] and p[2]==q[2],'Changed new background')
            distinct.append(sum(len({p[0][i],p[1][i],q[1][i]})==3 for i in AREA))
    demand(equal>=different>0 and min(distinct)>0 and opaque and blended,
           'Need complementary equal-colour examples and all destination cases')
    return dict(callbacks=review,source=dict(scenes=hal.TRIALS,locks=hal.TRIALS,simulated_nested=hal.TRIALS,
                unchanged_words=unchanged,changed_words=stored,opaque_changed=opaque,blend_changed=blended,
                equal_packed_different_samples=equal,different_color_samples=different,
                three_distinct_outcomes=sum(distinct),verified_depth_samples=hal.TRIALS*64*48*8,
                game=False,suppression_allowed=False))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','run'])
    if p.parse_args().action=='prepare':
        parent.prepare(BUILD,sources)
    else:
        parent.run(BUILD,sources,check)

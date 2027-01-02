"""Measure the complete offline recorder including transport and the nonwaiting join."""
import argparse
import sys

import stage_source_async as one
import stage_source_load as bench
from stage_source_load import demand,once,load
from stage_source_stream import SUMMARY,full

BUILD=one.BUILD.parent/'burst'


def sources(*,local=False):
    parts=bench.sources(True)
    parts['hal_diff.inc']=(load.ships.BIN/'hal_diff.inc').read_text('utf8')
    addon='#define SFC_RECORDED_HAL\n#include <algorithm>\n'+one.sources()['watch.cpp']
    addon=once(addon,'        orderLog.begin(false,true);','')
    addon=once(addon,'        active=true;','        orderLog.begin(true,observed);\n        active=true;')
    parts['watch.cpp']=once(addon,'static order_test::Async orderLog;',r'''static order_test::Async orderLog;
static bool observed=false;
extern "C" __declspec(dllexport) void SourceMode(BOOL on){ observed=on!=FALSE; }''')
    if local:
        at='        if(stats.witnesses++)throw 1;'
        parts['watch.cpp']='#define SFC_LOCAL_COPY\n'+once(parts['watch.cpp'],at,at+'\n        orderLog.resolve();')
    app=once(parts['hardware.cpp'],'    auto& test=*obtain();',r'''    auto& test=*obtain();
    using Before=BOOL(*)(UINT,UINT,UINT,const void*,UINT,const WORD*,UINT);
    using AfterCall=BOOL(*)(UINT,HRESULT);
    const auto beforeCall=std::bit_cast<Before>(GetProcAddress(module,"SourceBefore"));
    const auto afterCall=std::bit_cast<AfterCall>(GetProcAddress(module,"SourceAfter"));
    const auto selectMode=std::bit_cast<void(*)(BOOL)>(GetProcAddress(module,"SourceMode"));
    if(!beforeCall||!afterCall||!selectMode)throw std::runtime_error("No synthetic source callbacks");''')
    app=once(app,'        if(!test.begin(Full))throw std::runtime_error("Uninitialized reader");',
             '        selectMode(enabled);\n        if(!test.begin(Full))throw std::runtime_error("Uninitialized reader");')
    app=once(app,'            U ticket=enabled?source.before(i,ix):0;',r'''            // Vary unused UV on both halves. Every corner must be uniquely
            // identifiable without changing position, colour or any rendered sample.
            for(auto& v:vertices)v.tu=float(i);
            U ticket=enabled?source.before(i,ix):0;
            if(enabled)beforeCall(rep*4+slot+1,i,0,vertices.data(),6,ix,6);''')
    parts['hardware.cpp']=once(app,'            if(enabled)source.after(ticket,hr);',
                              '            if(enabled)afterCall(rep*4+slot+1,hr);\n            if(enabled)source.after(ticket,hr);')
    return parts


def verify_join(data,levels):
    demand(len(data)==336*SUMMARY.size,'Incomplete nonblocking join')
    sizes=[levels[g]-2 for g,m in load.sequence() if m==2]
    rows=list(SUMMARY.iter_unpack(data))
    for i,(row,n) in enumerate(zip(rows,sizes,strict=True),1):
        demand(row==(i,n,n,n,n*6,1),'No exact nonwaiting join '+str((i,n,row)))
    return dict(frames=len(rows),joined=sum(sizes),bytes=len(data),not_ready=0)


def check(folder,*,build=BUILD,generate=sources):
    for name,data in generate().items():
        demand((build/name).read_text('utf8')==data,'Changed nonblocking fixture')
    result=bench.validate(folder,paired_build=build)
    result['source']['join']=verify_join((folder/'joined.bin').read_bytes(),load.levels())
    return result


class Local:
    BUILD=one.BUILD.parent/'gather'

    @staticmethod
    def sources():
        return sources(local=True)

    @classmethod
    def check(cls,folder):
        return check(folder,build=cls.BUILD,generate=cls.sources)


class Sample:
    """Rotating synthetic witness. Each frame remains ineligible as a full proof."""
    BUILD=one.BUILD.parent/'sample'

    @staticmethod
    def sources():
        parts=sources()
        addon=once(parts['watch.cpp'],'static bool observed=false;',r'''static bool observed=false;
static UINT width=0,low=0,high=0,indexedOrdinal=0;
extern "C" __declspec(dllexport) void SourceWindow(UINT rep,UINT n){
    width=n;low=(16*rep)%n;high=low+16;indexedOrdinal=0;
}''')
        addon=once(addon,'        orderLog.capture(dx,n,start,base);',r'''        if(observed){
            const UINT ordinal=indexedOrdinal++;
            if(ordinal>=width)throw 1;
            if(ordinal>=low&&ordinal<high)orderLog.capture(dx,n,start,base);
        }''')
        parts['watch.cpp']=once(addon,'        orderLog.finish();',
                '        if(observed&&indexedOrdinal!=width)throw 1;\n        orderLog.finish();')
        app=once(parts['hardware.cpp'],'    auto& test=*obtain();',r'''    auto& test=*obtain();
    auto windowRange=std::bit_cast<void(*)(UINT,UINT)>(GetProcAddress(module,"SourceWindow"));
    if(!windowRange)throw std::runtime_error("Missing sample control");''')
        app=once(app,'        selectMode(enabled);',r'''        selectMode(enabled);
        windowRange(rep,n);
        const auto firstCall=(16*rep)%n;''')
        app=once(app,'            if(enabled)beforeCall(rep*4+slot+1,i,0,vertices.data(),6,ix,6);',
                 '            const bool sample=enabled&&i>=firstCall&&i<firstCall+16;\n'
                 '            if(sample)beforeCall(rep*4+slot+1,i-firstCall,0,vertices.data(),6,ix,6);')
        parts['hardware.cpp']=once(app,'            if(enabled)afterCall(rep*4+slot+1,hr);',
                                   '            if(sample)afterCall(rep*4+slot+1,hr);')
        return parts

    @classmethod
    def check(cls,folder):
        for name,data in cls.sources().items():
            demand((cls.BUILD/name).read_text('utf8')==data,'Changed sample source')
        result=bench.validate(folder,paired_build=cls.BUILD)
        result['source']['sample']=sample_summary((folder/'joined.bin').read_bytes(),load.levels())
        return result


def sample_summary(data,levels):
    demand(len(data)==336*SUMMARY.size,'Incomplete sample')
    seen=[set() for _ in levels]
    total=joined=0
    for i,((group,mode),row) in enumerate(zip((x for x in load.sequence() if x[1]==2),
                                              SUMMARY.iter_unpack(data),strict=True)):
        n=levels[group]-2
        demand(n>16,'Unexpected sample group')
        start=(16*(i//4))%n
        count=min(n-start,16)
        demand(row==(i+1,count,count,count,count*6,1),'Incomplete rotating sample')
        seen[group].update(range(start,start+count))
        joined+=count
        total+=n
    demand(all(len(x)==n-2 for x,n in zip(seen,levels,strict=True)),'Skipped an ordinal in the sweep')
    return dict(frames=336,checked=joined,not_checked=total-joined,verified_frames=0,
                ordinals=[len(x) for x in seen],full_proof=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','run'])
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--local',action='store_true')
    mode.add_argument('--sample',action='store_true')
    args=p.parse_args()
    selected=Local if args.local else Sample if args.sample else sys.modules[__name__]
    if args.action=='prepare':
        full.prepare(selected.BUILD,selected.sources)
    else:
        bench.run(compact=True,experiment=selected)

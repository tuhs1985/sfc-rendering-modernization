"""Count-only joins on the same hidden HAL. No game and no persistent vertex payload."""
import argparse
import json
import struct

import stage_source_order as full
from stage_source_order import lab,stage,hal,op,once,demand,sha,evaluate,correspond

BUILD=stage.LAB/'stream'
REFERENCE=full.BUILD/'test-zduj0ofn'
SUMMARY=struct.Struct('<6I')


def sources():
    parts=lab.sources()
    addon=full.sources()['watch.cpp']
    addon=once(addon,'#include "exclusive_source_order.h"\nstatic order_test::Order orderLog;',r'''#include "exclusive_source_stream.h"
static order_test::Stream orderLog;
extern "C" __declspec(dllexport) BOOL SourceBefore(UINT sequence,UINT slot,UINT offset,
        const void* v,UINT count,const WORD* ix,UINT n){
    return orderLog.source(sequence,slot,offset,v,count,ix,n);
}
extern "C" __declspec(dllexport) BOOL SourceAfter(UINT sequence,HRESULT result){
    return orderLog.result(sequence,result);
}''')
    parts['watch.cpp']=once(addon,'        active=false;', '        orderLog.finish();\n        active=false;')
    app=once(parts['hardware.cpp'],'    unsigned epoch=0;',r'''    unsigned epoch=0;
    using Before=BOOL(*)(UINT,UINT,UINT,const void*,UINT,const WORD*,UINT);
    using AfterCall=BOOL(*)(UINT,HRESULT);
    const auto beforeCall=std::bit_cast<Before>(GetProcAddress(module,"SourceBefore"));
    const auto afterCall=std::bit_cast<AfterCall>(GetProcAddress(module,"SourceAfter"));
    if(!beforeCall||!afterCall)throw std::runtime_error("No synthetic source callbacks");''')
    app=once(app,'                const auto result=dev->DrawIndexedPrimitive(',
             '                beforeCall(serial,j,offset,verts,j?4:8,ix+offset,count);\n'
             '                const auto result=dev->DrawIndexedPrimitive(')
    parts['hardware.cpp']=once(app,'                witness.result(token,result);',
                              '                afterCall(serial,result);\n                witness.result(token,result);')
    return parts


def unannounced(sequence,row,deferred):
    # In this negative control the unreported call interposes after six
    # corners. Inline matching notices it during the fourth observed call.
    # Deferred matching sees its return before examining any GPU data.
    demand(row==(sequence,4 if deferred else 3,2,1,6,0),'Unexpected unclaimed draw result')


def review(data,bound,*,deferred=False):
    demand(len(bound)==90 and len(data)==SUMMARY.size*90,'Missing or extra stream receipts')
    passed=spans=calls=draws=elements=0
    for i,(actual,gpu) in enumerate(zip(SUMMARY.iter_unpack(data),bound,strict=True)):
        native=full.recipe(i)
        # The mixed call contains two producer ranges. The independent recipe
        # includes the deliberate unannounced clip. The live-sized ledger must reject it.
        ranges=[a[j:j+6] for a in native for j in range(0,len(a),6)]
        expected=correspond(ranges,gpu)
        if i%10==7:
            unannounced(i+1,actual,deferred)
            continue
        total=sum(map(len,gpu))
        demand(actual==(i+1,len(native),len(gpu),len(expected),total,1),
               'Bounded proof diverged at frame '+str(i+1))
        passed+=1
        spans+=len(expected)
        calls+=len(native)
        draws+=len(gpu)
        elements+=total
    return dict(joined=passed,unclaimed_rejected=90-passed,calls_joined=calls,draws_joined=draws,
                triangles_joined=elements//3,ranges_joined=spans,summary_bytes=len(data))


def check(folder,build=BUILD,generate=sources,*,deferred=False):
    demand(folder.parent==build and folder.resolve()==folder and folder.name.startswith('test-'),
           'Unbound proof run')
    for name,data in generate().items():
        demand((build/name).read_text('utf8')==data,'Different stream source')
    for name in ('translated.exe','Split.addon32'):
        demand(sha(build/name)==sha(folder/name),'Changed stream program')
    demand(not any((folder/k).exists() for k in ('bound.bin','native.bin')),'Geometry dump left behind')
    demand(full.check(REFERENCE)==json.loads((REFERENCE/'result.json').read_bytes()),'Reference changed')
    report=hal.validate(folder)
    raw=hal.unpack_results((folder/'hal.z').read_bytes())
    base=hal.unpack_results((lab.baseline()/'hal.z').read_bytes())
    meta=json.loads((folder/'graphics-ops.json').read_bytes())
    gfx=op.unpack((folder/'graphics-ops.z').read_bytes(),meta['bytes'])[:meta['closed']]
    report['source']=evaluate(folder/'source.bin',raw,gfx,base)
    draws=[]
    for i,events in enumerate(op.frames(gfx),1):
        for j,e in enumerate(events):
            if op.OPS[e.op]=='indexed':
                p=events[j-1]
                demand(j and op.OPS[p.op]=='range' and not p.c and e.g==1,'Missing draw base')
                draws.append((i,e.f,p.a,p.b))
    gpu=full.batches((REFERENCE/'bound.bin').read_bytes(),draws)
    report['source']['join']=review((folder/'joined.bin').read_bytes(),gpu,deferred=deferred)
    report['source'].update(game=False,timing=False,suppression_allowed=False)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','run'])
    if p.parse_args().action=='prepare':
        full.prepare(BUILD,sources)
    else:
        lab.run(BUILD,sources,check)

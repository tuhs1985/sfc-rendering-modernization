"""Private v69 source trial. Derive from the sealed parent. No install or SFC launch."""
import argparse
import json
import sys
from datetime import datetime,timezone

from source_maps import VERSION,Survey,inspect
from stage_operations import ROOT,HERE,RUNS,preflight,freeze,prove_route,sha
from operation_trace import demand
import stage_operations as prior
from stage_host import once

LAB=prior.BUILD.parent/'source'
BUILD=LAB/'observer'
ADDON=BUILD/'SFCRemixReturn.dll'
SOURCE=BUILD/'observed.cpp'
EXE=BUILD/'d3d11_return_fixture.exe'


def sources():
    """Keep the original journal within the sampled intervals. Do not open
    a late journal if the initialization callback was never observed.
    """
    pipe=(HERE/'work_pipe.h').read_text('utf8')
    pipe=once(pipe,'p->version!=68',f'p->version!={VERSION}')
    pipe=once(pipe,'Present,PsSlots,Viewport,Range','Present,PsSlots,Viewport,Range,DeviceBegin,DeviceEnd')
    survey=prior.HEADER.read_text('utf8')
    survey=once(survey,'#include "work_pipe.h"','#include "source_pipe.h"')
    survey=once(survey,'    if(!output.load()){open();return;}','    if(!output.load())return;')
    at='inline void events(bool add){'
    survey=once(survey,at,'''inline void deviceStart(api::device* d){
    if(d->get_api()!=api::device_api::d3d11)return;
    if(!output.load()){
        ordinal=0;
        open();
    }
    if(auto* p=current())note(p,DeviceBegin);
}
inline void deviceStop(api::device* d){
    if(d->get_api()==api::device_api::d3d11)
        if(auto* p=current())note(p,DeviceEnd);
}
'''+at)
    at='    WORK_EVENT(draw,draw);'
    survey=once(survey,at,'''    WORK_EVENT(init_device,deviceStart);
    WORK_EVENT(destroy_device,deviceStop);
'''+at)
    addon=once(prior.source(),'#include "operation_survey.h"','#include "source_survey.h"')
    # The same authorized hidden control, with two outstanding dynamic
    # buffers across the first and last display, as observed in WORK.
    app=(ROOT/'tests/paired_layer_present.cpp').read_text(encoding='utf8')
    start='    check(swap->Present(0,0)); // establish the producer thread'
    app=once(app,start,'''    ComPtr<ID3D11Buffer> held[2];
    for(UINT slot=0;slot<2;++slot){
        D3D11_BUFFER_DESC desc{};
        desc.ByteWidth=4096;
        desc.Usage=D3D11_USAGE_DYNAMIC;
        desc.BindFlags=slot?D3D11_BIND_INDEX_BUFFER:D3D11_BIND_VERTEX_BUFFER;
        desc.CPUAccessFlags=D3D11_CPU_ACCESS_WRITE;
        check(d->CreateBuffer(&desc,nullptr,&held[slot]));
        D3D11_MAPPED_SUBRESOURCE data{};
        check(c->Map(held[slot].Get(),0,D3D11_MAP_WRITE_DISCARD,0,&data));
    }
'''+start)
    stage='        c->RSSetViewports(1,&viewport);'
    app=once(app,stage,'''        for(auto& item:held){
            c->Unmap(item.Get(),0);
            D3D11_MAPPED_SUBRESOURCE data{};
            check(c->Map(item.Get(),0,D3D11_MAP_WRITE_DISCARD,0,&data));
        }
'''+stage)
    stop='    std::puts("SFC_LAYER_FIXTURE_PASS");'
    app=once(app,stop,'    for(auto& item:held)c->Unmap(item.Get(),0);\n'+stop)
    return {'source_pipe.h':pipe,'source_survey.h':survey,'observed.cpp':addon,'mapped.cpp':app}


def stage():
    prior.layer_receipt.verify()
    preflight(96*1024**2)
    demand(BUILD.resolve()==BUILD,'Unexpected private root')
    BUILD.mkdir(exist_ok=True,parents=True)
    for name,data in sources().items():
        dest=BUILD/name
        demand(dest.resolve()==dest and (not dest.exists() or dest.stat().st_nlink==1),'Unexpected source')
        dest.write_text(data,encoding='utf8',newline='\n')


def verify_source():
    for name,data in sources().items():
        demand((BUILD/name).read_text('utf8')==data,'Rebuild the private v69 observer')


def hidden():
    prior.layer_receipt.verify()
    verify_source()
    preflight(36*1024**2)
    # The normal verifier binds the hidden test to a fresh run directory.
    folder=RUNS/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f-source-fixture')
    folder.mkdir()
    print(folder,flush=True)
    route=prove_route.check(folder,files=sys.modules[__name__],monitor_type=Survey)
    result=inspect(folder,route)
    r=result['graphics']
    demand((r['frames'],r['routes'],r['to_display'],r['different_target_draws'],
            r['no_depth_draws'],r['submitted_scene_draws'],r['unrouted_draws'])==(6,5,5,1,1,6,3)
           and len(r['examples'])==1 and r['examples'][0]['frame']==3 and r['examples'][0]['reason']=='pack',
           'Lost a negative control from WORK')
    life=result['lifetime']
    demand((life['initial_open'],life['late_closes'],life['counts']['buffer_map'])==(2,2,14),
           'Did not prove both early and late buffer lifetimes')
    freeze(folder/'source-check.json',result)
    print(json.dumps(result['lifetime']))
    return folder


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['stage','hidden'])
    args=parser.parse_args()
    (stage if args.action=='stage' else hidden)()

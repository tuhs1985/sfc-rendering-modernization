// GPU instrumentation restricted to the hidden Device3 synthetic fixture.
// No game loads this module. Readbacks and blocking queries are deliberately offline.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <d3d11.h>
#include <wrl/client.h>
#include <reshade.hpp>
#include "exclusive_hal.h"
#ifdef SFC_RECORDED_HAL
#include <d3dcompiler.h>
#include <stdexcept>
#include "exclusive_ship_reader.h"
#else
#include "paired_sample_readback.h"
#endif
#include "operation_survey.h"

namespace {
using namespace reshade;
using Microsoft::WRL::ComPtr;
using namespace trial;
using split_test::ok;
Probe probe{};
struct Hardware {
    ComPtr<ID3D11DeviceContext> ctx;
    ComPtr<ID3D11Device> device;
    ComPtr<ID3D11Query> query;
    ComPtr<ID3D11Query> disjoint;
    ComPtr<ID3D11Query> stamps[6];
    UINT nCopy=0,nQuad=0;
    split_test::Readback reader;
    split_test::Frame result,hidden,copy,previous;
    sfc_layers::Page* route=nullptr;
    sfc_work::Page* journal=nullptr;
    bool active=false,done=false,reentrant=false;
    Mode mode=Full;
    Stats stats{};
    UINT tid=0;
    void init(ID3D11DeviceContext* c){
        tid=GetCurrentThreadId();
        ctx=c;ctx->GetDevice(&device);
        ComPtr<IDXGIDevice> gx;
        ComPtr<IDXGIAdapter> adapter;
        DXGI_ADAPTER_DESC desc{};
        ok(device.As(&gx));ok(gx->GetAdapter(&adapter));ok(adapter->GetDesc(&desc));
        if(!desc.VendorId||desc.VendorId==0x1414)throw 1;
        stats.hardware=desc.VendorId;
        stats.feature=UINT(device->GetFeatureLevel());
        D3D11_QUERY_DESC q{D3D11_QUERY_PIPELINE_STATISTICS,0};
        ok(device->CreateQuery(&q,&query));
        if(probe.monitor){
            q.Query=D3D11_QUERY_TIMESTAMP_DISJOINT;
            ok(device->CreateQuery(&q,&disjoint));
            q.Query=D3D11_QUERY_TIMESTAMP;
            for(auto& stamp:stamps)ok(device->CreateQuery(&q,&stamp));
            LARGE_INTEGER hz{};
            if(!QueryPerformanceFrequency(&hz))throw 1;
            probe.clock.cpuHz=hz.QuadPart;
        }
        result.init(device.Get());hidden.init(device.Get());copy.init(device.Get());
        previous.init(device.Get());reader.init(ctx.Get());
        sfc_layers::open();sfc_work::open();
        route=sfc_layers::bus.exchange(nullptr);
        journal=sfc_work::output.exchange(nullptr);
        if(!route||!journal)throw 1;
    }
    void start(Mode m){
        if(!ctx||tid!=GetCurrentThreadId()||active||done||probe.error)throw 1;
        mode=m;
        stats.copies=stats.hiddenDraws=stats.witnesses=stats.submissions=0;
        probe.barrier=0;
        nCopy=nQuad=0;
        ctx->Begin(query.Get());
        sfc_layers::frame={};
        if(probe.monitor!=1){
            sfc_layers::bus.store(route);
            sfc_work::output.store(journal);
        }
        if(probe.monitor){
            probe.clock.first=sfc_layers::now();
            ctx->Begin(disjoint.Get());
            ctx->End(stamps[0].Get());
        }
        active=true;
    }
    void capture(split_test::Frame& target){
        ComPtr<ID3D11RenderTargetView> rt;
        ComPtr<ID3D11DepthStencilView> ds;
        ctx->OMGetRenderTargets(1,&rt,&ds);
        if(!rt||!ds)throw 1;
        ComPtr<ID3D11Resource> colour,depth;
        rt->GetResource(&colour);ds->GetResource(&depth);
        ctx->CopyResource(target.colour.Get(),colour.Get());
        ctx->CopyResource(target.depth.Get(),depth.Get());
    }
    void stop(){
        if(!stats.witnesses || stats.witnesses!=1)throw 1;
        if(probe.monitor){
            if(nCopy!=2||nQuad!=2)throw 1;
            ctx->End(stamps[2].Get());
            ctx->End(disjoint.Get());
            probe.clock.complete=sfc_layers::now();
        }
        ctx->End(query.Get());
        sfc_layers::end(0);
        sfc_work::end(0);
        sfc_work::output.store(nullptr);sfc_layers::bus.store(nullptr);
        active=false;
        if(!probe.monitor)capture(result);
        done=true;
    }
    // Inject a GPU call below the SDK observer. Do not leave either resource
    // bound. This is a negative control for relying on counts or pixels alone.
    void leak(UINT n,UINT start,INT base){
        ComPtr<ID3D11RenderTargetView> saved;
        ComPtr<ID3D11DepthStencilView> z;
        ctx->OMGetRenderTargets(1,&saved,&z);
        if(!saved||!z)throw 1;
        const FLOAT black[4]{};
        ctx->ClearRenderTargetView(hidden.rt.Get(),black);
        ctx->ClearDepthStencilView(hidden.ds.Get(),D3D11_CLEAR_DEPTH,1,0);
        ctx->OMSetRenderTargets(1,hidden.rt.GetAddressOf(),hidden.ds.Get());
        ctx->DrawIndexed(n,start,base);
        ctx->OMSetRenderTargets(1,saved.GetAddressOf(),z.Get());
        ctx->CopyResource(copy.colour.Get(),hidden.colour.Get());
        ++stats.copies;++stats.hiddenDraws;
    }
    void draw(api::command_list* c,UINT n,UINT start,INT base){
        auto* dx=reinterpret_cast<ID3D11DeviceContext*>(uintptr_t(c->get_native()));
        if(!dx||dx->GetType()!=D3D11_DEVICE_CONTEXT_IMMEDIATE)throw 1;
        if(!ctx){init(dx);return;}
        if(ctx.Get()!=dx||tid!=GetCurrentThreadId())throw 1;
        if(!active)return;
        if(probe.barrier){stop();return;}
        if(mode==Hidden && stats.submissions==0)leak(n,start,base);
        ++stats.submissions;
    }
    void before_pack(){
        if(!active)return;
        if(stats.witnesses++)throw 1;
        if(probe.monitor){ctx->End(stamps[1].Get());return;}
        // At resolve the view can be unbound. Its sources are captured on the
        // last indexed callback by reference, before the driver executes it.
        if(!original||!originalDepth)throw 1;
        ctx->CopyResource(previous.colour.Get(),original.Get());
        ctx->CopyResource(previous.depth.Get(),originalDepth.Get());
        original.Reset();originalDepth.Reset();
    }
    ComPtr<ID3D11Resource> original,originalDepth;
    void watch(){
        ComPtr<ID3D11RenderTargetView> r;
        ComPtr<ID3D11DepthStencilView> d;
        ctx->OMGetRenderTargets(1,&r,&d);
        if(!r||!d)throw 1;
        original.Reset();originalDepth.Reset();
        r->GetResource(&original);d->GetResource(&originalDepth);
    }
    void finish(Stats* out,void* prior,void* pixels){
        if(!done||active||probe.error||!out||!prior||!pixels)throw 1;
        D3D11_QUERY_DATA_PIPELINE_STATISTICS q{};
        ULONGLONG deadline=GetTickCount64()+3000;
        HRESULT hr;
        do{
            hr=ctx->GetData(query.Get(),&q,sizeof(q),0);
            if(hr!=S_FALSE)break;
            Sleep(1);
        }while(GetTickCount64()<deadline);
        if(hr!=S_OK)throw 1;
        stats.iaVertices=q.IAVertices;stats.iaPrimitives=q.IAPrimitives;
        stats.vertexCalls=q.VSInvocations;stats.pixelCalls=q.PSInvocations;
        stats.clipIn=q.CInvocations;stats.clipOut=q.CPrimitives;
        if(probe.monitor){
            D3D11_QUERY_DATA_TIMESTAMP_DISJOINT frequency{};
            if(ctx->GetData(disjoint.Get(),&frequency,sizeof(frequency),0)!=S_OK||
               frequency.Disjoint||!frequency.Frequency)throw 1;
            auto& qpc=probe.clock;
            qpc.gpuHz=frequency.Frequency;
            if(ctx->GetData(stamps[0].Get(),&qpc.begin,sizeof(uint64_t),0)!=S_OK||
               ctx->GetData(stamps[1].Get(),&qpc.resolve,sizeof(uint64_t),0)!=S_OK||
               ctx->GetData(stamps[2].Get(),&qpc.end,sizeof(uint64_t),0)!=S_OK||
               ctx->GetData(stamps[3].Get(),&qpc.packed,sizeof(uint64_t),0)!=S_OK||
               ctx->GetData(stamps[4].Get(),&qpc.returnCopy,sizeof(uint64_t),0)!=S_OK||
               ctx->GetData(stamps[5].Get(),&qpc.unpack,sizeof(uint64_t),0)!=S_OK)throw 1;
        }else{
#ifdef SFC_RECORDED_HAL
            reader.mode=mode;
#endif
            reader.read(ctx.Get(),previous,prior);
            reader.read(ctx.Get(),result,pixels);
        }
        *out=stats;
        done=false;
    }
} gpu;
bool indexed(api::command_list* c,UINT n,UINT count,UINT start,INT base,UINT){
    if(gpu.reentrant)return false;
    gpu.reentrant=true;
    try{
        if(count!=1||c->get_device()->get_api()!=api::device_api::d3d11)throw 1;
        gpu.draw(c,n,start,base);
        if(gpu.active&&!probe.monitor)gpu.watch();
    }catch(...){probe.error=1;}
    gpu.reentrant=false;
    return false;
}
bool resolve(api::command_list*,api::resource,UINT,const api::subresource_box*,api::resource,UINT,UINT,UINT,UINT,api::format){
    try{gpu.before_pack();}catch(...){probe.error=2;}
    return false;
}
// Observe the verified two-copy, two-quad conversion route. Each stamp
// precedes a call. Intervals may contain GPU idle time waiting for the CPU.
bool copying(api::command_list*,api::resource,api::resource){
    if(gpu.active&&probe.monitor){
        if(gpu.nCopy>=2||gpu.nQuad!=1)probe.error=3;
        else gpu.ctx->End(gpu.stamps[3+gpu.nCopy++].Get());
    }
    return false;
}
bool quad(api::command_list*,UINT,UINT,UINT,UINT){
    if(gpu.active&&probe.monitor){
        if(++gpu.nQuad==2){
            if(gpu.nCopy!=2)probe.error=4;
            else gpu.ctx->End(gpu.stamps[5].Get());
        }
    }
    return false;
}
bool start(Mode mode){try{gpu.start(mode);return true;}catch(...){return false;}}
bool finish(Stats* out,void* prior,void* pixels){
    try{gpu.finish(out,prior,pixels);return true;}catch(...){return false;}
}
void closeLab(){
    sfc_work::output.store(nullptr);sfc_layers::bus.store(nullptr);
    auto* journal=gpu.journal;auto* route=gpu.route;
    gpu=Hardware{};
    if(journal)UnmapViewOfFile(journal);
    if(route)UnmapViewOfFile(route);
}
}
extern "C" __declspec(dllexport) Probe* HardwareFixture(){
    probe.begin=start;probe.finish=finish;probe.close=closeLab;return &probe;
}
BOOL APIENTRY DllMain(HMODULE m,DWORD reason,LPVOID){
    bool add=reason==DLL_PROCESS_ATTACH;
    if(!add && reason!=DLL_PROCESS_DETACH)return TRUE;
    if(add&&!reshade::register_addon(m))return FALSE;
    if(add){
        reshade::register_event<reshade::addon_event::draw_indexed>(indexed);
        reshade::register_event<reshade::addon_event::resolve_texture_region>(resolve);
        reshade::register_event<reshade::addon_event::copy_resource>(copying);
        reshade::register_event<reshade::addon_event::draw>(quad);
    }else{
        reshade::unregister_event<reshade::addon_event::draw_indexed>(indexed);
        reshade::unregister_event<reshade::addon_event::resolve_texture_region>(resolve);
        reshade::unregister_event<reshade::addon_event::copy_resource>(copying);
        reshade::unregister_event<reshade::addon_event::draw>(quad);
    }
    sfc_layers::events(add);
    sfc_work::events(add);
    if(!add)reshade::unregister_addon(m);
    return TRUE;
}

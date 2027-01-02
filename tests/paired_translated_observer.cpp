#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <algorithm>
#include <d3d11.h>
#include <wrl/client.h>
#include <reshade.hpp>
#include "paired_translated.h"
#include "paired_hud_replay.h"
#include "../tools/ue_wrapper/pairing/layer_survey.h"

namespace {
using namespace reshade;
using Microsoft::WRL::ComPtr;
TranslatedCheck data;
bool issuing=false;
struct Lab {
    ComPtr<ID3D11DeviceContext> ctx;
    ComPtr<ID3D11Resource> colour,depth;
    split_test::Readback reader;
    split_test::Frame original,side,prior,sidePrior;
    split_test::Hud hud;
    bool snap=false,packed=false;
    UINT consumed=0;

    // This fixture has two contiguous, explicitly witnessed triangle lists.
    // The SDK callback itself does not provide their owner or ordering.
    bool selectRange(UINT count){
        D3D11_PRIMITIVE_TOPOLOGY topology{};
        ctx->IAGetPrimitiveTopology(&topology);
        const auto& a=data.batch.spans[0];
        const auto& b=data.batch.spans[1];
        if(topology!=D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST||
           !data.epoch||a.epoch!=data.epoch||b.epoch!=data.epoch||
           !((a.owner==1&&b.owner==2)||(a.owner==2&&b.owner==1))||
           !a.count||!b.count||a.count%3||b.count%3||a.count>=count||b.count!=count-a.count)
            return false;
        data.batch.offset=0;data.batch.count=count;
        if(data.mode!=TranslatedCheck::BatchMirror){
            if(a.owner==2){data.batch.offset=a.count;data.batch.count=b.count;}
            else data.batch.count=a.count;
        }
        return true;
    }
    void init(ID3D11DeviceContext* context){
        ctx=context;
        reader.init(ctx.Get());
        original.init(reader.device.Get());
        side.init(reader.device.Get());
        prior.init(reader.device.Get());
        sidePrior.init(reader.device.Get());
        hud.init(reader.device.Get());
    }
    void event(ID3D11DeviceContext* c,ID3D11RenderTargetView* a,ID3D11DepthStencilView* z,
               UINT op,UINT n,UINT start,INT base){
        if(!ctx)init(c);
        if(ctx.Get()!=c||!a||c->GetType()!=D3D11_DEVICE_CONTEXT_IMMEDIATE){data.error=1;return;}
        const bool privateHud=data.mode>=TranslatedCheck::Mirror&&data.mode!=TranslatedCheck::Reuse;
        if(data.step==60&&op==1){
            if(!colour||!depth){data.error=14;return;}
            ctx->CopyResource(prior.colour.Get(),colour.Get());
            ctx->CopyResource(prior.depth.Get(),depth.Get());
            if(data.mode>=TranslatedCheck::Mirror){
                ctx->CopyResource(sidePrior.colour.Get(),side.colour.Get());
                ctx->CopyResource(sidePrior.depth.Get(),side.depth.Get());
            }
            if(privateHud&&data.rejected!=3){
                if(packed||data.mask!=15||n!=4||z||!hud.quad(c,side,start,true))data.error=hud.fault?hud.fault:11;
                else packed=true;
            }
            return;
        }
        const unsigned phase=data.step;
        ComPtr<ID3D11Resource> scene,zbuffer;
        a->GetResource(&scene);
        if(z)z->GetResource(&zbuffer);
        const bool branch=data.mode>=TranslatedCheck::Mirror;
        if(!colour){
            colour=scene;depth=zbuffer;
            if(!depth){data.error=2;return;}
        }
        if(scene!=colour || (phase!=91&&depth!=zbuffer)){data.error=3;return;}
        if(phase==100){ // Next tiny draw is only a barrier, it is not part of this image.
            sfc_layers::end(0); // Offscreen boundary. No real backbuffer here.
            ctx->CopyResource(original.colour.Get(),scene.Get());
            ctx->CopyResource(original.depth.Get(),depth.Get());
            if(snap)data.error=4;
            snap=true;
            return;
        }
        if(!branch || phase==12 || data.rejected==3)return;
        const bool early=phase==11||phase==21||phase==23;
        const bool batch=(phase==30||early)&&data.mode>=TranslatedCheck::BatchMirror;
        // The fixture marks the owner's entry and exit. The first draw of
        // that owner is where we freeze a full, unmodified 8x prefix.
        unsigned bit=0;
        switch(phase){
        case 11:case 21:case 23:case 30:if(!batch){data.error=15;return;}[[fallthrough]];
        case 22:bit=1;break;
        case 40:bit=2;break;
        case 50:bit=4;break;
        case 55:bit=8;break;
        case 91:bit=16;break;
        default:data.error=5;return;
        }
        if((phase==91?(op!=1||n!=4||z):(op!=2||(!batch&&n!=6)||!z))||data.mask!=bit-1){
            data.error=6;return;
        }
        if(phase==22||(batch&&!consumed)){
            ctx->CopyResource(side.colour.Get(),scene.Get());
            ctx->CopyResource(side.depth.Get(),depth.Get());
        }
        if(batch){
            // The translator may end the first batch on the next submission,
            // even if the application never changes its render state.
            if((early&&(consumed||n!=6))||(!early&&n!=12-consumed)){data.error=17;return;}
            if(!consumed&&!selectRange(12)){data.rejected=3;data.mask=1;return;}
            const UINT previous=consumed;
            consumed+=n;
            if(!early)data.mask|=bit;
            const UINT first=std::max(previous,data.batch.offset);
            const UINT last=std::min(consumed,data.batch.offset+data.batch.count);
            if(last<=first)return; // selected span only, on the private side
            if(UINT_MAX-start<first-previous){data.error=16;return;}
            start+=first-previous;n=last-first;
        }else{
            data.mask|=bit;
            if(phase==22&&data.mode!=TranslatedCheck::Mirror)return;
        }
        if(phase==40 && data.mode==TranslatedCheck::Fault){data.rejected=1;return;}
        if(phase==91&&privateHud){
            if(!packed){if(!data.error)data.error=12;return;}
            if(!hud.apply(c,reader.vs.Get(),data.edit)){data.rejected=2;return;}
            if(!hud.quad(c,side,start,false))data.error=hud.fault?hud.fault:13;
            else ++data.issued;
            return;
        }
        // Reuse is a negative control. It reuses the real HUD inputs.
        // This scene has no queries, UAVs, predicates or stream output.
        // Never skip an application draw. Restore its exact target and depth.
        ctx->OMSetRenderTargets(1,side.rt.GetAddressOf(),z?side.ds.Get():nullptr);
        ComPtr<ID3D11RenderTargetView> active;
        ComPtr<ID3D11DepthStencilView> activeZ;
        ctx->OMGetRenderTargets(1,&active,&activeZ);
        if(active!=side.rt||activeZ.Get()!=(z?side.ds.Get():nullptr))data.error=7;
        else{
            if(op==2)ctx->DrawIndexed(n,start,base);
            else ctx->Draw(n,start);
            ++data.issued;
        }
        ctx->OMSetRenderTargets(1,&a,z);
        active.Reset();activeZ.Reset();
        ctx->OMGetRenderTargets(1,&active,&activeZ);
        if(active.Get()!=a||activeZ.Get()!=z)data.error=8;
    }
} lab;
bool finish(void* source,void* selected,void* before,void* alternate){
    if(!lab.snap||data.error||!source||!selected||!before||!alternate)return false;
    try{
        const bool mirror=data.mode>=TranslatedCheck::Mirror;
        if(mirror&&data.mask!=(data.rejected==3?1u:31u))return false;
        lab.reader.read(lab.ctx.Get(),lab.prior,before);
        if(mirror)lab.reader.read(lab.ctx.Get(),lab.sidePrior,alternate);
        lab.reader.read(lab.ctx.Get(),lab.original,source);
        if(mirror)lab.reader.read(lab.ctx.Get(),data.rejected?lab.original:lab.side,selected);
        sfc_layers::frame={}; // Ignore the synchronization draw and diagnostic readback.
        lab.colour.Reset();lab.depth.Reset();lab.snap=false;lab.packed=false;lab.consumed=0;
        return true;
    }catch(...){data.error=9;return false;}
}
void closeLab(){lab=Lab{};}
bool observe(api::command_list* c,UINT op,UINT n,UINT start,int base){
    if(issuing)return false;
    if(!data.step || c->get_device()->get_api()!=api::device_api::d3d11)return false;
    auto* ctx=reinterpret_cast<ID3D11DeviceContext*>(uintptr_t(c->get_native()));
    ID3D11RenderTargetView* targets[2]{};
    ComPtr<ID3D11DepthStencilView> z;
    ctx->OMGetRenderTargets(2,targets,&z);
    ComPtr<ID3D11RenderTargetView> a,b;
    a.Attach(targets[0]);b.Attach(targets[1]);
    D3D11_RENDER_TARGET_VIEW_DESC ra{},rb{};
    D3D11_DEPTH_STENCIL_VIEW_DESC rz{};
    D3D11_TEXTURE2D_DESC desc{};
    if(a){
        a->GetDesc(&ra);ComPtr<ID3D11Resource> resource;ComPtr<ID3D11Texture2D> t;
        a->GetResource(&resource);
        if(SUCCEEDED(resource.As(&t)))t->GetDesc(&desc);
    }
    if(b)b->GetDesc(&rb);
    if(z)z->GetDesc(&rz);
    data.record(op,n,ra.Format,rz.Format,rb.Format,desc.SampleDesc.Count);
    issuing=true;
    try{lab.event(ctx,a.Get(),z.Get(),op,n,start,base);}
    catch(...){data.error=10;}
    issuing=false;
    return false;
}
bool draw(api::command_list* c,UINT n,UINT,UINT start,UINT){return observe(c,1,n,start,0);}
bool indexed(api::command_list* c,UINT n,UINT,UINT start,int base,UINT){return observe(c,2,n,start,base);}
bool copy(api::command_list*,api::resource,api::resource){if(!issuing)data.record(3);return false;}
bool resolve(api::command_list*,api::resource,UINT,const api::subresource_box*,api::resource,UINT,UINT,UINT,UINT,api::format fmt){
    data.record(4,UINT(fmt));return false;
}
void mapObserved(api::device*,api::resource,UINT,const api::subresource_box*,api::map_access access,api::subresource_data*){
    data.record(5,UINT(access));
}
void unmapObserved(api::device*,api::resource,UINT){data.record(6);}
}

extern "C" __declspec(dllexport) TranslatedCheck* SplitFixture(){sfc_layers::open();data.finish=finish;data.close=closeLab;return &data;}
BOOL APIENTRY DllMain(HMODULE m,DWORD reason,LPVOID){
    bool add=reason==DLL_PROCESS_ATTACH;
    if(!add && reason!=DLL_PROCESS_DETACH)return TRUE;
    if(add&&!reshade::register_addon(m))return FALSE;
#define EVENT(name,fn) if(add)reshade::register_event<reshade::addon_event::name>(fn);else reshade::unregister_event<reshade::addon_event::name>(fn)
    EVENT(draw,draw);EVENT(draw_indexed,indexed);EVENT(copy_resource,copy);
    EVENT(resolve_texture_region,resolve);EVENT(map_texture_region,mapObserved);
    EVENT(unmap_texture_region,unmapObserved);
#undef EVENT
    sfc_layers::events(add);
    if(!add)reshade::unregister_addon(m);
    return TRUE;
}

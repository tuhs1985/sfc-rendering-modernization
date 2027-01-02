// ReShade SDK test in the isolated 32-bit native layer fixture. Optional
// mirror mode draws onto the fixture's private target. Never skip a source draw.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <d3d11.h>
#include <wrl/client.h>
#include <reshade.hpp>
#include "paired_layer_events.h"

namespace {
using namespace reshade;
using Microsoft::WRL::ComPtr;
LayerTrace logbook;
bool issuing=false;
bool active(){return logbook.thread==GetCurrentThreadId()&&!issuing;}
void push(const LayerTrace::Row& row){
    UINT n=logbook.total++;
    if(n<logbook.events.size())logbook.events[n]=row;
}
UINT texture(api::resource res) {
    for(UINT i=0;i<logbook.textures.size();++i)
        if(uintptr_t(logbook.textures[i])==res.handle)return i+1;
    return 0;
}
bool copy(api::command_list*,api::resource src,api::resource dst) {
    if(active()&&(texture(src)||texture(dst)))push({4,texture(src),texture(dst)});
    return false;
}
bool clear(api::command_list*,api::resource_view rt,const float*,uint32_t,const api::rect*) {
    if(active())push({5,UINT(rt.handle==uintptr_t(logbook.views[0]))});
    return false;
}
bool clearZ(api::command_list*,api::resource_view ds,const float*,const uint8_t*,uint32_t,const api::rect*) {
    if(active())push({6,UINT(ds.handle==uintptr_t(logbook.views[1]))});
    return false;
}
bool update(api::device*,const void* data,api::resource res,uint64_t offset,uint64_t size) {
    if(active()&&res.handle==uintptr_t(logbook.constant)){
        // Report metadata only. This callback precedes the update and can
        // carry an unsized pointer. Never dereference the application's data.
        if(logbook.pending){push({});return false;}
        push({3,UINT(data!=nullptr),UINT(offset),UINT(offset>>32),UINT(size),UINT(size>>32)});
        logbook.pending=logbook.total;
    }
    return false;
}
bool primitive(api::command_list* list,UINT kind,UINT n,UINT instances,UINT start,INT base,UINT first) {
    if(!active())return false;
    if(!list || list->get_device()->get_api()!=api::device_api::d3d11 ||
       n!=3||instances!=1||start||base||first){push({});return false;}
    auto* ctx=reinterpret_cast<ID3D11DeviceContext*>(uintptr_t(list->get_native()));
    if(!ctx||ctx->GetType()!=D3D11_DEVICE_CONTEXT_IMMEDIATE){push({});return false;}
    ComPtr<ID3D11RenderTargetView> rt;
    ComPtr<ID3D11DepthStencilView> ds;
    ComPtr<ID3D11BlendState> blend;
    ComPtr<ID3D11Buffer> cb;
    UINT mask=0,rects=1,ports=1;
    D3D11_RECT rect{};
    D3D11_VIEWPORT port{};
    ctx->OMGetRenderTargets(1,&rt,&ds);
    ctx->OMGetBlendState(&blend,nullptr,&mask);
    ctx->RSGetScissorRects(&rects,&rect);
    ctx->RSGetViewports(&ports,&port);
    ctx->PSGetConstantBuffers(0,1,&cb);
    UINT target=0;
    for(UINT i=0;i<2;++i)
        if(rt.Get()==logbook.views[2*i] && ds.Get()==logbook.views[2*i+1])target=i+1;
    if(rects!=1||ports!=1||cb.Get()!=logbook.constant)target=0;
    if(logbook.pending){
        const UINT row=logbook.pending-1,k=logbook.captured;
        if(target!=1||!cb||row>=logbook.events.size()||k>=logbook.staging.size()||
           !logbook.staging[k]){push({});return false;}
        D3D11_BUFFER_DESC desc{};
        cb->GetDesc(&desc);
        if(desc.ByteWidth!=32||desc.BindFlags!=D3D11_BIND_CONSTANT_BUFFER){push({});return false;}
        ctx->CopyResource(logbook.staging[k],cb.Get());
        logbook.events[row][6]=++logbook.captured;
        logbook.pending=0;
    }
    LayerTrace::Row row{kind,target,mask,UINT(rect.left),UINT(rect.right),UINT(rect.top),UINT(rect.bottom),
                        UINT(port.Width),UINT(port.Height)};
    push(row);
    if(auto* branch=logbook.branch){
        const UINT id=++branch->original;
        if(id>10||target!=1||!logbook.sideColour||!logbook.sideDepth||
           logbook.sideColour!=logbook.views[2]||logbook.sideDepth!=logbook.views[3]||
           kind!=(id<=4?2u:1u)){push({});return false;}
        if(branch->miss&&id==5)return false;
        branch->observed|=1u<<(id-1);
        if(branch->omit&&id<=3)return false;
        // Immediate, single-target, query-free fixture only. Duplicate the
        // draw before the application's next write to the shared buffer.
        issuing=true;
        ctx->OMSetRenderTargets(1,&logbook.sideColour,logbook.sideDepth);
        ComPtr<ID3D11RenderTargetView> side,restored;
        ComPtr<ID3D11DepthStencilView> sideZ,restoredZ;
        ctx->OMGetRenderTargets(1,&side,&sideZ);
        const bool ready=side.Get()==logbook.sideColour&&sideZ.Get()==logbook.sideDepth;
        if(ready){
            if(kind==2)ctx->DrawIndexed(n,start,base);
            else ctx->Draw(n,start);
        }
        ctx->OMSetRenderTargets(1,rt.GetAddressOf(),ds.Get());
        ctx->OMGetRenderTargets(1,&restored,&restoredZ);
        issuing=false;
        if(!ready||restored.Get()!=rt.Get()||restoredZ.Get()!=ds.Get()){push({});return false;}
        ++branch->duplicated;
        row[0]+=6;row[1]=2;
        push(row);
    }
    return false;
}
bool draw(api::command_list* list,UINT n,UINT instances,UINT start,UINT first){
    return primitive(list,1,n,instances,start,0,first);
}
bool indexed(api::command_list* list,UINT n,UINT instances,UINT start,INT base,UINT first){
    return primitive(list,2,n,instances,start,base,first);
}
}

extern "C" __declspec(dllexport) LayerTrace* LayerFixtureTrace(){return &logbook;}

BOOL APIENTRY DllMain(HMODULE module,DWORD reason,void*){
    if(reason==DLL_PROCESS_ATTACH){
        if(!reshade::register_addon(module))return FALSE;
        reshade::register_event<reshade::addon_event::draw>(draw);
        reshade::register_event<reshade::addon_event::draw_indexed>(indexed);
        reshade::register_event<reshade::addon_event::copy_resource>(copy);
        reshade::register_event<reshade::addon_event::update_buffer_region>(update);
        reshade::register_event<reshade::addon_event::clear_render_target_view>(clear);
        reshade::register_event<reshade::addon_event::clear_depth_stencil_view>(clearZ);
    }else if(reason==DLL_PROCESS_DETACH){
        reshade::unregister_event<reshade::addon_event::clear_depth_stencil_view>(clearZ);
        reshade::unregister_event<reshade::addon_event::clear_render_target_view>(clear);
        reshade::unregister_event<reshade::addon_event::update_buffer_region>(update);
        reshade::unregister_event<reshade::addon_event::copy_resource>(copy);
        reshade::unregister_event<reshade::addon_event::draw_indexed>(indexed);
        reshade::unregister_event<reshade::addon_event::draw>(draw);
        reshade::unregister_addon(module);
    }
    return TRUE;
}

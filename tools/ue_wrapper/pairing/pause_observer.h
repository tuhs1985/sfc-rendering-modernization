#pragma once
// Opt-in native B diagnostic only. Wrap the qualified route callbacks in
// order, so each measurement uses the resources checked by that exact draw.
#include "layer_survey.h"
#include "pause_reduce.h"

namespace sfc_pause {
namespace api=reshade::api;
namespace route=sfc_layers;
constexpr u32 SampleLimit=(route::Limit+Stride-1)/Stride;
struct Page {
    u32 magic,version,size,unused,token[4];
    volatile LONG pid,thread,written,error;
    u32 reserved[4];
    Sample rows[SampleLimit];
};
static_assert(offsetof(Page,rows)==64);
inline Page* page{};
inline api::swapchain* active{};
inline Monitor monitor;

inline void connect(api::swapchain* chain,route::Page* control){
    if(page||!control||!chain)return;
    wchar_t name[64]{};
    if(swprintf_s(name,L"Local\\SFCPause_%08x%08x%08x%08x",control->token[0],control->token[1],
                  control->token[2],control->token[3])!=int(_countof(L"Local\\SFCPause_")-1+32))return;
    const HANDLE file=OpenFileMappingW(FILE_MAP_WRITE|FILE_MAP_READ,FALSE,name);
    if(!file)return;
    auto* p=static_cast<Page*>(MapViewOfFile(file,FILE_MAP_WRITE|FILE_MAP_READ,0,0,sizeof(Page)));
    CloseHandle(file);
    if(!p)return;
    if(p->magic!=control->magic||p->version!=53||p->size!=sizeof(Page)||p->unused||
       std::memcmp(control->token,p->token,sizeof(p->token))||p->thread||p->written||p->error||
       InterlockedCompareExchange(&p->pid,control->pid,0)){
        UnmapViewOfFile(p);return;
    }
    p->thread=control->thread;
    page=p;
    active=chain;
    if(!monitor.init(reinterpret_cast<ID3D11Device*>(uintptr_t(chain->get_device()->get_native()))))
        page->error=1;
}

inline Sample* selected(){
    if(!page||page->error||DWORD(page->thread)!=GetCurrentThreadId()||!active)return nullptr;
    auto* p=route::bus.load();
    if(!p)return nullptr;
    const u32 i=u32(p->written);
    if(i>=route::Limit||i%Stride)return nullptr;
    auto& sample=page->rows[i/Stride];
    sample.ordinal=i+1;
    return &sample;
}

inline ID3D11DeviceContext* context(api::command_list* cmd){
    if(!cmd||cmd->get_device()->get_api()!=api::device_api::d3d11||
       uintptr_t(cmd->get_device()->get_native())!=monitor.deviceId)return nullptr;
    auto* c=reinterpret_cast<ID3D11DeviceContext*>(uintptr_t(cmd->get_native()));
    return c&&c->GetType()==D3D11_DEVICE_CONTEXT_IMMEDIATE?c:nullptr;
}

inline ID3D11Resource* resource(uint64_t handle){
    return reinterpret_cast<ID3D11Resource*>(uintptr_t(handle));
}

// Counts and state only. No process addresses, dynamic geometry, atlas
// contents or stable texture identifiers. A state match never proves ownership.
inline void describe(Sample& s,ID3D11DeviceContext* c,u32 n,bool indexed){
    if(s.count>=MaxDraws){++s.overflow;return;}
    auto& d=s.draws[s.count++];
    d.count=n;
    d.state=indexed?1u:0u;
    if(!c){d.state|=0x80000000u;return;}
    ComPtr<ID3D11BlendState> blend;
    c->OMGetBlendState(&blend,nullptr,nullptr);
    if(blend){
        D3D11_BLEND_DESC b{};
        blend->GetDesc(&b);
        const auto& r=b.RenderTarget[0];
        if(r.BlendEnable)d.state|=2u|(u32(r.SrcBlend)<<2)|(u32(r.DestBlend)<<7)|(u32(r.BlendOp)<<12);
    }
    ComPtr<ID3D11DepthStencilState> depth;
    c->OMGetDepthStencilState(&depth,nullptr);
    D3D11_DEPTH_STENCIL_DESC z{};
    if(depth)depth->GetDesc(&z);
    if(!depth||z.DepthEnable)d.state|=1u<<15;
    if(!depth||z.DepthWriteMask)d.state|=1u<<16;
    ComPtr<ID3D11ShaderResourceView> first;
    c->PSGetShaderResources(0,1,&first);
    if(first){
        ComPtr<ID3D11Resource> tex;
        first->GetResource(&tex);
        ComPtr<ID3D11Texture2D> t;
        if(SUCCEEDED(tex.As(&t))){
            D3D11_TEXTURE2D_DESC td{};
            t->GetDesc(&td);
            // Width class up to 16K. Record odd sizes as class 31.
            u32 k=0;
            while(k<14&&(1u<<k)<td.Width)++k;
            d.state|=((1u<<k)==td.Width?k+1:31u)<<17;
            if(td.Width==td.Height)d.state|=1u<<22;
        }
    }
}

inline bool observe_draw(Sample* s,api::command_list* cmd,u32 n,u32 instances,bool indexed){
    const u32 stage=route::frame.row.stage;
    route::note(cmd,n,instances,indexed);
    if(!s||!n||!instances)return false;
    auto* c=context(cmd);
    auto& f=route::frame;
    if(!stage){describe(*s,c,n,indexed);return false;}
    if(f.row.width!=1920||f.row.height!=1080)return false;
    if(!f.row.errors&&stage==1&&f.row.stage==2)
        monitor.capture(*s,c,0,resource(f.single));
    else if(!f.row.errors&&stage==8&&f.row.stage==9)
        monitor.capture(*s,c,2,resource(f.pack[0]));
    return false;
}
inline bool draw(api::command_list* c,u32 n,u32 instances,u32,u32){
    return observe_draw(selected(),c,n,instances,false);
}
inline bool indexed(api::command_list* c,u32 n,u32 instances,u32,int32_t,u32){
    return observe_draw(selected(),c,n,instances,true);
}
inline bool observe_copy(Sample* s,api::command_list* cmd,api::resource src,api::resource dst){
    route::copy(cmd,src,dst);
    const auto& f=route::frame;
    if(s&&!f.row.errors&&f.row.stage==3&&f.pack[0]==src.handle)
        monitor.capture(*s,context(cmd),1,resource(src.handle));
    return false;
}

inline bool copy(api::command_list* cmd,api::resource src,api::resource dst){
    return observe_copy(selected(),cmd,src,dst);
}

inline void present(api::command_queue* q,api::swapchain* chain,const api::rect* a,
                    const api::rect* b,u32 count,const api::rect* dirty){
    if(!route::bus.load()){
        route::present(q,chain,a,b,count,dirty);
        if(route::bus.load())connect(chain,route::current());
        return;
    }
    if(page&&!page->error&&DWORD(page->thread)==GetCurrentThreadId()&&active==chain&&chain){
        auto* device=reinterpret_cast<ID3D11Device*>(uintptr_t(chain->get_device()->get_native()));
        ComPtr<ID3D11DeviceContext> c;
        if(device&&uintptr_t(device)==monitor.deviceId)device->GetImmediateContext(&c);
        if(!c||!monitor.poll(c.Get()))page->error=2;
        if(auto* s=selected()){
            const auto buffer=chain->get_current_back_buffer().handle;
            const auto& f=route::frame;
            if(buffer&&buffer==f.buffer&&f.row.stage==10&&!f.row.errors){
                monitor.capture(*s,c.Get(),3,resource(buffer));
                monitor.submit(c.Get(),*s);
            }
            if(monitor.rejected)page->error=LONG(monitor.rejected);
            InterlockedIncrement(&page->written);
        }
    }else if(page&&active&&active!=chain)page->error=3;
    route::present(q,chain,a,b,count,dirty);
}

inline void release(api::swapchain* chain,bool){
    if(chain!=active)return;
    active=nullptr;
    monitor=Monitor{};
}
inline void events(bool add){
#define SFC_PAUSE_EVENT(id,fn) if(add)reshade::register_event<reshade::addon_event::id>(fn);else reshade::unregister_event<reshade::addon_event::id>(fn)
    SFC_PAUSE_EVENT(bind_render_targets_and_depth_stencil,route::targets);
    SFC_PAUSE_EVENT(draw,draw);
    SFC_PAUSE_EVENT(draw_indexed,indexed);
    SFC_PAUSE_EVENT(resolve_texture_region,route::resolve);
    SFC_PAUSE_EVENT(copy_resource,copy);
    SFC_PAUSE_EVENT(map_texture_region,route::map);
    SFC_PAUSE_EVENT(unmap_texture_region,route::unmap);
    SFC_PAUSE_EVENT(present,present);
    SFC_PAUSE_EVENT(destroy_swapchain,release);
#undef SFC_PAUSE_EVENT
    if(!add){
        if(active)release(active,false);
        if(page){UnmapViewOfFile(page);page=nullptr;}
        if(auto* p=route::bus.exchange(nullptr))UnmapViewOfFile(p);
    }
}
}

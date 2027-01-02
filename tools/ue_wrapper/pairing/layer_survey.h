#pragma once
// Passive D3D11 metadata only. One interval per SDK Present, no pixels, no
// GPU copies, no wait for a consumer. Unknown or out-of-order stays unknown.
#include <windows.h>
#include <d3d11.h>
#include <reshade.hpp>
#include <atomic>
#include <cstdint>
#include <cstring>

namespace sfc_layers {
namespace api=reshade::api;
using u64=uint64_t;
using u32=uint32_t;
constexpr u32 Limit=32768;
struct Row {
    u64 first,resolve,read,write,unpack,end;
    u32 draws,indexed,resolves,copies,maps,stage,errors,width,height,samples,fmt,pack,access,bounded,matched,ordinal;
    u32 sceneChecks,sceneFlags;
};
struct Page {
    u32 magic,version,size,unused,token[4];
    volatile LONG pid,thread,written,lost,other;
    u32 reserved;
    u64 hz;
    Row rows[Limit];
};
static_assert(sizeof(Row)==120 && offsetof(Page,rows)==64);
inline u64 now(){LARGE_INTEGER t{};QueryPerformanceCounter(&t);return t.QuadPart;}

struct Interval {
    Row row{};
    u64 scene{},single{},pack[2]{},staging{},buffer{},context{};
    // Observe the first actual draw after a bind. Transient, unused
    // bindings are irrelevant. Resources are never retained across calls.
    bool dirty=true;
    u64 firstColor{},firstDepth{},firstContext{};
    void sampleScene(api::command_list* cmd){
        auto& r=row;
        const u64 ctx=cmd->get_native();
        if(firstContext&&ctx!=firstContext)r.sceneFlags|=32;
        if(!dirty)return;
        dirty=false;
        if(!ctx||cmd->get_device()->get_api()!=api::device_api::d3d11){
            r.sceneFlags|=32;return;
        }
        auto* c=reinterpret_cast<ID3D11DeviceContext*>(uintptr_t(ctx));
        if(c->GetType()!=D3D11_DEVICE_CONTEXT_IMMEDIATE){r.sceneFlags|=32;return;}
        ID3D11RenderTargetView* targets[D3D11_SIMULTANEOUS_RENDER_TARGET_COUNT]{};
        ID3D11DepthStencilView* z=nullptr;
        c->OMGetRenderTargets(D3D11_SIMULTANEOUS_RENDER_TARGET_COUNT,targets,&z);
        auto resourceId=[](ID3D11View* v)->u64{
            if(!v)return 0;
            ID3D11Resource* res=nullptr;
            v->GetResource(&res);
            const u64 id=uintptr_t(res);
            if(res)res->Release();
            return id;
        };
        const u64 color=resourceId(targets[0]),depth=resourceId(z);
        for(u32 i=0;i<D3D11_SIMULTANEOUS_RENDER_TARGET_COUNT;i++){
            if(targets[i]){
                if(i)r.sceneFlags|=1;
                targets[i]->Release();
            }
        }
        if(z)z->Release();
        if(!color)r.sceneFlags|=1;
        if(!depth)r.sceneFlags|=2;
        if(!r.sceneChecks++){
            firstColor=color;firstDepth=depth;firstContext=ctx;
        }else{
            if(color!=firstColor)r.sceneFlags|=4;
            if(depth!=firstDepth)r.sceneFlags|=8;
        }
    }
    void checkContext(api::command_list* cmd){
        if(context!=cmd->get_native())row.errors|=1;
    }
    // The two conversion draws have their own distinct binding contracts.
    void quad(api::command_list* cmd,u32 n,u32 instances,bool indexed){
        const bool capture=row.stage==1;
        checkContext(cmd);
        if(indexed||instances!=1||n!=4){row.errors|=2;return;}
        auto* c=reinterpret_cast<ID3D11DeviceContext*>(uintptr_t(context));
        if(!c||row.errors||c->GetType()!=D3D11_DEVICE_CONTEXT_IMMEDIATE){row.errors|=4;return;}
        ID3D11RenderTargetView* targets[D3D11_SIMULTANEOUS_RENDER_TARGET_COUNT]{};
        ID3D11DepthStencilView* z=nullptr;
        c->OMGetRenderTargets(D3D11_SIMULTANEOUS_RENDER_TARGET_COUNT,targets,&z);
        if(z){row.errors|=4;z->Release();}
        u64 ids[2]{};
        for(u32 i=0;i<D3D11_SIMULTANEOUS_RENDER_TARGET_COUNT;i++){
            if(!targets[i])continue;
            if(i>=(capture?2u:1u))row.errors|=4;
            else{
                D3D11_RENDER_TARGET_VIEW_DESC view{};
                targets[i]->GetDesc(&view);
                if(capture&&!i)row.pack=u32(view.Format);
                if(view.Format!=(capture?DXGI_FORMAT_R16_UINT:DXGI_FORMAT_R8G8B8A8_UNORM))row.errors|=4;
                ID3D11Resource* r=nullptr;
                targets[i]->GetResource(&r);
                if(r){ids[i]=uintptr_t(r);r->Release();}
            }
            targets[i]->Release();
        }
        if(!ids[0]||(capture?(!ids[1]||ids[0]==ids[1]):ids[0]!=scene))row.errors|=4;
        ID3D11ShaderResourceView* inputs[2]{};
        c->PSGetShaderResources(0,capture?1:2,inputs);
        for(u32 i=0;i<(capture?1u:2u);i++){
            ID3D11Resource* r=nullptr;
            if(inputs[i]){
                inputs[i]->GetResource(&r);
                inputs[i]->Release();
            }
            if(!r||uintptr_t(r)!=(capture?single:pack[i]))row.errors|=8;
            if(r)r->Release();
        }
        if(capture){pack[0]=ids[0];pack[1]=ids[1];row.stage=2;}
        else{row.unpack=now();row.stage=9;}
    }
};
inline Interval frame;
inline std::atomic<Page*> bus{};
inline Page* current(){
    Page* p=bus.load();
    if(!p)return nullptr;
    if(DWORD(p->thread)!=GetCurrentThreadId()){InterlockedIncrement(&p->other);return nullptr;}
    return p;
}

// First real present owns the producer. A missing consumer is inert.
inline void open(){
    constexpr wchar_t prefix[]=L"Local\\SFCLayer_";
    wchar_t name[64]{};
    constexpr size_t n=_countof(prefix)-1;
    if(GetEnvironmentVariableW(L"SFC_PAIR_LAYER_BUS",name,_countof(name))!=n+32||
       wcsncmp(name,prefix,n)!=0)return;
    u32 token[4]{};
    for(u32 i=0;i<32;i++){
        wchar_t x=name[i+n];
        if(!(x>=L'0'&&x<=L'9')&&!(x>=L'a'&&x<=L'f'))return;
        token[i/8]=(token[i/8]<<4)|u32(x<L'a'?x-L'0':x-L'a'+10);
    }
    HANDLE file=OpenFileMappingW(FILE_MAP_WRITE|FILE_MAP_READ,FALSE,name);
    if(!file)return;
    auto* p=static_cast<Page*>(MapViewOfFile(file,FILE_MAP_WRITE|FILE_MAP_READ,0,0,sizeof(Page)));
    CloseHandle(file);
    if(!p)return;
    LARGE_INTEGER frequency{};
    if(p->magic!=0x31424c53||p->version!=52||p->size!=sizeof(Page)||p->unused||
       std::memcmp(token,p->token,sizeof(token))||p->written||!QueryPerformanceFrequency(&frequency)||
       InterlockedCompareExchange(&p->pid,LONG(GetCurrentProcessId()),0)){
        UnmapViewOfFile(p);return;
    }
    p->thread=LONG(GetCurrentThreadId());p->hz=frequency.QuadPart;
    bus.store(p);
}
inline void end(u64 target){
    auto* p=current();
    if(!p)return;
    auto& r=frame.row;
    r.end=now();
    r.matched=(target&&target==frame.buffer)?1u:0u;
    u32 i=u32(p->written);
    if(i<Limit){
        r.ordinal=i+1;
        p->rows[i]=r;
        InterlockedExchange(&p->written,LONG(i+1));
    }else InterlockedIncrement(&p->lost);
    frame={};
}
inline void present(api::command_queue*,api::swapchain* chain,const api::rect*,const api::rect*,u32,const api::rect*){
    if(!chain||chain->get_device()->get_api()!=api::device_api::d3d11)return;
    if(!bus.load()){open();return;}
    if(current())end(chain->get_current_back_buffer().handle);
}
inline void targets(api::command_list*,u32,const api::resource_view*,api::resource_view){
    if(current())frame.dirty=true;
}
inline bool note(api::command_list* cmd,u32 n,u32 instances,bool indexed){
    if(!current()||!n||!instances)return false;
    auto& r=frame.row;
    if(!r.first)r.first=now();
    ++r.draws;
    if(indexed)++r.indexed;
    if(!r.stage)frame.sampleScene(cmd);
    else if(r.stage==1||r.stage==8)frame.quad(cmd,n,instances,indexed);
    else if(r.stage)r.errors|=16;
    return false;
}
inline bool draw(api::command_list* c,u32 n,u32 instances,u32,u32){
    return note(c,n,instances,false);
}
inline bool indexed(api::command_list* c,u32 n,u32 instances,u32,int32_t,u32){
    return note(c,n,instances,true);
}
inline bool copy(api::command_list* cmd,api::resource src,api::resource dst){
    if(!current())return false;
    auto& r=frame.row;++r.copies;
    if(!r.stage){r.sceneFlags|=64;return false;}
    frame.checkContext(cmd);
    if(r.stage==2&&src.handle==frame.pack[0]&&dst.handle&&dst.handle!=src.handle){
        frame.staging=dst.handle;r.stage=3;
    }else if(r.stage==7&&src.handle==frame.staging&&dst.handle==frame.pack[0])r.stage=8;
    else r.errors|=32;
    return false;
}
inline void map(api::device*,api::resource item,u32 sub,const api::subresource_box* box,
                api::map_access access,api::subresource_data*){
    if(!current())return;
    auto& r=frame.row;++r.maps;
    if(!r.stage)return;
    if(item.handle!=frame.staging||sub){r.errors|=64;return;}
    if(box)++r.bounded;
    if(r.stage==3){r.stage=4;r.read=now();r.access=u32(access);}
    else if(r.stage==5){r.stage=6;r.write=now();r.access|=u32(access)<<4;}
    else r.errors|=64;
}
inline void unmap(api::device*,api::resource item,u32 sub){
    if(!current())return;
    auto& r=frame.row;
    if(!r.stage)return;
    if((r.stage!=4&&r.stage!=6)||item.handle!=frame.staging||sub)r.errors|=128;
    else ++r.stage;
}
inline bool resolve(api::command_list* cmd,api::resource src,u32 sub,const api::subresource_box* box,
                    api::resource dst,u32 destSub,u32 x,u32 y,u32 z,api::format fmt){
    if(!current())return false;
    auto& r=frame.row;++r.resolves;
    if(!r.stage){
        const auto info=cmd->get_device()->get_resource_desc(src);
        if(info.type!=api::resource_type::texture_2d||info.texture.samples!=8){r.sceneFlags|=64;return false;}
        frame.context=cmd->get_native();
        if(frame.firstColor!=src.handle)r.sceneFlags|=16;
        if(frame.firstContext!=frame.context)r.sceneFlags|=32;
        frame.scene=src.handle;frame.single=dst.handle;
        r.resolve=now();r.width=info.texture.width;r.height=info.texture.height;
        r.samples=info.texture.samples;r.fmt=u32(info.texture.format);r.stage=1;
    }else if(r.stage==9&&src.handle==frame.scene){
        frame.checkContext(cmd);frame.buffer=dst.handle;r.stage=10;
    }else r.errors|=256;
    if(!src.handle||!dst.handle||src.handle==dst.handle||sub||destSub||box||x||y||z||u32(fmt)!=28)r.errors|=512;
    return false;
}
inline void events(bool add){
#define SFC_LAYER_EVENT(id, fn) if(add)reshade::register_event<reshade::addon_event::id>(fn);else reshade::unregister_event<reshade::addon_event::id>(fn)
    SFC_LAYER_EVENT(bind_render_targets_and_depth_stencil,targets);
    SFC_LAYER_EVENT(draw,draw);
    SFC_LAYER_EVENT(draw_indexed,indexed);
    SFC_LAYER_EVENT(resolve_texture_region,resolve);
    SFC_LAYER_EVENT(copy_resource,copy);
    SFC_LAYER_EVENT(map_texture_region,map);
    SFC_LAYER_EVENT(unmap_texture_region,unmap);
    SFC_LAYER_EVENT(present,present);
#undef SFC_LAYER_EVENT
    if(!add)if(auto* p=bus.exchange(nullptr))UnmapViewOfFile(p);
}
}

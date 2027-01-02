#pragma once
#include "ink_mirror.h"

namespace sfc_ink {
namespace api=reshade::api;
namespace base=sfc_pause;
struct Channel {
    u32 magic,version,size,unused,token[4];
    volatile LONG pid,thread,written,error;
    u32 reserved[4];
    Record rows[base::SampleLimit];
};
static_assert(offsetof(Channel,rows)==64);
inline Channel* channel{};
inline Mirror mirror;
inline bool snapshot{};

inline void connect(){
    auto* p=base::page;
    if(!p||p->error||channel)return;
    wchar_t name[64]{};
    if(swprintf_s(name,L"Local\\SFCInk_%08x%08x%08x%08x",p->token[0],p->token[1],
                  p->token[2],p->token[3])!=int(_countof(L"Local\\SFCInk_")-1+32))return;
    HANDLE file=OpenFileMappingW(FILE_MAP_WRITE|FILE_MAP_READ,FALSE,name);
    if(!file)return;
    auto* ch=static_cast<Channel*>(MapViewOfFile(file,FILE_MAP_READ|FILE_MAP_WRITE,0,0,sizeof(Channel)));
    CloseHandle(file);
    if(!ch)return;
    if(ch->magic!=p->magic||ch->version!=54||ch->size!=sizeof(Channel)||ch->unused||
       std::memcmp(ch->token,p->token,sizeof(ch->token))||ch->thread||ch->written||ch->error||
       InterlockedCompareExchange(&ch->pid,p->pid,0)){
        UnmapViewOfFile(ch);return;
    }
    ch->thread=p->thread;
    channel=ch;
}
inline Record* select(base::Sample* sample){
    if(!channel||channel->error||!sample||!sample->ordinal)return nullptr;
    u32 k=(sample->ordinal-1)/base::Stride;
    if(k>=base::SampleLimit||k!=u32(channel->written)){channel->error=1;return nullptr;}
    auto& r=channel->rows[k];r.ordinal=sample->ordinal;
    return &r;
}

inline bool observe(Record* r,base::Sample* s,api::command_list* cmd,u32 n,u32 instances,
                    bool indexed,u32 start,int32_t bias,u32 firstInstance){
    auto& f=route::frame;
    const auto stage=f.row.stage;
    base::observe_draw(s,cmd,n,instances,indexed);
    if(!r||!s||!n||!instances)return false;
    if(stage==1&&f.row.stage==2&&r->flags==1&&!r->errors){
        if(!snapshot||f.row.errors)r->errors=14;
        else mirror.resolvedScene(*r,base::context(cmd),base::resource(f.single));
    }
    if(stage||s->overflow||!s->count)return false;
    if(n!=6||s->draws[s->count-1].state!=Signature)return false;
    if(++r->attempt!=2)return false;
    r->draw=s->count;
    snapshot=false;
    if(instances!=1||firstInstance){r->errors=15;return false;}
    mirror.begin(*r,base::context(cmd),start,bias);
    return false;
}
inline bool onDraw(api::command_list* c,u32 n,u32 instances,u32 start,u32 first){
    auto* s=base::selected();
    return observe(select(s),s,c,n,instances,false,start,0,first);
}
inline bool onIndexed(api::command_list* c,u32 n,u32 instances,u32 start,int32_t bias,u32 first){
    auto* s=base::selected();
    return observe(select(s),s,c,n,instances,true,start,bias,first);
}
inline bool resolved(Record* r,base::Sample* s,api::command_list* cmd,api::resource src,u32 sub,
                     const api::subresource_box* box,api::resource dst,u32 destSub,u32 x,u32 y,u32 z,api::format fmt){
    const auto previous=route::frame.row.stage;
    route::resolve(cmd,src,sub,box,dst,destSub,x,y,z,fmt);
    const auto& f=route::frame;
    if(!previous&&r&&s&&r->flags==1&&!r->errors){
        if(f.row.stage!=1||f.row.errors||s->overflow||s->count!=r->draw||
           r->attempt!=2||f.scene!=src.handle)r->errors=16;
        else {
            mirror.original(*r,base::context(cmd),base::resource(src.handle));
            snapshot=!r->errors;
        }
    }
    return false;
}
inline bool onResolve(api::command_list* c,api::resource src,u32 sub,const api::subresource_box* box,
                      api::resource dst,u32 destSub,u32 x,u32 y,u32 z,api::format fmt){
    auto* s=base::selected();
    return resolved(select(s),s,c,src,sub,box,dst,destSub,x,y,z,fmt);
}
inline void onPresent(api::command_queue* q,api::swapchain* chain,const api::rect* a,
                      const api::rect* b,u32 count,const api::rect* dirty){
    const bool first=!route::bus.load();
    if(channel&&base::active==chain&&chain&&DWORD(channel->thread)==GetCurrentThreadId()){
        auto* device=reinterpret_cast<ID3D11Device*>(uintptr_t(chain->get_device()->get_native()));
        ComPtr<ID3D11DeviceContext> c;
        if(device&&uintptr_t(device)==base::monitor.deviceId)device->GetImmediateContext(&c);
        if(!c||!mirror.poll(c.Get()))channel->error=2;
        auto* row=select(base::selected());
        const auto& f=route::frame;
        const bool complete=f.row.stage==10&&!f.row.errors&&f.buffer&&
            f.buffer==chain->get_current_back_buffer().handle;
        mirror.finish(complete?row:nullptr,c.Get());
        if(row)InterlockedIncrement(&channel->written);
    }
    base::present(q,chain,a,b,count,dirty);
    if(first)connect();
}
inline void destroy(api::swapchain* chain,bool resize){
    if(chain==base::active)mirror=Mirror{};
    base::release(chain,resize);
}
inline void registerEvents(bool add){
#define INK_EVENT(id,fn) if(add)reshade::register_event<reshade::addon_event::id>(fn);else reshade::unregister_event<reshade::addon_event::id>(fn)
    INK_EVENT(bind_render_targets_and_depth_stencil,route::targets);
    INK_EVENT(draw,onDraw);INK_EVENT(draw_indexed,onIndexed);
    INK_EVENT(resolve_texture_region,onResolve);
    INK_EVENT(copy_resource,base::copy);
    INK_EVENT(map_texture_region,route::map);INK_EVENT(unmap_texture_region,route::unmap);
    INK_EVENT(present,onPresent);INK_EVENT(destroy_swapchain,destroy);
#undef INK_EVENT
    if(!add){
        if(base::active)destroy(base::active,false);
        if(channel){UnmapViewOfFile(channel);channel=nullptr;}
        if(base::page){UnmapViewOfFile(base::page);base::page=nullptr;}
        if(auto* p=route::bus.exchange(nullptr))UnmapViewOfFile(p);
    }
}
}

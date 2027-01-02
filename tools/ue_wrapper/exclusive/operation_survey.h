#pragma once
// Passive test-only SDK observer. No retained COM references, pixel reads,
// command recording, pipeline changes, waiting or event cancellation.
#include "layer_survey.h"
#include "work_pipe.h"
namespace sfc_work {
namespace api=reshade::api;
inline u64 context=0;

// Process-local handles never go to the reader. Reuse after a witnessed
// release receives a different number. Shared diagnostics do not retain views.
struct Entry{u64 native;u32 key;};
inline Entry dictionary[65536]{};
inline u32 id(Page* p,u64 handle,bool retire=false) {
    if(!handle)return 0;
    const u32 hash=(u32(handle>>3)*2654435761u)>>16;
    Entry* slot=nullptr;
    for(u32 j=0;j<_countof(dictionary);++j) {
        Entry& v=dictionary[(hash+j)&65535u];
        if(!v.native){if(!slot)slot=&v;break;}
        if(!v.key){if(!slot)slot=&v;continue;}
        if(v.native==handle){
            u32 key=v.key;
            if(retire)v.key=0;
            return key;
        }
    }
    if(!slot || serial>=0x7fffffffu){InterlockedIncrement(&p->lost);return 0;}
    const u32 key=++serial;
    *slot={handle,retire?0u:key};
    return key;
}
inline void end(u64 target){
    if(auto* p=current())publish(p,id(p,target));
}
inline void present(api::command_queue*,api::swapchain* chain,const api::rect*,const api::rect*,u32,const api::rect*){
    if(!chain||chain->get_device()->get_api()!=api::device_api::d3d11)return;
    if(!output.load()){open();return;}
    end(chain->get_current_back_buffer().handle);
}
inline u32 inspect(Page* p,ID3D11View* v){
    if(!v)return 0;
    ID3D11Resource* resource=nullptr;
    v->GetResource(&resource);
    u32 key=id(p,uintptr_t(resource));
    if(resource)resource->Release();
    v->Release();
    return key;
}
// Full PS bindings are observed at the draw itself. Keep changes only.
inline u32 slots[128]{};
inline u32 viewport[6]{};
inline bool knownView=false;
inline bool submission(api::command_list* cmd,Op op,u32 n,u32 instances,u32 firstElement,u32 base,u32 firstInstance){
    auto* p=current();
    if(!p)return false;
    const u64 ctx=cmd->get_native();
    if(!context)context=ctx;
    u32 flags=0;
    u32 color=0,second=0,z=0,primary=0,extra=0;
    if(!ctx||ctx!=context||cmd->get_device()->get_api()!=api::device_api::d3d11)flags|=1;
    else{
        auto* dx=reinterpret_cast<ID3D11DeviceContext*>(uintptr_t(ctx));
        if(dx->GetType()!=D3D11_DEVICE_CONTEXT_IMMEDIATE)flags|=2;
        else{
            ID3D11RenderTargetView* rt[8]{};
            ID3D11DepthStencilView* dsv=nullptr;
            dx->OMGetRenderTargets(_countof(rt),rt,&dsv);
            color=inspect(p,rt[0]);second=inspect(p,rt[1]);z=inspect(p,dsv);
            if(!color)flags|=4;
            for(u32 i=2;i<_countof(rt);++i)if(rt[i]){flags|=8;rt[i]->Release();}
            // A texture bound to a shader slot is a possible dependency, even
            // if the current shader might not sample that slot.
            ID3D11ShaderResourceView* ps[D3D11_COMMONSHADER_INPUT_RESOURCE_SLOT_COUNT]{};
            dx->PSGetShaderResources(0,_countof(ps),ps);
            primary=inspect(p,ps[0]);extra=inspect(p,ps[1]);
            static_assert(_countof(ps)==128);
            for(u32 start=2;start<128;start+=6){
                bool changed=false;
                for(u32 i=start;i<start+6;++i){
                    u32 next=inspect(p,ps[i]);
                    changed|=slots[i]!=next;
                    slots[i]=next;
                }
                if(changed)note(p,PsSlots,start,slots[start],slots[start+1],slots[start+2],
                                slots[start+3],slots[start+4],slots[start+5]);
            }
            D3D11_VIEWPORT vp[D3D11_VIEWPORT_AND_SCISSORRECT_OBJECT_COUNT_PER_PIPELINE]{};
            UINT count=_countof(vp);
            dx->RSGetViewports(&count,vp);
            if(count!=1)flags|=32;
            static_assert(sizeof(viewport)==sizeof(vp[0]));
            if(!knownView||std::memcmp(viewport,vp,sizeof(viewport))){
                std::memcpy(viewport,vp,sizeof(viewport));
                note(p,Viewport,count,viewport[0],viewport[1],viewport[2],viewport[3],viewport[4],viewport[5]);
                knownView=true;
            }
        }
    }
    // Keep offsets as actually submitted. They do not prove vertex identity.
    note(p,Range,firstElement,base,firstInstance);
    note(p,op,color,z,second,primary,extra,n,instances,flags);
    return false;
}
inline bool draw(api::command_list* c,u32 n,u32 count,u32 start,u32 first){
    return submission(c,Draw,n,count,start,0,first);
}
inline bool indexed(api::command_list* c,u32 n,u32 count,u32 start,int32_t base,u32 first){
    return submission(c,Indexed,n,count,start,u32(base),first);
}
inline bool copy(api::command_list*,api::resource src,api::resource dst){
    if(auto* p=current())note(p,Copy,id(p,src.handle),id(p,dst.handle));
    return false;
}
inline bool resolve(api::command_list*,api::resource src,u32 sub,const api::subresource_box* box,
        api::resource dst,u32 ds,u32 x,u32 y,u32 z,api::format fmt){
    if(auto* p=current())note(p,Resolve,id(p,src.handle),id(p,dst.handle),sub,ds,u32(fmt),0,0,u32(box||x||y||z));
    return false;
}
inline bool region(api::command_list*,api::resource src,u32 sub,const api::subresource_box* a,
                   api::resource dst,u32 ds,const api::subresource_box* b,api::filter_mode filter){
    if(auto* p=current())note(p,Region,id(p,src.handle),id(p,dst.handle),sub,ds,u32(filter),u32(a!=nullptr),u32(b!=nullptr));
    return false;
}
inline void map(api::device*,api::resource item,u32 sub,const api::subresource_box* box,
                api::map_access access,api::subresource_data*){
    if(auto* p=current())note(p,Map,id(p,item.handle),u32(access),sub,u32(box!=nullptr));
}
inline void unmap(api::device*,api::resource item,u32 sub){
    if(auto* p=current())note(p,Unmap,id(p,item.handle),sub);
}
inline void bufferMap(api::device*,api::resource item,u64,u64,api::map_access access,void**){
    if(auto* p=current())note(p,BufferMap,id(p,item.handle),u32(access));
}
inline void bufferUnmap(api::device*,api::resource item){
    if(auto* p=current())note(p,BufferUnmap,id(p,item.handle));
}
inline bool bufferCopy(api::command_list*,api::resource a,u64,api::resource b,u64,u64){
    if(auto* p=current())note(p,BufferCopy,id(p,a.handle),id(p,b.handle));
    return false;
}
inline bool upload(api::device*,const api::subresource_data&,api::resource r,u32 sub,const api::subresource_box* box){
    if(auto* p=current())note(p,Upload,id(p,r.handle),sub,u32(box!=nullptr));
    return false;
}
inline bool bufferUpload(api::device*,const void*,api::resource r,u64,u64){
    if(auto* p=current())note(p,BufferUpload,id(p,r.handle));
    return false;
}
inline void create(api::device*,const api::resource_desc& desc,const api::subresource_data* initial,api::resource_usage,api::resource r){
    if(auto* p=current())note(p,Create,id(p,r.handle),u32(desc.type),u32(initial!=nullptr));
}
inline void destroy(api::device*,api::resource r){
    if(auto* p=current())note(p,Destroy,id(p,r.handle,true));
}
inline u32 view(Page* p,api::command_list* c,api::resource_view v){
    return id(p,c->get_device()->get_resource_from_view(v).handle);
}
inline bool clear(api::command_list* c,api::resource_view r,const float[4],u32 n,const api::rect*){
    if(auto* p=current())note(p,Clear,view(p,c,r),n);
    return false;
}
inline bool zclear(api::command_list* c,api::resource_view r,const float* z,const uint8_t* s,u32 n,const api::rect*){
    if(auto* p=current())note(p,ZClear,view(p,c,r),n,u32(z!=nullptr),u32(s!=nullptr));
    return false;
}
template<class T>inline bool uav(api::command_list* c,api::resource_view r,const T[4],u32 n,const api::rect*){
    if(auto* p=current())note(p,Uav,view(p,c,r),n);
    return false;
}
inline bool mips(api::command_list* c,api::resource_view r){
    if(auto* p=current())note(p,Mips,view(p,c,r));
    return false;
}
inline bool dispatch(api::command_list*,u32 x,u32 y,u32 z){
    if(auto* p=current())note(p,Dispatch,x,y,z);
    return false;
}
inline bool indirect(api::command_list*,api::indirect_command type,api::resource r,u64,u32 count,u32){
    if(auto* p=current())note(p,Indirect,id(p,r.handle),u32(type),count);
    return false;
}
inline void secondary(api::command_list*,api::command_list*){
    if(auto* p=current())note(p,Secondary);
}
template<Op op>inline bool query(api::command_list*,api::query_heap,api::query_type type,u32 slot){
    if(auto* p=current())note(p,op,u32(type),slot);
    return false;
}
inline bool queryRead(api::device*,api::query_heap,u32 first,u32 count,void*,u32 stride){
    if(auto* p=current())note(p,QueryRead,first,count,stride);
    return false;
}
inline bool queryCopy(api::command_list*,api::query_heap,api::query_type type,u32 first,u32 count,api::resource r,u64,u32){
    if(auto* p=current())note(p,QueryCopy,id(p,r.handle),u32(type),first,count);
    return false;
}
inline void events(bool add){
#define WORK_EVENT(id,fn) if(add)reshade::register_event<reshade::addon_event::id>(fn);else reshade::unregister_event<reshade::addon_event::id>(fn)
    WORK_EVENT(draw,draw);
    WORK_EVENT(draw_indexed,indexed);
    WORK_EVENT(clear_depth_stencil_view,zclear);
    WORK_EVENT(clear_render_target_view,clear);
    WORK_EVENT(copy_resource,copy);
    WORK_EVENT(copy_texture_region,region);
    WORK_EVENT(resolve_texture_region,resolve);
    WORK_EVENT(map_texture_region,map);
    WORK_EVENT(unmap_texture_region,unmap);
    WORK_EVENT(map_buffer_region,bufferMap);
    WORK_EVENT(unmap_buffer_region,bufferUnmap);
    WORK_EVENT(update_texture_region,upload);
    WORK_EVENT(update_buffer_region,bufferUpload);
    WORK_EVENT(copy_buffer_region,bufferCopy);
    WORK_EVENT(init_resource,create);
    WORK_EVENT(destroy_resource,destroy);
    WORK_EVENT(begin_query,query<QueryStart>);
    WORK_EVENT(end_query,query<QueryEnd>);
    WORK_EVENT(get_query_heap_results,queryRead);
    WORK_EVENT(copy_query_heap_results,queryCopy);
    WORK_EVENT(dispatch,dispatch);
    WORK_EVENT(draw_or_dispatch_indirect,indirect);
    WORK_EVENT(clear_unordered_access_view_uint,uav<u32>);
    WORK_EVENT(clear_unordered_access_view_float,uav<float>);
    WORK_EVENT(generate_mipmaps,mips);
    WORK_EVENT(execute_secondary_command_list,secondary);
    WORK_EVENT(present,present);
#undef WORK_EVENT
}
} // namespace sfc_work

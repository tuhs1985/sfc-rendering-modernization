#pragma once
// One producer, one diagnostic collector. Only complete display prefixes
// are published. An optional final retirement tail is read after process exit.
namespace sfc_work {
using sfc_layers::u32;
using sfc_layers::u64;
constexpr u32 Limit=1u<<18,Maximum=1u<<23;
enum Op:u32 {
    Draw=1,Indexed,Clear,ZClear,Copy,Resolve,Map,Unmap,BufferMap,BufferUnmap,
    Region,BufferCopy,Upload,BufferUpload,Create,Destroy,QueryStart,QueryEnd,
    QueryRead,QueryCopy,Dispatch,Indirect,Uav,Mips,Secondary,Present,PsSlots,Viewport,Range
};
struct Event {
    u64 tick;
    u32 frame,op,a,b,c,d,e,f,g,flags;
};
struct Page {
    u32 magic,version,size;
    volatile LONG consumed;
    u32 token[4];
    volatile LONG pid,thread,written,lost,other,total;
    u64 hz;
    Event entries[Limit];
};
static_assert(sizeof(Event)==48 && offsetof(Page,entries)==64 && Present==26);
inline std::atomic<Page*> output{};
inline u32 index=0,ordinal=1,serial=0,released=0;

inline void open(){
    constexpr wchar_t prefix[]=L"Local\\SFCLayer_";
    constexpr wchar_t out[]=L"Local\\SFCWorkA_";
    static_assert(sizeof(prefix)==sizeof(out));
    constexpr size_t n=_countof(prefix)-1;
    wchar_t name[64]{};
    if(GetEnvironmentVariableW(L"SFC_PAIR_LAYER_BUS",name,_countof(name))!=n+32||
       std::wcsncmp(name,prefix,n))return;
    u32 token[4]{};
    for(u32 i=0;i<32;++i){
        const wchar_t x=name[i+n];
        if(!(x>=L'0'&&x<=L'9')&&!(x>=L'a'&&x<=L'f'))return;
        token[i/8]=(token[i/8]<<4)|u32(x<L'a'?x-L'0':x-L'a'+10);
    }
    std::memcpy(name,out,n*sizeof(wchar_t));
    HANDLE m=OpenFileMappingW(FILE_MAP_READ|FILE_MAP_WRITE,FALSE,name);
    if(!m)return;
    auto* p=static_cast<Page*>(MapViewOfFile(m,FILE_MAP_READ|FILE_MAP_WRITE,0,0,sizeof(Page)));
    CloseHandle(m);
    if(!p)return;
    LARGE_INTEGER hz{};
    if(p->magic!=0x31424c53||p->version!=68||p->size!=sizeof(Page)||p->consumed||
       std::memcmp(token,p->token,sizeof(token))||p->written||p->lost||p->other||p->total||
       !QueryPerformanceFrequency(&hz)||InterlockedCompareExchange(&p->pid,LONG(GetCurrentProcessId()),0)){
        UnmapViewOfFile(p);return;
    }
    p->thread=LONG(GetCurrentThreadId());
    p->hz=hz.QuadPart;
    output.store(p);
}
// Only the x64 diagnostic reader can release a prefix. Read its watermark
// once per wrap, never wait. A slow reader invalidates the recording.
inline bool space(Page* p){
    if(index<Maximum){
        if(index-released<Limit)return true;
        const u32 ack=u32(InterlockedCompareExchange(&p->consumed,0,0));
        if(ack>released&&ack<=u32(p->written)&&ack<=index){
            released=ack;
            if(index-released<Limit)return true;
        }
    }
    InterlockedIncrement(&p->lost);
    return false;
}
inline Page* current(){
    auto* p=output.load();
    if(!p)return nullptr;
    if(DWORD(p->thread)!=GetCurrentThreadId()){InterlockedIncrement(&p->other);return nullptr;}
    if(!space(p))return nullptr;
    return p;
}
inline void note(Page* p,Op op,u32 a=0,u32 b=0,u32 c=0,u32 d=0,u32 e=0,u32 f=0,u32 g=0,u32 flags=0){
    if(!space(p))return;
    p->entries[(index++)%Limit]={sfc_layers::now(),ordinal,op,a,b,c,d,e,f,g,flags};
    // Keep the tail too. Review the final display and shutdown separately.
    p->total=LONG(index);
}
inline void publish(Page* p,u32 target){
    note(p,Present,target);
    ++ordinal;
    InterlockedExchange(&p->written,LONG(index));
}
} // namespace sfc_work

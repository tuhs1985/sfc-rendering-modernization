#pragma once
// Private OP diagnostic. The x86 writer holds the header and one 5 MiB block.
// Its last 40 bytes fit in the header even during process detach. No file I/O,
// mapping, waits or service calls are needed to close an orderly session.
#include <windows.h>
#include "native_storage.h"
#include "source_delta.h"

namespace sfc_contact {
using sfc_source::U;
using sfc_source::Event;
constexpr U Version=73,WorldVersion=74,EffectsVersion=75,Capacity=1u<<23,Block=1u<<17,Offset=65536;
constexpr U Extent=Offset+Capacity*sizeof(Event);
struct Header {
    U magic,version,size,reserved,token[4];
    volatile LONG pid,thread,count,lost,other,closed;
    std::uint64_t hz;
    Event tail;
    U events,prelude,unmatched,depth,discarded;
};
static_assert(sizeof(Header)==128);
class Channel {
    Header* page=nullptr;
    HANDLE file=nullptr;
    sfc_observe::Stream<Event,Offset,Capacity,Block> blocks;
    sfc_source::Compact<Channel> stream;
    bool sealing=false,extra=false,extended=false;
public:
    Channel():stream(*this){}
    Channel(const Channel&)=delete;
    Channel& operator=(const Channel&)=delete;
    ~Channel(){
        blocks.release();
        if(page)UnmapViewOfFile(page);
        if(file)CloseHandle(file);
    }
    bool world()const{return extra;}
    bool effects()const{return extended;}
    bool open(){
        constexpr wchar_t prefix[]=L"Local\\SFCContact_";
        constexpr size_t n=_countof(prefix)-1;
        wchar_t name[64]{};
        if(page||file||GetEnvironmentVariableW(L"SFC_CONTACT_OBS",name,_countof(name))!=n+32||
           wcsncmp(name,prefix,n))return false;
        U ids[4]{};
        for(size_t i=0;i<32;++i){
            const auto x=name[n+i];
            if(!(x>=L'0'&&x<=L'9')&&!(x>=L'a'&&x<=L'f'))return false;
            ids[i/8]=(ids[i/8]<<4)|U(x<L'a'?x-L'0':x-L'a'+10);
        }
        file=OpenFileMappingW(FILE_MAP_READ|FILE_MAP_WRITE,FALSE,name);
        if(!file)return false;
        auto* h=static_cast<Header*>(MapViewOfFile(file,FILE_MAP_READ|FILE_MAP_WRITE,0,0,sizeof(Header)));
        LARGE_INTEGER hz{};
        if(!h||h->magic!=0x31424c53||(h->version!=Version&&h->version!=WorldVersion&&h->version!=EffectsVersion)||h->size!=Extent||h->reserved||
           std::memcmp(h->token,ids,sizeof(ids))||h->thread||h->count||h->lost||h->other||
           h->closed||h->hz||h->events||h->prelude||h->unmatched||h->depth||h->discarded||
           !QueryPerformanceFrequency(&hz)||InterlockedCompareExchange(&h->pid,LONG(GetCurrentProcessId()),0)){
            if(h)UnmapViewOfFile(h);
            return false;
        }
        // Capture modes are immutable once this session claims the header.
        extended=h->version==EffectsVersion;
        extra=extended||h->version==WorldVersion;
        page=h;page->hz=std::uint64_t(hz.QuadPart);
        return true;
    }
    bool accept(bool anchor=false){
        if(!page||page->lost||page->closed)return false;
        LONG tid=LONG(GetCurrentThreadId());
        if(!page->thread){
            if(!anchor){InterlockedIncrement(reinterpret_cast<volatile LONG*>(&page->prelude));return false;}
            InterlockedCompareExchange(&page->thread,tid,0);
        }
        if(tid!=page->thread){InterlockedIncrement(&page->other);return false;}
        return true;
    }
    bool put(const Event& e){
        if(page->lost||page->closed||page->count>=LONG(Capacity))return false;
        if(sealing){page->tail=e;return true;}
        blocks.put(file,page->count,page->lost,e);
        return !page->lost;
    }
    bool finish(){return sealing&&!page->lost&&InterlockedExchange(&page->closed,1)==0;}
    void emit(const Event& e){
        if(!page||page->lost||sealing)return;
        if(!stream.put(e)){InterlockedExchange(&page->lost,1);return;}
        ++page->events;
    }
    void seal(U depth,U unmatched,U discarded){
        if(!page||sealing)return;
        sealing=true;
        page->depth=depth;page->unmatched=unmatched;page->discarded=discarded;
        if(!stream.finish())InterlockedExchange(&page->lost,1);
    }
};
}

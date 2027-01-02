#pragma once
#include "paired_frame.h"
#include <atomic>
#include <cwchar>
#include <windows.h>

namespace sfc_pair {
static_assert(std::atomic_ref<int32_t>::is_always_lock_free);
inline std::atomic_ref<int32_t> word(volatile int32_t& v){
    return std::atomic_ref<int32_t>(const_cast<int32_t&>(v));
}
inline uint64_t ticks(){LARGE_INTEGER t{};QueryPerformanceCounter(&t);return uint64_t(t.QuadPart);}
inline uint64_t frequency(){LARGE_INTEGER f{};QueryPerformanceFrequency(&f);return uint64_t(f.QuadPart);}
inline uint64_t adapter(LUID v){return v.LowPart | (uint64_t(uint32_t(v.HighPart))<<32);}
struct Link {
    HANDLE mapping{},other{};
    Page* page{};
    TimedPage* timed{};
    DetailedPage* extended{};
    DeliveryPage* delivery{};
    DeliverySample* detail(uint64_t id) const {
        return delivery&&id&&id<=Limit ? &delivery->rows[id-1] : nullptr;
    }
    DeliveryAction* releaseEvent(bool host) const {
        if(!delivery)return nullptr;
        auto& h=delivery->header;
        uint32_t i=uint32_t(word(host?h.routeCount:h.nativeCount).fetch_add(1));
        if(i>=ActionLimit)return nullptr;
        auto& a=host?delivery->route[i]:delivery->native[i];
        a.start=ticks();
        a.prior=uint32_t(word(page->control.nativeEvents).load());
        a.shown=uint32_t(word(page->control.latestShown).load());
        return &a;
    }
    Sample* row(uint64_t id) const {
        return timed&&id&&id<=Limit ? &timed->rows[id-1] : nullptr;
    }
    Peer peer{};
    Generation generation{1,1,1};
    uint32_t flags{};
    Link()=default;
    Link(const Link&)=delete;
    Link& operator=(const Link&)=delete;
    ~Link(){
        if(extended)UnmapViewOfFile(extended);
        if(timed)UnmapViewOfFile(timed);
        if(page)UnmapViewOfFile(page);
        if(mapping)CloseHandle(mapping);
        if(other)CloseHandle(other);
    }
    bool mapSession(){
        wchar_t name[80]{};
        constexpr wchar_t prefix[]=L"Local\\SFCPair_";
        constexpr size_t n=sizeof(prefix)/sizeof(*prefix)-1;
        if(GetEnvironmentVariableW(L"SFC_PAIR_LINK",name,80)!=n+32 || wcsncmp(name,prefix,n))return false;
        for(size_t i=0;i<32;++i){
            wchar_t ch=name[n+i];
            if(!((ch>=L'0'&&ch<=L'9')||(ch>=L'a'&&ch<=L'f')))return false;
            peer.session[i/16]=(peer.session[i/16]<<4)|uint64_t(ch<=L'9'?ch-L'0':ch-L'a'+10);
        }
        mapping=OpenFileMappingW(FILE_MAP_WRITE|FILE_MAP_READ,FALSE,name);
        if(!mapping)return false;
        page=static_cast<Page*>(MapViewOfFile(mapping,FILE_MAP_WRITE|FILE_MAP_READ,0,0,sizeof(Page)));
        return page!=nullptr;
    }
    bool open(bool producer){return mapSession()&&bind(producer);}
    bool bind(bool producer){
        if(!page)return false;
        if(other)return true;
        Control& ctl=page->control;
        if(word(ctl.phase).load()!=1)return false;
        const uint32_t mode=ctl.flags&~uint32_t(Delivery);
        if(ctl.magic!=Magic||ctl.version!=Version||ctl.bytes!=sizeof(Page)||!ctl.producer||!ctl.consumer||
           ctl.producer==ctl.consumer||ctl.frequency!=frequency()||ctl.session[0]!=peer.session[0]||
           ctl.session[1]!=peer.session[1]||GetCurrentProcessId()!=(producer?ctl.producer:ctl.consumer)||
           !(mode==Proof||mode==PresentGame||mode==(PresentGame|Trace)||mode==StartupFlags||
             (producer&&mode==(ObserveGame|Trace))))return false;
        peer.producer=ctl.producer;peer.consumer=ctl.consumer;flags=mode;
        if((ctl.flags&Delivery)&&!delivery){
            if(!(mode&Trace)||extended)return fail(BadSession);
            extended=static_cast<DetailedPage*>(MapViewOfFile(mapping,FILE_MAP_WRITE|FILE_MAP_READ,0,0,sizeof(DetailedPage)));
            if(!extended)return fail(BadSession);
            auto& h=extended->delivery.header;
            if(h.magic!=DeliveryMagic||h.version!=1||h.limit!=Limit||h.actions!=ActionLimit||
               h.hz!=ctl.frequency||h.session[0]!=peer.session[0]||h.session[1]!=peer.session[1]||
               h.fixture>1||h.reserved)return fail(BadSession);
            delivery=&extended->delivery;
        }
        if((flags&Trace)&&!timed){
            timed=static_cast<TimedPage*>(MapViewOfFile(mapping,FILE_MAP_WRITE|FILE_MAP_READ,0,0,sizeof(TimedPage)));
            if(!timed)return fail(BadSession);
        }
        other=OpenProcess(SYNCHRONIZE|(producer?0:PROCESS_DUP_HANDLE),FALSE,producer?peer.consumer:peer.producer);
        return other!=nullptr;
    }
    bool alive() const {return other && WaitForSingleObject(other,0)==WAIT_TIMEOUT;}
    bool stopping() const {return !page || word(page->control.stop).load() || word(page->control.error).load();}
    bool fail(int32_t error,HRESULT hr=S_OK){
        if(page){
            int32_t ok=0;
            if(word(page->control.error).compare_exchange_strong(ok,error))word(page->control.lastHr).store(hr);
        }
        return false;
    }
};
}

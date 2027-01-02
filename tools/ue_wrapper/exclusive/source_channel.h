#pragma once
// Same-user, single-writer evidence channel for the isolated source controls.
// The observer never waits for the reader. Only the x64 reader keeps the whole
// mapping. Once a row is missed the session cannot be admitted.
#include "native_storage.h"
#include "source_ranges.h"
#include <cstdint>
#include <cwchar>
#include <cstring>
namespace sfc_source {
#ifdef SFC_SOURCE_COMPACT
constexpr U Version=71;
#else
constexpr U Version=70;
#endif
constexpr U Capacity=1u<<23,Block=1u<<17,Offset=65536;
constexpr U Extent=Offset+sizeof(Event)*Capacity;
struct Header {
    U magic,version,size,reserved,token[4];
    volatile LONG pid,thread,count,lost,wrong,closed;
    std::uint64_t hz;
};
static_assert(sizeof(Header)==64);
class Sink {
    Header* page=nullptr;
    HANDLE file=nullptr;
    sfc_observe::Stream<Event,Offset,Capacity,Block> rows;
public:
    Sink()=default;
    Sink(const Sink&)=delete;
    Sink& operator=(const Sink&)=delete;
    ~Sink(){release();}
    void release(){
        rows.release();
        if(page)UnmapViewOfFile(page);
        if(file)CloseHandle(file);
        page=nullptr;file=nullptr;
    }
    bool open(const U (&ids)[4]){
        if(file||page)return false;
        wchar_t name[64]{};
        if(swprintf_s(name,L"Local\\SFCSource_%08x%08x%08x%08x",ids[0],ids[1],ids[2],ids[3])<=0)return false;
        file=OpenFileMappingW(FILE_MAP_READ|FILE_MAP_WRITE,FALSE,name);
        if(!file)return false;
        page=static_cast<Header*>(MapViewOfFile(file,FILE_MAP_READ|FILE_MAP_WRITE,0,0,sizeof(Header)));
        LARGE_INTEGER hz{};
        if(!page||page->magic!=0x31424c53||page->version!=Version||page->size!=Extent||
           page->reserved||std::memcmp(page->token,ids,sizeof(ids))||page->closed||page->thread||
           page->count||page->lost||page->wrong||page->hz||!QueryPerformanceFrequency(&hz)||
           InterlockedCompareExchange(&page->pid,LONG(GetCurrentProcessId()),0)){
            release();return false;
        }
        page->hz=std::uint64_t(hz.QuadPart);
        page->thread=LONG(GetCurrentThreadId());
        return true;
    }
    bool current(){
        if(!page)return false;
        if(page->thread!=LONG(GetCurrentThreadId())||page->closed){
            InterlockedIncrement(&page->wrong);return false;
        }
        return !page->lost&&!page->wrong;
    }
    bool put(const Event& e){
        if(!current())return false;
        rows.put(file,page->count,page->lost,e);
        return !page->lost;
    }
    bool finish(){
        if(!current()||!page->count)return false;
        rows.release();
        return !InterlockedExchange(&page->closed,1);
    }
};
} // namespace sfc_source

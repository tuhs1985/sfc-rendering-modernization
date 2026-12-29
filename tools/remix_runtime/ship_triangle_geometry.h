#pragma once
// Receiver-private UE edge data. One writer on each side of an entry's
// Empty -> Requested -> Ready/Rejected handoff. Draws never wait for uploads.
#include <windows.h>
#include <d3d11.h>
#include <wrl/client.h>
#include <atomic>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <vector>
#include "../scene_bridge/scene_capacity.h"

namespace ship_triangle {
using Microsoft::WRL::ComPtr;
struct Header {
    uint32_t magic,version,bytes,ready,session[4],pid,vertices,indices,crc;
    BYTE content[32];
};
static_assert(sizeof(Header)==80);
struct Geometry {
    ComPtr<ID3D11Buffer> vertices,indices;
    UINT count=0;
};
inline uint32_t checksum(const void* data,size_t size){
    static const auto table=[]{
        std::array<uint32_t,256> values{};
        for(unsigned i=0;i<256;++i){
            unsigned x=i;
            for(unsigned bit=0;bit<8;++bit)x=(x>>1)^((x&1)?0xedb88320u:0);
            values[i]=x;
        }
        return values;
    }();
    auto* bytes=static_cast<const BYTE*>(data);
    uint32_t crc=~0u;
    for(size_t i=0;i<size;++i)crc=(crc>>8)^table[(crc^bytes[i])&255];
    return ~crc;
}

class Cache {
    enum State {Empty,Requested,Ready,Rejected};
    struct Entry {
        std::atomic<State> state{Empty};
        BYTE content[32]{};
        ULONGLONG next=0;
        Geometry gpu;
    };
    struct ReadMap {
        HANDLE handle=nullptr;
        const void* data=nullptr;
        bool map(size_t size){
            if(data)UnmapViewOfFile(data);
            data=MapViewOfFile(handle,FILE_MAP_READ,0,0,size);
            return data!=nullptr;
        }
        ~ReadMap(){if(data)UnmapViewOfFile(data);if(handle)CloseHandle(handle);}
    };
    std::unique_ptr<Entry[]> entries{new Entry[scene_capacity::Assets]};
    std::atomic<unsigned> pending{0},created{0};
    unsigned cursor=0;
    uint32_t session[4]{};
    DWORD pid;
    ComPtr<ID3D11Device> device;

    State load(Entry& e){
        // Shared content still has a distinct owner/revision binding in the sealed manifest.
        for(unsigned i=0;i<scene_capacity::Assets;++i){
            auto& other=entries[i];
            if(other.state.load(std::memory_order_acquire)==Ready&&!memcmp(e.content,other.content,32)){
                e.gpu=other.gpu;
                return Ready;
            }
        }
        wchar_t digest[65]{},name[144]{};
        constexpr wchar_t hex[]=L"0123456789abcdef";
        for(unsigned i=0;i<32;++i){digest[2*i]=hex[e.content[i]>>4];digest[2*i+1]=hex[e.content[i]&15];}
        swprintf_s(name,L"Local\\SFCUETri_%08x_%ls_%08x%08x%08x%08x",unsigned(pid),digest,
                   session[0],session[1],session[2],session[3]);
        ReadMap view;
        view.handle=OpenFileMappingW(FILE_MAP_READ,FALSE,name);
        if(!view.handle)return GetLastError()==ERROR_FILE_NOT_FOUND?Requested:Rejected;
        if(!view.map(sizeof(Header)))return Rejected;
        if(static_cast<const volatile Header*>(view.data)->ready!=1)return Requested;
        std::atomic_thread_fence(std::memory_order_acquire);
        Header h{};memcpy(&h,view.data,sizeof(h));
        if(h.magic!=0x31424c53||h.version!=1||h.ready!=1||h.pid!=pid||memcmp(h.session,session,16)||
           memcmp(h.content,e.content,32)||!h.vertices||!h.indices||h.indices%3||
           h.bytes>sizeof(h)+128*1024*1024||sizeof(h)+12ull*h.vertices+4ull*h.indices!=h.bytes||
           !view.map(h.bytes))return Rejected;
        // Copy first, then verify exactly the bytes that D3D will upload.
        const UINT vb=h.vertices*12,ib=h.indices*4;
        std::vector<BYTE> payload(vb+ib);
        memcpy(payload.data(),static_cast<const BYTE*>(view.data)+sizeof(h),payload.size());
        if(memcmp(view.data,&h,sizeof(h))||checksum(payload.data(),payload.size())!=h.crc)return Rejected;
        for(size_t off=0;off<vb;off+=4){
            float v;memcpy(&v,payload.data()+off,4);
            if(!std::isfinite(v))return Rejected;
        }
        for(size_t off=vb;off<payload.size();off+=4){
            UINT i;memcpy(&i,payload.data()+off,4);
            if(i>=h.vertices)return Rejected;
        }
        auto create=[&](UINT bind,UINT bytes,const void* data,ID3D11Buffer** out){
            D3D11_BUFFER_DESC desc{};desc.ByteWidth=bytes;desc.Usage=D3D11_USAGE_IMMUTABLE;desc.BindFlags=bind;
            D3D11_SUBRESOURCE_DATA src{data,0,0};return SUCCEEDED(device->CreateBuffer(&desc,&src,out));
        };
        Geometry g{};
        if(!create(D3D11_BIND_VERTEX_BUFFER,vb,payload.data(),&g.vertices)||
           !create(D3D11_BIND_INDEX_BUFFER,ib,payload.data()+vb,&g.indices))return Rejected;
        g.count=h.indices;e.gpu=std::move(g);++created;
        return Ready;
    }
public:
    Cache(ID3D11Device* d,const uint32_t* identity,DWORD sourcePid):pid(sourcePid),device(d){memcpy(session,identity,16);}
    unsigned uploads()const{return created.load();}
    // Only the render thread posts requests. Catalogue IDs are immutable for this session.
    const Geometry* find(DWORD asset,const BYTE* content){
        if(!asset||asset>scene_capacity::Assets)return nullptr;
        auto& e=entries[asset-1];
        auto state=e.state.load(std::memory_order_acquire);
        if(state==Empty){
            memcpy(e.content,content,32);
            e.state.store(Requested,std::memory_order_release);
            ++pending;
        }else if(state==Ready&&!memcmp(content,e.content,32))return &e.gpu;
        return nullptr;
    }
    // Receiver import worker only. Never touch the immediate context here.
    void poll() noexcept {
        if(!pending.load())return;
        const auto now=GetTickCount64();
        for(unsigned i=0;i<scene_capacity::Assets;++i){
            auto& e=entries[cursor++%scene_capacity::Assets];
            if(e.state.load(std::memory_order_acquire)!=Requested||e.next>now)continue;
            State result=Rejected;
            try{result=load(e);}catch(...){/* Optional upload failure leaves ordinary insertion available. */}
            if(result==Requested)e.next=now+20;
            else{e.state.store(result,std::memory_order_release);--pending;}
            break;
        }
    }
};
} // namespace ship_triangle

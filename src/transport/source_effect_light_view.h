#pragma once
// Read-only view of the existing native effect-light bank. Source values and
// opaque words are preserved; unit conversion and renderer policy live outside.
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace sfc_source_lights {
constexpr size_t Offset=15*1024*1024+384*1024,Bytes=16960,CellBytes=4224;
constexpr uint32_t Magic=0x31464c53,Frames=4;
struct Frame {
    uint32_t frame,manager,thread,gate;
    uint64_t captured;
    uint32_t records[64][16];
    uint8_t enables[64];
};
struct Light {uint32_t slot,type;float position[3],rgb[3],range;};
enum class Status {Ready,Missing,Stopped,Invalid};
static_assert(sizeof(Frame)==4184&&offsetof(Frame,records)==24&&offsetof(Frame,enables)==4120);

namespace detail {
inline uint32_t load(const uint8_t* at){
    const auto value=*reinterpret_cast<const volatile uint32_t*>(at);
    std::atomic_thread_fence(std::memory_order_acquire);return value;
}
inline Status header(const uint8_t* at,const std::array<uint32_t,4>& session,uint32_t pid){
    uint32_t words[8]{};std::memcpy(words,at,sizeof(words));
    if(!words[0])return Status::Missing;
    if(words[0]!=Magic||words[1]!=1||words[2]!=Bytes||words[7]!=pid||
       std::memcmp(words+3,session.data(),16))return Status::Invalid;
    return load(at+32)?Status::Stopped:Status::Ready;
}
}

inline Status snapshot(const void* base,size_t mappingBytes,const std::array<uint32_t,4>& session,
                       uint32_t pid,uint32_t frame,Frame& out){
    out={};
    if(!base)return Status::Missing;
    if(mappingBytes<Offset+Bytes||!pid||!frame||reinterpret_cast<uintptr_t>(base)%alignof(uint64_t))return Status::Invalid;
    const auto* bank=static_cast<const uint8_t*>(base)+Offset;
    auto state=detail::header(bank,session,pid);if(state!=Status::Ready)return state;
    const auto* cell=bank+64+(frame%Frames)*CellBytes;
    const auto before=detail::load(cell);if(!before||(before&1))return Status::Missing;
    uint64_t captured=0;Frame value{};
    std::memcpy(&captured,cell+8,sizeof(captured));std::memcpy(&value,cell+16,sizeof(value));
    std::atomic_thread_fence(std::memory_order_acquire);
    if(detail::load(cell)!=before)return Status::Missing;
    state=detail::header(bank,session,pid);if(state!=Status::Ready)return state;
    if(value.frame!=frame)return Status::Missing;
    if(!captured||captured!=value.captured)return Status::Invalid;
    out=value;return Status::Ready;
}

// 1: active, 0: off/outside transient slots/unsupported, -1: bad used fields.
// Native activation ends at the first disabled slot, including slots 0 and 1.
inline int light(const Frame& frame,unsigned slot,Light& out){
    out={};
    if(slot<2||slot>=64||!frame.gate)return 0;
    for(unsigned i=0;i<=slot;++i)if(!frame.enables[i])return 0;
    const auto& words=frame.records[slot];if(words[0]!=1&&words[0]!=5)return 0;
    Light value{};value.slot=slot;value.type=words[0];
    std::memcpy(value.position,words+4,12);std::memcpy(value.rgb,words+7,12);std::memcpy(&value.range,words+10,4);
    if(!std::isfinite(value.range)||value.range<=0)return -1;
    for(unsigned i=0;i<3;++i)if(!std::isfinite(value.position[i])||!std::isfinite(value.rgb[i])||value.rgb[i]<0)return -1;
    out=value;return 1;
}
}

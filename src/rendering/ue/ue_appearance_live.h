#pragma once
#include <cstdint>
#include <cstring>
namespace sfc_appearance_live {
constexpr uint32_t Magic=0x31414c55,Version=1,Limit=65536,Payload=32;
constexpr uint32_t Header=256,SlotBytes=Limit+Payload,Bytes=Header+2*SlotBytes;
inline uint32_t word(const void* p){uint32_t v;std::memcpy(&v,p,4);return v;}
inline uint32_t hash(const void* data,uint32_t bytes){
    auto* p=static_cast<const unsigned char*>(data);uint32_t h=2166136261u;
    for(uint32_t i=0;i<bytes;++i)h=(h^p[i])*16777619u;return h;
}
inline bool valid_slot(const unsigned char* p,uint32_t revision){
    const uint32_t n=word(p+4);
    return revision&&revision<0x40000000u&&word(p)==revision*2&&n&&n<=Limit&&word(p+8)==hash(p+Payload,n);
}
}

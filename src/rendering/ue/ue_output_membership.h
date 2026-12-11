#pragma once
// UE-private rendered subset. Indices refer to one immutable source frame.
#include "../../transport/source_scene_view.h"
namespace sfc_ue_export {
constexpr uint32_t Cohort=8;
using Membership=std::array<uint64_t,(sfc_source_view::Owners+63)/64>;
struct OwnerTable {uint32_t count=0;std::array<uint32_t,sfc_source_view::Owners> ids{};};
inline bool member(const Membership& bits,uint32_t index){
    return index<sfc_source_view::Owners&&(bits[index/64]&(uint64_t(1)<<(index%64)))!=0;
}
inline bool include(Membership& bits,uint32_t index){
    if(index>=sfc_source_view::Owners||member(bits,index))return false;
    bits[index/64]|=uint64_t(1)<<(index%64);return true;
}
inline bool any_members(const Membership& bits){for(auto word:bits)if(word)return true;return false;}
inline bool membership_valid(const Membership& bits,uint32_t count){
    if(!count||count>sfc_source_view::Owners)return false;
    const uint32_t full=count/64,tail=count%64;
    for(uint32_t word=0;word<bits.size();++word){
        const uint64_t allowed=word<full?UINT64_MAX:(word==full&&tail?(uint64_t(1)<<tail)-1:0);
        if(bits[word]&~allowed)return false;
    }
    return any_members(bits);
}
}

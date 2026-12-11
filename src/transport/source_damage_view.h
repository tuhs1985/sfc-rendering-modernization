#pragma once
// Read-only interpretation of the existing five source damage words.
// No backend conversion, allocation, temporal smoothing or wire changes.
#include <cmath>
#include <cstdint>
#include <cstring>

namespace sfc_source_damage {
struct State {uint32_t owner,revision,scalar,family,qualified;};
static_assert(sizeof(State)==5*sizeof(uint32_t));

inline bool interpret(const State& state,uint32_t owner,uint32_t revision,int& severity){
    if(!owner||!revision||state.owner!=owner||state.revision!=revision||
       state.qualified!=1||state.family>=3)return false;
    float scalar=0;
    std::memcpy(&scalar,&state.scalar,sizeof(scalar));
    if(!std::isfinite(scalar))return false;
    // Pinned native arithmetic: negative finite state means no damage. Repair
    // follows this exact snapshot in either direction; no monotonic history.
    severity=scalar<.125f?-1:scalar>=.625f?2:static_cast<int>(double(scalar)*4.+.5)-1;
    return true;
}
}

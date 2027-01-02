#pragma once
// Private v62+ draw format. No game pointers,
// pixels, buffers or asset data are exported. Producer and post-exit reader only.
#include <array>
#include <windows.h>
#include <cstdint>
#include <cstring>
#include <cstddef>

namespace sfc_observe {
constexpr DWORD DetailLimit=2097152;
enum PrimaryFlags:DWORD { TornPose=1, CaptureSlotUsed=2, CaptureFailed=4 };
enum DetailKind:DWORD { Main=1, Second=2, Alternate=3, Unknown=4, Roster=5, Seal=6 };
enum Trouble:DWORD {
    InvalidShip=1, UnknownModel=2, IncompleteModel=4, Detached=8,
    WrongManager=16, IncompleteBatch=32, BadBatch=64, RejectedVisual=128
};
enum UnknownReason:DWORD {
    NoAlternate=1, AlternateManager=2, AlternateCount=3, AlternateList=4,
    AlternateMode=5, AlternateCaller=6, RejectedScope=7
};
using Pose=std::array<DWORD,17>;
struct Detail {
    DWORD scene,frame,kind,owner,revision,ordinal,outcome,flags;
    std::uint64_t tick,sequence,checksum;
    Pose pose;
    DWORD spare;
};
static_assert(sizeof(Detail)==128 && offsetof(Detail,pose)==56);
inline void canonical(Pose& p) {
    // Only the affine byte of the native flag word is relevant. The unused
    // fourth row can contain old scratch data on an affine matrix.
    p[16]&=0xff00;
    if(p[16]==0x100) {p[12]=p[13]=p[14]=0;p[15]=0x3f800000;}
}
struct Scope {
    DWORD owner=0,alternateCount=0,alternateList=0,issues=0;
    bool submitted=false;
    void boundary() {
        if((owner && !submitted) || alternateCount) issues|=IncompleteModel;
        owner=alternateCount=alternateList=0;
        submitted=false;
    }
};
}

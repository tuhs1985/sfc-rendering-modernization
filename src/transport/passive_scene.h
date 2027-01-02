#pragma once
// Optional offline observation wire. No Windows or UE types. SXS1 is never
// overlaid on the production owner channel and never drives presentation.
#include "source_scene_view.h"
#include <type_traits>

namespace sfc_passive {
using Word=std::uint32_t;
using Tick=std::uint64_t;
constexpr Word Magic=0x31535853u, Version=1u;
constexpr Word Capacity=scene_capacity::Owners;
constexpr Word CameraAndVisibleSet=1;
enum Origin:Word { Measured=1, Inferred=2, Synthetic=3 };
enum Kind:Word { Intact=1, Fragment=2 };
enum Flags:Word { Sealed=1, CameraInstalled=2, VisibilityComplete=4, Paused=8 };
enum MissingFamily:Word { Environment=1, Transients=2, Operations=4, SimulationTime=8, PauseState=16, Damage=32 };
constexpr Word AlwaysMissing=Environment|Transients|Operations;
constexpr Word AllMissing=AlwaysMissing|SimulationTime|PauseState|Damage;
enum Fault:Word { MixedFrame=1, UnknownVisibility=2, Overflow=4, UnstableCamera=8, DuplicateOwner=16 };
using Camera=std::array<Word,40>;
struct Key {
    std::array<Word,4> session;
    Word pid,mission,device,frame;
    Tick sequence,frequency,start,firstOffer,offered;
};
struct Owner {
    Word id,generation,asset,revision,kind,damage;
    std::array<Word,17> matrix;
    Word reserved;
};
struct Frame {
    Word magic,version,bytes,capabilities;
    Key key;
    Tick closed,deadline,simulation;
    Word origin,flags,missing,faults,width,height,count,reserved;
    Camera camera;
    std::array<Owner,Capacity> owners;
    Tick checksum;
};
static_assert(sizeof(Key)==72 && sizeof(Owner)==96 && sizeof(Camera)==160);
static_assert(std::is_trivially_copyable_v<Frame> && std::is_standard_layout_v<Frame>);
static_assert(offsetof(Frame,camera)==144 && offsetof(Frame,owners)==304);
static_assert(sizeof(Frame)==312+96*Capacity && Capacity==256);
inline Tick checksum(const Frame& f) {
    return sfc_source_view::hash(&f,offsetof(Frame,checksum));
}
// The supervisor supplies the original mission's first eligible offer.
// Do not arm at the first observation, empty view, resize or device change.
inline Tick deadline(const Key& k) {
    if (!k.frequency || k.frequency>10000000000ull || !k.start ||
        k.offered<k.start || k.firstOffer>k.offered) return 0;
    const bool startup=k.firstOffer && k.offered-k.firstOffer<k.frequency;
    // Match native_gate::deadline's ceiling in source ticks.
    const Tick limit=startup?(k.frequency+19)/20:(k.frequency+29)/30;
    return k.start>UINT64_MAX-limit ? 0 : k.start+limit;
}
}

#pragma once
// Private finished-image direction. No insertion, game pointers or CPU pixels.
#include "ue_output_contract.h"
#include <cstddef>
#include <cstdint>
#include <type_traits>

namespace sfc_pair {
constexpr uint32_t Magic=0x31504653, Version=1, RGBA8=28, BGRA8=87, DisplaySDR=1;
enum Phase : int32_t { Free, Writing, Published, Reading, Releasing };
enum Options : uint32_t { Proof=1, Trace=2, PresentGame=4, ObserveGame=8, UEFirst=16, Delivery=32 };
constexpr uint32_t StartupFlags=PresentGame|Trace|UEFirst;
// Diagnostic-only switchRequest transitions, disjoint from staged handoff
// (1,2) and the initial return of a vacant foreground (3). No ABI change.
enum BriefFocusPhase : int32_t { FocusOffered=4, FocusAccepted=5, FocusReturning=6,
    FocusBack=7, FocusTimeout=-4, FocusDenied=-5, FocusInterrupted=-6 };
inline bool focusPending(int32_t phase){
    return phase>=FocusOffered&&phase<=FocusReturning;
}
inline bool focusWindow(int32_t phase,bool host,bool child,bool vacant,uint64_t elapsed,uint64_t hz){
    return focusPending(phase)&&elapsed<hz&&(host||child||vacant);
}
// Only the opt-in UE-first presenter uses this clock. A selection near the
// last image is a hint, never a mission boundary or a new ship deadline.
enum GapStep { GapPanel, GapFirst, GapResume, GapExpired };
struct TransitionWatch {
    uint64_t anchor{},first{};
    bool begin(uint64_t last,uint64_t selection,uint64_t now,uint64_t hz){
        if(anchor||!hz||!selection||selection>last||last-selection>4*hz||
           now<last||now-last<2*hz||now-last>=12*hz)return false;
        anchor=last;
        return true;
    }
    GapStep step(uint64_t now,uint64_t hz,bool fresh){
        if(!anchor||!hz||now<anchor||now-anchor>=12*hz||
           (first&&(now<first||now-first>=2*hz)))return GapExpired;
        if(!fresh)return first?GapFirst:GapPanel;
        if(!first){first=now;return GapFirst;}
        first=anchor=0;
        return GapResume;
    }
};
enum Failure : int32_t { Healthy, BadSession, BadSource, BadDevice, BadDescriptor,
    BadImport, LostFence, BadBackbuffer, Stalled, PeerGone, ResizeNeeded, BadClock };
struct Peer {
    uint64_t session[2]{};
    uint32_t producer{},consumer{};
    uint64_t luid{};
};
struct Generation { uint64_t device{},target{},mission{}; };
struct Rect { uint32_t x{},y{},width{},height{}; };
struct alignas(8) Frame {
    uint32_t magic=Magic,version=Version,bytes=sizeof(Frame),flags{};
    Peer peer{};
    Generation generation{};
    uint32_t width{},height{},format=RGBA8,transfer=DisplaySDR;
    Rect viewport{};
    uint32_t slot{},reserved{};
    uint64_t source{},sequence{},view{},epoch{};
    uint64_t image{},readyFence{},releaseFence{},readyValue{},releaseValue{};
    uint64_t started{},copied{},checksum{};
};
static_assert(sizeof(Frame)==208 && offsetof(Frame,checksum)==200 && std::is_trivially_copyable_v<Frame>);
inline void seal(Frame& f){ f.checksum=sfc_ue_output::hash(&f,offsetof(Frame,checksum)); }
inline bool same(const Peer& a,const Peer& b){
    return (a.session[0] || a.session[1]) && a.session[0]==b.session[0] && a.session[1]==b.session[1]
        && a.producer && a.consumer && a.producer!=a.consumer && a.producer==b.producer
        && a.consumer==b.consumer && a.luid && a.luid==b.luid;
}
inline bool same(const Generation& a,const Generation& b){
    return a.device && a.target && a.mission && a.device==b.device && a.target==b.target && a.mission==b.mission;
}
inline bool handle32(uint64_t value){return value && value<UINT32_MAX;}
inline bool valid(const Frame& f,const Peer& peer,const Generation& generation,uint32_t slot,
                  uint64_t lastSequence,uint64_t lastEpoch){
    const auto& v=f.viewport;
    return f.magic==Magic && f.version==Version && f.bytes==sizeof(f) && !f.flags && !f.reserved
        && same(f.peer,peer) && same(f.generation,generation)
        && f.slot<2 && f.slot==slot && f.epoch>lastEpoch && f.sequence>lastSequence
        && f.sequence<UINT64_MAX && f.source && f.view && f.started && f.copied>=f.started
        && f.width<=4096 && f.height<=4096 && v.width && v.height
        && uint64_t(v.x)+v.width<=f.width && uint64_t(v.y)+v.height<=f.height
        && (f.format==RGBA8 || f.format==BGRA8) && f.transfer==DisplaySDR
        && handle32(f.image) && handle32(f.readyFence) && handle32(f.releaseFence)
        && f.image!=f.readyFence && f.image!=f.releaseFence && f.readyFence!=f.releaseFence
        && f.readyValue==f.sequence && f.releaseValue==f.sequence
        && f.checksum==sfc_ue_output::hash(&f,offsetof(Frame,checksum));
}
inline bool completed(uint64_t observed,uint64_t goal){
    return goal>0 && observed!=UINT64_MAX && observed>=goal;
}
inline bool reusable(int32_t phase,uint64_t observed,uint64_t expected){
    return phase==Free || (phase==Releasing && completed(observed,expected));
}

// The coordinator writes the first 48 bytes once, before releasing the two peers.
struct alignas(64) Control {
    uint32_t magic{},version{},bytes{},flags{};
    uint64_t session[2]{};
    uint32_t producer{},consumer{};
    uint64_t frequency{};
    volatile int32_t stop{},error{},published{},shown{},busy{},repeats{},skipped{},invalid{};
    volatile int32_t sourceReady{},hostReady{},interaction{},lastHr{};
    volatile int32_t width{},height{},format{},outputs{},latestSource{},latestShown{},generation{},phase{};
    volatile int32_t command{},ack{},producerAlive{},consumerAlive{};
    // ack counts proof readbacks, or loading backbuffers in the disjoint UEFirst mode.
    volatile int32_t nativeWindow{},hostWindow{},nativeActive{},hostActive{},fullscreen{},hostHz{};
    // Previously unused inputDrops word. Only UE-first writes this startup
    // milestone. 1 = armed, 2 = own window created, 3 = veto before D3D.
    volatile int32_t inputEvents{},inputReleases{},windowGuard{},inputError{},nativeClientW{},nativeClientH{};
    volatile int32_t controlPid{},startPermit{},hostPlaced{},nativeEvents{},nativeOccluded{},pointer{};
    volatile int32_t testKeys{},testChars{},testUp{},testMouse{},testWheel{},testDrag{},testPoint{};
    volatile int32_t switchRequest{},controlReady{},held{};
};
struct alignas(64) Slot {
    volatile int32_t phase{};
    uint32_t padding{};
    Frame packet{};
    uint64_t observed{},copied{},submitted{},retired{},reserved{};
};
struct alignas(64) Page {
    Control control;
    Slot slots[2];
};
static_assert(sizeof(Control)==256 && offsetof(Control,stop)==48 && offsetof(Control,command)==128);
static_assert(sizeof(Slot)==256 && sizeof(Page)==768);
constexpr uint32_t Limit=32768;
struct Sample {
    uint64_t start{},copied{},observed{},imported{},submitted{},queued{},source{},serial{};
};
// Append to the private trace only. Keep the frame, base page and timing
// file offsets unchanged. The game thread acknowledges input suspension.
enum WaitPhase : int32_t { Playing, SuspendInput, AwaitImage, AwaitPair };
struct alignas(64) TransitionTrace {
    volatile int32_t phase{},count{},resumed{},panels{},lastSource{},firstBack{},secondBack{},
        gapMs{},selectionMs{},startMs{},blockedAt{},resumedAt{};
    uint32_t reserved[4]{};
};
struct TimedPage {Page page;Sample rows[Limit];TransitionTrace transition;};
static_assert(sizeof(Sample)==64&&offsetof(TimedPage,rows)==768);
static_assert(sizeof(TransitionTrace)==64&&offsetof(TimedPage,transition)==768+Limit*64);
// Optional diagnostic tail. Existing proofs and the normal host do not map it.
constexpr uint32_t DeliveryMagic=0x31545053,ActionLimit=1024;
struct DeliveryHeader {
    uint32_t magic{},version{},limit{},actions{};
    uint64_t hz{},session[2]{};
    volatile int32_t nativeCount{},routeCount{},faults{};
    uint32_t fixture{};
    uint64_t reserved{};
};
struct DeliverySample {
    uint64_t entered{},returned{},ueFrame{},begin{},end{},slot{},epoch{},marker{};
};
struct DeliveryAction {uint64_t start{},end{},prior{},shown{};};
struct DeliveryPage {
    DeliveryHeader header;
    DeliverySample rows[Limit];
    DeliveryAction native[ActionLimit],route[ActionLimit];
};
struct DetailedPage {TimedPage timed;DeliveryPage delivery;};
static_assert(sizeof(DeliveryHeader)==64 && sizeof(DeliverySample)==64 && sizeof(DeliveryAction)==32);
static_assert(offsetof(DetailedPage,delivery)==768+Limit*64+64);
static_assert(sizeof(DeliveryPage)==64+Limit*64+ActionLimit*64);
}

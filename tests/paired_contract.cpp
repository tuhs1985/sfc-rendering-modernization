// Compile and run for both the x86 game side and the x64 presenter.
#include "../tools/ue_wrapper/pairing/paired_frame.h"
#include <cassert>
#include <cstdio>
using namespace sfc_pair;

int main(){
    // A menu selection is only a hint. Delayed single frames cannot move the cap.
    TransitionWatch gap;
    assert(!gap.begin(10000,0,12000,1000));
    assert(!gap.begin(10000,5999,12000,1000));
    assert(!gap.begin(10000,10001,12000,1000));
    assert(!gap.begin(10000,8000,11999,1000));
    assert(!gap.begin(10000,8000,22000,1000));
    assert(gap.begin(10000,6800,12000,1000));
    assert(!gap.begin(10000,6800,12001,1000));
    assert(gap.step(20004,1000,false)==GapPanel);
    assert(gap.step(20005,1000,true)==GapFirst);
    assert(gap.step(20016,1000,false)==GapFirst);
    assert(gap.step(20022,1000,true)==GapResume);
    assert(gap.begin(30000,28000,32000,1000));
    assert(gap.step(41500,1000,true)==GapFirst);
    assert(gap.step(42000,1000,true)==GapExpired);
    TransitionWatch lone;
    assert(lone.begin(10000,6000,12000,1000));
    assert(lone.step(13000,1000,true)==GapFirst);
    assert(lone.step(15000,1000,true)==GapExpired);
    assert(!focusPending(0)&&!focusPending(3)&&!focusPending(FocusBack)&&!focusPending(FocusTimeout));
    assert(focusPending(FocusOffered)&&focusPending(FocusAccepted)&&focusPending(FocusReturning));
    assert(focusWindow(FocusOffered,true,false,false,999,1000));
    assert(focusWindow(FocusAccepted,false,true,false,220,1000));
    assert(focusWindow(FocusReturning,false,false,true,999,1000));
    assert(!focusWindow(FocusAccepted,false,false,false,220,1000)); // unrelated foreground
    assert(!focusWindow(FocusAccepted,false,true,false,1000,1000));
    assert(!focusWindow(FocusBack,true,false,false,2,1000));
    const Peer peer{{9,12},100,200,0x100000123};
    const Generation gen{3,5,7};
    Frame f{};
    f.peer=peer;f.generation=gen;
    f.width=1920;f.height=1080;f.viewport={200,30,1720,1020};
    f.source=144;f.sequence=600;f.view=17;f.slot=1;f.epoch=4;
    f.image=120;f.readyFence=128;f.releaseFence=132;
    f.readyValue=f.releaseValue=600;f.started=123;f.copied=140;
    seal(f);
    auto accept=[&](const Frame& p){return valid(p,peer,gen,1,599,3);};
    assert(accept(f));
    assert(!valid(f,peer,gen,0,599,3));
    assert(!valid(f,peer,gen,1,600,3));
    assert(!valid(f,peer,gen,1,599,4));
    Frame broken=f;broken.source++;assert(!accept(broken));
    int faults=0;
    auto reject=[&](auto change){Frame bad=f;change(bad);seal(bad);assert(!accept(bad));++faults;};
#define WRONG(field, value) reject([](Frame& x){x.field=value;})
    WRONG(magic,0); WRONG(version,7); WRONG(bytes,1); WRONG(flags,255);
    WRONG(peer.session[1],99); WRONG(peer.producer,0); WRONG(peer.consumer,42);
    WRONG(peer.luid,0x123); WRONG(generation.device,2); WRONG(generation.target,6);
    WRONG(generation.mission,1); WRONG(source,0); WRONG(view,0);
    WRONG(width,0); WRONG(height,100000); WRONG(width,4097);
    WRONG(viewport.x,UINT32_MAX); WRONG(viewport.height,1051); WRONG(viewport.width,0);
    WRONG(format,71); WRONG(transfer,99); WRONG(image,0); WRONG(image,0x100000002);
    WRONG(readyFence,UINT32_MAX); WRONG(releaseFence,128); WRONG(readyValue,599);
    WRONG(releaseValue,601); WRONG(copied,121); WRONG(started,0);
    WRONG(slot,2); WRONG(epoch,0);
    f.viewport={0,0,1920,1080};seal(f);assert(accept(f));
    assert(!reusable(Reading,42,42) && !reusable(Published,42,42));
    assert(!reusable(Releasing,41,42) && !reusable(Releasing,UINT64_MAX,42));
    assert(reusable(Releasing,42,42) && reusable(Free,0,0));
    assert(!completed(0,0) && !completed(UINT64_MAX,2));
    printf("PASS %zu-bit descriptor=%zu page=%zu faults=%d plus ordering/leases\n",
           sizeof(void*)*8,sizeof(Frame),sizeof(Page),faults);
}

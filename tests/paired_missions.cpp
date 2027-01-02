// Standalone input: QPC frequency then ordered (offer QPC, frame, owner, empty).
// Frame zero models a scene observation with no submission. No game or renderer.
#include "../tools/native_insertion/gate_contract.h"
#include <iostream>
#include <memory>

int main(){
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    using namespace native_gate;
    auto store=std::make_unique<Store>();
    auto& h=store->header;
    h.policy=DWORD(Policy::ExtraFrame);
    h.adaptive=MissionTiming;
    if(!(std::cin>>h.frequency) || h.frequency!=10000000) return 2;
    MissionWindow timer{};
    uint64_t stamp=0;
    DWORD frame=0,owner=0,empty=0,n=0;
    while(std::cin>>stamp){
        if(!(std::cin>>frame>>owner>>empty) || stamp<2 || empty>1 ||
            stamp-1<=h.frameStart || (frame==0)!=(owner==0) || (frame && empty)) return 3;
        // A fixed one-tick offset lets the test check that deadline starts with
        // the frame. Transport latency cannot be derived from native-only poses.
        h.frameStart=stamp-1;
        timer.scene(h.frameStart,h.frequency,empty!=0);
        if(!frame) continue;
        Ticket t{};
        t.frame=frame;
        t.owner=owner;
        t.frameStart=h.frameStart;
        t.offered=stamp;
        store->current.flags=7;
        timer.request(*store,t);
        if((store->current.flags&0xffffu)!=7 || t.deadline!=deadline(h,t.frameStart)) return 4;
        InterlockedIncrement(&h.requests);
        ++n;
        std::cout<<frame<<' '<<stamp<<' '<<(store->current.flags>>16)<<' '<<t.deadline-t.frameStart<<'\n';
    }
    if(!std::cin.eof() || !n || n!=DWORD(h.requests)) return 5;
    return 0;
}

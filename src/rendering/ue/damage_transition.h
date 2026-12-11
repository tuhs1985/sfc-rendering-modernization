#pragma once
#include <array>

namespace sfc_ue_damage {
struct Transition {
    static constexpr double Seconds=.15;
    static constexpr int PrimitiveDataIndex=0; // UE-adapter private RGBA slots 0..3.
    std::array<float,3> weights{},from{};
    int goal=-1;
    double began=0,seconds=Seconds;
    bool active=false;
    bool advance(double now){
        if(!active)return false;
        double t=seconds>0?(now-began)/seconds:1;t=t<0?0:t>1?1:t;
        const float blend=static_cast<float>(t*t*(3-2*t));
        auto next=from;
        for(int i=0;i<3;++i)next[i]=from[i]+((i==goal?1.f:0.f)-from[i])*blend;
        active=t<1;
        if(next==weights)return false;
        weights=next;return true;
    }
    void set_seconds(double value,double now){
        if(value==seconds)return;
        advance(now);seconds=value;
        if(active){from=weights;began=now;advance(now);}
    }
    void target(int tier,double now,double duration=Seconds){
        set_seconds(duration,now);
        if(tier==goal)return;
        advance(now);from=weights;goal=tier;began=now;active=true;
    }
};
}

#pragma once
#include <cmath>
#include <cstdint>

namespace sfc_break_light {
struct Clock {
    double age=0, last=-1;
    bool moving=false;
    // Once per parent per coherent snapshot. Stationary snapshots consume
    // wall time without ageing. Never catch up a long delivery interruption.
    void advance(double now,bool moved){
        if(last>=0 && moved && now>last && age<10)
            age+=now-last>.1 ? .1 : now-last;
        last=now;
    }
};
inline double noise(uint32_t seed,uint32_t index){
    uint32_t v=seed+0x9e3779b9u*(index+1);
    v^=v>>16; v*=0x7feb352du; v^=v>>15; v*=0x846ca68bu; v^=v>>16;
    return double(v)/4294967296.;
}
inline double smooth(double x){
    return x<=0?0:x>=1?1:x*x*(3-2*x);
}
inline float gain(double age,uint32_t seed,double peak,double rate,double duration){
    const double end=duration*(.56+.44*noise(seed,0));
    if(age>=end)return 0.f;
    const double surge=duration*.10;
    const double phase=(age-surge)*rate+noise(seed,1);
    if(age<=surge)return float(peak*(1-.24*smooth(age/surge)));
    const auto i=uint32_t(phase);
    auto pulse=[seed](uint32_t k){
        const double v=noise(seed,k+2);
        return v*v;
    };
    const double level=pulse(i)+(pulse(i+1)-pulse(i))*smooth(phase-i);
    const double flicker=.76+(level-.76)*smooth((age-surge)/(.06*duration));
    return float(peak*flicker*(1-smooth((age-end+.2*duration)/(.2*duration))));
}
}

#include "../src/rendering/ue/break_illumination.h"
#include <cassert>
#include <cstdio>

int main(){
    using namespace sfc_break_light;
    Clock c;
    c.advance(10,false);
    for(int i=1;i<=30;++i)c.advance(10+i/60.,true);
    assert(std::abs(c.age-.5)<.001);
    const auto held=c.age;
    for(int i=0;i<100;++i)c.advance(11+i,false);
    assert(c.age==held);
    c.advance(300,true);
    assert(c.age-held<=.101);
    int otherMap=0,otherShip=0;
    for(int i=0;i<=300;++i){
        const double t=i/100.;
        const auto a=gain(t,1,2.5,6,2.5);
        assert(a>=0 && a<=2.5 && a==gain(t,1,2.5,6,2.5));
        if(i>=250)assert(a==0);
        if(i==0)assert(a==2.5);
        otherMap+=a!=gain(t,2,2.5,6,2.5);
        otherShip+=a!=gain(t,3,2.5,6,2.5);
    }
    assert(otherMap>50 && otherShip>50);
    puts("PASS pause, bounded resume, peak, independent seeds and blackout");
}

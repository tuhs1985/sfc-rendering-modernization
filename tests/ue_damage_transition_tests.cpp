#include "damage_transition.h"
#include <cmath>
#include <cstdio>
int main(){
    using sfc_ue_damage::Transition;
    int checks=0;auto check=[&](bool ok){++checks;if(!ok)std::printf("FAIL %d\n",checks);return ok;};
    auto near=[](double a,double b){return std::abs(a-b)<1e-5;};
    Transition a,b;
    if(!check(!a.active&&!a.advance(0)))return 1;
    a.target(0,0);
    if(!check(a.active&&near(a.weights[0],0)))return 1;
    a.advance(.075);
    if(!check(near(a.weights[0],.5)&&near(a.weights[1],0)))return 1;
    a.target(0,.1); // Duplicate source state must not extend the fade.
    a.advance(.15);
    if(!check(!a.active&&near(a.weights[0],1)))return 1;
    if(!check(!a.advance(.2)))return 1;
    a.target(2,.2);a.advance(.275);
    if(!check(near(a.weights[0],.5)&&near(a.weights[2],.5)))return 1;
    a.target(1,.275); // Interrupted fade begins at the visible mixture.
    if(!check(near(a.weights[0],.5)&&near(a.weights[2],.5)))return 1;
    a.advance(.35);
    if(!check(near(a.weights[0],.25)&&near(a.weights[1],.5)&&near(a.weights[2],.25)))return 1;
    if(!check(near(b.weights[0]+b.weights[1]+b.weights[2],0)))return 1;
    a.target(-1,.35);a.advance(.425);
    if(!check(near(a.weights[0]+a.weights[1]+a.weights[2],.5)))return 1;
    a.advance(.51);
    if(!check(!a.active&&near(a.weights[0]+a.weights[1]+a.weights[2],0)))return 1;
    for(int i=0;i<500;++i){
        const double now=1+i*.01;a.target((i%4)-1,now);a.advance(now+.005);
        const double sum=a.weights[0]+a.weights[1]+a.weights[2];
        if(!check(sum>=-1e-6&&sum<=1.000001))return 1;
        for(double w:a.weights)if(!check(w>=-1e-6&&w<=1.000001))return 1;
    }
    a.target(2,10);a.advance(20);
    if(!check(!a.active&&near(a.weights[2],1)))return 1;
    Transition adjustable;adjustable.target(0,0);adjustable.advance(.075);
    adjustable.set_seconds(.3,.075);
    if(!check(near(adjustable.weights[0],.5)))return 1;
    adjustable.advance(.225);
    if(!check(near(adjustable.weights[0],.75)))return 1;
    adjustable.target(-1,.225,.1);adjustable.advance(.275);
    if(!check(near(adjustable.weights[0],.375)))return 1;
    adjustable.target(2,1,0);adjustable.advance(1);
    if(!check(!adjustable.active&&near(adjustable.weights[2],1)))return 1;
    std::printf("PASS %d damage transition checks\n",checks);return 0;
}

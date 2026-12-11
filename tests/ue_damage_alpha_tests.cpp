#include "damage_alpha.h"
#include <cstdio>
int main(){
    using sfc_ue_damage::alpha;
    int checks=0;auto check=[&](bool ok){++checks;if(!ok){std::printf("FAIL %d\n",checks);return false;}return true;};
    if(!check(alpha(0,0,0)==0)||!check(alpha(255,255,255)==255))return 1;
    // Encoded 8-bit samples of the requested 0..5% smooth transition.
    const int expected[]={0,4,17,36,60,87,116,146,175,202,225,242,252,255};
    for(int v=0;v<14;++v){const auto c=static_cast<uint8_t>(v);if(!check(alpha(c,c,c)==expected[v]))return 1;}
    for(int v=1;v<256;++v){
        const auto c=static_cast<uint8_t>(v),before=static_cast<uint8_t>(v-1);
        if(!check(alpha(c,0,0)==alpha(0,c,0)&&alpha(c,0,0)==alpha(0,0,c)))return 1;
        if(!check(alpha(c,c,c)>=alpha(before,before,before)))return 1;
        if(v>=13&&!check(alpha(c,0,0)==255))return 1;
    }
    if(!check(alpha(1,1,1,.02)==26&&alpha(1,1,1,.05)==4))return 1;
    if(!check(alpha(0,0,0,0)==0&&alpha(1,0,0,0)==255))return 1;
    if(!check(alpha(255,0,0,1)==255&&alpha(128,0,0,1)<255))return 1;
    if(!check(alpha(5,5,5,.07,.02)==0&&alpha(18,18,18,.07,.02)==255))return 1;
    if(!check(alpha(10,0,0,.07,.02)>0&&alpha(10,0,0,.07,.02)<255))return 1;
    if(!check(alpha(5,0,0,.02,.02)==0&&alpha(6,0,0,.02,.02)==255))return 1;
    for(int v=1;v<256;++v){
        const auto c=static_cast<uint8_t>(v),before=static_cast<uint8_t>(v-1);
        if(!check(alpha(c,c,c,.07,.02)>=alpha(before,before,before,.07,.02)))return 1;
    }
    std::printf("PASS %d damage feather checks\n",checks);return 0;
}

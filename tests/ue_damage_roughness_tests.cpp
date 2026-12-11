#include "../src/rendering/ue/damage_roughness.h"
#include <cstdio>
int main(){
 using namespace sfc_ue_damage; Roughness c;
 if(roughness(0,0,0,c)!=230||roughness(255,255,255,c)!=89)return 1;
 if(roughness(255,100,0,c)<220||roughness(0,255,0,c)<200)return 2;
 for(int v=0;v<256;++v){auto b=static_cast<unsigned char>(v);if(roughness(b,b,b,c)<89||roughness(b,b,b,c)>230)return 3;}
 c.dark=c.bright=c.red=c.green=c.blue=.4;
 for(int r=0;r<256;r+=17)for(int g=0;g<256;g+=17)for(int b=0;b<256;b+=17)
  if(roughness(static_cast<unsigned char>(r),static_cast<unsigned char>(g),static_cast<unsigned char>(b),c)!=102)return 4;
 std::puts("PASS damage roughness endpoints, warm/organic, neutral ramp and 4096 colour parity samples");
}
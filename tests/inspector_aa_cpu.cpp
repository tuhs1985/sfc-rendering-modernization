#include "../tools/model_inspector/InspectorAA.h"
#include <cassert>
#include <chrono>
#include <cstdio>
int main(){
 using namespace InspectorAA;
 // A fold a quarter texel from centre. Both orientations and both slopes
 // must mix the original colours, preserving the control for unsafe samples.
 for(bool vertical:{false,true})for(int side:{-1,1}){
  auto trial=[&](float slope,float hi,bool gap){
   return ship_crease::blend(0,0,128.f,1.f,1.f,.5f,hi,0xff555555u,
    [&](int x,int y){
     if(gap&&x==1&&y==1)return 1.f;
     return .5f+slope*(std::max)(0.f,side*float(vertical?x:y)-.25f)/256;
    },[](int x,int y){return (x||y)?0xffffffffu:0xff000000u;});
  };
  assert(trial(1,.501f,false)==0xff404040u);
  assert(trial(-1,.501f,false)==0xff404040u);
  assert(trial(0,.501f,false)==0xff555555u);
  assert(trial(1,1,false)==0xff555555u);
  assert(trial(1,.55f,false)==0xff555555u);
  assert(trial(1,.501f,true)==0xff555555u);
 }
 std::vector<Vertex> v={{-1,-1,.5,1},{1,-1,.5,1},{-1,1,.5,1}};
 std::vector<unsigned> i={0,1,2};
 std::vector<float> d(64,.5f);std::vector<uint32_t> c(64,0xff808080),out;
 assert(Resolve(8,8,v,i,d,c,4,out));bool mixed=false;
 for(auto p:out){assert((p&255)<=128);if((p&255)>0&&(p&255)<128)mixed=true;}assert(mixed);
 auto original=c;
 assert(!Resolve(8,8,v,{},d,c,4,out));
 v[0].z=-.01;assert(!Resolve(8,8,v,i,d,c,4,out));v[0].z=.5;
 // A three-pixel depth difference is within the same four-pixel slope bound as the player.
 d.assign(64,1.f);d[57]=.515f;c[57]=0xff0042ff;
 assert(Resolve(8,8,v,i,d,c,96,out));assert(out[56]==c[57]);
 d[57]=.525f;assert(Resolve(8,8,v,i,d,c,96,out));assert(out[56]==0xff000000);
 c=original;d.assign(64,1);assert(!Resolve(8,8,v,i,d,c,4,out));assert(c==original);
 d.assign(64,.75f);assert(Resolve(8,8,v,i,d,c,1000,out)); // incompatible donor restores original source per sample
 assert(out[56]==0xff808080); // covered triangle interior, per-sample fallback
 i[0]=99;assert(!Resolve(8,8,v,i,d,c,4,out));i[0]=0;
 v[0].w=0;assert(!Resolve(8,8,v,i,d,c,4,out));v[0].w=1;
 assert(!Resolve(0,8,v,i,d,c,4,out));
 for(const auto dimensions:{std::array<unsigned,2>{960,540},std::array<unsigned,2>{1920,1080}}){
 const unsigned w=dimensions[0],h=dimensions[1];d.assign(w*h,.5f);c.assign(w*h,0xff808080);
 auto begin=std::chrono::steady_clock::now();
 for(int repeat=0;repeat<5;repeat++)assert(Resolve(w,h,v,i,d,c,w*.5,out));
 printf("inspector coverage CPU PASS; %ux%u five-run mean %.3f ms\n",w,h,std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-begin).count()/5);
 }
}

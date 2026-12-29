// Inspector file/CPU resolve and standalone sample oracle. The game runs only HLSL.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
namespace ship_crease {
template<class Depth,class Colour>
inline uint32_t blend(int x,int y,float pitch,float farZ,float spanScale,
                      float lo,float hi,uint32_t fallback,Depth depth,Colour colour){
    if(!(lo>=0 && hi<1 && hi>=lo && farZ>hi && (hi-lo)*pitch<=4*spanScale*(farZ-hi)))return fallback;
    const float d=depth(x,y);
    if(!(d>=0&&d<1&&farZ>d))return fallback;
    auto ok=[&](float a,float b){
        return b>=0&&b<1&&std::abs(a-b)*pitch<=4*(farZ-(std::max)(a,b));
    };
    const float east=depth(x+1,y),west=depth(x-1,y),north=depth(x,y-1),south=depth(x,y+1);
    if(!ok(d,east)||!ok(d,west)||!ok(d,north)||!ok(d,south))return fallback;
    const float u=std::abs((east-d)+(west-d)),v=std::abs((north-d)+(south-d));
    const float units=pitch/(farZ-d);
    if((std::max)(u,v)*units<=.32f)return fallback;
    const int dx=u>v?1:0,dy=1-dx;
    auto sample=[&](int i,int j){return depth(x+dx*i+dy*j,y+dy*i+dx*j);};
    int side=0;
    float weight=0;
    for(int k:{-1,1}){
        const float a=sample(-k,0),b=sample(k,0),c=sample(2*k,0),l=sample(-2*k,0),r=sample(3*k,0);
        if(!ok(a,l)||!ok(b,c)||!ok(c,r))continue;
        const float left=(a-l)*units,right=(r-c)*units;
        const float nearL=(a-d)*units+left,nearR=(c-d)*units-right;
        if(std::abs(left-right)<.75f||std::abs(nearL)>.08f||std::abs(nearR-(b-d)*units)>.08f)continue;
        const float crossing=((c-a)-2*(r-c)-(a-l))/((a-l)-(r-c));
        if(!(crossing>=0&&crossing<=1))continue;
        if(side)return fallback;
        side=k;
        weight=(std::max)(0.f,.5f-crossing);
    }
    if(!side)return fallback;
    for(int k:{-1,1}){
        const float mid=sample(0,k);
        if(!ok(mid,sample(0,2*k))||!ok(mid,sample(1,k))||!ok(mid,sample(-1,k)))return fallback;
    }
    const uint32_t a=colour(x,y),b=colour(x+dx*side,y+dy*side);
    const auto w=uint32_t(std::nearbyint(weight*4096));
    uint32_t result=fallback&0xff000000u;
    for(int ch=0;ch<24;ch+=8){
        const auto p=(a>>ch)&255,q=(b>>ch)&255;
        result|=((p*(4096-w)+q*w+2048)>>12)<<ch;
    }
    return result;
}
}

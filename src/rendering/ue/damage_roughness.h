#pragma once
#include <algorithm>
#include <cstdint>
namespace sfc_ue_damage {
// Artistic colour heuristic over original encoded RGB, not measured physical data.
struct Roughness {double dark=.9,bright=.35,red=.95,green=.85,blue=.8;};
inline uint8_t roughness(uint8_t r,uint8_t g,uint8_t b,const Roughness& c={}){
 const double hi=std::max({double(r),double(g),double(b)}),lo=std::min({double(r),double(g),double(b)});
 const double gray=c.dark+(c.bright-c.dark)*(hi/255.0);
 const double span=hi-lo,weights=(r-lo)+(g-lo)+(b-lo);
 const double colour=weights>0?((r-lo)*c.red+(g-lo)*c.green+(b-lo)*c.blue)/weights:gray;
 const double saturation=hi>0?span/hi:0;
 return uint8_t(std::clamp(gray+(colour-gray)*saturation,0.0,1.0)*255+.5);
}
}

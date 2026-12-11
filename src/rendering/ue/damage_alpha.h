#pragma once
#include <cstdint>

namespace sfc_ue_damage {
// Adapter-only damage-layer coverage in original encoded RGB values.
// Pure black is clear; the default 5% brightness is solid. Use the brightest channel so
// equally dim colored marks receive the same key treatment as gray marks.
constexpr uint8_t alpha(uint8_t r,uint8_t g,uint8_t b,double opaque=.05,double transparent=0){
    const unsigned rg=r>g?r:g,bright=rg>b?rg:b;
    if(!bright)return 0;
    const double value=double(bright)/255.0;
    if(value<=transparent)return 0;
    if(opaque<=transparent)return 255; // Coincident handles: hard threshold.
    const double t=(value-transparent)/(opaque-transparent);
    if(t>=1)return 255;
    return static_cast<uint8_t>((t*t*(3.0-2.0*t))*255.0+.5);
}
}

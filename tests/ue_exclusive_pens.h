#pragma once
// Private replay tests share one validated glyph input. No asset data here.
#define NOMINMAX
#include <windows.h>
#include <array>
#include <bit>
#include <cstdio>
#include <fcntl.h>
#include <io.h>
#include <stdexcept>
#include <vector>
#include "exclusive_source_ink.h"

namespace {
constexpr int W=1920,H=1080,Pitch=W+12;
void check(bool ok){if(!ok)throw std::runtime_error("Invalid world glyph input or output");}
void readBytes(void* p,size_t size){check(fread(p,1,size,stdin)==size);}
struct Pen {
    int x,y,w,h,color;
    sfc_cpu::Rect clip;
    std::vector<BYTE> mask;
    void read(){
        std::array<int,9> a{};
        readBytes(a.data(),sizeof(a));x=a[0];y=a[1];w=a[2];h=a[3];color=a[4];
        clip={a[5],a[6],a[7],a[8]};
        check(w>0&&w<=256&&h>0&&h<=256&&x>=0&&x<W&&y>=0&&y<H&&color>=0&&color<=65535);
        check(sfc_cpu::valid(clip,W,H));
        mask.resize(size_t(w)*h);readBytes(mask.data(),mask.size());
    }
};
}

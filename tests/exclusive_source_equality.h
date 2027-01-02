#pragma once
#include "source_surface.h"
#include <vector>
// A real Device3 lock around a synthetic destination-dependent writer. Compare
// equal packed pixels on opposite sides of an 8-sample coverage edge.
namespace equality_test {
struct Log {
    std::vector<sfc_cpu::Record> rows;
    bool put(const sfc_cpu::Record& e){
        if(rows.size()>=1024)return false;
        rows.push_back(e);return true;
    }
};
struct Audit {
    Log events;
    sfc_cpu::Surface<Log> target{events};
    std::array<std::array<WORD,64*48>,2> foreground{};
    void open(){
        events.rows.reserve(1024);
        if(!target.create(1,1,64,48,true))throw std::runtime_error("No surface");
    }
    void draw(BYTE* base,const DDSURFACEDESC2& map,HRESULT hr,UINT seq,UINT op){
        const auto& fmt=map.ddpfPixelFormat;
        if(fmt.dwRBitMask!=0xf800||fmt.dwGBitMask!=0x7e0||fmt.dwBBitMask!=31||
           !target.acquire(1,UINT(map.lPitch),seq,true,hr)||
           !target.acquire(2,UINT(map.lPitch),seq,false))throw std::runtime_error("Lock generation");
        auto& ink=foreground[op%2];
        const auto alpha=op<2?0u:(op/2)%2?255u:128u;
        if(!target.write(1,seq,sfc_cpu::Glyph,{28,16,36,21},0,0))throw std::runtime_error("Clip");
        for(int y=16;y<21;++y)for(int x=28;x<36;++x){
            auto& v=reinterpret_cast<volatile WORD*>(base+y*map.lPitch)[x];
            auto& src=ink[y*64+x];
            if(op<2)src=v;
            if(alpha)v=sfc_cpu::tint(v,src,alpha,true);
        }
        if(!target.release(1,false))throw std::runtime_error("Nested release");
    }
    void unlock(HRESULT hr){
        if(!target.release(0,true,hr))throw std::runtime_error("Physical release");
    }
    void save(){
        if(!target.close())throw std::runtime_error("Unretired device");
        std::ofstream out("lifetime.bin",std::ios::binary);
        out.write(reinterpret_cast<const char*>(events.rows.data()),
                  std::streamsize(events.rows.size()*sizeof(sfc_cpu::Record)));
        out.close();
        if(!out)throw std::runtime_error("Lost CPU events");
    }
};
} // namespace equality_test

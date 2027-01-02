#pragma once
// CPU and real Lock controls around the local OP coverage routines.
// No original glyphs. Verify the private reference before compiling.
#include "source_surface.h"
#include <fstream>

namespace recovered_ink {
unsigned char g_00c32458[64][256]{},g_00c36458[32][256]{};
char g_00c38459=0;
float g_007b06e4=std::bit_cast<float>(0x3b808081u);
float g_007959c8=0.5f;
void fn_005387ee();
// The original stores computed 16-bit channel values through a WORD.
#pragma warning(push)
#pragma warning(disable:4244)
#include "renderer_private.inc"
#pragma warning(pop)
inline void draw(BYTE* destination,int pitch,WORD source,unsigned alpha){
    int clip[]={0,0,1,1};
    const auto a=BYTE(alpha);
    fn_00538897(clip,source,0,0,pitch,destination,1,1,&a);
}
inline void controls(){
    using namespace sfc_cpu;
    constexpr int width=17,padded=22,height=10;
    // Choose padded images with guard rows. Exercise nonzero clip origins,
    // left/top clipping, right/bottom clipping, no overlap and empty regions.
    std::array<Word,padded*(height+2)> pixels{},oracle{};
    std::array<BYTE,8*5> alpha{};
    unsigned cases=0;
    for(bool six:{false,true}){
        for(int phase=0;phase<256;++phase){
            for(unsigned j=0;j<alpha.size();++j)alpha[j]=BYTE(phase+73*j);
            for(unsigned j=0;j<pixels.size();++j)pixels[j]=WORD(2357*j+phase*31);
            const Word source=Word((phase*1297)^0xad42);
            oracle=pixels;
            for(auto rect:{Rect{0,0,width,height},Rect{4,3,9,7},Rect{5,2,5,8},Rect{15,9,17,10}}){
                for(int x:{0,3,8,9})for(int y:{0,2,5}){
                    int clip[]={rect.x,rect.y,rect.r,rect.b};
                    constexpr int pitch=2*padded;
                    auto* at=reinterpret_cast<BYTE*>(pixels.data()+(y+1)*padded+x);
                    const auto fn=six?fn_00538897:fn_00538621;
                    fn(clip,source,x,y,pitch,at,8,5,alpha.data());
                    Image img{oracle.data()+padded,width,height,pitch,six};
                    if(!glyph(img,rect,x,y,8,5,source,alpha.data(),alpha.size())||pixels!=oracle)
                        throw std::runtime_error("OP coverage, clip, pitch or padding mismatch");
                    ++cases;
                }
            }
        }
    }
    if(cases!=24576||!g_00c38459)throw std::runtime_error("Missing OP font table");
    std::ofstream out("tables.bin",std::ios::binary);
    out.write(reinterpret_cast<const char*>(g_00c36458),sizeof(g_00c36458));
    out.write(reinterpret_cast<const char*>(g_00c32458),sizeof(g_00c32458));
    out.close();
    if(!out)throw std::runtime_error("Lost OP font table");
}
} // namespace recovered_ink

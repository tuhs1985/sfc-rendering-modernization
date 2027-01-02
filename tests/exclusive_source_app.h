#pragma once
// Truth source for the private Device3 controls only. The two quads can be
// in either order. Work is classified at the producer, before any translation.
#include "source_ranges.h"
namespace source_fixture {
using namespace sfc_source;
struct Journal {
    std::array<Event,8192> rows{};
    U count=0;
    bool put(const Event& e){
        if(count==rows.size())throw std::runtime_error("Source journal overflow");
        rows[count++]=e;return true;
    }
    void save(){
        std::ofstream f("source.bin",std::ios::binary);
        f.write("SFCSRC01",8);
        f.write(reinterpret_cast<const char*>(rows.data()),count*sizeof(Event));
        f.close();
        if(!f)throw std::runtime_error("Source journal incomplete");
    }
};
struct App {
    Journal log;
    Tracker<Journal> t{log};
    State state{1,1,1};
    U serial=0;
    bool reversed=false;
    void begin(U epoch,bool swap){
        serial=epoch;reversed=swap;
        if(!t.begin(epoch,state,{}))throw std::runtime_error("Source begin");
    }
    U request(U j,U offset,U count,const WORD* indices){
        const U nv=j?4:8;
        if(j>=6||offset%6||!count||count%6||offset+count>nv*3/2)
            throw std::runtime_error("Unexpected Device3 call");
        // This fixture's filtered mixed draw still supplies eight vertices.
        // Keep its actual base, full vertex count and absolute index bytes.
        // Rebase only a private observer copy for the four-vertex span.
        const U base=4*(offset/6);
        unsigned short local[12]{};
        U fingerprint=2166136261u;
        for(U k=0;k<count;k++){
            const auto v=indices[k];
            if(v<base||v>=nv)throw std::runtime_error("Bad address in synthetic index stream");
            local[k]=static_cast<unsigned short>(v-base);
            fingerprint=(fingerprint^v)*16777619u;
        }
        log.put({serial,15,{j,offset,count,nv,base,fingerprint}});
        Queue q{};
        for(U k=0;k<count/6;++k){
            U owner=j?j+2:1+((offset/6+k)^U(reversed));
            bool world=owner==1||owner==3||owner==4;
            if(world){t.enter({owner,1,1},state,q,1);t.select(0,q);}
            else t.direct({owner,2,1});
            auto a=t.before(q,4);
            q={Triangles,q.vertices+4,q.triangles+2};
            t.after(a,true,q,0,0,false);
            if(world){t.selected(true,q);t.leave(true,state,q);}
            else t.endDirect();
        }
        return t.call(1,state,q,Triangles,q.vertices,count,local);
    }
    void result(U ticket,HRESULT hr){t.result(ticket,hr);}
    void end(){
        if(!t.finish(state,{}))throw std::runtime_error("Incomplete source trace");
    }
    void mapped(HRESULT hr,const DDSURFACEDESC2& map){
        const auto& fmt=map.ddpfPixelFormat;
        log.put({serial,Surface,{1,U(hr),U(map.lPitch),map.dwWidth,map.dwHeight,
                                  fmt.dwRBitMask,fmt.dwGBitMask,fmt.dwBBitMask}});
    }
    void unmapped(HRESULT hr){log.put({serial,Surface,{2,U(hr)}});}
    void stroke(const TranslatedCheck::Edit& e){
        log.put({serial,Writer,{1,e.left,e.top,e.right,e.bottom,e.glyphX,e.glyphY,e.word}});
        log.put({serial,Writer,{2,e.coverage[0],e.coverage[1],e.coverage[2],e.coverage[3],
                               e.coverage[4],e.coverage[5],e.coverage[6]}});
    }
    void layer(U ink,bool shadow){log.put({serial,Writer,{3,ink,U(shadow)}});}
    void toggle(){log.put({serial,Writer,{4,12,32,22,36,0x3ff}});}
    void equal(){log.put({serial,Writer,{5,42,19}});}
};
inline App app;
}

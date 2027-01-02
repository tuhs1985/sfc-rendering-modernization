#pragma once
#include "source_ranges.h"
// Private trial with known roles. Do not infer live owners from a texture.
namespace texture_source {
using namespace sfc_source;
struct Store {
    std::vector<Event> rows;
    bool put(const Event& row){
        if(rows.size()>=65536)return false;
        rows.push_back(row);return true;
    }
};
struct Capture {
    Store log;
    Tracker<Store> track{log};
    U scene=0,item=0,revision=0;
    bool worldOnly=false,mixed=false;
    U keepOffset=0;
    void begin(U mode,U phase){
        scene=mode*(Again+1)+phase+1;
        revision=2*mode+1+U(mode==::Lost&&phase==Again);
        if(!track.begin(scene,{1,1,1},{}))throw std::runtime_error("Inactive geometry");
    }
    void prepared(U i,bool partial){
        if(!log.put({scene,17,{i+1,revision,partial?2u:1u}}))throw std::runtime_error("Upload trace");
    }
    void bound(U i,bool solo,bool both,U offset){
        item=i+1;worldOnly=solo;mixed=both;keepOffset=offset;
        if(!log.put({scene,18,{item,revision}}))throw std::runtime_error("Bind trace");
    }
    U start(U length,U offset,const WORD* indices){
        if(!scene)return 0; // initialization marker
        if((length!=6&&length!=12)||offset%6||length+offset>12)throw std::runtime_error("Bad slice");
        Queue q{};
        unsigned short local[12]{};
        for(U i=0;i<length;++i){
            if(indices[i]<offset/6*4)throw std::runtime_error("Wrong texture base");
            local[i]=WORD(indices[i]-offset/6*4);
        }
        for(U first=0;first<length;first+=6){
            const bool world=worldOnly||(mixed&&offset+first!=keepOffset);
            track.direct({item,world?1u:2u,revision});
            auto attempt=track.before(q,4);
            q={Triangles,q.vertices+4,q.triangles+2};
            track.after(attempt,true,q,item,0,false);
            track.endDirect();
        }
        return track.call(1,{1,1,1},q,Triangles,q.vertices,length,local);
    }
    void result(U ticket,HRESULT hr){
        if(scene)track.result(ticket,hr);
    }
    void end(){
        if(!track.finish({1,1,1},{}))throw std::runtime_error("Incomplete geometry");
    }
    void save(){
        std::ofstream out("producers.bin",std::ios::binary);
        out.write(reinterpret_cast<const char*>(log.rows.data()),std::streamsize(log.rows.size()*sizeof(Event)));
        out.close();
        if(!out)throw std::runtime_error("Producer file");
    }
};
} // namespace texture_source

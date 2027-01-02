#pragma once
#include "source_channel.h"
#include "source_delta.h"
#include "source_calls.h"
#include "source_surface.h"
#include <thread>
#include <cstdio>
#include <io.h>
#include <fcntl.h>
namespace load_source {
using namespace sfc_source;
struct Audit {
#ifdef SFC_SOURCE_COMPACT
    Sink endpoint;
    Compact<Sink> channel{endpoint};
    bool open(const U (&ids)[4]){return endpoint.open(ids);}
    Tracker<Compact<Sink>,true> recorder{channel};
#else
    Sink channel;
    bool open(const U (&ids)[4]){return channel.open(ids);}
    Tracker<Sink,true> recorder{channel};
#endif
    State state{1,1,1};
    U serial=0;
    // Logical HUD commands and their scalar payloads use distinct packets.
    struct Writer {
        Audit& parent;
        bool put(const sfc_cpu::Record& r){
            return parent.channel.put({parent.serial,Surface,{r.target,r.revision,r.phase,r.writer,
                      r.source,r.generation,r.depth,r.mapping}})&&
                   parent.channel.put({parent.serial,WriterFields,{r.pitch,U(r.clip.x),U(r.clip.y),
                      U(r.clip.r),U(r.clip.b),r.detail}});
        }
        static constexpr U WriterFields=16;
    } writer{*this};
    sfc_cpu::Surface<Writer> image{writer};
    void begin(U epoch){
        serial=epoch;
        if(!recorder.begin(serial,state,{}))throw std::runtime_error("Lost source epoch");
    }
    U before(U i,const WORD* ix){
        // Two complete, local triangles with deliberately distinct vertex
        // spans. A list per call is a high-frequency synthetic stress case.
        // Pairing metadata is simulated. Indices, submission and HRESULT
        // come from the actual Device3 test. No sample is a game observation.
        op::Pair tap;
        op::Session session{GetCurrentThreadId(),1,1,state};
        op::Frame parent{session.tid,1,2,1},child{session.tid,1,1,2};
        op::Arguments args{2,i+1,1};
        if(!tap.list(session,parent,{i+1,1,i+1,0,2,0,2,0},op::Primary,args))
            throw std::runtime_error("List identity");
        Queue q{};
        recorder.enter(tap.owner(),state,q,args.count);
        if(!tap.selection(child,0,args))throw std::runtime_error("Pass identity");
        recorder.select(0,q);
        for(U v=0;v<2;v++){
            if(!tap.append(0,i%2+1,3))throw std::runtime_error("Fan identity");
            auto a=recorder.before(q,3);
            q={Triangles,q.vertices+3,q.triangles+1};
            recorder.after(a,true,q,i%2+1,0,false);
        }
        recorder.selected(tap.selected(child,1),q);recorder.leave(tap.leave(parent,1),state,q);
        return recorder.call(1,state,q,Triangles,6,6,ix);
    }
    void after(U ticket,HRESULT hr){recorder.result(ticket,hr);}
    void end(){
        if(!recorder.finish(state,{}))throw std::runtime_error("Rejected source");
    }
    void acquire(HRESULT hr,U pitch){
        if((serial==1&&!image.create(1,1,1920,1080,true))||
           !image.acquire(1,pitch,serial,true,hr)||!image.write(1,serial,sfc_cpu::Fill,{0,0,1,1},0,0))
            throw std::runtime_error("Surface observer");
    }
    void release(HRESULT hr){
        if(!image.release(0,true,hr))throw std::runtime_error("Release observer");
    }
};
// Small standalone process controls. No game or graphics APIs.
inline int negative(const char* flag){
    U token[4]{};
    if(_setmode(_fileno(stdin),_O_BINARY)==-1)return 11;
    if(std::fread(token,sizeof(token),1,stdin)!=1)return 1;
    Sink out;
    if(!std::strcmp(flag,"--wrong-version"))return out.open(token)?2:0;
    if(!out.open(token))return 3;
    if(!std::strcmp(flag,"--reuse")){Sink other;if(other.open(token))return 4;}
    if(!out.put({1,Start,{1,1,1}}))return 5;
    if(!std::strcmp(flag,"--incomplete"))return 0;
    if(!std::strcmp(flag,"--other-thread")){
        std::thread t([&]{out.put({1,End,{}});});t.join();
        return out.finish()?6:0;
    }
    if(!std::strcmp(flag,"--full")){
        const Event item{1,Piece,{}};
        for(U i=1;i<Capacity;i++)if(!out.put(item))return 7;
        return out.put(item)||out.finish()?8:0;
    }
    if(!out.put({1,End,{}})||!out.finish())return 9;
    if(!std::strcmp(flag,"--late")&&out.put({2,Start,{}}))return 10;
    return 0;
}
} // namespace load_source

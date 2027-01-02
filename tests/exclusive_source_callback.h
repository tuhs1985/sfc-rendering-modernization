#pragma once
// Drives the real private M1 dispatch and synthetic completions in one native
// process. No observer is installed. The original test controls own all data.
#include "source_intake.h"
#include "source_channel.h"
#include "source_delta.h"
namespace link_test {
using namespace sfc_source;
using namespace sfc_source::op;
inline Sink pipe;
inline Compact<Sink> packed(pipe);
inline Intake<Compact<Sink>> intake(packed);
inline U serial=0,checks=0;
inline Session s{};
inline Batch b{};
inline unsigned short ix[216]{};
inline void check(bool value){
    ++checks;
    if(!value){
        std::fprintf(stderr,"Source adapter failed check %u in scene %u\n",checks,serial);
        std::abort();
    }
}
inline Batch empty(){return {0,0,s.manager+BatchOffset,~0u,s.device};}
inline void open(){
    U ids[4]{};
    DWORD n=0;
    check(ReadFile(GetStdHandle(STD_INPUT_HANDLE),ids,sizeof(ids),&n,nullptr)&&n==sizeof(ids)&&pipe.open(ids));
}
inline void begin(U m,U generation){
    s={GetCurrentThreadId(),m,1,{1,1,generation}};
    b=empty();
    check(intake.begin(++serial,s,b));
}
inline void deliver(){
    if(!b.triangles)return;
    const U count=3*b.triangles;
    const Draw draw{1,s.device,Triangles,0x1c4,s.manager+BatchOffset,b.vertices,
                    s.manager+BatchOffset+IndexOffset,count,0x1c};
    check(intake.request(s.tid,s.state,b,draw,ix,count));
    check(intake.returned(s.tid,S_OK));
    b=empty();
}
inline void finish(){
    deliver();
    check(intake.end(s.state,b));
}
inline void run(Links& links,U caller,U stack){
    // The only observed input is M1's own dispatch. Simulate a known
    // post-clip quad and a rejected fan on separate layers. This test
    // never assigns an owner to the unknown control cases.
    const auto m=links.take();
    check(!links.take());
    if(!m)return;
    const Frame outer{s.tid,s.manager,stack,caller};
    const bool overlay=m.kind==Overlay||m.kind==PieceOverlay;
    check(intake.enter(m,outer,b));
    const Frame pass{s.tid,s.manager,stack-128,11};
    const Frame fan{s.tid,s.manager,stack-256,12};
    check(intake.select(pass,m.arguments,0,b));
    check(intake.before(fan,0,4,2,7,false,b));
    if(!overlay){
        const U k=3*b.triangles,v=b.vertices;
        check(k<=210&&v<=212);
        U j=k;
        for(U i:{0u,1u,2u,0u,2u,3u})ix[j++]=static_cast<unsigned short>(v+i);
        b.vertices+=4;b.triangles+=2;b.next+=4*32;b.mode=Triangles;
    }
    check(intake.after(fan,overlay?0x100:0x101,b));
    check(intake.selected(pass,0x101,b));
    check(intake.leave(outer,0x101,b));
}
struct Counter {
    U rows=0;
    bool put(const Event&){++rows;return true;}
};
inline void controls(){
    using namespace sfc_source::op;
    Counter log{};
    const Frame outer{s.tid,s.manager,2048,0x42e55d};
    const Frame pass{s.tid,s.manager,1024,11};
    const Frame fan{s.tid,s.manager,512,12};
    Link input{1,0,s.manager,1,{1,1,4,12,1,0,1,0},Primary,{1,4,1}};
    for(U k=0;k<8;++k){
        Intake<Counter> probe(log);
        check(probe.begin(1,s,b));
        check(probe.enter(input,outer,b));
        check(probe.select(pass,input.arguments,2,b));
        if(k==0){check(!probe.end(s.state,b));continue;}
        if(k==1){
            check(!probe.selected(pass,0x100,b));
            check(!probe.select(pass,input.arguments,1,b));
        }else if(k==2){
            auto other=pass;++other.stack;
            check(!probe.selected(other,1,b));
        }else if(k==3){
            check(probe.before(fan,2,4,0,1,false,b));
            check(!probe.selected(pass,1,b));
        }else if(k==4){
            auto other=fan;++other.tid;
            check(!probe.before(other,2,4,0,1,false,b));
        }else if(k==5){
            auto other=b;other.next+=32;
            check(!probe.before(fan,2,4,0,1,false,other));
        }else if(k==6){
            check(probe.selected(pass,1,b));
            auto other=outer;++other.manager;
            check(!probe.leave(other,1,b));
        }else{
            check(probe.selected(pass,1,b));
            check(probe.select(pass,input.arguments,1,b));
            check(probe.selected(pass,1,b));
            check(probe.leave(outer,1,b));
            check(probe.end(s.state,b));
            continue;
        }
        check(!probe.end(s.state,b));
    }
    check(log.rows>0);
}
inline void close(Links& links){
    check(packed.finish());
    controls();
    std::printf("Source dispatch %u %u %u %u\n",serial,links.known,links.unresolved,checks);
}
} // namespace link_test

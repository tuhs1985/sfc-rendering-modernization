// Offline x86 harness. Saved identities drive artificial one-triangle lists.
// No native calls, scene pixels or device success inferred from those lists.
#include "source_boundary.h"
#include "source_delta.h"
#include <chrono>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <io.h>
#include <fcntl.h>
using namespace sfc_source;
using namespace sfc_source::audit;
namespace cpu=sfc_cpu;
#define REQUIRE(x) do{if(!(x)){std::fprintf(stderr,"failed at %d\n",__LINE__);std::exit(2);}}while(0)

struct Buffer {
    std::vector<Event> rows;
    size_t limit=50000;
    bool put(const Event& e){
        if(rows.size()>=limit)return false;
        rows.push_back(e);return true;
    }
    bool finish(){return true;}
};
struct Input {U scene,ordinal,owner,revision;};
struct Verify {
    const Input* data;
    size_t count,pos=0;
    U pieces=0,requests=0,labels=0;
    bool put(const Event& e){
        if(e.kind==Placement){
            if(labels>=count)return false;
            const auto& v=data[labels++];
            if(e.scene!=v.scene||e.p[0]!=v.ordinal||e.p[1]!=v.owner||e.p[2]!=op::Primary||
               e.p[3]!=v.revision||e.p[4]||!e.p[5])return false;
        }
        if(e.kind==Request)++requests;
        if(e.kind==Piece){
            if(pos>=labels||e.scene!=data[pos].scene||e.p[0]!=data[pos].ordinal||
               e.p[2]!=data[pos].revision||e.p[4]!=3)return false;
            ++pieces;++pos;
        }
        return true;
    }
};
constexpr op::Session session{1,0x10000,2,{1,20,2}};
constexpr U base=session.manager+op::BatchOffset;
constexpr op::Frame outer{1,session.manager,300,1},inner{1,session.manager,200,2},fan{1,session.manager,100,3};
op::Batch batch(U n){return {3*n,n,base+96*n,Triangles,2};}
Effective style(U i){return {1,i%2,1+i%3,1,i+1,i+7,9};}

template<class Sink> void submit(Sink& out,const Input* data,size_t length,bool churn){
    op::Intake<Sink> in(out);
    Ordinals<Sink> ord(out);
    Snapshot<Sink> state(out);
    unsigned short index[216];
    for(unsigned short i=0;i<216;++i)index[i]=i;
    U used=0,scene=0,token=0;
    Effective active{};
    auto flush=[&](){
        if(!used)return;
        REQUIRE(state.drain(token,active));
        op::Draw d{1,2,Triangles,0x1c4,base,3*used,base+op::IndexOffset,3*used,0x1c};
        REQUIRE(in.request(1,session.state,batch(used),d,index,used*3));
        REQUIRE(in.returned(1,0));
        used=0;
    };
    for(size_t i=0;i<length;++i){
        const Input& v=data[i];
        if(v.scene!=scene){
            flush();
            if(scene)REQUIRE(in.end(session.state,batch(0)));
            scene=v.scene;
            REQUIRE(in.begin(scene,session,batch(0)));
        }
        if(churn||used==71)flush();
        active=style(churn?U(i):0);
        token=state.accept(scene,active,used!=0);
        op::Link raw{scene,v.ordinal,session.manager,17,{v.owner,v.revision,24,0,1,0,1,0},op::Primary,{1,24,1}},tagged;
        REQUIRE(ord.label(raw,token,tagged));
        REQUIRE(in.enter(tagged,outer,batch(used)));
        REQUIRE(in.select(inner,tagged.arguments,0,batch(used)));
        REQUIRE(in.before(fan,0,3,active.stage0,active.stage1,false,batch(used)));
        ++used;
        REQUIRE(in.after(fan,1,batch(used)));
        REQUIRE(in.selected(inner,1,batch(used)));
        REQUIRE(in.leave(outer,1,batch(used)));
    }
    flush();
    REQUIRE(in.end(session.state,batch(0)));
}

template<class Sink> void writes(Sink& out){
    Images<Sink> images(out);
    Binding f{1,10,0,565},b{2,20,30,565};
    REQUIRE(images.observe(1,1,42,f,b));
    auto t=images.ticket(Back);
    REQUIRE(same(t,session.state));
    WriterSink<Sink> adapter{out,images,1,Back};
    cpu::Surface<WriterSink<Sink>> surf(adapter);
    REQUIRE(surf.create(t.target,t.epoch,3,2,true));
    REQUIRE(surf.acquire(1,8,1,true)&&surf.acquire(2,8,1,false));
    REQUIRE(surf.write(t.epoch,1,cpu::Glyph,{0,0,3,1},0,0));
    REQUIRE(surf.release(1,false)&&surf.yield(0));
    REQUIRE(surf.copy(5,1,cpu::Panel,{0,0,3,1},0,0));
    REQUIRE(surf.resume(0,2,12));
    REQUIRE(surf.write(t.epoch,2,cpu::BackCursor,{0,0,2,1},5,1));
    REQUIRE(surf.release(0,true)&&surf.close());
    REQUIRE(images.observe(2,1,42,f,b)&&images.live(Back,t));
    std::swap(f.storage,b.storage);
    REQUIRE(images.observe(3,1,42,f,b)&&!images.live(Back,t));
    t=images.ticket(Back);++b.depth;
    REQUIRE(images.observe(4,1,42,f,b)&&!images.live(Back,t));
    t=images.ticket(Back);
    REQUIRE(images.observe(5,1,42,f,b,true)&&!images.live(Back,t));
    images.invalidate();
    REQUIRE(!images.ticket(Back).epoch);
    REQUIRE(images.observe(6,1,42,f,b)&&!images.live(Back,t));
}

void negative(){
    Buffer out;
    Images<Buffer> images(out);
    Binding f{1,10,0,565},b{2,20,30,565};
    for(int i=0;i<4;++i){
        REQUIRE(images.observe(1,1,42,f,b,true));
        auto t=images.ticket(Back);
        WriterSink<Buffer> adapter{out,images,1,Back};
        cpu::Surface<WriterSink<Buffer>> s(adapter);
        REQUIRE(s.create(t.target,t.epoch,3,2,true)&&s.acquire(1,8,1,true));
        if(i==0)images.invalidate();
        if(i==1)REQUIRE(images.observe(2,1,42,f,b,true));
        if(i>=2){
            REQUIRE(s.yield(0));
            REQUIRE(s.resume(i==2?-1:0,2,12)==(i==3));
        }
        REQUIRE(!s.write(t.epoch,1,cpu::Glyph,{0,0,1,1},0,0));
    }
    Snapshot<Buffer> state(out);
    REQUIRE(state.accept(1,style(0),false)&&!state.accept(1,style(1),true));
    Snapshot<Buffer> changed(out);
    REQUIRE(!changed.drain(changed.accept(1,style(0),false),style(1)));
    Content<Buffer> tex(out);
    REQUIRE(tex.allocate(7,1)&&tex.update(1,true,true,true,true,false)&&tex.use(1,7,1,1,true,0));
    REQUIRE(tex.update(1,true,false,false,false,true)&&tex.use(1,7,1,1,true,0));
    REQUIRE(!tex.use(1,7,1,2,true,0)&&!tex.use(1,7,1,1,false,0));
    REQUIRE(tex.allocate(7,2)&&!tex.use(1,7,1,1,true,0));
    REQUIRE(tex.update(2,true,true,true,false,false)&&!tex.use(2,7,2,1,true,0));
    REQUIRE(tex.update(2,true,true,true,true,false)&&tex.use(2,7,2,2,true,0));
    REQUIRE(tex.update(2,true,true,false,false,false)&&!tex.use(2,7,2,2,true,0));
    op::Link piece{1,1,session.manager,17,{7,101,24,0,1,0,1,101},op::PieceList,{1,24,1}},key;
    Ordinals<Buffer> ord(out);
    REQUIRE(ord.label(piece,1,key)&&key.role.pieceToken==101);
    REQUIRE(!ord.label(piece,1,key));
    Buffer lost;lost.limit=0;
    Images<Buffer> dead(lost);
    REQUIRE(!dead.observe(1,1,42,f,b)&&!dead.ticket(Back).epoch);
    Compact<Buffer> packed(lost);
    REQUIRE(packed.put(Event{1,Start,{}})&&!packed.finish());
    unsigned char alpha[]={96};
    cpu::Word x=0,y=0xffff;
    REQUIRE(cpu::glyph({&x,1,1,2,true},{0,0,1,1},0,0,1,1,0xf800,alpha,1));
    REQUIRE(cpu::glyph({&y,1,1,2,true},{0,0,1,1},0,0,1,1,0xf800,alpha,1));
    REQUIRE(x!=y);
}

void sampled(){
    ViewWords view{};
    U backing=0x40000;
    bool race=false;
    auto read=[&](U address,U* dst,U length){
        if(length!=4)return false;
        switch(address){
        case 0x10000:*dst=0x007b8d4c;break;
        case 0x13c54:*dst=7;break;
        case 0x17f64:*dst=8;break;
        case 0x13c20:*dst=0x20000;break;
        case 0x13c24:*dst=0x30000;break;
        case 0x20058:*dst=0x50000;break;
        case 0x30058:*dst=backing;if(race)++backing;break;
        default:return false;
        }
        return true;
    };
    REQUIRE(sample(0x10000,read,view)&&view.backStorage==backing);
    auto prior=view;++backing;
    REQUIRE(sample(0x10000,read,view)&&view.back==prior.back&&view.framework==prior.framework&&
            view.backStorage!=prior.backStorage);
    race=true;
    REQUIRE(!sample(0x10000,read,view)&&!view.backStorage);
    REQUIRE(!sample(~0u,read,view));
    Camera camera{1,1,1,1};
    REQUIRE(camera.sameAs(camera)&&!camera.sameAs({1,1,2,1})&&!camera.sameAs({2,1,1,1})&&
            !camera.sameAs({1,1,1,2})&&!camera.sameAs({1,2,1,1}));
    Stage stage;
    stage.issue(7,true,31,1);
    REQUIRE(stage.matches(7,31,1));
    stage.issue(8,false,32,1);
    REQUIRE(stage.cached==8&&!stage.matches(8,32,1)&&!stage.matches(7,31,1));
    stage.issue(8,true,32,1);
    REQUIRE(stage.matches(8,32,1)&&!stage.matches(8,33,1)&&!stage.matches(8,32,2));
}

void order(){
    sampled();
    Buffer out;
    for(U i=0;i<4;++i){
        HardwareOrder<Buffer> a(out,i+1);
        REQUIRE(a.gates(false,false,false));
        REQUIRE(a.record(Tick)&&a.record(BeginAttempt,0)&&a.record(BeginAttempt,1));
        REQUIRE(a.record(Dispatch)&&a.record(EndAttempt,1)&&a.record(Paint)&&a.record(GuardIn,0,41));
        REQUIRE(a.record(Lock,i!=0,42));
        if(i==1){
            // Empty clipped sprite returns after a successful nested lock.
            REQUIRE(a.record(Lock,1,42)&&a.record(Unlock,1,42));
            REQUIRE(!a.record(GuardOut,0,41)&&!a.complete());
            continue;
        }
        if(i==2){REQUIRE(!a.record(Unlock,1,41)&&!a.complete());continue;}
        if(i==3)REQUIRE(a.record(Unlock,1,42));
        REQUIRE(a.record(GuardOut,0,41)&&a.record(EndReturn,1));
        REQUIRE(a.record(Present,0)&&a.record(Post)&&a.record(Complete)&&a.complete());
    }
    HardwareOrder<Buffer> b(out,5),c(out,6),d(out,7),e(out,8),f(out,9),g(out,10);
    REQUIRE(b.gates(true,true,false)&&c.gates(false,false,false)&&d.gates(true,false,false));
    REQUIRE(e.gates(false,false,true)&&f.gates(false,true,false));
    REQUIRE(f.record(Tick)&&f.record(BeginAttempt,1)&&f.record(Dispatch)&&!f.record(Complete,1));
    REQUIRE(!g.record(Tick));
    REQUIRE(b.record(Tick)&&b.record(Dispatch)&&b.record(Complete,1)&&b.complete());
    REQUIRE(c.record(Tick)&&c.record(BeginAttempt,0)&&c.record(Dispatch)&&c.record(EndAttempt,0));
    REQUIRE(c.record(EndReturn,0)&&c.record(Present,1)&&c.record(Post)&&c.record(Complete));
    REQUIRE(d.record(Tick)&&d.record(Dispatch)&&d.record(EndAttempt,0)&&!d.record(Paint));
    REQUIRE(e.record(Tick)&&e.record(BeginAttempt,1)&&e.record(Dispatch)&&e.record(EndAttempt,1));
    REQUIRE(e.record(EndReturn,1)&&e.record(Complete,1)&&e.complete());
}

// A single immediate producer can outlive both a 216-point device batch
// and the 336-input producer flush. Never synthesize a new owner at either.
void intermediate(){
    Buffer out;
    Tracker<Buffer,true> tr(out);
    REQUIRE(tr.begin(1,session.state,{}));
    tr.direct({23,7,1});
    U total=0;
    for(U n:{216u,120u,1u}){
        tr.points(n,0);
        tr.result(tr.call(4,session.state,{Points,n,0},Points,n,0,nullptr),0);
        total+=n;
    }
    tr.endDirect();
    REQUIRE(tr.finish(session.state,{}));
    for(auto e:out.rows)if(e.kind==Piece){
        REQUIRE(e.p[0]==23&&total>=e.p[4]);total-=e.p[4];
    }
    REQUIRE(!total);
    // Two fragments share a parent and one revision. Two accepted passes
    // per placement must survive one device drain, including reused vertices.
    Buffer b;
    op::Intake<Buffer> in(b);
    Ordinals<Buffer> ord(b);
    REQUIRE(in.begin(1,session,batch(0)));
    U n=0;
    for(U i=1;i<=2;++i){
        op::Link link{1,i,session.manager,17,{7,5,24,0,1,0,1,100+i},
                      op::PieceList,{1,24,1}},tagged;
        REQUIRE(ord.label(link,1,tagged)&&in.enter(tagged,outer,batch(n)));
        for(U pass:{2u,1u}){
            REQUIRE(in.select(inner,tagged.arguments,pass,batch(n)));
            REQUIRE(in.before(fan,pass,3,0,7,false,batch(n)));
            REQUIRE(in.after(fan,1,batch(++n)));
            REQUIRE(in.selected(inner,1,batch(n)));
        }
        REQUIRE(in.leave(outer,1,batch(n)));
    }
    unsigned short idx[12]={0,1,2,3,4,5,6,7,8,9,10,11};
    op::Draw draw{1,2,Triangles,0x1c4,base,12,base+op::IndexOffset,12,0x1c};
    REQUIRE(in.request(1,session.state,batch(n),draw,idx,12)&&in.returned(1,0));
    REQUIRE(in.end(session.state,batch(0)));
    U placements=0,parts=0;
    for(auto e:b.rows){
        if(e.kind==Placement){
            ++placements;
            REQUIRE(e.p[1]==7&&e.p[4]==100+placements);
        }
        if(e.kind==Piece){
            REQUIRE(e.p[0]==parts/2+1&&e.p[3]==3*parts&&e.p[5]==3-parts%2);
            ++parts;
        }
    }
    REQUIRE(placements==2&&parts==4);
    // An unsuccessful selection cannot be repaired by a later outer success.
    op::Intake<Buffer> failed(b);
    op::Link l{2,1,session.manager,17,{7,5,24,0,1,0,1,0},op::Primary,{1,24,1}};
    REQUIRE(failed.begin(2,session,batch(0))&&failed.enter(l,outer,batch(0)));
    REQUIRE(failed.select(inner,l.arguments,2,batch(0)));
    REQUIRE(!failed.selected(inner,0,batch(0))&&!failed.leave(outer,1,batch(0)));
    REQUIRE(!failed.end(session.state,batch(0)));
}

void direct(){
    intermediate();
    Buffer out;
    Tracker<Buffer,true> tr(out);
    Queue empty{},tri{Triangles,3,1},points{Points,2,0};
    REQUIRE(tr.begin(1,session.state,empty));
    tr.direct({1,5,1});
    auto a=tr.before(empty,3);
    tr.after(a,true,tri,2,0,false);tr.endDirect();
    tr.direct({2,6,1});
    unsigned short index[]={0,1,2};
    tr.result(tr.call(2,session.state,tri,Triangles,3,3,index),0);
    tr.result(tr.call(5,session.state,empty,Lines,2,0,nullptr),0);
    tr.endDirect();tr.direct({3,7,1});tr.points(2,0);tr.endDirect();
    tr.result(tr.call(1,session.state,points,Points,2,0,nullptr),0);
    REQUIRE(tr.finish(session.state,empty));
    U count=0;
    for(auto e:out.rows)if(e.kind==Piece)REQUIRE(e.p[0]==++count);
    REQUIRE(count==3);
    Tracker<Buffer,true> failed(out);
    REQUIRE(failed.begin(2,session.state,empty));
    failed.direct({4,6,1});
    failed.result(failed.call(5,session.state,empty,Lines,2,0,nullptr),-1);
    failed.endDirect();
    REQUIRE(!failed.finish(session.state,empty)&&(failed.errors&DrawFailed));
}
template<class Sink> void workload(Sink& sink,const std::vector<Input>& data,bool churn){
    writes(sink);
    submit(sink,data.data(),data.size(),churn);
}
void bench(bool churn){
    std::vector<Input> data;
    for(U i=1;i<=1250;++i)data.push_back({1,i,7,1});
    Buffer full,packed;
    full.rows.reserve(50000);packed.rows.reserve(50000);
    using clock=std::chrono::steady_clock;
    double samples[2][41]{};
    for(int i=0;i<43;i++){
        for(int k=0;k<2;k++){
            int j=(i+k)%2;
            auto& buffer=j?packed:full;
            buffer.rows.clear();
            auto start=clock::now();
            if(j){
                Compact<Buffer> sink(buffer);
                workload(sink,data,churn);REQUIRE(sink.finish());
            }else workload(buffer,data,churn);
            auto elapsed=std::chrono::duration<double,std::micro>(clock::now()-start).count();
            if(i>=2)samples[j][i-2]=elapsed;
        }
    }
    for(auto& a:samples)std::sort(a,a+41);
    std::fprintf(stderr,"%d %zu %zu %.3f %.3f %.3f %.3f\n",churn,full.rows.size(),packed.rows.size(),
        samples[0][20],samples[0][38],samples[1][20],samples[1][38]);
    for(const Buffer* b:{&full,&packed})
        REQUIRE(std::fwrite(b->rows.data(),sizeof(Event),b->rows.size(),stdout)==b->rows.size());
}
int main(int argc,char**){
    static_assert(sizeof(void*)==4&&sizeof(Input)==16);
    _setmode(_fileno(stdin),_O_BINARY);_setmode(_fileno(stdout),_O_BINARY);
    if(argc==1){negative();order();direct();bench(false);bench(true);return 0;}
    U length=0;
    REQUIRE(std::fread(&length,sizeof(U),1,stdin)==1&&length&&length<2000000);
    std::vector<Input> data(length);
    REQUIRE(std::fread(data.data(),sizeof(Input),length,stdin)==length&&std::getc(stdin)==EOF);
    Verify sink{data.data(),data.size()};
    submit(sink,data.data(),length,false);
    REQUIRE(sink.pos==length&&sink.pieces==length&&sink.labels==length);
    std::printf("%u %u\n",sink.pieces,sink.requests);
}

// CPU-only x86 tests for the producer. No game modules, no device creation.
#include "source_ranges.h"
#include "source_calls.h"
#include <array>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace sfc_source;
static unsigned checks;
static void expect(bool ok,int line){
    ++checks;
    if(!ok){std::fprintf(stderr,"check %u at %d\n",checks,line);std::exit(1);}
}
#define CHECK(a) expect((a),__LINE__)
struct Memory {
    std::vector<Event> entries;
    unsigned limit=1000;
    bool put(const Event& item){
        if(entries.size()==limit)return false;
        entries.push_back(item);return true;
    }
    size_t hits(unsigned op)const{
        size_t n=0;for(auto& e:entries)n+=e.kind==op;return n;
    }
};
struct Scene {
    Memory output;
    Tracker<Memory> t{output};
    State state{1,1,1};
    Queue q{};
    std::array<unsigned short,216> ix{};
    Scene(){t.begin(1,state,q);}
    void open(U part=1,U owner=7){
        t.enter({owner,part,4},state,q,100);
        t.select(0,q);
    }
    void close(){
        t.selected(true,q);t.leave(true,state,q);
    }
    void flush(U origin=1,int hr=0){
        const auto call=t.call(origin,state,q,q.mode,q.vertices,q.indices(),q.triangles?ix.data():nullptr);
        t.result(call,hr);q={};
    }
    void append(U corners,U material=23,bool reverse=false){
        auto a=t.before(q,corners);
        const U start=q.vertices;
        for(U j=0;j<corners-2;++j){
            auto k=3*(q.triangles+j);
            ix[k]=static_cast<unsigned short>(start);
            ix[k+1]=static_cast<unsigned short>(start+j+(reverse?2:1));
            ix[k+2]=static_cast<unsigned short>(start+j+(reverse?1:2));
        }
        q.mode=Triangles;q.vertices+=corners;q.triangles+=corners-2;
        t.after(a,true,q,material,0,reverse);
    }
};
// The test supplies normalized local identities. No game process is accessed.
static void calls(){
    using namespace sfc_source::op;
    constexpr U m=0x12000,receiver=m+BatchOffset,device=0x31000;
    const Session session{13,m,device,{1,2,3}};
    const Batch b{4,2,receiver+128,Triangles,device};
    const Frame parent{13,m,0x41000,0x4000},child{13,m,0x40f00,0x5000};
    const Role normal{7,3,0x32000,0x52000,20,0,20,0};
    const Role piece{9,4,0x33000,0x53000,20,6,16,3};
    const Role empty{9,4,0x33000,0x53000,20,6,6,3};
    Ticket t{};
    CHECK(capture(session,m,false,b,t)&&t.queue.indices()==6);
    CHECK(capture(session,receiver,true,b,t));
    CHECK(!capture(session,m,true,b,t)&&!capture(session,receiver,false,b,t));
    CHECK(!capture(session,m,false,{4,2,receiver+124,4,device},t));
    CHECK(!capture(session,m,false,{4,2,receiver+128,4,device+1},t));
    CHECK(!capture(session,m,false,{217,0,receiver+32*217,Points,device},t));
    CHECK(capture(session,m,false,{0,0,receiver,~0u,device},t));
    CHECK(capture(session,m,false,{0,0,receiver,Points,device},t));
    CHECK(!capture(session,m,false,{0,0,receiver,Lines,device},t));
    CHECK(!capture({13,~0u,device,{1,2,3}},1,true,b,t));
    const Arguments args{20,0x32000,0xabcdef01};
    for(U k=0;k<4;++k){
        Pair p;
        CHECK(p.list(session,parent,normal,Primary,args));
        CHECK(p.owner().id==7&&p.owner().revision==3&&p.owner().role==Primary);
        CHECK(p.selection(child,2,args));
        CHECK(p.append(2,0,6));
        CHECK(p.selected(child,0xff01));
        CHECK(p.selection(child,1,args));
        CHECK(p.selected(child,1));
        Frame returned=parent;
        unsigned* fields[]{&returned.tid,&returned.manager,&returned.stack,&returned.caller};
        ++*fields[k];
        CHECK(!p.leave(returned,1)&&!p.valid());
    }
    {Pair v;
        CHECK(v.list(session,parent,normal,Overlay,{20,0x52000,0}));
        CHECK(v.selection(child,0,{20,0x52000,0}));
        CHECK(v.append(0,5,3));
        CHECK(v.selected(child,0x10001)&&v.leave(parent,0x12340001)&&v.closed());
    }
    {Pair v;CHECK(!v.leave(parent,1));} // A skip continuation cannot close a list.
    {Pair v;CHECK(v.list(session,parent,empty,PieceList,{0,0x33018,1}));CHECK(v.leave(parent,1));}
    {Pair v;CHECK(!v.list(session,parent,empty,PieceOverlay,{0,0x53018,1}));}
    {Pair v;CHECK(v.list(session,parent,piece,PieceOverlay,{10,0x53018,1}));}
    {Pair v;CHECK(!v.list(session,parent,piece,PieceList,{10,0x33000,1}));}
    {Pair v;CHECK(!v.list(session,parent,piece,PieceList,{11,0x33018,1}));}
    {Pair v;CHECK(!v.list(session,parent,piece,Primary,{10,0x33018,1}));}
    {Pair v;CHECK(!v.list(session,parent,normal,Primary,{20,0x52000,1}));}
    {Pair v;CHECK(!v.list(session,parent,normal,Primary,{20,0x32000,2}));}
    {auto old=normal; old.revision=0;Pair v;CHECK(!v.list(session,parent,old,Primary,args));}
    for(U bad=0;bad<10;++bad){
        Pair v;
        CHECK(v.list(session,parent,normal,Primary,args));
        if(bad==0)v.selection(child,3,args);
        if(bad==1)v.selection(parent,0,args);
        if(bad==2)v.selection(child,1,{20,0x32000,0});
        if(bad==3)v.selection(child,1,{20,0x52000,1});
        if(bad==4){v.selection(child,1,args);v.append(1,4,7);}
        if(bad==5){v.selection(child,2,args);v.append(1,0,7);}
        if(bad==6){v.selection(child,2,args);v.selected(child,0x100);v.leave(parent,1);}
        if(bad==7){v.selection(child,1,args);v.selected(child,1);v.selection(child,2,args);}
        if(bad==8){v.selection(child,1,args);v.selected(parent,1);}
        if(bad==9){v.selection(child,1,args);v.selected(child,1);v.leave(parent,0x100);}
        CHECK(!v.valid()&&!v.closed());
    }
    for(U i=1;i<=4;++i){
        CHECK(arguments(session,b,{i,device,Triangles,0x1c4,receiver,4,receiver+0x1b00,6,0x1c}));
        CHECK(!arguments(session,b,{i,device,Triangles,0x1c4,receiver,4,receiver+0x1b02,6,0x1c}));
        CHECK(!arguments(session,b,{i,device,Triangles,0x1c4,receiver,4,receiver+0x1b00,2,0x1c}));
        CHECK(arguments(session,{3,0,receiver+96,1,device},{i,device,Points,0x1c4,receiver,3,0,0,0x1c}));
    }
    CHECK(arguments(session,{0,0,receiver,~0u,device},{5,device,Lines,0x1c4,0x36000,2,0,0,0xc}));
    CHECK(!arguments(session,b,{5,device,Lines,0x1c4,0x36000,2,0,0,0xc}));
    CHECK(!arguments(session,b,{0,device,Triangles,0x1c4,receiver,4,receiver+0x1b00,6,0x1c}));
}
int main(){
    calls();
    // Native triangle fans use increasing indices even when the projected
    // corners are reversed. Swapping valid triples leaves aggregate counts intact.
    for(U variant=0;variant<6;++variant){
        Memory out;
        Tracker<Memory,true> t{out};
        State state{2,3,4};
        CHECK(t.begin(1,state,{}));
        t.enter({4,1,2},state,{},1);t.select(0,{});
        auto a=t.before({},5);
        const Queue q{Triangles,5,3};
        t.after(a,true,q,2,1,variant==1);
        t.selected(true,q);t.leave(true,state,q);
        unsigned short ix[]{0,1,2,0,2,3,0,3,4};
        if(variant==2)for(U i=0;i<3;++i)std::swap(ix[i],ix[i+3]);
        if(variant==3)std::swap(ix[4],ix[5]);
        if(variant==4)ix[8]=2;
        if(variant==5)ix[6]=1;
        auto id=t.call(1,state,q,Triangles,5,9,ix);
        if(id)t.result(id,0);
        CHECK(t.finish(state,{})==(variant<2));
        CHECK(bool(t.errors&WrongIndex)==(variant>=2));
    }
    U cases=0,drains=0,equals=0;
    for(U earlier=0;earlier<72;++earlier)for(U n=3;n<=12;++n)
    for(U texture=0;texture<2;++texture)for(U accept=0;accept<2;++accept){
        Scene s;
        s.open();
        for(U j=0;j<earlier;++j)s.append(3);
        s.close();
        s.open(2,17);
        // An incoming fan can submit another producer's vertices first.
        auto a=s.t.before(s.q,n);
        bool drain=accept&&earlier&&(texture||earlier+n-2>=72);
        if(drain){s.flush();++drains;}
        if(earlier+n-2==72&&accept)++equals;
        if(accept){
            const U base=s.q.vertices;
            for(U j=0;j<n-2;++j){
                U at=s.q.indices()+3*j;
                for(U i=0;i<3;++i)s.ix[at+i]=static_cast<unsigned short>(base+(i?i+j:0));
            }
            s.q={Triangles,base+n,s.q.triangles+n-2};
        }
        s.t.after(a,accept!=0,s.q,texture?32:23,0,false);
        s.close();
        if(s.q.vertices)s.flush(2);
        CHECK(s.t.finish(s.state,s.q));
        CHECK(s.output.hits(ListEnter)==2&&s.output.hits(ListExit)==2);
        CHECK(s.output.hits(SelectionExit)==2);
        CHECK(s.t.successful==3*(earlier+(accept?n-2:0)));
        CHECK(s.output.hits(Piece)==unsigned(earlier>0)+accept);
        for(auto& e:s.output.entries)if(e.kind==Piece){
            CHECK(e.p[0]==(e.p[1]==1?7u:17u));
            CHECK(e.p[3]==(e.p[1]==1||drain?0:3*earlier));
            CHECK(e.p[4]==(e.p[1]==1?3*earlier:3*(n-2)));
        }
        ++cases;
    }
    CHECK(cases==2880&&drains==765&&equals==20);
    {Scene s;s.open();s.append(5);s.append(4,23,true);s.close();s.flush();
        CHECK(s.t.finish(s.state,s.q)&&s.output.hits(Piece)==2);}
    {Scene s;s.open();s.append(3);s.close();s.open(1,8);s.append(3);
        s.close();s.ix[0]=3;s.flush();CHECK(!s.t.finish(s.state,s.q));}
    {Scene s;s.open();s.append(4);s.close();s.flush(1,-1);
        CHECK(!s.t.finish(s.state,s.q)&&s.t.successful==0);}
    {Scene s;s.open();s.append(3);s.close();s.state.target=2;s.flush();
        CHECK(!s.t.finish(s.state,s.q));}
    {Scene s;s.open();s.append(3);s.close();s.q={};CHECK(!s.t.finish(s.state,s.q));}
    {Scene s;s.open();s.append(3);s.close();s.flush(0);CHECK(!s.t.finish(s.state,s.q));}
    {Scene s;s.t.enter({7,1,3},s.state,s.q,2);s.t.select(2,s.q);s.t.selected(false,s.q);
        s.t.select(1,s.q);s.append(3);s.close();s.flush();
        CHECK(s.output.hits(SelectionExit)==2&&!s.t.finish(s.state,s.q));}
    {Scene s;s.t.enter({7,1,3},s.state,s.q,0);s.t.leave(true,s.state,s.q);
        CHECK(s.t.finish(s.state,s.q)&&s.output.hits(Piece)==0&&s.output.hits(ListExit)==1);}
    {Scene s;s.open();CHECK(!s.t.finish(s.state,s.q));}
    {Scene s;s.t.leave(true,s.state,s.q);CHECK(!s.t.finish(s.state,s.q));}
    {Scene s;s.output.limit=1;s.open();s.close();CHECK(!s.t.finish(s.state,s.q));}
    {Scene s;s.open();auto a=s.t.before(s.q,4);s.t.after(a,true,{Triangles,3,2},11,0,false);
        CHECK(!s.t.finish(s.state,s.q));}
    {Scene s;s.open();auto a=s.t.before(s.q,4);s.t.after(a,false,{Triangles,4,2},11,0,false);
        CHECK(!s.t.finish(s.state,s.q));}
    {Scene s;s.open();s.append(3);s.close();s.flush(2);
        s.t.direct({4,7,1});s.t.points(216,1);s.q={Points,216,0};s.flush(4);
        auto c=s.t.call(5,s.state,{},Lines,2,0,nullptr);s.t.result(c,0);s.t.endDirect();
        CHECK(s.t.finish(s.state,s.q)&&s.output.hits(Request)==3&&s.t.successful==3);}
    std::printf("source ranges checks=%u cases=%u drains=%u equality=%u\n",checks,cases,drains,equals);
}

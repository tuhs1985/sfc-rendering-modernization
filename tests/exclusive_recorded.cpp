// Replay projected ship geometry from a verified pose, with a known partial
// UI submission, synthetic shield and destination-dependent surface writing.
// Never link this test module into the observer or SFC.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <ddraw.h>
#include <d3d.h>
#include <wrl/client.h>
#include <algorithm>
#include <array>
#include <bit>
#include <iostream>
#include <fstream>
#include <vector>
#include <stdexcept>
#include <cstring>
#include "paired_translated.h"
#include "exclusive_span.h"
#include "exclusive_hal.h"
using Microsoft::WRL::ComPtr;
using namespace trial;
using U=unsigned;
using Point=D3DTLVERTEX;
static_assert(sizeof(Point)==32);
#include "hal_helpers.inc"
struct Input {U frame,mission,owners,x,y,width,height;};
struct Ship {U owner,revision,n;};
struct Packet {
    List plan{};
    std::vector<Point> vertices;
    bool transparent=false;
};
constexpr U width=1920,height=1080;
struct Answer {Record proof;U differences[8];};
static_assert(sizeof(Answer)==152);

std::vector<Point> quad(float x,float y,float w,float h,float z,DWORD color){
    std::vector<Point> points;
    for(int i:{0,1,2,2,1,3}){
        Point v{};
        v.sx=x+((i&1)?w:0);v.sy=y+((i&2)?h:0);v.sz=z;v.rhw=1;v.color=color;
        points.push_back(v);
    }
    return points;
}
void append(Packet& p,const Point* begin,unsigned n,U epoch,Role role){
    if(p.plan.count>=2||!n||n%3||n>222||p.plan.indices>222-n)throw std::runtime_error("Bad range");
    p.plan.spans[p.plan.count++]={epoch,p.plan.indices,n,role};
    p.plan.indices+=n;
    p.vertices.insert(p.vertices.end(),begin,begin+n);
}
void whole(std::vector<Packet>& commands,const std::vector<Point>& pts,U epoch,Role role,bool blend){
    Packet& p=commands.emplace_back();p.transparent=blend;
    append(p,pts.data(),U(pts.size()),epoch,role);
}

static uint64_t now(){
    LARGE_INTEGER stamp{};QueryPerformanceCounter(&stamp);
    return stamp.QuadPart;
}
int main(int argc,char** argv) try {
    const bool cost=argc==2&&std::strcmp(argv[1],"--time")==0;
    if(argc!=1&&!cost)return 2;
#include "hal_setup.inc"
    auto obtain=module?std::bit_cast<Probe*(*)()>(GetProcAddress(module,"HardwareFixture")):nullptr;
    if(!obtain)throw std::runtime_error("Missing SDK instrument");
    auto& test=*obtain();
    if(cost)test.monitor=1;
    auto state=[&](D3DRENDERSTATETYPE type,DWORD value){check(dev->SetRenderState(type,value),"state");};
    state(D3DRENDERSTATE_CULLMODE,D3DCULL_NONE);
    state(D3DRENDERSTATE_ZFUNC,D3DCMP_LESSEQUAL);
    state(D3DRENDERSTATE_ZENABLE,TRUE);
    WORD ix[222]{};
    for(U i=0;i<222;i++)ix[i]=WORD(i);
    auto marker=[&](){
        check(dev->BeginScene(),"barrier");
        auto m=quad(350,120,10,10,.15f,0xff888888);
        check(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,m.data(),6,ix,6,0),"marker");
        check(dev->EndScene(),"barrier end");
    };
    marker();
    std::ifstream stream("ships.bin",std::ios::binary);
    std::ofstream out(cost?"cost.bin":"proof.bin",std::ios::binary);
    auto load=[&](void* data,U n){if(!stream.read(static_cast<char*>(data),n))throw std::runtime_error("Truncated projection");};
    char prefix[8]{};
    load(prefix,8);
    if(std::memcmp(prefix,"SFCBSHP1",8))throw std::runtime_error("Version");
    out.write(cost?"SFCBTIM2":prefix,8);
    U identity=0,last=0;
    for(U j=0;j<8;++j){
        Input input{};
        load(&input,sizeof(input));
        if(input.frame<=last||input.owners<1||input.owners>2||input.mission!=1+j/4||
           input.width>width||!input.width||input.x>width-input.width||
           input.height>height||!input.height||input.y>height-input.height)throw std::runtime_error("Pose order");
        last=input.frame;
        std::vector<Packet> world;
        U total=0;
        for(U i=0;i<input.owners;i++){
            Ship s{};load(&s,sizeof(s));
            if(!s.owner||!s.revision||!s.n||s.n%3||s.n>131072)throw std::runtime_error("Ship projection");
            std::vector<Point> vertices(s.n);
            load(vertices.data(),s.n*U(sizeof(Point)));
            total+=s.n;
            for(U index=0;index<s.n;index+=216){
                Packet& part=world.emplace_back();
                append(part,vertices.data()+index,(std::min)(216u,s.n-index),input.frame,World);
            }
        }
        // Deliberately share one source call between UI and a ship. Reverse
        // the order independently of which owner led this scene.
        auto icon=quad(940.f+float(j)*4,519,97,68,.01f,0xff20d881);
        if(j%2){
            Packet& mixed=world.front();
            auto old=mixed.vertices;
            mixed={};
            append(mixed,icon.data(),6,input.frame,Interface);
            append(mixed,old.data(),U(old.size()),input.frame,World);
        }else append(world.back(),icon.data(),6,input.frame,Interface);
        whole(world,quad(660,580,820,23,.04f,0x7072c0ff),input.frame,World,true);
        auto control=quad(245,70,53,61,.03f,0xff172a47);
        whole(world,control,input.frame,Interface,false);
        auto bar=quad(247,109,40,14,.01f,0x90d4b011);
        whole(world,bar,input.frame,Interface,true);
        std::vector<Packet> ui;
        whole(ui,icon,input.frame,Interface,false);
        whole(ui,control,input.frame,Interface,false);
        whole(ui,bar,input.frame,Interface,true);
        constexpr Mode controls[]={Full,Plain,Selective,Stale,After};
        // Two warmups and twelve measured pairs per view. Rotate the order
        // so no role or observation level always runs first.
        for(U trial=0;trial<(cost?84u:5u);++trial){
            const U index=(trial%6+trial/6+j)%6;
            if(cost)test.monitor=1+index/3;
            const Mode mode=cost?Mode(index%3):controls[trial];
            const bool independent=mode==Plain;
            auto& commands=independent?ui:world;
            std::vector<List> plan;
            for(auto& part:commands)plan.push_back(part.plan);
            if(mode==Stale)--plan.back().spans[0].epoch;
            bool filter=(mode==Selective||mode==Stale)&&eligible(plan.data(),U(plan.size()),input.frame);
            Answer a{};
            Record& rec=a.proof;
            rec.view=input.frame;rec.style=input.mission;rec.mode=mode;rec.epoch=++identity;
            rec.hash=2166136261u;rec.admitted=U(filter);
            if(!test.begin(mode))throw std::runtime_error("GPU statistics unavailable");
            vp.dwX=vp.dwY=0;vp.dwWidth=width;vp.dwHeight=height;
            check(view->SetViewport2(&vp),"reset");
            check(dev->SetCurrentViewport(view.Get()),"view");
            D3DRECT box{0,0,width,height};
            check(view->Clear2(1,&box,D3DCLEAR_TARGET|D3DCLEAR_ZBUFFER,0xff172840,1,0),"clear");
            vp.dwX=input.x;vp.dwY=input.y;vp.dwWidth=input.width;vp.dwHeight=input.height;
            check(view->SetViewport2(&vp),"fleet");
            check(dev->SetCurrentViewport(view.Get()),"camera");
            check(dev->BeginScene(),"begin");
            for(U i=0;i<commands.size();i++){
                auto& p=commands[i];
                auto& l=plan[i];
                ++rec.visited;
                state(D3DRENDERSTATE_ZWRITEENABLE,!p.transparent);
                state(D3DRENDERSTATE_ALPHABLENDENABLE,p.transparent);
                if(p.transparent){
                    state(D3DRENDERSTATE_SRCBLEND,D3DBLEND_SRCALPHA);
                    state(D3DRENDERSTATE_DESTBLEND,D3DBLEND_INVSRCALPHA);
                }
                auto bytes=reinterpret_cast<const BYTE*>(p.vertices.data());
                if(!cost)for(size_t b=0;b<sizeof(Point)*p.vertices.size();b++)rec.hash=(rec.hash^bytes[b])*16777619u;
                auto issue=[&](U base,U n){
                    ++rec.called;rec.indices+=n;
                    if(l.count==2&&n==6)++rec.mixed;
                    return SUCCEEDED(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,
                                p.vertices.data(),l.indices,ix+base,n,0));
                };
                if(!submit(l,filter,issue,rec.omitted))throw std::runtime_error("Partial command");
            }
            check(dev->EndScene(),"end");
            if(!independent && rec.indices+rec.omitted!=total+24)throw std::runtime_error("Index balance");
            DDSURFACEDESC2 m{};m.dwSize=sizeof(m);
            if(cost)test.clock.beforeLock=now();
            check(image->Lock(nullptr,&m,DDLOCK_WAIT,nullptr),"surface");
            if(cost)test.clock.locked=now();
            if(!m.lpSurface||m.lPitch<3840||m.dwWidth!=width||m.dwHeight!=height||
                m.ddpfPixelFormat.dwRGBBitCount!=16)throw std::runtime_error("Map extent");
            auto* base=static_cast<BYTE*>(m.lpSurface);
            TranslatedCheck::Edit edit{};
            label(base+LONG(499*m.lPitch)+1812,m.lPitch,6,0,edit);
            for(int y=522;y<556;y++)for(int x=910;x<1050;x++){
                auto& v=reinterpret_cast<WORD*>(base+y*m.lPitch)[x];
                v=WORD(v^0x31fu);
                ++rec.edited;
            }
            check(image->Unlock(nullptr),"unlock");
            test.barrier=1;
            marker();
            if(!test.finish(&rec.gpu,a.differences,a.differences+4)||IsWindowVisible(window))
                throw std::runtime_error("Incomplete hidden GPU comparison");
            if(cost){
                out.write(reinterpret_cast<const char*>(&rec),sizeof(rec));
                out.write(reinterpret_cast<const char*>(&test.monitor),sizeof(test.monitor));
                out.write(reinterpret_cast<const char*>(&test.clock),sizeof(test.clock));
            }else out.write(reinterpret_cast<const char*>(&a),sizeof(a));
        }
    }
    test.close();
    out.close();
    if(!out||stream.peek()!=EOF)throw std::runtime_error("Bad proof extent");
    std::cout<<"Recorded complete "<<identity<<"\n";
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}

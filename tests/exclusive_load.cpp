// Match the number of translated submissions, not the shape or cost of a ship.
// All GPU verification is performed outside the timed CPU interval.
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
#include "exclusive_hal.h"
using Microsoft::WRL::ComPtr;
using namespace trial;
using U=unsigned;
using Point=D3DTLVERTEX;
static_assert(sizeof(Point)==32);
#include "hal_helpers.inc"
std::vector<Point> quad(float x,float y,float w,float h,float z,DWORD color){
    std::vector<Point> points;
    for(int i:{0,1,2,2,1,3}){
        Point v{};
        v.sx=x+((i&1)?w:0);v.sy=y+((i&2)?h:0);v.sz=z;v.rhw=1;v.color=color;
        points.push_back(v);
    }
    return points;
}
static uint64_t now(){
    LARGE_INTEGER stamp{};QueryPerformanceCounter(&stamp);
    return stamp.QuadPart;
}
#ifdef SFC_INTERVAL_TEST
struct Pause {
    // Only this synthetic app changes arrival spacing. No timer resolution
    // changes and no modification of the renderer's deadline or settings.
    HANDLE timer=CreateWaitableTimerExW(nullptr,nullptr,0x2,TIMER_MODIFY_STATE|SYNCHRONIZE);
    uint64_t begin{},end{};
    void hold(U ms){
        LARGE_INTEGER due{};
        due.QuadPart=-10000*LONGLONG(ms);
        begin=now();
        if(ms && (!timer||!SetWaitableTimer(timer,&due,0,nullptr,nullptr,FALSE)||
                  WaitForSingleObject(timer,1000)!=WAIT_OBJECT_0))
            throw std::runtime_error("High resolution arrival interval failed");
        end=now();
    }
    ~Pause(){if(timer)CloseHandle(timer);}
};
#endif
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
    if(!cost)return 2;
    std::ifstream stream("ships.bin",std::ios::binary);
    std::ofstream out("load.bin",std::ios::binary);
    U draws[4]{};
    if(!stream.read(reinterpret_cast<char*>(draws),sizeof(draws))||stream.peek()!=EOF)return 3;
#ifdef SFC_INTERVAL_TEST
    Pause pause;
    constexpr U delays[4]{0,3,7,12};
    out.write("SFCBGAP1",8);
#else
    out.write("SFCBLD01",8);
#endif
    for(U rep=0;rep<84;rep++)for(U slot=0;slot<4;slot++)for(U pass=0;pass<2;pass++){
        U id=(slot+rep)%4, n=draws[id]-2;
        if(n==0||n>2048)return 4;
        auto vertices=quad(400,200,4,4,.45f,0xff456789);
#ifdef SFC_INTERVAL_TEST
        const U within=(rep+id+pass)%2;
        test.monitor=2;
        const auto initial=now();
        if(!within)pause.hold(delays[id]);
#else
        test.monitor=1+((rep+id+pass)%2);
#endif
        if(!test.begin(Full))throw std::runtime_error("Uninitialized reader");
        D3DRECT box{0,0,1920,1080};
        check(view->Clear2(1,&box,D3DCLEAR_TARGET|D3DCLEAR_ZBUFFER,0xff172840,1.f,0),"clear");
        auto mark=now();
        check(dev->BeginScene(),"begin");
        for(U i=0;i<n;i++){
            // Alternate states defeat the translator's adjacent batch merging.
            state(D3DRENDERSTATE_ZWRITEENABLE,(i&1)?TRUE:FALSE);
            check(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,
                vertices.data(),6,ix,6,0),"quad");
        }
        check(dev->EndScene(),"end");
        DDSURFACEDESC2 m{};m.dwSize=sizeof(m);
#ifdef SFC_INTERVAL_TEST
        if(within)pause.hold(delays[id]);
#endif
        test.clock.beforeLock=now();
        check(image->Lock(nullptr,&m,DDLOCK_WAIT,nullptr),"lock");
        test.clock.locked=now();
        if(!m.lpSurface||m.ddpfPixelFormat.dwRGBBitCount!=16||m.lPitch<3840)return 5;
        *static_cast<WORD*>(m.lpSurface)=0xfb35u;
        check(image->Unlock(nullptr),"unlock");
        test.barrier=1;
        marker();
        Stats stats{};
        U unused[8]{};
        if(!test.finish(&stats,unused,unused+4)||IsWindowVisible(window))return 6;
        U prefix[4]{id,n,rep,test.monitor};
        out.write(reinterpret_cast<const char*>(prefix),sizeof(prefix));
        out.write(reinterpret_cast<const char*>(&stats),sizeof(stats));
        out.write(reinterpret_cast<const char*>(&mark),sizeof(mark));
        out.write(reinterpret_cast<const char*>(&test.clock),sizeof(test.clock));
#ifdef SFC_INTERVAL_TEST
        const uint64_t stamps[]{initial,test.clock.complete,pause.begin,pause.end};
        out.write(reinterpret_cast<const char*>(stamps),sizeof(stamps));
#endif
    }
    test.close();
    out.close();
    if(!out)throw std::runtime_error("Incomplete timings");
    std::cout<<"Recorded complete 672\n";
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}

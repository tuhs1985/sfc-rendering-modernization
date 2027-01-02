// Isolated Device3 HAL. The setup and antialiased 565 label come from the
// pinned paired_translated.cpp control. No game, visible window or user input.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <ddraw.h>
#include <d3d.h>
#include <wrl/client.h>
#include <bit>
#include <array>
#include <cstring>
#include <iostream>
#include <fstream>
#include <vector>
#include <stdexcept>
#include "paired_translated.h"
#include "exclusive_span.h"
#include "exclusive_hal.h"
using Microsoft::WRL::ComPtr;
using namespace trial;
#include "hal_helpers.inc"
struct Face{float x,y,w,h,z;DWORD colour;};
void quad(D3DTLVERTEX* v,Face a){
    for(int i=0;i<4;i++){
        v[i].sx=a.x+((i&1)?a.w:0);v[i].sy=a.y+((i&2)?a.h:0);
        v[i].sz=a.z;v[i].rhw=1;v[i].color=a.colour;
    }
}
int main() try {
#include "hal_setup.inc"
    auto obtain=module?std::bit_cast<Probe*(*)()>(GetProcAddress(module,"HardwareFixture")):nullptr;
    if(!obtain)throw std::runtime_error("Missing hardware observer");
    auto& test=*obtain();
    auto state=[&](D3DRENDERSTATETYPE type,DWORD value){check(dev->SetRenderState(type,value),"state");};
    state(D3DRENDERSTATE_CULLMODE,D3DCULL_NONE);
    state(D3DRENDERSTATE_ZFUNC,D3DCMP_LESSEQUAL);
    state(D3DRENDERSTATE_ZENABLE,TRUE);
    auto marker=[&](){
        check(dev->BeginScene(),"begin barrier");
        D3DTLVERTEX v[4]{};
        quad(v,{58,2,4,4,0.1f,0xff002040});
        WORD ix[]{0,1,2,2,1,3};
        check(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,v,4,ix,6,0),"barrier");
        check(dev->EndScene(),"end barrier");
    };
    marker();
    if(IsWindowVisible(window))throw std::runtime_error("Unexpected visible surface");
    std::ofstream out("hal.bin",std::ios::binary);
    out.write("SFCBHAL1",8);
    std::vector<char> firstFrame(Samples*8),lastFrame(Samples*8);
    unsigned epoch=0;
    const DWORD colors[]={0xff182838,0xffc8e0e8,0xff504068};
    for(unsigned viewCase=0;viewCase<3;++viewCase)for(unsigned style=0;style<3;++style)
    for(unsigned m=0;m<ModeCount;++m){
        const Mode mode=Mode(m);
        const bool reversed=(style+viewCase)%2==1;
        const UINT serial=++epoch;
        // Synthetic truth precedes the first submitted index. Do not derive
        // this metadata from translated addresses, triangle sizes or colours.
        List commands[]={
            {12,2,{{serial,0,6,reversed?Interface:World},{serial,6,6,reversed?World:Interface}}},
            {6,1,{{serial,0,6,World},{}}}, // tinted transparent shield
            {6,1,{{serial,0,6,World},{}}}, // fully clipped world geometry
            {6,1,{{serial,0,6,Interface},{}}}, // inset, front
            {6,1,{{serial,0,6,Interface},{}}}, // overlapping geometry, behind
            {6,1,{{serial,0,6,Interface},{}}}  // overlay
        };
        if(mode==Missing)commands[0].count=1;
        if(mode==Stale)commands[5].spans[0].epoch--;
        if(mode==Dependent)commands[4].spans[0].role=NeedsWorld;
        const bool requested=mode!=Full&&mode!=Plain&&mode!=After;
        const bool filter=requested&&eligible(commands,_countof(commands),serial);
        Record rec{viewCase,style,m,serial,0,2166136261u,0,0,0,0,UINT(filter),0,{}};
        if(!test.begin(mode)){std::cerr<<"no start "<<epoch<<" "<<test.error<<"\n";return 2;}
        vp.dwX=0;vp.dwY=0;vp.dwWidth=64;vp.dwHeight=48;
        check(view->SetViewport2(&vp),"reset viewport");
        check(dev->SetCurrentViewport(view.Get()),"activate viewport");
        D3DRECT area{0,0,64,48};
        check(view->Clear2(1,&area,D3DCLEAR_TARGET|D3DCLEAR_ZBUFFER,colors[style],1,0),"clear");
        if(viewCase){
            vp.dwX=viewCase==1?6:0;vp.dwY=2;
            vp.dwWidth=64-vp.dwX;vp.dwHeight=viewCase==1?46:39;
            check(view->SetViewport2(&vp),"viewport");
            check(dev->SetCurrentViewport(view.Get()),"active viewport");
        }
        check(dev->BeginScene(),"begin");
        const Face ship={1.f+viewCase*4,4,49,36,.65f,0xffa01808};
        const Face ui={8.f-2*viewCase,11.f+viewCase*2,8,16,.12f,0xff80f030};
        const Face faces[]={reversed?ui:ship,reversed?ship:ui,{2,23,51,13,.36f,0x904020c0},
                            {93,94,16,10,.1f,0xfff04080},{46,7,7,8,.08f,0xff4858ff},
                            {43,6,13,12,.10f,0xff17c060},{12,22.f+viewCase*9,43,4,.04f,0x90d04850}};
        for(unsigned j=0;j<_countof(commands);j++){
            const bool blend=j==1||j==5;
            state(D3DRENDERSTATE_ZWRITEENABLE,!blend);
            state(D3DRENDERSTATE_ALPHABLENDENABLE,blend);
            if(blend){
                state(D3DRENDERSTATE_SRCBLEND,D3DBLEND_SRCALPHA);
                state(D3DRENDERSTATE_DESTBLEND,D3DBLEND_INVSRCALPHA);
            }
            D3DTLVERTEX verts[8]{};
            quad(verts,faces[j?j+1:0]);if(!j)quad(verts+4,faces[1]);
            WORD ix[]={0,1,2,2,1,3,4,5,6,6,5,7};
            ++rec.visited;
            for(auto byte:std::bit_cast<std::array<unsigned char,sizeof(verts)>>(verts))
                rec.hash=(rec.hash^byte)*16777619u;
            auto issue=[&](UINT offset,UINT count){
                if(offset>12||count>12-offset)return false;
                if(!j&&count==6)++rec.mixed;
                ++rec.called;rec.indices+=count;
                if(mode==Swapped&&!j)offset=6-offset;
                return SUCCEEDED(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,verts,
                                                         j?4:8,ix+offset,count,0));
            };
            if(mode==Plain){
                // Independent interface-only recipe, never uses the removal plan.
                if((!j&&!issue(reversed?0:6,6))||(j>=3&&!issue(0,6)))return 3;
                if(j<=2)rec.omitted+=6;
            }else if(!submit(commands[j],filter,issue,rec.omitted))return 4;
            if(mode==Clipped&&j==2){
                // A deliberately unaccounted source call outside the viewport.
                check(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,verts,4,ix,6,0),"rogue");
            }
        }
        check(dev->EndScene(),"end");
        DDSURFACEDESC2 mapped{};mapped.dwSize=sizeof(mapped);
        check(image->Lock(nullptr,&mapped,DDLOCK_WAIT,nullptr),"HUD lock");
        if(!mapped.lpSurface||mapped.ddpfPixelFormat.dwRGBBitCount!=16||
           mapped.dwWidth!=64||mapped.dwHeight!=48||mapped.lPitch<128)throw std::runtime_error("HUD format");
        auto* base=static_cast<BYTE*>(mapped.lpSurface);
        std::array<WORD,64*48> before{},after{};
        auto observe=[&](auto& words){for(int y=0;y<48;y++)std::memcpy(words.data()+y*64,base+mapped.lPitch*y,128);};
        observe(before);
        TranslatedCheck::Edit edit{};
        label(base,mapped.lPitch,5+style,0,edit);
        // Include a destination-dependent write and a no-change store.
        for(int y=32;y<36;++y)for(int x=12;x<22;++x){
            auto& word=reinterpret_cast<WORD*>(base+y*mapped.lPitch)[x];
            word=WORD(word^0x3ffu);
        }
        volatile WORD* same=reinterpret_cast<WORD*>(base+mapped.lPitch*19);
        same[42]=same[42];
        observe(after);
        for(unsigned i=0;i<before.size();++i)rec.edited+=before[i]!=after[i];
        check(image->Unlock(nullptr),"HUD unlock");
        test.barrier=1;
        marker();
        if(!test.finish(&rec.gpu,firstFrame.data(),lastFrame.data())){
            std::cerr<<"missing end "<<epoch<<" err="<<test.error<<"\n";return 5;
        }
        out.write(reinterpret_cast<const char*>(&rec),sizeof(rec));
        for(auto* words:{&before,&after})out.write(reinterpret_cast<const char*>(words->data()),sizeof(before));
        for(auto* data:{&firstFrame,&lastFrame})out.write(data->data(),Samples*8);
        if(!out||IsWindowVisible(window))throw std::runtime_error("Output or visibility");
    }
    test.close();
    out.close();
    if(!out)throw std::runtime_error("Trace incomplete");
    std::cout<<"Hardware completed "<<epoch<<" trials\n";
    return 0;
}catch(const std::exception& ex){std::cerr<<ex.what()<<'\n';return 1;}

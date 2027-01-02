// Offscreen Device3 HAL. No game, visible window, desktop blit or input.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <ddraw.h>
#include <d3d.h>
#include <wrl/client.h>
#include <bit>
#include <iostream>
#include <fstream>
#include <vector>
#include <stdexcept>
#include "paired_translated.h"

using Microsoft::WRL::ComPtr;
void check(HRESULT hr,const char* op){
    if(FAILED(hr)){std::cerr<<op<<" hr="<<std::hex<<hr<<"\n";throw std::runtime_error(op);}
}

// Known commands for an artificial six-column letter. The CPU draws its
// strokes directly into the original translated surface, in painter order.
// No font data from the client or assumption about its blending arithmetic.
void label(BYTE* target,LONG pitch,UINT hud,WORD match,TranslatedCheck::Edit& e){
    const bool crop=hud==5;
    e={0,0,64,48,hud==6?4u:hud==7?5u:3u,hud==8?match:0xfff6u,16,crop?14u:15u,
       {0xcffa40,0xff48fa,0xff03ff,0xff48fa,0xfffa40,0xff2000,0xeb1000,0}};
    if(crop){e.left=17;e.right=21;e.top=15;e.bottom=20;}
    auto emit=[&](bool shadow){
        UINT source=shadow?0x0842:e.word;
        for(UINT row=0;row<7;row++)for(UINT col=0;col<6;col++){
            UINT x=e.glyphX+col+shadow,y=e.glyphY+row+shadow;
            if(x<e.left||x>=e.right||y<e.top||y>=e.bottom)continue;
            UINT weight=(e.coverage[row]>>(4*(5-col)))&15;
            if(shadow)weight/=2;
            if(!weight)continue;
            auto& dst=reinterpret_cast<WORD*>(target+pitch*y)[x];
            auto component=[&](UINT shift,UINT mask){
                UINT old=(dst>>shift)&mask,ink=(source>>shift)&mask;
                return ((old*(15-weight)+ink*weight+7)/15)<<shift;
            };
            dst=WORD(component(11,31)|component(5,63)|component(0,31));
        }
    };
    if(hud==6)emit(true);
    emit(false);
    if(hud==7)emit(true);
}

int main() try {
    auto dxgi=LoadLibraryW(L".\\dxgi.dll");
    auto direct=LoadLibraryW(L".\\DDraw.dll");
    if(!direct||!dxgi)throw std::runtime_error("Missing test dependencies");
    auto create=std::bit_cast<decltype(&DirectDrawCreate)>(GetProcAddress(direct,"DirectDrawCreate"));
    if(!create)throw std::runtime_error("No DirectDraw");
    HWND window=CreateWindowExW(0,L"STATIC",L"Layer test",WS_POPUP,0,0,64,48,nullptr,nullptr,nullptr,nullptr);
    if(!window)throw std::runtime_error("Hidden client");
    ComPtr<IDirectDraw> first;
    check(create(nullptr,&first,nullptr),"DDraw");
    ComPtr<IDirectDraw4> dd;
    check(first->QueryInterface(IID_IDirectDraw4,reinterpret_cast<void**>(dd.GetAddressOf())),"DDraw4");
    check(dd->SetCooperativeLevel(window,DDSCL_NORMAL),"cooperative");
    ComPtr<IDirect3D3> d3;
    check(dd->QueryInterface(IID_IDirect3D3,reinterpret_cast<void**>(d3.GetAddressOf())),"D3D3");
    DDSURFACEDESC2 desc{};
    desc.dwSize=sizeof(desc);
    desc.dwFlags=DDSD_CAPS|DDSD_WIDTH|DDSD_HEIGHT|DDSD_PIXELFORMAT;
    desc.dwWidth=64;desc.dwHeight=48;
    desc.ddsCaps.dwCaps=DDSCAPS_OFFSCREENPLAIN|DDSCAPS_3DDEVICE|DDSCAPS_VIDEOMEMORY;
    auto& fmt=desc.ddpfPixelFormat;
    fmt.dwSize=sizeof(fmt);fmt.dwFlags=DDPF_RGB;fmt.dwRGBBitCount=16;
    fmt.dwRBitMask=0xf800;fmt.dwGBitMask=0x7e0;fmt.dwBBitMask=0x1f;
    ComPtr<IDirectDrawSurface4> image,z;
    check(dd->CreateSurface(&desc,&image,nullptr),"RGB565 target");
    desc.ddsCaps.dwCaps=DDSCAPS_ZBUFFER|DDSCAPS_VIDEOMEMORY;
    fmt={};fmt.dwSize=sizeof(fmt);fmt.dwFlags=DDPF_ZBUFFER;fmt.dwZBufferBitDepth=16;fmt.dwZBitMask=0xffff;
    check(dd->CreateSurface(&desc,&z,nullptr),"Z");
    check(image->AddAttachedSurface(z.Get()),"attach Z");
    ComPtr<IDirect3DDevice3> dev;
    check(d3->CreateDevice(IID_IDirect3DHALDevice,image.Get(),&dev,nullptr),"HAL");
    ComPtr<IDirect3DViewport3> view;
    check(d3->CreateViewport(&view,nullptr),"viewport");
    check(dev->AddViewport(view.Get()),"add");
    D3DVIEWPORT2 vp{};
    vp.dwSize=sizeof(vp);vp.dwWidth=64;vp.dwHeight=48;vp.dvClipX=-1;vp.dvClipY=1;
    vp.dvClipWidth=vp.dvClipHeight=2;vp.dvMaxZ=1;
    check(view->SetViewport2(&vp),"set");
    check(dev->SetCurrentViewport(view.Get()),"current");
    auto module=GetModuleHandleW(L"Split.addon32");
    auto obtain=module?std::bit_cast<TranslatedCheck*(*)()>(GetProcAddress(module,"SplitFixture")):nullptr;
    if(!obtain)throw std::runtime_error("No SDK observer");
    auto& test=*obtain();
    auto state=[&](D3DRENDERSTATETYPE type,DWORD value){check(dev->SetRenderState(type,value),"state");};
    state(D3DRENDERSTATE_CULLMODE,D3DCULL_NONE);
    state(D3DRENDERSTATE_ZFUNC,D3DCMP_LESSEQUAL);
    state(D3DRENDERSTATE_ZENABLE,TRUE);
    auto surface=[&](unsigned step,float x,float y,float w,float h,float depth,DWORD colour,unsigned effect=0){
        test.step=step*10;
        state(D3DRENDERSTATE_ZWRITEENABLE,!effect);
        state(D3DRENDERSTATE_ALPHABLENDENABLE,effect);
        if(effect){state(D3DRENDERSTATE_SRCBLEND,effect==2?D3DBLEND_SRCALPHA:D3DBLEND_ONE);state(D3DRENDERSTATE_DESTBLEND,effect==2?D3DBLEND_INVSRCALPHA:D3DBLEND_ONE);}
        D3DTLVERTEX v[4]{};
        for(int i=0;i<4;i++){
            v[i].sx=x+((i&1)?w:0);v[i].sy=y+((i&2)?h:0);
            v[i].sz=depth;v[i].rhw=1;v[i].color=colour;
        }
        WORD indices[]{0,1,2,2,1,3};
        test.step++;
        check(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,v,4,indices,6,0),"quad");
    };
    std::ofstream out("scenes.bin",std::ios::binary);
    out.write("SFC51RT4",8);
    std::vector<char> original(test.Bytes),selected(test.Bytes),prior(test.Bytes),alternate(test.Bytes);
    WORD match=0;
    for(unsigned viewCase=0;viewCase<3;++viewCase)for(unsigned hud=0;hud<9;++hud)
    for(unsigned mode=0;mode<=TranslatedCheck::ExpiredSpan;++mode){
    test.mode=mode;
    ++test.epoch;
    test.batch={};
    test.n=test.error=test.mask=test.issued=test.rejected=0;
    vp.dwX=0;vp.dwWidth=64;vp.dwHeight=48;
    check(view->SetViewport2(&vp),"full viewport");
    check(dev->SetCurrentViewport(view.Get()),"clear viewport");
    D3DRECT area{0,0,64,48};
    test.step=1;
    check(view->Clear2(1,&area,D3DCLEAR_TARGET|D3DCLEAR_ZBUFFER,0xff182838,1,0),"clear");
    if(viewCase==2){
        vp.dwX=4;vp.dwWidth=60;vp.dwHeight=40;
        check(view->SetViewport2(&vp),"move viewport");
        check(dev->SetCurrentViewport(view.Get()),"active viewport");
    }
    check(dev->BeginScene(),"begin");
    const bool batch=mode>=TranslatedCheck::BatchMirror;
    const bool reversed=mode==TranslatedCheck::ShipFirst;
    auto fence=[&](unsigned id){
        test.step=id;
        DWORD old=0,now=0;
        check(dev->GetRenderState(D3DRENDERSTATE_ZWRITEENABLE,&old),"read Z state");
        state(D3DRENDERSTATE_ZWRITEENABLE,!old);
        state(D3DRENDERSTATE_ZWRITEENABLE,old);
        check(dev->GetRenderState(D3DRENDERSTATE_ZWRITEENABLE,&now),"check Z state");
        if(old!=now)throw std::runtime_error("Z not restored");
    };
    auto emit=[&](UINT owner,UINT slot){
        // Only this synthetic producer knows both submissions. No inferred
        // split from D3D11 counts and no state fence in the merged cases.
        if(batch && !(slot==1&&mode==TranslatedCheck::MissingSpan)){
            UINT epoch=test.epoch-(slot==1&&mode==TranslatedCheck::ExpiredSpan?1u:0u);
            test.batch.spans[slot]={epoch,owner,6};
        }
        if(batch&&slot==1&&hud==5)fence(23); // force both forms into every run
        if(owner==1)surface(1,2,2,50,41,0.85f,0xff306018u);
        else surface(2,5.25f+4*viewCase,5.5f,36,36,0.5f,0xffc82020u);
    };
    emit(reversed?2:1,0);
    if(!batch&&mode>=TranslatedCheck::Mirror)fence(12);
    if(mode!=TranslatedCheck::Absent)emit(reversed?1:2,1);
    if(!batch&&mode>=TranslatedCheck::Mirror)fence(22);
    surface(3,2,9,50,23,0.65f,0xff101060u,true);
    surface(4,22,15,20,20,0.25f,0xff1830c0u);
    surface(5,2,23,53,16,0.45f,0x80402080u,2);
    test.step=55;
    check(dev->EndScene(),"end");
    test.step=60;
    DDSURFACEDESC2 mapped{};mapped.dwSize=sizeof(mapped);
    check(image->Lock(nullptr,&mapped,DDLOCK_WAIT,nullptr),"lock fixture HUD");
    if(!mapped.lpSurface||mapped.ddpfPixelFormat.dwRGBBitCount!=16)throw std::runtime_error("Lock format");
    const auto* base=static_cast<BYTE*>(mapped.lpSurface);
    if(mapped.dwWidth!=64||mapped.dwHeight!=48||mapped.lPitch<128)throw std::runtime_error("Invalid fixture pitch");
    auto observeWords=[&](){
        for(int row=0;row<48;row++)
            out.write(reinterpret_cast<const char*>(base+mapped.lPitch*row),128);
    };
    if(mode<2)observeWords();
    if(mode==TranslatedCheck::Full)match=reinterpret_cast<const WORD*>(base+mapped.lPitch*20)[18];
    // Keep the original rectangle and no-op controls as well.
    if(hud<5&&hud!=3)for(int y=19;y<(hud==4?22:24);y++) {
        auto* row=reinterpret_cast<WORD*>(static_cast<BYTE*>(mapped.lpSurface)+mapped.lPitch*y);
        for(int x=hud==4?18:0;x<(hud==4?21:60);x++)
            row[x]=hud==0?WORD(0xff20):hud==2?WORD(row[x]^0x03ff):match;
    }
    test.edit={0,19,60,24,hud==2?2u:1u,hud==0?0xff20u:hud==2?0x3ffu:match,0,0};
    if(hud==3)test.edit={};
    if(hud==4)test.edit={18,19,21,22,1,match,0,0};
    if(hud>=5)label(static_cast<BYTE*>(mapped.lpSurface),mapped.lPitch,hud,match,test.edit);
    if(mode==TranslatedCheck::Unknown)test.edit.op=~0u;
    if(mode<2)observeWords();
    test.step=70;
    check(image->Unlock(nullptr),"unlock HUD");
    test.step=80;
    check(dev->BeginScene(),"begin next");
    surface(9,60,0,3,4,.01f,0xff604020);
    test.step=100;
    check(dev->EndScene(),"end next");
    test.step=0;
    bool world=false,pair=false,post=false;
    if(!test.finish(original.data(),selected.data(),prior.data(),alternate.data())){
        std::cerr<<"Bad native layer case "<<viewCase<<" "<<hud<<" "<<mode<<" error "<<test.error<<'\n';
        for(unsigned i=0;i<test.n;i++)std::cerr<<test.events[i].step<<"/"<<test.events[i].op<<"/"<<test.events[i].count<<" ";
        std::cerr<<"\n";return 2;
    }
    const UINT record[]={viewCase,hud,mode,test.mask,test.issued,test.rejected,test.n};
    out.write(reinterpret_cast<const char*>(record),sizeof(record));
    out.write(reinterpret_cast<const char*>(test.events),sizeof(test.events[0])*test.n);
    if(batch)out.write(reinterpret_cast<const char*>(&test.batch),sizeof(test.batch));
    out.write(prior.data(),test.Bytes);
    if(mode>=TranslatedCheck::Mirror)out.write(alternate.data(),test.Bytes);
    out.write(original.data(),test.Bytes);
    if(mode>=TranslatedCheck::Mirror)out.write(selected.data(),test.Bytes);
    if(!out)throw std::runtime_error("Scene export failed");
    for(unsigned i=0;i<test.n;++i){
        const auto& r=test.events[i];
        if(!viewCase&&!hud&&(mode==0||mode==3))std::cout<<r.step<<' '<<r.op<<' '<<r.count<<' '<<r.colour<<' '<<r.depth<<' '<<r.secondary<<' '<<r.samples<<'\n';
        world|=r.op==2&&r.depth&&r.samples==8;
        pair|=r.op==1&&r.secondary==57;
        post|=r.op==1&&r.colour==28&&!r.depth&&r.samples==8;
    }
    if(!world||!pair||!post)throw std::runtime_error("Required native shape missing");
    }
    test.close();
    out.close();
    if(!out)throw std::runtime_error("Trace close");
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}

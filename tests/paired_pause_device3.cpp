// Hidden Device3 lab. Exercise the same observation callbacks on a real
// translated 1080p target without a game, presentation, keyboard or window focus.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <wrl/client.h>
#include <stdexcept>
#include <cstdio>
using Microsoft::WRL::ComPtr;

struct Trial {
    void (*begin)();
    bool (*end)();
    bool (*read)(UINT*);
    void (*close)();
};
#ifdef SFC_COUNTER_OBSERVER
#ifdef SFC_INK_TRIAL
#include "../tools/ue_wrapper/pairing/ink_observer.h"
#else
#include "../tools/ue_wrapper/pairing/pause_observer.h"
#endif
namespace {
namespace obs=sfc_pause;
namespace route=sfc_layers;
namespace api=reshade::api;
route::Page control{};
obs::Sample sample{};
ComPtr<ID3D11DeviceContext> ctx;
ComPtr<ID3D11Texture2D> resolved;
ComPtr<ID3D11Resource> scene;
bool failed=false;
UINT preMaps{},preCopies{};

#ifdef SFC_INK_TRIAL
sfc_ink::Record ink{};
UINT trial{};
bool resolveInk(api::command_list* cmd,api::resource src,UINT sub,const api::subresource_box* box,
                api::resource dst,UINT destSub,UINT x,UINT y,UINT z,api::format fmt){
    return sfc_ink::resolved(trial>12?&ink:nullptr,&sample,cmd,src,sub,box,dst,destSub,x,y,z,fmt);
}
#endif
bool observe(api::command_list* cmd,UINT n,UINT instances,bool indexed,UINT start,INT bias,UINT first){
    if(!route::current()||failed)return false;
    if(!ctx){
        auto* d=reinterpret_cast<ID3D11Device*>(uintptr_t(cmd->get_device()->get_native()));
        if(!obs::monitor.init(d)){failed=true;return false;}
        ctx=obs::context(cmd);
        D3D11_TEXTURE2D_DESC t{};
        t.Width=1920;t.Height=1080;t.Format=DXGI_FORMAT_R8G8B8A8_TYPELESS;
        t.MipLevels=t.ArraySize=t.SampleDesc.Count=1;
        if(!ctx||FAILED(d->CreateTexture2D(&t,nullptr,&resolved))){failed=true;return false;}
    }
    if(scene)return false; // the last offscreen sentinel draw is outside the observation
    if(!route::frame.row.stage){
        preMaps=route::frame.row.maps;
        preCopies=route::frame.row.copies;
    }
#ifdef SFC_INK_TRIAL
    sfc_ink::observe(trial>12?&ink:nullptr,&sample,cmd,n,instances,indexed,start,bias,first);
#else
    (void)start;(void)bias;(void)first;
    obs::observe_draw(&sample,cmd,n,instances,indexed);
#endif
    if(route::frame.row.stage==9){
        ComPtr<ID3D11RenderTargetView> rt;
        ctx->OMGetRenderTargets(1,&rt,nullptr);
        if(rt)rt->GetResource(&scene);
        if(!scene||uintptr_t(scene.Get())!=route::frame.scene)failed=true;
    }
    return false;
}
bool draw(api::command_list* c,UINT n,UINT i,UINT start,UINT first){return observe(c,n,i,false,start,0,first);}
bool indexed(api::command_list* c,UINT n,UINT i,UINT start,INT bias,UINT first){return observe(c,n,i,true,start,bias,first);}
bool copy(api::command_list* c,api::resource src,api::resource dst){
    return obs::observe_copy(route::current()?&sample:nullptr,c,src,dst);
}
void begin(){
    scene.Reset();preMaps=preCopies=0;
#ifdef SFC_INK_TRIAL
    ++trial;ink={};ink.ordinal=trial;
#endif
    route::frame={};sample={};
    control.thread=LONG(GetCurrentThreadId());
    route::bus.store(&control);
}
bool finish(){
    route::bus.store(nullptr);
    const auto& r=route::frame.row;
    if(failed||!scene||r.errors||r.stage!=9||r.resolves!=1||r.copies!=preCopies+2||r.maps!=preMaps+2||
       r.bounded||r.access!=0x21||r.samples!=8||r.pack!=57||r.fmt!=27||sample.flags!=7||
       sample.overflow||!sample.count||sample.count!=r.draws-2){
        std::fprintf(stderr,"before conversion %u %u\n",preMaps,preCopies);
        std::fprintf(stderr,"Device3 route: %u %u error %u %u stage %u %u %u %u samp %u fmt %u %u flags %u draws %u %u\n",
            r.width,r.height,r.errors,obs::monitor.rejected,r.stage,r.resolves,r.copies,r.maps,
            r.samples,r.fmt,r.pack,sample.flags,r.draws,sample.count);
        return false;
    }
    // The offscreen surface has no Present. Supply a private resolve here.
    // The separate swapchain proof covers the real final Present callback.
    ctx->ResolveSubresource(resolved.Get(),0,scene.Get(),0,DXGI_FORMAT_R8G8B8A8_UNORM);
    obs::monitor.capture(sample,ctx.Get(),3,resolved.Get());
#ifdef SFC_INK_TRIAL
    sfc_ink::mirror.finish(trial>12?&ink:nullptr,ctx.Get());
#endif
    obs::monitor.submit(ctx.Get(),sample);
    return sample.flags==15;
}
bool read(UINT* result){
    if(!obs::monitor.poll(ctx.Get())||sample.flags!=31)return false;
#ifdef SFC_INK_TRIAL
    if(!sfc_ink::mirror.poll(ctx.Get()))return false;
    if(trial>12&&(ink.flags!=7||ink.draw!=sample.count||ink.errors)){
        std::fprintf(stderr,"Ink case %u flags %u draw %u/%u err %u states:",trial,ink.flags,
                     ink.draw,sample.count,ink.errors);
        for(UINT i=0;i<sample.count;++i)std::fprintf(stderr," %u@%x",sample.draws[i].count,sample.draws[i].state);
        std::fprintf(stderr,"\n");return false;
    }
    std::memcpy(result,&ink,sizeof(ink));
#else
    std::memcpy(result,sample.scores,sizeof(sample.scores));
#endif
    return true;
}
void closeLab(){
    route::bus.store(nullptr);
#ifdef SFC_INK_TRIAL
    sfc_ink::mirror=sfc_ink::Mirror{};
#endif
    scene.Reset();ctx.Reset();resolved.Reset();obs::monitor=obs::Monitor{};
}
Trial test{begin,finish,read,closeLab};
}
extern "C" __declspec(dllexport) Trial* CounterFixture(){return &test;}
BOOL APIENTRY DllMain(HMODULE m,DWORD reason,LPVOID){
    const bool add=reason==DLL_PROCESS_ATTACH;
    if(!add&&reason!=DLL_PROCESS_DETACH)return TRUE;
    if(add&&!reshade::register_addon(m))return FALSE;
#define EVENT(id,fn) if(add)reshade::register_event<reshade::addon_event::id>(fn);else reshade::unregister_event<reshade::addon_event::id>(fn)
    EVENT(bind_render_targets_and_depth_stencil,route::targets);
    EVENT(draw,draw);EVENT(draw_indexed,indexed);
#ifdef SFC_INK_TRIAL
    EVENT(resolve_texture_region,resolveInk);
#else
    EVENT(resolve_texture_region,route::resolve);
#endif
    EVENT(copy_resource,copy);
    EVENT(map_texture_region,route::map);EVENT(unmap_texture_region,route::unmap);
#undef EVENT
    if(!add)reshade::unregister_addon(m);
    return TRUE;
}
#else
#include <ddraw.h>
#include <d3d.h>
#include <wrl/client.h>
#include <bit>
#include <iostream>
#include <fstream>
#include <vector>
#include <stdexcept>


using Microsoft::WRL::ComPtr;
void check(HRESULT hr,const char* op){
    if(FAILED(hr)){std::cerr<<op<<" hr="<<std::hex<<hr<<"\n";throw std::runtime_error(op);}
}

int main() try {
    auto dxgi=LoadLibraryW(L".\\dxgi.dll");
    auto direct=LoadLibraryW(L".\\DDraw.dll");
    if(!direct||!dxgi)throw std::runtime_error("Missing test dependencies");
    auto create=std::bit_cast<decltype(&DirectDrawCreate)>(GetProcAddress(direct,"DirectDrawCreate"));
    if(!create)throw std::runtime_error("No DirectDraw");
    HWND window=CreateWindowExW(0,L"STATIC",L"Counter test",WS_POPUP,0,0,1920,1080,nullptr,nullptr,nullptr,nullptr);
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
    desc.dwWidth=1920;desc.dwHeight=1080;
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
    vp.dwSize=sizeof(vp);vp.dwWidth=1920;vp.dwHeight=1080;vp.dvClipX=-1;vp.dvClipY=1;
    vp.dvClipWidth=vp.dvClipHeight=2;vp.dvMaxZ=1;
    check(view->SetViewport2(&vp),"set");
    check(dev->SetCurrentViewport(view.Get()),"current");
    auto module=GetModuleHandleW(L"Counter.addon32");
    auto obtain=module?std::bit_cast<Trial*(*)()>(GetProcAddress(module,"CounterFixture")):nullptr;
    if(!obtain)throw std::runtime_error("No SDK observer");
    auto& test=*obtain();
    struct Cleanup {Trial& host; ~Cleanup(){host.close();}} cleanup{test};
    auto state=[&](D3DRENDERSTATETYPE type,DWORD value){check(dev->SetRenderState(type,value),"state");};
    state(D3DRENDERSTATE_CULLMODE,D3DCULL_NONE);
    state(D3DRENDERSTATE_ZFUNC,D3DCMP_LESSEQUAL);
    state(D3DRENDERSTATE_ZENABLE,TRUE);
    std::ofstream out("control.bin",std::ios::binary);
    out.exceptions(std::ios::failbit|std::ios::badbit);
    auto quad=[&](float x,float y,float w,float h,float depth,DWORD colour){
        D3DTLVERTEX v[4]{};
        for(int i=0;i<4;i++){
            v[i].sx=x+((i&1)?w:0);v[i].sy=y+((i&2)?h:0);
#ifdef SFC_INK_TRIAL
            v[i].tu=(i&1)?0.5f:0.f;v[i].tv=(i&2)?0.1875f:0.f;
#endif
            v[i].sz=depth;v[i].rhw=1;v[i].color=colour;
        }
        WORD indices[]{0,1,2,2,1,3};
        check(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,v,4,indices,6,0),"quad");
    };
    auto mapped=[&](auto&& work){
        DDSURFACEDESC2 m{};m.dwSize=sizeof(m);
        check(image->Lock(nullptr,&m,DDLOCK_WAIT,nullptr),"lock");
        if(!m.lpSurface||m.dwWidth!=1920||m.dwHeight!=1080||m.lPitch<3840||
           m.ddpfPixelFormat.dwGBitMask!=0x7e0||m.ddpfPixelFormat.dwRGBBitCount!=16)
            throw std::runtime_error("Unexpected packed layout");
        auto line=[&](int y){return reinterpret_cast<WORD*>(static_cast<BYTE*>(m.lpSurface)+y*m.lPitch);};
        auto dump=[&](){
#ifdef SFC_INK_TRIAL
            for(int y=496;y<564;y++)out.write(reinterpret_cast<char*>(line(y)+876),248*2);
#else
            for(int y=516;y<564;y++)out.write(reinterpret_cast<char*>(line(y)+896),228*2);
#endif
        };
        work(line,dump);
        check(image->Unlock(nullptr),"unlock");
    };
#ifdef SFC_INK_TRIAL
#include "paired_ink_device3.inl"
#else
    for(int mode=0;mode<7;mode++)for(int origin:{896,996}){
        test.begin();
        D3DRECT bounds{0,0,1920,1080};
        check(view->Clear2(1,&bounds,D3DCLEAR_TARGET|D3DCLEAR_ZBUFFER,0xff18304au,1,0),"clear");
        check(dev->BeginScene(),"begin");
        quad(810,510,360,60,.8f,0xff303040u);
        // Wide bars on a regular grid, independent of the shader's probe pairs.
        auto left=[&](int i){return origin+3+(i*43+2)/4;};
        if(mode==1||mode==3)
            for(int i=0;i<12;++i)quad(float(left(i)),516,6,48,.2f,0xfff0e8a0u);
        check(dev->EndScene(),"end");
        mapped([&](auto line,auto dump){
            dump();
            if(mode>=2){
                for(int y=516;y<564;y++)for(int i=0;i<12;i++)for(int j=0;j<6;j++){
                    const int x=left(i)+j;
                    if((mode==5&&i>=6)||(mode==6&&i>=2))continue;
                    WORD& dest=line(y)[x];
                    if(mode==3){
                        volatile WORD* p=&dest; *p=dest; // unchanged write
                    }else if(mode==4){
                        UINT g=(((dest>>5)&63)+3*63+2)/4;
                        dest=WORD((dest&0xf81f)|(g<<5));
                    }else dest=0xf7a1;
                }
            }
            // Ensure a real upload even when the marks do not change.
            line(0)[0]=0x07e0;
            dump();
        });
        check(dev->BeginScene(),"sentinel");
        quad(8,8,8,8,.1f,0xff306018u);
        check(dev->EndScene(),"finish");
        if(!test.end())throw std::runtime_error("Route failed");
        // The fixture itself independently locks the rendered target. This
        // synchronizes only this offline comparison, never the observer.
        mapped([](auto,auto dump){dump();});
        UINT scores[10]{};
        if(!test.read(scores))throw std::runtime_error("Missing GPU reduction");
        out.write(reinterpret_cast<char*>(scores),sizeof(scores));
    }
#endif
    out.close();
    return 0;
}catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 1;}
#endif

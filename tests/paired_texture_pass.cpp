// Synthetic 64x48 Device3 scene. No SFC binary, presentation or user input.
// Compare two independent references with an immediate private branch.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <wrl/client.h>
#include <stdexcept>
#include <cstdio>
using Microsoft::WRL::ComPtr;
struct Trial {
    enum { Full, Absent, Branch };
    unsigned mode,phase,flags,checks,conversions,bindings,draws,replayed,fault;
    void (*begin)(unsigned);
    bool (*finish)(void*,void*);
    void (*close)();
};

#ifdef SFC_TEXTURE_OBSERVER
#include <reshade.hpp>
#include "paired_sample_readback.h"
#include "../tools/ue_wrapper/pairing/layer_survey.h"
namespace {
using namespace reshade;
Trial test{};
sfc_layers::Page page{};
struct Branch {
    split_test::Readback reader;
    split_test::Frame original,side;
    ComPtr<ID3D11DeviceContext> ctx;
    ComPtr<ID3D11Resource> pending;
    bool busy=false;
    void apply(ID3D11DeviceContext* c,bool indexed,UINT n,UINT start,INT base){
        if(!ctx){
            ctx=c;
            reader.init(c);
            original.init(reader.device.Get());
            side.init(reader.device.Get());
        }
        if(ctx.Get()!=c){test.fault=1;return;}
        ComPtr<ID3D11RenderTargetView> target;
        ComPtr<ID3D11DepthStencilView> z;
        c->OMGetRenderTargets(1,&target,&z);
        if(!target){test.fault=2;return;}
        ComPtr<ID3D11Resource> color;
        target->GetResource(&color);
        ComPtr<ID3D11Texture2D> tex;
        split_test::ok(color.As(&tex));
        D3D11_TEXTURE2D_DESC desc{};
        tex->GetDesc(&desc);
        if(!z){
            // An auxiliary texture is built once by the translator. Only the
            // following scene draw can consume that version on the other side.
            if(indexed||n!=4||pending||desc.SampleDesc.Count!=1||desc.Width!=desc.Height||
               desc.Format!=DXGI_FORMAT_R8G8B8A8_TYPELESS){test.fault=3;return;}
            pending=color;
            ++test.conversions;
            return;
        }
        if(!indexed||n!=6||desc.Width!=64||desc.Height!=48||desc.SampleDesc.Count!=8){
            test.fault=4;return;
        }
        if(pending){
            ComPtr<ID3D11ShaderResourceView> srv;
            ComPtr<ID3D11Resource> input;
            c->PSGetShaderResources(0,1,&srv);
            if(srv)srv->GetResource(&input);
            if(input!=pending){test.fault=5;return;}
            pending.Reset();
            ++test.bindings;
        }
        ++test.draws;
        ComPtr<ID3D11Resource> depth;
        z->GetResource(&depth);
        // Preserve the native resources until all scene calls have completed.
        if(test.draws==1){
            split_test::ok(color.As(&original.colour));
            split_test::ok(depth.As(&original.depth));
        }else if(color.Get()!=original.colour.Get()||depth.Get()!=original.depth.Get()){
            test.fault=6;return;
        }
        if(test.mode!=Trial::Branch||test.phase==1)return;
        if(test.phase==2){
            c->CopyResource(side.colour.Get(),color.Get());
            c->CopyResource(side.depth.Get(),depth.Get());
            return;
        }
        if(test.phase!=3){test.fault=7;return;}
        c->OMSetRenderTargets(1,side.rt.GetAddressOf(),side.ds.Get());
        c->DrawIndexed(n,start,base);
        ++test.replayed;
        c->OMSetRenderTargets(1,target.GetAddressOf(),z.Get());
    }
} lab;

bool observe(api::command_list* cmd,bool indexed,UINT n,UINT start,INT base){
    if(!test.phase||lab.busy||test.fault)return false;
    lab.busy=true;
    try{
        if(cmd->get_device()->get_api()!=api::device_api::d3d11)test.fault=8;
        else lab.apply(reinterpret_cast<ID3D11DeviceContext*>(uintptr_t(cmd->get_native())),indexed,n,start,base);
    }catch(...){test.fault=9;}
    lab.busy=false;
    return false;
}
bool draw(api::command_list* c,UINT n,UINT,UINT start,UINT){return observe(c,false,n,start,0);}
bool indexed(api::command_list* c,UINT n,UINT,UINT start,INT base,UINT){return observe(c,true,n,start,base);}
void begin(unsigned mode){
    test.mode=mode;test.phase=0;
    test.fault=test.draws=test.conversions=test.bindings=test.replayed=0;
    lab.pending.Reset();
    sfc_layers::frame={};
    page.thread=LONG(GetCurrentThreadId());
    sfc_layers::bus.store(&page);
}
bool finish(void* native,void* branch){
    test.phase=0;
    sfc_layers::bus.store(nullptr);
    test.flags=sfc_layers::frame.row.sceneFlags;
    test.checks=sfc_layers::frame.row.sceneChecks;
    if(test.fault||!test.draws||lab.pending)return false;
    try{
        lab.reader.read(lab.ctx.Get(),lab.original,native);
        if(test.mode==Trial::Branch)lab.reader.read(lab.ctx.Get(),lab.side,branch);
    }catch(...){test.fault=10;return false;}
    return true;
}
void closeLab(){sfc_layers::bus.store(nullptr);lab=Branch{};}
}
extern "C" __declspec(dllexport) Trial* TextureFixture(){
    test.begin=begin;test.finish=finish;test.close=closeLab;return &test;
}
BOOL APIENTRY DllMain(HMODULE m,DWORD reason,LPVOID){
    if(reason==DLL_PROCESS_ATTACH){
        if(!reshade::register_addon(m))return FALSE;
        reshade::register_event<reshade::addon_event::draw>(draw);
        reshade::register_event<reshade::addon_event::draw_indexed>(indexed);
        sfc_layers::events(true);
    }else if(reason==DLL_PROCESS_DETACH){
        sfc_layers::bus.store(nullptr);
        sfc_layers::events(false);
        reshade::unregister_event<reshade::addon_event::draw>(draw);
        reshade::unregister_event<reshade::addon_event::draw_indexed>(indexed);
        reshade::unregister_addon(m);
    }
    return TRUE;
}
#else
#include <ddraw.h>
#include <d3d.h>
#include <bit>
#include <fstream>
#include <vector>
static void ok(HRESULT hr){
    if(FAILED(hr)){std::fprintf(stderr,"Device3 %08lX\n",hr);throw std::runtime_error("Device3 failure");}
}
int main() try {
    HWND wnd=CreateWindowExW(WS_EX_NOACTIVATE,L"STATIC",L"Textures",WS_POPUP,0,0,64,48,nullptr,nullptr,nullptr,nullptr);
    if(!wnd||IsWindowVisible(wnd)||!LoadLibraryW(L".\\dxgi.dll"))return 2;
    auto ddlib=LoadLibraryW(L".\\DDraw.dll");
    if(!ddlib)return 3;
    auto create=std::bit_cast<decltype(&DirectDrawCreate)>(GetProcAddress(ddlib,"DirectDrawCreate"));
    if(!create)return 4;
    ComPtr<IDirectDraw> first;
    ComPtr<IDirectDraw4> dd;
    ComPtr<IDirect3D3> d3;
    ok(create(nullptr,&first,nullptr));
    ok(first->QueryInterface(IID_IDirectDraw4,reinterpret_cast<void**>(dd.GetAddressOf())));
    ok(dd->SetCooperativeLevel(wnd,DDSCL_NORMAL));
    ok(dd->QueryInterface(IID_IDirect3D3,reinterpret_cast<void**>(d3.GetAddressOf())));
    using Surface=ComPtr<IDirectDrawSurface4>;
    auto make=[&](DWORD w,DWORD h,DWORD role){
        DDSURFACEDESC2 d{};d.dwSize=sizeof(d);d.dwWidth=w;d.dwHeight=h;
        d.dwFlags=DDSD_CAPS|DDSD_WIDTH|DDSD_HEIGHT|DDSD_PIXELFORMAT;
        d.ddsCaps.dwCaps=role|DDSCAPS_VIDEOMEMORY;
        auto& f=d.ddpfPixelFormat;f.dwSize=sizeof(f);f.dwRGBBitCount=16;
        if(role==DDSCAPS_ZBUFFER){f.dwFlags=DDPF_ZBUFFER;f.dwZBitMask=0xffff;}
        else {f.dwFlags=DDPF_RGB;f.dwRBitMask=0xf800;f.dwGBitMask=0x07e0;f.dwBBitMask=0x1f;}
        Surface s;ok(dd->CreateSurface(&d,&s,nullptr));return s;
    };
    auto scene=make(64,48,DDSCAPS_OFFSCREENPLAIN|DDSCAPS_3DDEVICE);
    auto depth=make(64,48,DDSCAPS_ZBUFFER);
    ok(scene->AddAttachedSurface(depth.Get()));
    ComPtr<IDirect3DDevice3> dev;
    ok(d3->CreateDevice(IID_IDirect3DHALDevice,scene.Get(),&dev,nullptr));
    ComPtr<IDirect3DViewport3> view;
    ok(d3->CreateViewport(&view,nullptr));ok(dev->AddViewport(view.Get()));
    D3DVIEWPORT2 vp{};vp.dwSize=sizeof(vp);vp.dwWidth=64;vp.dwHeight=48;
    vp.dvClipX=-1;vp.dvClipY=1;vp.dvClipWidth=vp.dvClipHeight=2;vp.dvMaxZ=1;
    ok(view->SetViewport2(&vp));ok(dev->SetCurrentViewport(view.Get()));
    auto addon=GetModuleHandleW(L"Texture.addon32");
    auto get=addon?std::bit_cast<Trial*(*)()>(GetProcAddress(addon,"TextureFixture")):nullptr;
    if(!get)return 5;
    auto& t=*get();
    ok(dev->SetRenderState(D3DRENDERSTATE_CULLMODE,D3DCULL_NONE));
    ok(dev->SetRenderState(D3DRENDERSTATE_ZENABLE,TRUE));
    ok(dev->SetRenderState(D3DRENDERSTATE_ZWRITEENABLE,TRUE));
    ok(dev->SetRenderState(D3DRENDERSTATE_ZFUNC,D3DCMP_LESSEQUAL));
    auto rect=[&](float x,float y,float w,float h,float z,DWORD colour){
        D3DTLVERTEX vertices[4]{};
        for(unsigned i=0;i<4;i++){
            auto& v=vertices[i];
            v.sx=x+((i&1)?w:0);v.sy=y+((i&2)?h:0);
            v.sz=z;v.rhw=1;v.color=colour;
            v.tu=(i&1)?.75f:.25f;v.tv=(i&2)?.75f:.25f;
        }
        WORD ids[]={0,1,2,2,1,3};
        ok(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,vertices,4,ids,6,0));
        // The fixture owns its geometry and marks its own boundaries.
        ok(dev->SetRenderState(D3DRENDERSTATE_ZWRITEENABLE,FALSE));
        ok(dev->SetRenderState(D3DRENDERSTATE_ZWRITEENABLE,TRUE));
    };
    std::ofstream out("textures.bin",std::ios::binary);
    std::vector<char> native(64*48*8*8),side(native.size());
    constexpr DWORD sizes[]={32,64,256};
    constexpr WORD colours[]={0xf800,0x07e0,0x001f,0xffe0,0x07ff,0xf81f};
    for(unsigned n=1;n<=3;++n)for(unsigned mode=0;mode<3;++mode){
        Surface data[3];
        ComPtr<IDirect3DTexture2> tex[3];
        for(unsigned i=0;i<n;++i){
            data[i]=make(sizes[i],sizes[i],DDSCAPS_TEXTURE);
            ok(data[i]->QueryInterface(IID_IDirect3DTexture2,reinterpret_cast<void**>(tex[i].GetAddressOf())));
        }
        for(unsigned j=0;j<4;++j){
            if(j%2==0)for(unsigned i=0;i<n;++i){
                DDSURFACEDESC2 d{};d.dwSize=sizeof(d);
                ok(data[i]->Lock(nullptr,&d,DDLOCK_WAIT|DDLOCK_WRITEONLY,nullptr));
                if(!d.lpSurface||d.dwWidth!=sizes[i]||d.dwHeight!=sizes[i]||d.lPitch<LONG(2*sizes[i]))return 6;
                for(unsigned y=0;y<d.dwHeight;y++){
                    auto* row=reinterpret_cast<WORD*>(static_cast<BYTE*>(d.lpSurface)+y*d.lPitch);
                    for(unsigned x=0;x<d.dwWidth;x++)row[x]=colours[i+(j==2?3:0)];
                }
                ok(data[i]->Unlock(nullptr));
            }
            D3DRECT all{0,0,64,48};
            ok(view->Clear2(1,&all,D3DCLEAR_TARGET|D3DCLEAR_ZBUFFER,0xff142832,1,0));
            t.begin(mode);
            ok(dev->BeginScene());
            t.phase=1;rect(1,1,60,46,.85f,0xff505050);
            if(mode!=Trial::Absent){t.phase=2;rect(8,8,48,30,.25f,0xffa05030);}
            t.phase=3;
            for(unsigned i=0;i<n;++i){
                ok(dev->SetTexture(0,tex[i].Get()));
                rect(3.f+18.f*i,3,17,38,.6f,0xffffffff);
            }
            ok(dev->SetTexture(0,nullptr));
            ok(dev->EndScene());
            bool finished=t.finish(native.data(),side.data());
            std::printf("%u %u %u %u %u %u %u %u %u %u\n",n,mode,j,t.flags,t.checks,t.conversions,
                        t.bindings,t.draws,t.replayed,t.fault);
            if(!finished||IsWindowVisible(wnd))return 7;
            out.write(native.data(),native.size());
            if(mode==Trial::Branch)out.write(side.data(),side.size());
        }
    }
    t.close();out.close();
    return out?0:8;
}catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 1;}
#endif

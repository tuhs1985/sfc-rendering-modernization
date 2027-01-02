// Hidden process only. Known source roles and diagnostic readbacks belong to
// this synthetic trial. No game binary, observer registration in SFC or input.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <wrl/client.h>
#include <array>
#include <bit>
#include <iostream>
#include <fstream>
#include <vector>
#include <stdexcept>
using Microsoft::WRL::ComPtr;
using U=unsigned;
constexpr U Count=116, Bursts=23, Warm=Bursts, Edit=Warm+1, Reveal=Edit+1, Again=Reveal+1;
enum Mode:U { Full, Plain, Early, Keep, Lost, Wrong, Modes };
struct Item {U burst,width,height,solo;};
struct Record {
    U visited,accepted,indices,attempted,callbacks,conversions,linked,dropped,submitted,primitives;
    U vendor,invocations;
};
struct Trial {
    Mode mode;
    U phase,number;
    struct Command {U length,keep,offset;};
    Command calls[Count];
    Record row;
    bool (*begin)();
    bool (*finish)(void*);
    void (*close)();
};

#ifdef SFC_TEXTURE_LIFETIME_OBSERVER
#include <reshade.hpp>
#include "paired_sample_readback.h"

namespace {
using namespace reshade;
using split_test::ok;
Trial trial{};
struct State {
    ComPtr<ID3D11DeviceContext> context;
    ComPtr<ID3D11Query> query;
    ComPtr<ID3D11Resource> output;
    split_test::Readback reader;
    split_test::Frame main;
    U thread=0,vendor=0;
    bool active=false,fault=false,busy=false;
    void setup(ID3D11DeviceContext* ctx){
        thread=GetCurrentThreadId();
        context=ctx;
        reader.init(ctx);
        ComPtr<IDXGIDevice> device;
        ComPtr<IDXGIAdapter> adapter;
        DXGI_ADAPTER_DESC desc{};
        ok(reader.device.As(&device));
        ok(device->GetAdapter(&adapter));
        ok(adapter->GetDesc(&desc));
        vendor=desc.VendorId;
        if(!vendor||vendor==0x1414)throw 1;
        D3D11_QUERY_DESC q{D3D11_QUERY_PIPELINE_STATISTICS,0};
        ok(reader.device->CreateQuery(&q,&query));
    }

    bool observe(ID3D11DeviceContext* ctx,bool indexed,U n,U start,INT base){
        if(!context&&indexed)setup(ctx);
        if(!active&&!indexed)return false;
        if(!ctx||context.Get()!=ctx||GetCurrentThreadId()!=thread)throw 1;
        ComPtr<ID3D11RenderTargetView> rt;
        ComPtr<ID3D11DepthStencilView> depth;
        ctx->OMGetRenderTargets(1,&rt,&depth);
        if(!rt)throw 1;
        ComPtr<ID3D11Resource> target;
        rt->GetResource(&target);
        if(!indexed){
            if(n!=4||depth||output)throw 1;
            output=target;
            ++trial.row.conversions;
            // Fault injection in the update only. A retained draw in the
            // following scene must expose the lost version.
            if(trial.mode==Lost&&trial.phase==Edit){
                ++trial.row.dropped;
                return true;
            }
            return false;
        }
        if(!depth)throw 1;
        ComPtr<ID3D11Resource> z;
        depth->GetResource(&z);
        if(!main.colour){
            ok(target.As(&main.colour));
            ok(z.As(&main.depth));
        }else if(target.Get()!=main.colour.Get()||z.Get()!=main.depth.Get())throw 1;
        if(!active)return false;
        if(output){
            ComPtr<ID3D11ShaderResourceView> slot;
            ComPtr<ID3D11Resource> input;
            ctx->PSGetShaderResources(0,1,&slot);
            if(slot)slot->GetResource(&input);
            if(output.Get()!=input.Get())throw 1;
            output.Reset();
            ++trial.row.linked;
        }
        auto& r=trial.row;
        if(r.callbacks>=trial.number)throw 1;
        auto cmd=trial.calls[r.callbacks++];
        if(cmd.length!=n||cmd.offset+cmd.keep>n)throw 1;
        r.attempted+=n;
        if(trial.mode<Keep||cmd.keep==n){r.submitted+=n;return false;}
        if(cmd.keep){
            if(n!=12||cmd.keep!=6)throw 1;
            auto shift=trial.mode==Wrong?6-cmd.offset:cmd.offset;
            ctx->DrawIndexed(cmd.keep,start+shift,base);
            r.submitted+=cmd.keep;
        }
        return true;
    }
} state;

bool inspect(api::command_list* c,bool indexed,U n,U instances,U start,INT base){
    if(state.busy||state.fault)return false;
    state.busy=true;
    bool replaced=false;
    try{
        if(instances!=1||c->get_device()->get_api()!=api::device_api::d3d11)throw 1;
        replaced=state.observe(reinterpret_cast<ID3D11DeviceContext*>(uintptr_t(c->get_native())),
                               indexed,n,start,base);
    }catch(...){state.fault=true;}
    state.busy=false;
    return replaced;
}
bool draw(api::command_list* c,U n,U count,U start,U){return inspect(c,false,n,count,start,0);}
bool indexed(api::command_list* c,U n,U count,U start,INT base,U){return inspect(c,true,n,count,start,base);}
bool begin(){
    if(!state.main.colour||state.active||state.fault||state.output)return false;
    state.active=true;
    state.context->Begin(state.query.Get());
    return true;
}
bool finish(void* pixels){
    if(!state.active||state.fault||state.output||trial.row.callbacks!=trial.number)return false;
    state.active=false;
    auto* c=state.context.Get();
    c->End(state.query.Get());
    D3D11_QUERY_DATA_PIPELINE_STATISTICS q{};
    auto until=GetTickCount64()+4000;
    HRESULT hr;
    do{
        hr=c->GetData(state.query.Get(),&q,sizeof(q),0);
        if(hr!=S_FALSE)break;
        Sleep(1);
    }while(GetTickCount64()<until);
    if(hr!=S_OK||q.IAPrimitives>MAXDWORD||q.PSInvocations>MAXDWORD)return false;
    trial.row.vendor=state.vendor;
    trial.row.primitives=U(q.IAPrimitives);
    trial.row.invocations=U(q.PSInvocations);
    try{state.reader.read(c,state.main,pixels);}catch(...){return false;}
    return true;
}
void closeLab(){state=State{};}
}
extern "C" __declspec(dllexport) Trial* GetTextureLab(){
    trial.begin=begin;trial.finish=finish;trial.close=closeLab;
    return &trial;
}
BOOL APIENTRY DllMain(HMODULE m,DWORD reason,LPVOID){
    if(reason==DLL_PROCESS_ATTACH){
        if(!reshade::register_addon(m))return FALSE;
        reshade::register_event<reshade::addon_event::draw>(draw);
        reshade::register_event<reshade::addon_event::draw_indexed>(indexed);
    }else if(reason==DLL_PROCESS_DETACH){
        reshade::unregister_event<reshade::addon_event::draw>(draw);
        reshade::unregister_event<reshade::addon_event::draw_indexed>(indexed);
        reshade::unregister_addon(m);
    }
    return TRUE;
}

#else
#include <ddraw.h>
#include <d3d.h>
#include "paired_translated.h"
#include "hal_helpers.inc"

struct Texture {
    ComPtr<IDirectDrawSurface4> image;
    ComPtr<IDirect3DTexture2> sampler;

    void init(IDirectDraw4* dd,const Item& item){
        DDSURFACEDESC2 d{};
        d.dwSize=sizeof(d);d.dwFlags=DDSD_CAPS|DDSD_WIDTH|DDSD_HEIGHT|DDSD_PIXELFORMAT;
        d.ddsCaps.dwCaps=DDSCAPS_TEXTURE|DDSCAPS_VIDEOMEMORY;
        d.dwWidth=item.width;d.dwHeight=item.height;
        auto& f=d.ddpfPixelFormat;
        f.dwSize=sizeof(f);f.dwRGBBitCount=16;f.dwFlags=DDPF_RGB;
        f.dwRBitMask=0xf800;f.dwGBitMask=0x07e0;f.dwBBitMask=0x1f;
        check(dd->CreateSurface(&d,&image,nullptr),"texture");
        check(image->QueryInterface(IID_IDirect3DTexture2,reinterpret_cast<void**>(sampler.GetAddressOf())),"sampler");
    }

    void update(const Item& item,U index,bool partial){
        DDSURFACEDESC2 d{};
        d.dwSize=sizeof(d);
        RECT rect{0,0,LONG(item.width/2),LONG(item.height)};
        RECT* area=partial?&rect:nullptr;
        check(image->Lock(area,&d,DDLOCK_WAIT|DDLOCK_WRITEONLY,nullptr),"write");
        const U w=partial?item.width/2:item.width;
        if(!d.lpSurface||d.lPitch<LONG(2*w))throw std::runtime_error("Bad texture range");
        WORD value=WORD(0x2010+(index%16)*0x800+(index/16)*0xc0);
        if(partial)value^=0xffff;
        for(U y=0;y<item.height;y++){
            auto* row=reinterpret_cast<WORD*>(static_cast<BYTE*>(d.lpSurface)+y*d.lPitch);
            std::fill_n(row,w,value);
        }
        check(image->Unlock(area),"unlock");
    }
};

void quad(D3DTLVERTEX* v,U tile,bool world){
    const float x=1.f+float(tile%12)*5.f,y=1.f+float(tile/12)*4.f;
    for(U j=0;j<4;++j){
        auto& a=v[j];
        a.sx=x+(j&1?4.f:0.f);a.sy=y+(j&2?3.f:0.f);
        a.sz=world?.25f:.6f;a.rhw=1;a.color=world?0xff804020:0xffffffff;
        a.tu=j&1?.90f:.10f;a.tv=j&2?.90f:.10f;
    }
}

int main() try {
    std::array<Item,Count> items{};
    std::ifstream input("schedule.bin",std::ios::binary);
    input.read(reinterpret_cast<char*>(items.data()),sizeof(items));
    if(!input||input.peek()!=EOF)throw std::runtime_error("Missing texture schedule");
    for(auto& x:items)if(!x.width||!x.height||x.width>4096||x.height>4096||x.solo>1||
                         x.burst>=Bursts)throw std::runtime_error("Bad schedule");
#include "hal_setup.inc"
    auto get=module?std::bit_cast<Trial*(*)()>(GetProcAddress(module,"GetTextureLab")):nullptr;
    if(!get||IsWindowVisible(window))throw std::runtime_error("Hidden observer unavailable");
    auto& t=*get();
    check(dev->SetRenderState(D3DRENDERSTATE_CULLMODE,D3DCULL_NONE),"cull");
    check(dev->SetRenderState(D3DRENDERSTATE_ZENABLE,TRUE),"depth");
    check(dev->SetRenderState(D3DRENDERSTATE_ZWRITEENABLE,TRUE),"write");
    check(dev->SetRenderState(D3DRENDERSTATE_ZFUNC,D3DCMP_LESSEQUAL),"compare");
    WORD ids[]={0,1,2,2,1,3,4,5,6,6,5,7};
    auto issue=[&](D3DTLVERTEX* verts,U length,U off){
        HRESULT result=dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,verts,
                                                  length==12||off?8:4,ids+off,length,0);
        check(result,"indexed");
        if(result!=D3D_OK)throw std::runtime_error("Unexpected Device3 return");
    };
    D3DTLVERTEX marker[4]{};
    quad(marker,0,false);
    check(dev->BeginScene(),"initialize");issue(marker,6,0);check(dev->EndScene(),"finish init");
    std::ofstream out("samples.bin",std::ios::binary);
    std::vector<char> pixels(64*48*8*8);
    for(U mode=0;mode<Modes;++mode){
        std::array<Texture,Count> textures{};
        for(U phase=0;phase<=Again;++phase){
            t.mode=Mode(mode);t.phase=phase;t.row={};t.number=0;
            for(U i=0;i<Count;++i){
                if(items[i].burst==phase)textures[i].init(dd.Get(),items[i]);
                if(items[i].burst==phase||phase==Edit)textures[i].update(items[i],i,phase==Edit);
            }
            D3DRECT all{0,0,64,48};
            check(view->Clear2(1,&all,D3DCLEAR_TARGET|D3DCLEAR_ZBUFFER,0xff142832,1,0),"clear");
            if(!t.begin())throw std::runtime_error("Bad probe start");
            check(dev->BeginScene(),"begin");
            for(U i=0;i<Count;++i){
                const auto& item=items[i];
                if(phase<Bursts&&item.burst!=phase)continue;
                ++t.row.visited;
                const bool solo=phase==Edit||(phase<Bursts&&item.solo);
                const bool mixed=phase<Bursts&&!solo;
                const bool earlier=mode==Plain||mode==Early;
                if(mode==Plain&&solo)continue;
                check(dev->SetTexture(0,textures[i].sampler.Get()),"bind");
                if(earlier&&solo)continue;
                D3DTLVERTEX v[8]{};
                const U offset=mixed&&i%2?6:0;
                const U total=(!earlier&&mixed)?12:6;
                if(mode==Plain)quad(v,i,false);
                else{
                    quad(v,i,solo||offset!=0);
                    if(mixed)quad(v+4,i,offset==0);
                }
                t.calls[t.number++]={total,solo?0u:6u,earlier?0u:offset};
                issue(v,total,mode==Early?offset:0);
                ++t.row.accepted;
                t.row.indices+=total;
            }
            check(dev->SetTexture(0,nullptr),"unbind");
            check(dev->EndScene(),"end");
            const bool good=t.finish(pixels.data());
            auto& r=t.row;
            std::cout<<mode<<" "<<phase<<" "<<r.accepted<<" "<<r.indices<<" "<<r.callbacks
                     <<" "<<r.conversions<<" "<<r.linked<<" "<<r.submitted<<" "<<r.primitives<<std::endl;
            if(!good||IsWindowVisible(window))throw std::runtime_error("Missing witness or visible client");
            out.write(reinterpret_cast<const char*>(&r),sizeof(r));
            out.write(pixels.data(),pixels.size());
        }
    }
    t.close();
    out.close();
    return out?0:2;
}catch(const std::exception& e){std::cerr<<e.what()<<std::endl;return 1;}
#endif

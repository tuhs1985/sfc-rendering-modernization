// Offline dual-output experiment. Nothing is linked to SFC or shipped.
// Build once as the private observer and once as the Device3 application.
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <wrl/client.h>
#include <cstdio>
#include <stdexcept>
using Microsoft::WRL::ComPtr;
using U=unsigned;
constexpr U W=1920,H=1080;
enum Mode:U { Full,Absent,Scope,Entry,Target,Bracket,Stale,Repeat,Barrier,Queue,Replay,Reused,Frozen,Overflow,Missing,AbsentAgain,Ranges };
static bool delayed(U m){return m==Stale||(m>=Replay&&m<=Missing)||m==Ranges;}
static bool fault(U m){return m==Stale||m==Overflow||m==Missing;}
struct Trial {
    U mode,selected,seen,error,calls,other;
    struct Part {U n,skip;} parts[2100];
    U total,head;
    bool snapped;
    void (*start)(U);
    bool (*finish)(U*);
    void (*release)();
};
static void check(HRESULT hr){
    if(FAILED(hr)){std::fprintf(stderr,"hr=%08lx\n",hr);throw std::runtime_error("Device failure");}
}
#ifdef GATE_OBSERVER
#include <reshade.hpp>
#include <d3d11.h>
#include <d3dcompiler.h>
namespace {
using namespace reshade;
Trial t{};
bool enabled=false,busy=false;
using Image=ComPtr<ID3D11Texture2D>;
struct Pair {
    Image c,z;
    ComPtr<ID3D11RenderTargetView> rt;
    ComPtr<ID3D11DepthStencilView> ds;
    void copy(ID3D11DeviceContext* ctx,const Pair& from){
        ctx->CopyResource(c.Get(),from.c.Get());ctx->CopyResource(z.Get(),from.z.Get());
    }
    void init(ID3D11Device* d){
        D3D11_TEXTURE2D_DESC a{};
        a.Width=W;a.Height=H;a.MipLevels=a.ArraySize=1;a.SampleDesc.Count=8;
        a.Format=DXGI_FORMAT_R8G8B8A8_TYPELESS;
        a.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET;
        check(d->CreateTexture2D(&a,nullptr,&c));
        D3D11_RENDER_TARGET_VIEW_DESC b{};
        b.ViewDimension=D3D11_RTV_DIMENSION_TEXTURE2DMS;b.Format=DXGI_FORMAT_R8G8B8A8_UNORM;
        check(d->CreateRenderTargetView(c.Get(),&b,&rt));
        a.Format=DXGI_FORMAT_R32_TYPELESS;a.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_DEPTH_STENCIL;
        check(d->CreateTexture2D(&a,nullptr,&z));
        D3D11_DEPTH_STENCIL_VIEW_DESC e{};
        e.ViewDimension=D3D11_DSV_DIMENSION_TEXTURE2DMS;e.Format=DXGI_FORMAT_D32_FLOAT;
        check(d->CreateDepthStencilView(z.Get(),&e,&ds));
    }
};
struct Work {
    ComPtr<ID3D11Device> d;
    ComPtr<ID3D11DeviceContext> ctx;
    Pair full,absent,side,scratch,main,aux;
    ComPtr<ID3D11VertexShader> vert;
    ComPtr<ID3D11PixelShader> pixel;
    ComPtr<ID3D11RenderTargetView> output;
    Image sum,cpu;
    void init(ID3D11DeviceContext* source){
        ctx=source;ctx->GetDevice(&d);
        full.init(d.Get());absent.init(d.Get());side.init(d.Get());scratch.init(d.Get());
        const char* shader=R"(
        Texture2DMS<float4,8> a:register(t0),b:register(t1);
        Texture2DMS<float,8> az:register(t2),bz:register(t3);
        float4 vs(uint i:SV_VertexID):SV_POSITION {
            return float4(i==2?3:-1,i==1?3:-1,0,1);
        }
        uint4 ps(float4 p:SV_POSITION):SV_TARGET {
            uint4 dif=0;
            [unroll] for(int i=0;i<8;i++){
                float4 delta=abs(a.Load(int2(p.xy),i)-b.Load(int2(p.xy),i));
                dif.x+=any(delta!=0)?1:0;
                uint4 raw=uint4(round(delta*255));
                dif.z=max(dif.z,max(max(raw.r,raw.g),raw.b));
                dif.w=max(dif.w,raw.a);
                dif.y+=asuint(az.Load(int2(p.xy),i))!=asuint(bz.Load(int2(p.xy),i))?1:0;
            }
            return dif;
        })";
        ComPtr<ID3DBlob> v,p;
        check(D3DCompile(shader,strlen(shader),nullptr,nullptr,nullptr,"vs","vs_4_1",0,0,&v,nullptr));
        check(D3DCompile(shader,strlen(shader),nullptr,nullptr,nullptr,"ps","ps_4_1",0,0,&p,nullptr));
        check(d->CreateVertexShader(v->GetBufferPointer(),v->GetBufferSize(),nullptr,&vert));
        check(d->CreatePixelShader(p->GetBufferPointer(),p->GetBufferSize(),nullptr,&pixel));
        D3D11_TEXTURE2D_DESC a{};
        a.Width=W;a.Height=H;a.MipLevels=a.ArraySize=a.SampleDesc.Count=1;
        a.Format=DXGI_FORMAT_R8G8B8A8_UINT;a.BindFlags=D3D11_BIND_RENDER_TARGET;
        check(d->CreateTexture2D(&a,nullptr,&sum));
        check(d->CreateRenderTargetView(sum.Get(),nullptr,&output));
        a.Usage=D3D11_USAGE_STAGING;a.BindFlags=0;a.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        check(d->CreateTexture2D(&a,nullptr,&cpu));
    }
    // The only blocking check. Called after all native game-like work, offline.
    void diff(const Pair& a,const Pair& b,U* result,U* peak=nullptr){
        ComPtr<ID3D11DeviceContext> w;check(d->CreateDeferredContext(0,&w));
        ID3D11Texture2D* images[]={a.c.Get(),b.c.Get(),a.z.Get(),b.z.Get()};
        for(U i=0;i<4;++i){
            D3D11_SHADER_RESOURCE_VIEW_DESC desc{};
            desc.ViewDimension=D3D11_SRV_DIMENSION_TEXTURE2DMS;
            desc.Format=i<2?DXGI_FORMAT_R8G8B8A8_UNORM:DXGI_FORMAT_R32_FLOAT;
            ComPtr<ID3D11ShaderResourceView> view;
            check(d->CreateShaderResourceView(images[i],&desc,&view));
            w->PSSetShaderResources(i,1,view.GetAddressOf());
        }
        D3D11_VIEWPORT vp{0,0,float(W),float(H),0,1};
        w->OMSetRenderTargets(1,output.GetAddressOf(),nullptr);
        w->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        w->VSSetShader(vert.Get(),nullptr,0);w->PSSetShader(pixel.Get(),nullptr,0);
        w->RSSetViewports(1,&vp);w->Draw(3,0);
        w->OMSetRenderTargets(0,nullptr,nullptr);
        w->CopyResource(cpu.Get(),sum.Get());
        ComPtr<ID3D11CommandList> list;check(w->FinishCommandList(FALSE,&list));
        ctx->ExecuteCommandList(list.Get(),TRUE);
        D3D11_MAPPED_SUBRESOURCE map{};
        check(ctx->Map(cpu.Get(),0,D3D11_MAP_READ,0,&map));
        U shown=0;
        for(U y=0;y<H;++y){
            const auto* q=static_cast<const BYTE*>(map.pData)+y*map.RowPitch;
            for(U x=0;x<W;++x,q+=4){
                result[0]+=q[0];result[1]+=q[1];
                if(!peak||!q[0])continue;
                if(q[2]>peak[0])peak[0]=q[2];
                if(q[3]>peak[1])peak[1]=q[3];
                if((t.mode==Repeat||delayed(t.mode))&&t.mode!=Reused&&shown++<8)
                    std::fprintf(stderr,"%u %c %u %u %u %u %u\n",t.mode,
                        &a==&full?'F':'A',x,y,U(q[0]),U(q[2]),U(q[3]));
            }
        }
        ctx->Unmap(cpu.Get(),0);
    }
    void observe(ID3D11DeviceContext* c,U n,U start,INT base){
        if(!ctx)init(c);
        if(c!=ctx.Get()||n%3||!n){t.error=1;return;}
        ComPtr<ID3D11RenderTargetView> rt;
        ComPtr<ID3D11DepthStencilView> ds;
        c->OMGetRenderTargets(1,&rt,&ds);
        if(!rt||!ds){t.error=2;return;}
        ComPtr<ID3D11Resource> rgb,z;
        rt->GetResource(&rgb);ds->GetResource(&z);
        auto& dest=!main.c||rgb.Get()==main.c.Get()?main:aux;
        if(!dest.c){
            check(rgb.As(&dest.c));check(z.As(&dest.z));
            D3D11_TEXTURE2D_DESC a{},b{};dest.c->GetDesc(&a);dest.z->GetDesc(&b);
            if(a.Width!=W||a.Height!=H||b.Width!=W||b.Height!=H||
               a.SampleDesc.Count!=8||b.SampleDesc.Count!=8||a.SampleDesc.Quality||b.SampleDesc.Quality||
               a.Format!=DXGI_FORMAT_R8G8B8A8_TYPELESS||b.Format!=DXGI_FORMAT_R32_TYPELESS){t.error=3;return;}
        }
        if(dest.c.Get()!=rgb.Get()||dest.z.Get()!=z.Get()){t.error=4;return;}
        if(&dest==&aux){
            if((t.mode!=Target&&!delayed(t.mode))||dest.z==main.z)t.error=5;
            if(!t.other&&delayed(t.mode)){
                // The first translated side draw has not run. Native work
                // preceding the switch must already be visible here.
                scratch.copy(c,main);t.snapped=true;
            }
            ++t.other;return;
        }
        if(t.snapped){t.error=13;return;}
        ++t.calls;
        if(t.mode==AbsentAgain||t.mode==Target||delayed(t.mode)||t.mode<Scope||t.mode==Repeat||t.mode==Barrier)return;
        if(t.calls==1)side.copy(c,main);
        if(t.mode!=Queue&&t.selected){t.seen+=n;return;}
        c->OMSetRenderTargets(1,side.rt.GetAddressOf(),side.ds.Get());
        if(t.mode!=Queue)c->DrawIndexed(n,start,base);
        else{
            // A callback can consume pieces of several submitted commands.
            // Replay each maximal contiguous run of retained triangles once.
            U keep=0;
            while(n){
                if(t.head>=t.total){t.error=11;break;}
                auto& part=t.parts[t.head];
                const U take=n<part.n?n:part.n;
                if(part.skip){
                    if(keep)c->DrawIndexed(keep,start-keep,base);
                    keep=0;t.seen+=take;
                }else keep+=take;
                part.n-=take;
                if(!part.n)++t.head;
                n-=take;start+=take;
            }
            if(keep)c->DrawIndexed(keep,start-keep,base);
        }
        c->OMSetRenderTargets(1,rt.GetAddressOf(),ds.Get());
    }
} work;
bool draw(api::command_list* cmd,U n,U instances,U start,INT base,U first){
    if(!enabled||busy||t.error)return false;
    busy=true;
    try {
        if(first||instances!=1||cmd->get_device()->get_api()!=api::device_api::d3d11)t.error=6;
        else work.observe(reinterpret_cast<ID3D11DeviceContext*>(uintptr_t(cmd->get_native())),n,start,base);
    }catch(...){t.error=7;}
    busy=false;
    return false;
}
void begin(U mode){
    t.snapped=false;t.total=t.head=0;t.mode=mode;t.selected=t.seen=t.error=t.calls=t.other=0;
    work.main={};work.aux={};enabled=true;
}
bool finish(U* out){
    enabled=false;
    if(!t.calls||t.error)return false;
    try{
        auto* c=work.ctx.Get();
        if(t.mode==Full){work.full.copy(c,work.main);return true;}
        if(t.mode==Absent){
            work.absent.copy(c,work.main);work.diff(work.full,work.absent,out+2,out+8);return true;
        }
        if(t.snapped){
            work.side.copy(c,work.main);
            work.diff(work.scratch,work.side,out+4);
        }else if(delayed(t.mode)&&!fault(t.mode))return false;
        work.scratch.copy(c,work.main);
        if(t.mode==AbsentAgain){
            work.diff(work.absent,work.scratch,out+2,out+8);return true;
        }
        work.diff(work.full,work.scratch,out,out+6);
        if(t.mode==Repeat||t.mode==Barrier||fault(t.mode))return !t.other;
        if(t.mode==Queue&&t.total!=t.head){t.error=12;return false;}
        if(t.mode==Target||delayed(t.mode)){
            if(!work.aux.c)return false;
            work.side.copy(c,work.aux);
        }
        work.diff(work.absent,work.side,out+2,out+8);
    }catch(...){t.error=8;return false;}
    return true;
}
void release(){enabled=false;work=Work{};}
}
extern "C" __declspec(dllexport) Trial* OpenPair(){
    t.start=begin;t.finish=finish;t.release=release;return &t;
}
BOOL APIENTRY DllMain(HMODULE m,DWORD reason,LPVOID){
    if(reason==DLL_PROCESS_ATTACH){
        if(!reshade::register_addon(m))return FALSE;
        reshade::register_event<reshade::addon_event::draw_indexed>(draw);
    }else if(reason==DLL_PROCESS_DETACH){
        reshade::unregister_event<reshade::addon_event::draw_indexed>(draw);
        reshade::unregister_addon(m);
    }
    return TRUE;
}
#else
#include <ddraw.h>
#include <d3d.h>
#include <bit>
// The pinned native flush uses transformed, already clipped and lit vertices.
constexpr DWORD DrawFlags=D3DDP_DONOTCLIP|D3DDP_DONOTUPDATEEXTENTS|D3DDP_DONOTLIGHT;
static_assert(DrawFlags==0x1c&&D3DFVF_TLVERTEX==0x1c4);
#include <io.h>
#include <fcntl.h>
#include <vector>
#include <array>
#include "paired_source_intervals.h"
struct Packet {
    U frame,owner,revision,first,n;
    std::array<D3DTLVERTEX,216> v;
};
int main() try {
    HWND wnd=CreateWindowExW(WS_EX_NOACTIVATE,L"STATIC",L"Offline gate comparison",WS_POPUP,0,0,W,H,nullptr,nullptr,nullptr,nullptr);
    if(!wnd||IsWindowVisible(wnd)||!LoadLibraryW(L".\\dxgi.dll"))return 2;
    auto ddlib=LoadLibraryW(L".\\DDraw.dll");
    if(!ddlib)return 3;
    auto create=std::bit_cast<decltype(&DirectDrawCreate)>(GetProcAddress(ddlib,"DirectDrawCreate"));
    if(!create)return 4;
    ComPtr<IDirectDraw> first;
    ComPtr<IDirectDraw4> dd;
    ComPtr<IDirect3D3> d3;
    check(create(nullptr,&first,nullptr));
    check(first->QueryInterface(IID_IDirectDraw4,reinterpret_cast<void**>(dd.GetAddressOf())));
    check(dd->SetCooperativeLevel(wnd,DDSCL_NORMAL));
    check(dd->QueryInterface(IID_IDirect3D3,reinterpret_cast<void**>(d3.GetAddressOf())));
    using Surface=ComPtr<IDirectDrawSurface4>;
    auto make=[&](DWORD w,DWORD h,DWORD role){
        DDSURFACEDESC2 d{};d.dwSize=sizeof(d);d.dwWidth=w;d.dwHeight=h;
        d.dwFlags=DDSD_CAPS|DDSD_WIDTH|DDSD_HEIGHT|DDSD_PIXELFORMAT;
        d.ddsCaps.dwCaps=role|DDSCAPS_VIDEOMEMORY;
        auto& f=d.ddpfPixelFormat;f.dwSize=sizeof(f);f.dwRGBBitCount=16;
        if(role==DDSCAPS_ZBUFFER){f.dwFlags=DDPF_ZBUFFER;f.dwZBitMask=0xffff;}
        else {f.dwFlags=DDPF_RGB;f.dwRBitMask=0xf800;f.dwGBitMask=0x07e0;f.dwBBitMask=0x1f;}
        Surface s;check(dd->CreateSurface(&d,&s,nullptr));return s;
    };
    auto scene=make(W,H,DDSCAPS_OFFSCREENPLAIN|DDSCAPS_3DDEVICE);
    auto depth=make(W,H,DDSCAPS_ZBUFFER);
    check(scene->AddAttachedSurface(depth.Get()));
    ComPtr<IDirect3DDevice3> dev;
    check(d3->CreateDevice(IID_IDirect3DHALDevice,scene.Get(),&dev,nullptr));
    ComPtr<IDirect3DViewport3> view;
    check(d3->CreateViewport(&view,nullptr));check(dev->AddViewport(view.Get()));
    D3DVIEWPORT2 vp{};vp.dwSize=sizeof(vp);vp.dwWidth=W;vp.dwHeight=H;
    vp.dvClipX=-1;vp.dvClipY=1;vp.dvClipWidth=vp.dvClipHeight=2;vp.dvMaxZ=1;
    check(view->SetViewport2(&vp));check(dev->SetCurrentViewport(view.Get()));

    auto alternate=make(W,H,DDSCAPS_OFFSCREENPLAIN|DDSCAPS_3DDEVICE);
    auto alternateZ=make(W,H,DDSCAPS_ZBUFFER);
    check(alternate->AddAttachedSurface(alternateZ.Get()));
    auto addon=GetModuleHandleW(L"GatePair.addon32");
    auto open=addon?std::bit_cast<Trial*(*)()>(GetProcAddress(addon,"OpenPair")):nullptr;
    if(!open)return 5;
    auto& t=*open();
    auto state=[&](D3DRENDERSTATETYPE k,DWORD v){check(dev->SetRenderState(k,v));};
    state(D3DRENDERSTATE_CULLMODE,D3DCULL_NONE);
    state(D3DRENDERSTATE_ZENABLE,TRUE);
    state(D3DRENDERSTATE_ZFUNC,D3DCMP_LESSEQUAL);
    state(D3DRENDERSTATE_SRCBLEND,D3DBLEND_SRCALPHA);
    state(D3DRENDERSTATE_DESTBLEND,D3DBLEND_INVSRCALPHA);
    auto boundary=[&](){
        DWORD was,now;
        check(dev->GetRenderState(D3DRENDERSTATE_ZWRITEENABLE,&was));
        state(D3DRENDERSTATE_ZWRITEENABLE,!was);
        state(D3DRENDERSTATE_ZWRITEENABLE,was);
        check(dev->GetRenderState(D3DRENDERSTATE_ZWRITEENABLE,&now));
        if(now!=was)throw std::runtime_error("State restoration");
    };
    auto target=[&](const Surface& s){
        check(dev->SetRenderTarget(s.Get(),0));
        Surface actual;check(dev->GetRenderTarget(&actual));
        if(s!=actual)throw std::runtime_error("Target mismatch");
    };
    // One mutable RGB565 source plus a second immutable version. Both are
    // produced from the same known upload, never by reading the game back.
    Surface bits[2];ComPtr<IDirect3DTexture2> paints[2];
    for(U k=0;k<2;++k){
        bits[k]=make(64,64,DDSCAPS_TEXTURE);
        check(bits[k]->QueryInterface(IID_IDirect3DTexture2,reinterpret_cast<void**>(paints[k].GetAddressOf())));
    }
    auto upload=[&](U k,bool changed){
        DDSURFACEDESC2 a{};a.dwSize=sizeof(a);
        check(bits[k]->Lock(nullptr,&a,DDLOCK_WAIT|DDLOCK_WRITEONLY,nullptr));
        if(!a.lpSurface||a.lPitch<128||a.dwWidth!=64||a.dwHeight!=64)
            throw std::runtime_error("Texture mismatch");
        for(U y=0;y<64;++y){
            auto* line=reinterpret_cast<WORD*>(static_cast<BYTE*>(a.lpSurface)+y*a.lPitch);
            for(U x=0;x<64;++x)line[x]=changed?0x03ff:((x/8+y/8)%2?0xfc00:0x07e0);
        }
        check(bits[k]->Unlock(nullptr));
    };
    upload(1,false);
    bool textured=false,rejected=false;
    gate_lab::Intervals* tracker=nullptr;
    U submittedCalls=0;
    // Only blend enable, depth writes and the controlled texture can change.
    // Preserve submitted TL vertices and indices before their buffers are reused.
    struct Copy {
        U nv,ni;
        DWORD alpha,zwrite;
        bool useTexture;
        std::array<D3DTLVERTEX,216> v;
        std::array<WORD,216> idx;
    };
    std::vector<Copy> kept;kept.reserve(2100);
    auto emit=[&](D3DTLVERTEX* vertices,U count,WORD* idx,U n){
        auto submit=[&](){check(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,vertices,count,idx,n,DrawFlags));};
        if(t.mode==Queue){
            if(t.total>=2100||!n||n%3)throw std::runtime_error("Invalid submission");
            t.parts[t.total++]={n,t.selected};
        }
        if(delayed(t.mode)&&!t.selected&&!rejected){
            if(count>216||n>216||kept.size()>=(t.mode==Overflow?2u:2100u)){
                rejected=true;submit();return;
            }
            auto& cmd=kept.emplace_back();
            cmd.nv=count;cmd.ni=n;cmd.useTexture=textured;
            check(dev->GetRenderState(D3DRENDERSTATE_ALPHABLENDENABLE,&cmd.alpha));
            check(dev->GetRenderState(D3DRENDERSTATE_ZWRITEENABLE,&cmd.zwrite));
            std::memcpy(cmd.v.data(),vertices,count*sizeof(*vertices));
            std::memcpy(cmd.idx.data(),idx,n*sizeof(*idx));
        }
        submit();
        if(tracker&&!tracker->accept(++submittedCalls,n,true))rejected=true;
        if(t.mode==Target&&!t.selected){target(alternate);submit();target(scene);}
    };
    auto rect=[&](float x,float y,float w,float h,float z,DWORD colour){
        D3DTLVERTEX vertices[4]{};
        for(unsigned i=0;i<4;i++){
            auto& v=vertices[i];
            v.sx=x+((i&1)?w:0);v.sy=y+((i&2)?h:0);
            v.sz=z;v.rhw=1;v.color=colour;
            v.tu=(i&1)?.75f:.25f;v.tv=(i&2)?.75f:.25f;
        }
        WORD ids[]={0,1,2,2,1,3};
        emit(vertices,4,ids,6);
    };
    if(_setmode(_fileno(stdin),_O_BINARY)==-1)return 6;
    auto read=[](void* p,size_t n){if(std::fread(p,1,n,stdin)!=n)throw std::runtime_error("Truncated input");};
    static_assert(sizeof(D3DTLVERTEX)==32);
    U count=0;read(&count,4);
    if(!count||count>1024)return 7;
    std::vector<Packet> packets(count);
    U prev=0,offset=0;
    WORD ids[216];for(WORD i=0;i<216;++i)ids[i]=i;
    for(auto& p:packets){
        read(&p,5*sizeof(U));
        if(p.frame!=prev)offset=0;
        if(!p.owner||!p.revision||!p.frame||p.frame<prev||p.first!=offset||
           !p.n||p.n%3||p.n>216)throw std::runtime_error("Invalid input");
        read(p.v.data(),p.n*sizeof(D3DTLVERTEX));prev=p.frame;offset+=p.n;
    }
    LARGE_INTEGER hz{};QueryPerformanceFrequency(&hz);
    auto stamp=[](){LARGE_INTEGER q{};QueryPerformanceCounter(&q);return q.QuadPart;};
    auto micros=[&](LONGLONG delta){return U(delta*1000000/hz.QuadPart);};
    for(U perOwner=0;perOwner<2;++perOwner)
    for(U cycle=0;cycle<6;++cycle)
    for(U lo=0,hi=0;lo<count;lo=hi){
        U frame=packets[lo].frame;
        while(hi<count&&packets[hi].frame==frame)++hi;
        for(U mode=Full;mode<=Ranges;mode++){
            rejected=false;upload(0,false);
            D3DRECT box{0,0,W,H};
            auto clear=[&](){check(view->Clear2(1,&box,D3DCLEAR_TARGET|D3DCLEAR_ZBUFFER,0xff182838,1,0));};
            if(mode==Target){target(alternate);clear();target(scene);}
            const auto ticket=gate_lab::fixture(frame,2,2);
            gate_lab::Intervals ranges(ticket);
            tracker=mode==Ranges?&ranges:nullptr;
            submittedCalls=0;
            kept.clear();clear();t.start(mode);
            const auto before=stamp();
            check(dev->BeginScene());
            state(D3DRENDERSTATE_ALPHABLENDENABLE,FALSE);
            state(D3DRENDERSTATE_ZWRITEENABLE,TRUE);
            rect(32,60,1820,950,.9999f,0xff304050);
            // Emulate the two polygon-list boundaries. Each packet models a
            // completed source flush, never execute the game routine twice.
            U scheduled=0,passes=0;
            U selectionMask=0;
            // The mixed test packs up to 72 triangles regardless of owner.
            // Older work can be flushed by a later model. No extra boundary.
            D3DTLVERTEX batch[216]{};
            U pending=0,mixed=0;
            auto flush=[&](){
                if(pending)emit(batch,pending,ids,pending);
                pending=0;
            };
            // The stress sweep groups by pass to make cross-owner packets.
            // The second sweep takes each owner's adjacent solid and blended
            // lists together as in the recording. The same UV checker is
            // reused for the ship surfaces and updated before private replay.
            U begin=lo;
            while(begin<hi){
                U end=hi;
                if(perOwner){
                    end=begin+1;
                    while(end<hi&&packets[end].owner==packets[begin].owner&&
                          packets[end].revision==packets[begin].revision)++end;
                }
                for(U pass=0;pass<2;++pass){
                    if(perOwner||pass){
                        state(D3DRENDERSTATE_ZWRITEENABLE,!pass);
                        state(D3DRENDERSTATE_ALPHABLENDENABLE,pass);
                    }
                    if(perOwner){textured=true;check(dev->SetTexture(0,paints[0].Get()));}
                    for(U i=begin,j=begin;i<end;i=j){
                        auto& item=packets[i];
                        while(j<end&&packets[j].owner==item.owner&&packets[j].revision==item.revision)++j;
                        const bool chosen=item.owner==ticket.owner;
                        const U rev=item.revision+U(chosen&&mode==Stale&&pass);
                        if(chosen&&(ticket.frame!=item.frame||rev!=ticket.revision))rejected=true;
                        if(chosen){
                            ++passes;
                            if(!(mode==Missing&&pass))selectionMask|=1u<<pass;
                            for(U k=i;k<j;k++)scheduled+=packets[k].n;
                            if(mode==Absent||mode==AbsentAgain)continue;
                        }
                        const bool surround=mode==Bracket||mode==Barrier;
                        if(chosen&&(mode==Entry||surround))boundary();
                        if(chosen&&tracker&&!tracker->enter(ticket,pass,pending/3))rejected=true;
                        t.selected=U(chosen&&!rejected&&!tracker);
                        for(U k=i;k<j;k++){
                            auto& p=packets[k];
                            for(U m=0;m<p.n;++m)
                                p.v[m].color=(pass?0x45000000u:0xff000000u)|
                                    (chosen?(pass?0x804030u:0xc82020u):0x1875c0u+item.owner*8);
                            if(!tracker)emit(p.v.data(),p.n,ids,p.n);
                            else for(U m=0;m<p.n;m+=3){
                                if(pending==216)flush();
                                std::memcpy(batch+pending,p.v.data()+m,3*sizeof(*batch));
                                pending+=3;
                            }
                        }
                        if(chosen&&tracker&&!tracker->leave(ticket,pass,pending/3))rejected=true;
                        if(chosen&&surround)boundary();
                        t.selected=0;
                    }
                    flush();
                    if(perOwner){check(dev->SetTexture(0,nullptr));textured=false;}
                    if(begin==lo)rect(810,430,390,50,.53f,pass?0x80505180:0xff5994b6);
                }
                begin=end;
            }
            if(passes!=2)throw std::runtime_error("Missing selected list");
            rect(672,380,590,430,.10f,0x6122ce60);
            state(D3DRENDERSTATE_ALPHABLENDENABLE,FALSE);
            state(D3DRENDERSTATE_ZWRITEENABLE,TRUE);
            textured=true;check(dev->SetTexture(0,paints[0].Get()));
            rect(920,475,95,36,.01f,0xffefc080);
            check(dev->SetTexture(0,nullptr));textured=false;
            check(dev->EndScene());
            const auto submitted=stamp();
            if(selectionMask!=3)rejected=true;
            if(tracker){
                if(!tracker->seal(ticket,pending/3,submittedCalls))rejected=true;
                U firstIndex=0;
                for(auto& cmd:kept){
                    if(rejected)break;
                    const U n=tracker->retain(firstIndex,cmd.idx.data(),cmd.ni);
                    if(n>cmd.ni){rejected=true;break;}
                    if(n&&n<cmd.ni)++mixed;
                    firstIndex+=cmd.ni;t.seen+=cmd.ni-n;
                    cmd.ni=n;
                }
                if(!tracker->done()||t.seen!=scheduled||bool(mixed)==bool(perOwner))rejected=true;
            }
            const bool freeze=mode==Frozen||(mode==Ranges&&perOwner);
            if(freeze||mode==Reused)upload(0,true);
            if(delayed(mode)&&!rejected){
                target(alternate);clear();check(dev->BeginScene());
                for(auto& cmd:kept){
                    if(!cmd.ni)continue;
                    state(D3DRENDERSTATE_ALPHABLENDENABLE,cmd.alpha);
                    state(D3DRENDERSTATE_ZWRITEENABLE,cmd.zwrite);
                    if(cmd.useTexture)check(dev->SetTexture(0,paints[freeze?1:0].Get()));
                    check(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,
                            cmd.v.data(),cmd.nv,cmd.idx.data(),cmd.ni,DrawFlags));
                    if(cmd.useTexture)check(dev->SetTexture(0,nullptr));
                }
                check(dev->EndScene());target(scene);
            }
            const auto paired=stamp();
            DDSURFACEDESC2 lock{};lock.dwSize=sizeof(lock);
            check(scene->Lock(nullptr,&lock,DDLOCK_WAIT|DDLOCK_READONLY,nullptr));
            check(scene->Unlock(nullptr));
            const auto drained=stamp();
            U r[10]{};
            if(!t.finish(r)){
                std::fprintf(stderr,"observer %u mode %u calls %u alt %u\n",t.error,mode,t.calls,t.other);
                return 9;
            }
            if(rejected!=fault(mode))throw std::runtime_error("Unexpected rejection");
            if(mode)std::printf("%u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u\n",
                frame,mode,r[0],r[1],r[2],r[3],scheduled,t.seen,U(rejected),t.calls,t.other,
                r[4],r[5],micros(submitted-before),micros(paired-submitted),micros(drained-before),r[6],r[7],r[8],r[9],mixed,perOwner);
            std::fflush(stdout);
        }
    }
    t.release();return 0;
}catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 10;}
#endif

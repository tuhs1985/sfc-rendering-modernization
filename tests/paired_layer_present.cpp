// Lab-only, hidden DXGI chain for the native B diagnostic build.
// Perform real conversions, a CPU edit and a final hardware resolve.
#include "../tools/ue_wrapper/pairing/paired_producer.h"
#include <d3dcompiler.h>
#include <cstdio>
#include <stdexcept>
#include <wrl/client.h>

using Microsoft::WRL::ComPtr;

static void check(HRESULT code){
    if(FAILED(code)){
        std::fprintf(stderr,"D3D error %08lX\n",static_cast<unsigned long>(code));
        throw std::runtime_error("hidden Device11 fixture");
    }
}

#ifdef SFC_PAUSE_SAMPLE
#ifdef SFC_INK_SAMPLE
#include "paired_ink_control.h"
#else
#include "paired_pause_control.h"
#endif
#endif

int main() try {
    sfc_pair::Link link;
    link.open(true);
    if(!link.page)return 2;
    const auto until=GetTickCount64()+10000;
    while(!link.bind(true)&&!link.stopping()&&GetTickCount64()<until)Sleep(2);
    if(!link.other||!(link.flags&sfc_pair::ObserveGame))return 3;
    if(!GetModuleHandleW(L"SFCRemixReturn.dll")||!GetModuleHandleW(L"dxgi.dll"))return 4;
#ifdef SFC_PAUSE_SAMPLE
    constexpr UINT W=1920,H=1080;
#else
    constexpr UINT W=640,H=480;
#endif
    HWND hwnd=CreateWindowExW(WS_EX_NOACTIVATE|WS_EX_TOOLWINDOW,L"STATIC",L"Layer fixture",
        WS_POPUP,0,0,W,H,nullptr,nullptr,nullptr,nullptr);
    if(!hwnd||IsWindowVisible(hwnd))return 5;
    DXGI_SWAP_CHAIN_DESC chain{};
    chain.BufferCount=1;chain.BufferDesc.Width=W;chain.BufferDesc.Height=H;
    chain.BufferDesc.Format=DXGI_FORMAT_R8G8B8A8_UNORM;
    chain.BufferUsage=DXGI_USAGE_RENDER_TARGET_OUTPUT;chain.SampleDesc.Count=1;
    chain.OutputWindow=hwnd;chain.Windowed=TRUE;chain.SwapEffect=DXGI_SWAP_EFFECT_SEQUENTIAL;
    ComPtr<ID3D11Device> d;
    ComPtr<ID3D11DeviceContext> c;
    ComPtr<IDXGISwapChain> swap;
#ifdef SFC_PAUSE_SAMPLE
    // Match the pinned translator, including the shader level.
    constexpr D3D_FEATURE_LEVEL level=D3D_FEATURE_LEVEL_10_1;
    check(D3D11CreateDeviceAndSwapChain(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,&level,1,
#else
    check(D3D11CreateDeviceAndSwapChain(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,nullptr,0,
#endif
          D3D11_SDK_VERSION,&chain,&swap,&d,nullptr,&c));
    ComPtr<ID3D11Texture2D> back;
    check(swap->GetBuffer(0,IID_PPV_ARGS(&back)));
    struct Target{
        ComPtr<ID3D11Texture2D> t;
        ComPtr<ID3D11RenderTargetView> rt;
        ComPtr<ID3D11ShaderResourceView> read;
    };
    auto make=[&](DXGI_FORMAT fmt,DXGI_FORMAT as,UINT samples){
        Target result;
        D3D11_TEXTURE2D_DESC desc{};
        desc.Width=W;desc.Height=H;desc.Format=fmt;
        desc.MipLevels=desc.ArraySize=1;desc.SampleDesc.Count=samples;
        desc.BindFlags=D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE;
        check(d->CreateTexture2D(&desc,nullptr,&result.t));
        D3D11_RENDER_TARGET_VIEW_DESC r{};r.Format=as;
        r.ViewDimension=samples>1?D3D11_RTV_DIMENSION_TEXTURE2DMS:D3D11_RTV_DIMENSION_TEXTURE2D;
        check(d->CreateRenderTargetView(result.t.Get(),&r,&result.rt));
        D3D11_SHADER_RESOURCE_VIEW_DESC s{};s.Format=as;
        s.ViewDimension=samples>1?D3D11_SRV_DIMENSION_TEXTURE2DMS:D3D11_SRV_DIMENSION_TEXTURE2D;
        if(samples==1)s.Texture2D.MipLevels=1;
        check(d->CreateShaderResourceView(result.t.Get(),&s,&result.read));
        return result;
    };
    auto scene=make(DXGI_FORMAT_R8G8B8A8_TYPELESS,DXGI_FORMAT_R8G8B8A8_UNORM,8);
    auto extra=make(DXGI_FORMAT_R8G8B8A8_TYPELESS,DXGI_FORMAT_R8G8B8A8_UNORM,8);
    D3D11_TEXTURE2D_DESC depthDesc{};
    scene.t->GetDesc(&depthDesc);
    depthDesc.Format=DXGI_FORMAT_D32_FLOAT;
    depthDesc.BindFlags=D3D11_BIND_DEPTH_STENCIL;
    ComPtr<ID3D11Texture2D> depth;
    ComPtr<ID3D11DepthStencilView> dsv;
    check(d->CreateTexture2D(&depthDesc,nullptr,&depth));
    check(d->CreateDepthStencilView(depth.Get(),nullptr,&dsv));
    auto single=make(DXGI_FORMAT_R8G8B8A8_TYPELESS,DXGI_FORMAT_R8G8B8A8_UNORM,1);
    auto first=make(DXGI_FORMAT_R16_TYPELESS,DXGI_FORMAT_R16_UINT,1);
    auto second=make(DXGI_FORMAT_R16_TYPELESS,DXGI_FORMAT_R16_UINT,1);
    auto cpu=[&](ID3D11Texture2D* input,UINT access){
        D3D11_TEXTURE2D_DESC desc{};
        input->GetDesc(&desc);desc.BindFlags=0;desc.MiscFlags=0;
        desc.Usage=D3D11_USAGE_STAGING;desc.CPUAccessFlags=access;
        ComPtr<ID3D11Texture2D> result;
        check(d->CreateTexture2D(&desc,nullptr,&result));
        return result;
    };
    auto staging=cpu(first.t.Get(),D3D11_CPU_ACCESS_READ|D3D11_CPU_ACCESS_WRITE);
    auto audit=cpu(back.Get(),D3D11_CPU_ACCESS_READ);
#ifdef SFC_PAUSE_SAMPLE
    const auto& code=pause_control::code;
#else
    const char code[]=R"(
        float4 vertex(uint i:SV_VertexID):SV_POSITION {
            return float4((i&2)?1:-1,(i&1)?1:-1,0,1);
        }
        float4 base():SV_TARGET {return float4(0,1,0,1);}
        Texture2D<float4> input:register(t0);
        void pack(float4 xy:SV_POSITION,out uint a:SV_TARGET0,out uint b:SV_TARGET1){
            a=input.Load(int3(xy.xy,0)).g>.5?0x7e0:0;b=a;
        }
        Texture2D<uint> left:register(t0);
        Texture2D<uint> right:register(t1);
        float4 final(float4 xy:SV_POSITION):SV_TARGET {
            int3 p=int3(xy.xy,0);
            return left.Load(p)!=right.Load(p)?float4(1,0,0,1):float4(0,1,0,1);
        }
    )";
#endif
    auto compile=[&](const char* entry,const char* target){
        ComPtr<ID3DBlob> result,err;
        auto status=D3DCompile(code,sizeof(code)-1,nullptr,nullptr,nullptr,entry,target,0,0,&result,&err);
        if(err)std::fprintf(stderr,"%s\n",static_cast<const char*>(err->GetBufferPointer()));
        check(status);return result;
    };
    auto bytes=compile("vertex","vs_4_1");
    ComPtr<ID3D11VertexShader> vs;
    check(d->CreateVertexShader(bytes->GetBufferPointer(),bytes->GetBufferSize(),nullptr,&vs));
    auto pixel=[&](const char* entry){
        auto b=compile(entry,"ps_4_1");ComPtr<ID3D11PixelShader> ps;
        check(d->CreatePixelShader(b->GetBufferPointer(),b->GetBufferSize(),nullptr,&ps));return ps;
    };
    auto base=pixel("base"),pack=pixel("pack"),finish=pixel("final");
    const D3D11_VIEWPORT viewport{0,0,W,H,0,1};
    const float black[4]={0,0,0,1};
    ComPtr<ID3D11RenderTargetView> initial;
    check(d->CreateRenderTargetView(back.Get(),nullptr,&initial));
    c->ClearRenderTargetView(initial.Get(),black);
    check(swap->Present(0,0)); // establish the producer thread
#ifdef SFC_PAUSE_SAMPLE
    pause_control::Frames frames(d.Get());
    for(UINT i=0;i<frames.length;i++){
        frames.begin(c.Get(),i);
#else
    for(UINT i=0;i<6;i++){
#endif
        c->RSSetViewports(1,&viewport);
        c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLESTRIP);
        c->VSSetShader(vs.Get(),nullptr,0);
        c->PSSetShader(base.Get(),nullptr,0);
        c->ClearDepthStencilView(dsv.Get(),D3D11_CLEAR_DEPTH,1.f,0);
        c->OMSetRenderTargets(1,scene.rt.GetAddressOf(),i==4?nullptr:dsv.Get());
        c->Draw(4,0);
#ifdef SFC_INK_SAMPLE
        frames.foreground(c.Get(),scene.rt.Get(),i);
#endif
        // A real draw on a second target must be reported independently
        // even though the UI conversion and the displayed image are unchanged.
        if(i==1){
            c->OMSetRenderTargets(1,extra.rt.GetAddressOf(),dsv.Get());
            c->Draw(4,0);
        }
        c->OMSetRenderTargets(0,nullptr,nullptr);
        c->ResolveSubresource(single.t.Get(),0,scene.t.Get(),0,chain.BufferDesc.Format);
        ID3D11RenderTargetView* mrt[]={first.rt.Get(),second.rt.Get()};
        c->OMSetRenderTargets(2,mrt,nullptr);
        c->PSSetShader(pack.Get(),nullptr,0);
        c->PSSetShaderResources(0,1,single.read.GetAddressOf());
        c->Draw(4,0);
        c->OMSetRenderTargets(0,nullptr,nullptr);
        // Two numerically identical packed planes. Using plane 1 as
        // the CPU source must still invalidate the observed dependency.
#ifdef SFC_PAUSE_SAMPLE
        const bool wrong=frames.wrong(i);
#else
        const bool wrong=i==2;
#endif
        c->CopyResource(staging.Get(),wrong?second.t.Get():first.t.Get());
        D3D11_MAPPED_SUBRESOURCE v{};
        check(c->Map(staging.Get(),0,D3D11_MAP_READ,0,&v));
        WORD const value=*static_cast<const WORD*>(v.pData);
        c->Unmap(staging.Get(),0);
        if(value!=0x7e0)return 6;
        check(c->Map(staging.Get(),0,D3D11_MAP_WRITE,0,&v));
#ifdef SFC_PAUSE_SAMPLE
        frames.edit(v,i);
#else
        *static_cast<WORD*>(v.pData)=0xf800;
#endif
        c->Unmap(staging.Get(),0);
        c->CopyResource(first.t.Get(),staging.Get());
        c->OMSetRenderTargets(1,scene.rt.GetAddressOf(),nullptr);
        c->PSSetShader(finish.Get(),nullptr,0);
        ID3D11ShaderResourceView* reads[]={first.read.Get(),second.read.Get()};
        c->PSSetShaderResources(0,2,reads);
        c->Draw(4,0);
        ID3D11ShaderResourceView* empty[2]{};
        c->PSSetShaderResources(0,2,empty);
        c->OMSetRenderTargets(0,nullptr,nullptr);
        c->ResolveSubresource(back.Get(),0,scene.t.Get(),0,chain.BufferDesc.Format);
#ifdef SFC_PAUSE_SAMPLE
        frames.capture(c.Get(),back.Get(),audit.Get(),i);
#endif
        check(swap->Present(0,0));
#ifdef SFC_PAUSE_SAMPLE
        frames.verify(c.Get(),audit.Get(),i);
#endif
        if(IsWindowVisible(hwnd))return 7;
    }
#ifdef SFC_PAUSE_SAMPLE
    frames.verify();
#else
    // CPU readback is outside the measured sequence, never in the observer.
    c->CopyResource(audit.Get(),back.Get());
    D3D11_MAPPED_SUBRESOURCE result{};
    check(c->Map(audit.Get(),0,D3D11_MAP_READ,0,&result));
    const auto* data=static_cast<const UINT*>(result.pData);
    const bool ok=data[0]==0xff0000ff && data[1]==0xff00ff00;
    c->Unmap(audit.Get(),0);
    if(!ok)return 8;
#endif
    std::puts("SFC_LAYER_FIXTURE_PASS");
    return 0;
}catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 1;}

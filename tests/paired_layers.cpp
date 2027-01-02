// Isolated D3D11 test. No HWND, game, renderer, present, input or game data.
// Dump individual RGBA8/D32 samples to a file for an independent CPU oracle.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <d3d11.h>
#include <d3dcompiler.h>
#include <wrl/client.h>
#include <array>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <cstring>
#include "paired_layer_events.h"

namespace {
using Microsoft::WRL::ComPtr;
constexpr UINT W=16,H=6,N=8,Bytes=W*H*N*8;
void check(HRESULT hr) {
    if(FAILED(hr)) {
        std::cerr<<"D3D11 error 0x"<<std::hex<<hr<<"\n";
        throw std::runtime_error("Native sample proof failed");
    }
}
constexpr const char Shader[]=R"(
cbuffer Params : register(b0) { float4 rgb; float4 depth; };
float4 vs(uint i:SV_VertexID):SV_Position {
    return float4(i==1 ? 3 : -1,i==2 ? 3 : -1,depth.x,1);
}
float4 ps():SV_Target { return rgb; }
Texture2DMS<float4,8> colour : register(t0);
Texture2DMS<float,8> z : register(t1);
RWStructuredBuffer<uint2> samples : register(u0);
[numthreads(8,1,1)]
void cs(uint3 p:SV_DispatchThreadID) {
    uint4 c=uint4(round(saturate(colour.Load(p.xy,p.z))*255));
    samples[(p.y*16+p.x)*8+p.z]=uint2(c.x|(c.y<<8)|(c.z<<16)|(c.w<<24),asuint(z.Load(p.xy,p.z)));
}
)";
ComPtr<ID3DBlob> compile(const char* entry,const char* target) {
    ComPtr<ID3DBlob> blob,errors;
    HRESULT hr=D3DCompile(Shader,sizeof(Shader)-1,nullptr,nullptr,nullptr,entry,target,
                          D3DCOMPILE_WARNINGS_ARE_ERRORS,0,&blob,&errors);
    if(FAILED(hr)&&errors)std::cerr<<static_cast<const char*>(errors->GetBufferPointer());
    check(hr);
    return blob;
}
struct Frame {
    ComPtr<ID3D11Texture2D> c,z;
    ComPtr<ID3D11RenderTargetView> rt;
    ComPtr<ID3D11DepthStencilView> ds;
    ComPtr<ID3D11ShaderResourceView> colour,depth;
    void init(ID3D11Device* d) {
        D3D11_TEXTURE2D_DESC a{};
        a.Width=W;a.Height=H;a.MipLevels=a.ArraySize=1;a.SampleDesc.Count=N;
        a.Format=DXGI_FORMAT_R8G8B8A8_UNORM;a.BindFlags=D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE;
        check(d->CreateTexture2D(&a,nullptr,&c));
        check(d->CreateRenderTargetView(c.Get(),nullptr,&rt));
        check(d->CreateShaderResourceView(c.Get(),nullptr,&colour));
        a.Format=DXGI_FORMAT_R32_TYPELESS;a.BindFlags=D3D11_BIND_DEPTH_STENCIL|D3D11_BIND_SHADER_RESOURCE;
        check(d->CreateTexture2D(&a,nullptr,&z));
        D3D11_DEPTH_STENCIL_VIEW_DESC dv{};
        dv.ViewDimension=D3D11_DSV_DIMENSION_TEXTURE2DMS;dv.Format=DXGI_FORMAT_D32_FLOAT;
        check(d->CreateDepthStencilView(z.Get(),&dv,&ds));
        D3D11_SHADER_RESOURCE_VIEW_DESC sv{};
        sv.ViewDimension=D3D11_SRV_DIMENSION_TEXTURE2DMS;sv.Format=DXGI_FORMAT_R32_FLOAT;
        check(d->CreateShaderResourceView(z.Get(),&sv,&depth));
    }
};

enum Mode { Opaque, Additive, Alpha, Interface };
struct Lab {
    ComPtr<ID3D11Device> device;
    ComPtr<ID3D11DeviceContext> ctx;
    ComPtr<ID3D11VertexShader> vs;
    ComPtr<ID3D11PixelShader> ps;
    ComPtr<ID3D11ComputeShader> cs;
    ComPtr<ID3D11RasterizerState> rs;
    ComPtr<ID3D11Buffer> constant,gpu,readback;
    ComPtr<ID3D11UnorderedAccessView> output;
    std::array<ComPtr<ID3D11DepthStencilState>,4> tests;
    std::array<ComPtr<ID3D11BlendState>,4> blends;
    Frame main,pre,work,recovery;
    LayerBranch* mirror=nullptr;
    Lab() {
#if defined(SFC_LAYER_OBSERVER)
        ComPtr<IDXGIFactory1> factory;
        check(CreateDXGIFactory1(IID_PPV_ARGS(&factory)));
#endif
        const D3D_FEATURE_LEVEL level=D3D_FEATURE_LEVEL_11_0;
        check(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,&level,1,
                               D3D11_SDK_VERSION,&device,nullptr,&ctx));
        auto* d=device.Get();
        for(auto* f:{&main,&pre,&work,&recovery})f->init(d);
        auto v=compile("vs","vs_5_0"),p=compile("ps","ps_5_0"),s=compile("cs","cs_5_0");
        check(d->CreateVertexShader(v->GetBufferPointer(),v->GetBufferSize(),nullptr,&vs));
        check(d->CreatePixelShader(p->GetBufferPointer(),p->GetBufferSize(),nullptr,&ps));
        check(d->CreateComputeShader(s->GetBufferPointer(),s->GetBufferSize(),nullptr,&cs));
        D3D11_RASTERIZER_DESC raster{};
        raster.FillMode=D3D11_FILL_SOLID;raster.CullMode=D3D11_CULL_NONE;
        raster.ScissorEnable=raster.MultisampleEnable=raster.DepthClipEnable=TRUE;
        check(d->CreateRasterizerState(&raster,&rs));
        for(auto m:{Opaque,Additive,Alpha,Interface}) {
            D3D11_DEPTH_STENCIL_DESC z{};
            z.DepthEnable=m!=Interface;z.DepthFunc=D3D11_COMPARISON_LESS;
            z.DepthWriteMask=m==Opaque?D3D11_DEPTH_WRITE_MASK_ALL:D3D11_DEPTH_WRITE_MASK_ZERO;
            check(d->CreateDepthStencilState(&z,&tests[m]));
            D3D11_BLEND_DESC bd{};
            auto& b=bd.RenderTarget[0];b.RenderTargetWriteMask=7;
            b.BlendEnable=m==Additive||m==Alpha;
            b.BlendOp=b.BlendOpAlpha=D3D11_BLEND_OP_ADD;
            b.SrcBlendAlpha=D3D11_BLEND_ONE;b.DestBlendAlpha=D3D11_BLEND_ZERO;
            b.SrcBlend=m==Alpha?D3D11_BLEND_SRC_ALPHA:D3D11_BLEND_ONE;
            b.DestBlend=m==Alpha?D3D11_BLEND_INV_SRC_ALPHA:D3D11_BLEND_ONE;
            check(d->CreateBlendState(&bd,&blends[m]));
        }
        D3D11_BUFFER_DESC buffer{};buffer.ByteWidth=32;buffer.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
        check(d->CreateBuffer(&buffer,nullptr,&constant));
        buffer.ByteWidth=Bytes;buffer.BindFlags=D3D11_BIND_UNORDERED_ACCESS;
        buffer.MiscFlags=D3D11_RESOURCE_MISC_BUFFER_STRUCTURED;buffer.StructureByteStride=8;
        check(d->CreateBuffer(&buffer,nullptr,&gpu));
        check(d->CreateUnorderedAccessView(gpu.Get(),nullptr,&output));
        buffer.Usage=D3D11_USAGE_STAGING;buffer.BindFlags=buffer.MiscFlags=buffer.StructureByteStride=0;
        buffer.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        check(d->CreateBuffer(&buffer,nullptr,&readback));
        ctx->VSSetShader(vs.Get(),nullptr,0);ctx->PSSetShader(ps.Get(),nullptr,0);
        ctx->VSSetConstantBuffers(0,1,constant.GetAddressOf());ctx->PSSetConstantBuffers(0,1,constant.GetAddressOf());
        ctx->RSSetState(rs.Get());ctx->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
#if defined(SFC_LAYER_OBSERVER)
        const UINT indices[]={0,1,2};
        D3D11_BUFFER_DESC desc{};desc.ByteWidth=sizeof(indices);
        desc.BindFlags=D3D11_BIND_INDEX_BUFFER;desc.Usage=D3D11_USAGE_IMMUTABLE;
        const D3D11_SUBRESOURCE_DATA initial{indices,0,0};
        ComPtr<ID3D11Buffer> index;
        check(d->CreateBuffer(&desc,&initial,&index));
        ctx->IASetIndexBuffer(index.Get(),DXGI_FORMAT_R32_UINT,0);
#endif
    }
    void copy(Frame& dest,Frame& source) {
        ctx->OMSetRenderTargets(0,nullptr,nullptr);
        ctx->CopyResource(dest.c.Get(),source.c.Get());ctx->CopyResource(dest.z.Get(),source.z.Get());
    }
    void begin(Frame& f) {
        const float sky[]={0.f,48.f/255,96.f/255,1.f};
        ctx->ClearRenderTargetView(f.rt.Get(),sky);
        ctx->ClearDepthStencilView(f.ds.Get(),D3D11_CLEAR_DEPTH,1,0);
        draw(f,Opaque,1,3,.125f,32,48,48);
    }
    void draw(Frame& f,Mode m,LONG x0,LONG x1,float z,float r,float g,float b,
              UINT mask=0xff,LONG y0=1,LONG y1=5) {
        const float data[]={r/255,g/255,b/255,m==Alpha?1.f/3:1.f,z,0.f,0.f,0.f};
        ctx->UpdateSubresource(constant.Get(),0,nullptr,data,0,0);
        ctx->OMSetRenderTargets(1,f.rt.GetAddressOf(),f.ds.Get());
        ctx->OMSetDepthStencilState(tests[m].Get(),0);
        ctx->OMSetBlendState(blends[m].Get(),nullptr,mask);
        D3D11_RECT rect{x0,y0,x1,y1};ctx->RSSetScissorRects(1,&rect);
        const auto issue=[&]{
#if defined(SFC_LAYER_OBSERVER)
            if(m==Opaque){ctx->DrawIndexed(3,0,0);return;}
#endif
            ctx->Draw(3,0);
        };
        issue();
        if(!mirror)return;
        auto& mstate=*mirror;
        const UINT id=++mstate.original;
        if(id>10 || &f!=&main)throw std::runtime_error("Unclassified draw");
        if(mstate.miss && id==5)return; // Lose the first additive effect on the side only.
        mstate.observed|=1u<<(id-1);
        if(mstate.omit && id<=3)return; // Only the known primary on the private branch.
        // Use the same dynamic contents before the next UpdateSubresource.
        // This fixture has exactly one RT, one DSV, no UAV, queries or predication.
        ComPtr<ID3D11RenderTargetView> rt;
        ComPtr<ID3D11DepthStencilView> ds;
        ctx->OMGetRenderTargets(1,&rt,&ds);
        if(rt.Get()!=main.rt.Get()||ds.Get()!=main.ds.Get())throw std::runtime_error("Wrong target");
        ctx->OMSetRenderTargets(1,work.rt.GetAddressOf(),work.ds.Get());
        issue();
        ctx->OMSetRenderTargets(1,rt.GetAddressOf(),ds.Get());
        ++mstate.duplicated;
    }
    void primary(Frame& f,LONG dx=0) {
        draw(f,Opaque,2+dx,12+dx,.5f,0,0,0);
        draw(f,Opaque,12+dx,13+dx,.5f,0,0,0,0x55);
        draw(f,Opaque,13+dx,14+dx,.5f,0,0,0,0xaa);
    }
    void neighbour(Frame& f) {draw(f,Opaque,9,12,.25f,24,60,120,0xff,2,4);}
    void overlay(Frame& f,bool alternate,bool reverse=false) {
        draw(f,Additive,3,5,.75f,alternate?144.f:48.f,0,0);
        draw(f,alternate?Alpha:Additive,5,7,.25f,alternate?192.f:64.f,0,0);
        draw(f,Additive,9,12,.375f,42,42,0);
        draw(f,Additive,12,14,.75f,96,0,0,0x55);
        if(reverse)draw(f,Interface,7,9,1,16,32,64);
        draw(f,Additive,7,9,.25f,24,0,0);
        if(!reverse)draw(f,Interface,7,9,1,16,32,64);
    }
    void dump(Frame& f,std::ofstream& out) {
        ctx->OMSetRenderTargets(0,nullptr,nullptr);
        ID3D11ShaderResourceView* views[]={f.colour.Get(),f.depth.Get()};
        ctx->CSSetShader(cs.Get(),nullptr,0);
        ctx->CSSetShaderResources(0,2,views);
        ctx->CSSetUnorderedAccessViews(0,1,output.GetAddressOf(),nullptr);
        ctx->Dispatch(W/8,H,N);
        ID3D11UnorderedAccessView* none=nullptr;
        ctx->CSSetUnorderedAccessViews(0,1,&none,nullptr);
        ID3D11ShaderResourceView* empty[2]{};
        ctx->CSSetShaderResources(0,2,empty);
        ctx->CopyResource(readback.Get(),gpu.Get());
        D3D11_MAPPED_SUBRESOURCE bytes{};
        check(ctx->Map(readback.Get(),0,D3D11_MAP_READ,0,&bytes));
        out.write(static_cast<const char*>(bytes.pData),Bytes);
        ctx->Unmap(readback.Get(),0);
        if(!out)throw std::runtime_error("Could not write layer fixture");
    }
    void viewport(bool inset) {
        const D3D11_VIEWPORT full{1,1,14,4,0,1},reduced{2,2,12,2,0,1};
        ctx->RSSetViewports(1,inset?&reduced:&full);
    }
    void moving(std::ofstream& out) {
#if defined(SFC_LAYER_OBSERVER)
        HMODULE observer=GetModuleHandleW(L"LayerEvents.addon32");
        if(!observer)throw std::runtime_error("ReShade did not register the test observer");
        using Getter=LayerTrace*(*)();
        const auto proc=GetProcAddress(observer,"LayerFixtureTrace");
        if(!proc)throw std::runtime_error("Missing observer report");
        Getter getter{};
        std::memcpy(&getter,&proc,sizeof(getter));
        auto* log=getter();
        log->textures={main.c.Get(),main.z.Get(),work.c.Get(),work.z.Get(),recovery.c.Get(),recovery.z.Get()};
        log->views={main.rt.Get(),main.ds.Get(),work.rt.Get(),work.ds.Get()};
        log->constant=constant.Get();
        log->sideColour=work.rt.Get();
        log->sideDepth=work.ds.Get();
        std::array<ComPtr<ID3D11Buffer>,LayerTrace::Capacity> staging;
        D3D11_BUFFER_DESC desc{};
        desc.ByteWidth=32;desc.Usage=D3D11_USAGE_STAGING;desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        for(UINT k=0;k<staging.size();++k){
            check(device->CreateBuffer(&desc,nullptr,&staging[k]));
            log->staging[k]=staging[k].Get();
        }
        log->thread=GetCurrentThreadId();
#endif
        UINT seq=0;
        for(bool inset:{false,true})for(bool history:{false,true})
        for(LONG dx:{0,1,2,-1,-2})for(bool omit:{false,true})for(bool miss:{false,true}){
            viewport(inset);
            begin(main);
            copy(work,main);
            LayerBranch state{omit,miss};
#if defined(SFC_LAYER_BRANCH)
            log->branch=&state;
#else
            mirror=&state;
#endif
            primary(main,dx);
            neighbour(main);
            overlay(main,history);
#if defined(SFC_LAYER_BRANCH)
            log->branch=nullptr;
#else
            mirror=nullptr;
#endif
            const bool complete=state.original==10 && state.observed==1023 &&
                                state.duplicated==(omit?7u:10u);
            copy(recovery,complete?work:main);
            const UINT stamp[]={++seq,UINT(inset),UINT(history),UINT(dx),UINT(omit),
                                state.observed,state.duplicated,UINT(complete)};
            out.write(reinterpret_cast<const char*>(stamp),sizeof(stamp));
            dump(main,out);dump(work,out);dump(recovery,out);
        }
#if defined(SFC_LAYER_OBSERVER)
        log->thread=0;
        if(log->captured!=staging.size()||log->pending||std::filesystem::exists("versions.bin"))
            throw std::runtime_error("Missing, unmatched or stale version");
        // Wait only at offline verification, after observation has stopped.
        std::ofstream versions("versions.bin",std::ios::binary);
        for(auto& buffer:staging){
            D3D11_MAPPED_SUBRESOURCE view{};
            check(ctx->Map(buffer.Get(),0,D3D11_MAP_READ,0,&view));
            versions.write(static_cast<const char*>(view.pData),desc.ByteWidth);
            ctx->Unmap(buffer.Get(),0);
        }
        versions.close();
        if(!versions)throw std::runtime_error("Could not save GPU versions");
        if(!log->total||log->total>log->events.size()||std::filesystem::exists("events.bin"))
            throw std::runtime_error("Invalid or stale draw trace");
        std::ofstream events("events.bin",std::ios::binary);
        events.write(reinterpret_cast<const char*>(log->events.data()),log->total*sizeof(LayerTrace::Row));
        events.close();
        if(!events)throw std::runtime_error("Could not save observer events");
#endif
    }
    void render(bool inset,bool alternate,std::ofstream& out) {
        viewport(inset);
        begin(main);copy(pre,main);dump(pre,out);
        primary(main);neighbour(main);dump(main,out);
        overlay(main,alternate);copy(recovery,main);dump(main,out);
        // Direct reference without primary, then reconstruction on a separate
        // target. Both must keep the other object and later native draws.
        begin(work);neighbour(work);overlay(work,alternate);dump(work,out);
        copy(work,pre);neighbour(work);overlay(work,alternate);dump(work,out);
        copy(work,pre);neighbour(work);overlay(work,alternate,true);dump(work,out);
        // Discard the bad branch, then restore the intact native frame.
        copy(work,recovery);dump(work,out);
    }
};
}

int wmain(int argc,wchar_t** argv) {
    try {
        if((argc!=2&&argc!=3)||std::filesystem::exists(argv[1])||
           (argc==3&&std::filesystem::exists(argv[2])))return 2;
        Lab lab;
        std::ofstream out(std::filesystem::path(argv[1]),std::ios::binary);
        for(bool inset:{false,true})for(bool alternate:{false,true})lab.render(inset,alternate,out);
        out.close();
        if(argc==3){
            if(std::filesystem::exists(argv[2]))return 2;
            std::ofstream branches(std::filesystem::path(argv[2]),std::ios::binary);
            lab.moving(branches);
            branches.close();
            if(!branches)return 1;
        }
        return out?0:1;
    } catch(const std::exception& e) {
        std::cerr<<e.what()<<'\n';
        return 1;
    }
}

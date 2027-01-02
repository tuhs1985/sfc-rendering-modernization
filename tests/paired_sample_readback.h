#pragma once
// Diagnostic readback only after the native draw sequence. The game never
// imports this code. Use SM4.1 to match the wrapper's real feature level.
#include <d3d11.h>
#include <d3dcompiler.h>
#include <wrl/client.h>
#include <cstring>
#include <stdexcept>

namespace split_test {
using Microsoft::WRL::ComPtr;
inline void ok(HRESULT hr){if(FAILED(hr))throw std::runtime_error("D3D11 sample check");}

struct Frame {
    ComPtr<ID3D11Texture2D> colour,depth;
    ComPtr<ID3D11RenderTargetView> rt;
    ComPtr<ID3D11DepthStencilView> ds;

    void init(ID3D11Device* d){
        D3D11_TEXTURE2D_DESC t{};
        t.Width=64;t.Height=48;t.ArraySize=t.MipLevels=1;
        t.SampleDesc.Count=8;t.Format=DXGI_FORMAT_R8G8B8A8_TYPELESS;
        t.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET;
        ok(d->CreateTexture2D(&t,nullptr,&colour));
        D3D11_RENDER_TARGET_VIEW_DESC r{};
        r.ViewDimension=D3D11_RTV_DIMENSION_TEXTURE2DMS;r.Format=DXGI_FORMAT_R8G8B8A8_UNORM;
        ok(d->CreateRenderTargetView(colour.Get(),&r,&rt));
        t.Format=DXGI_FORMAT_R32_TYPELESS;
        t.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_DEPTH_STENCIL;
        ok(d->CreateTexture2D(&t,nullptr,&depth));
        D3D11_DEPTH_STENCIL_VIEW_DESC z{};
        z.ViewDimension=D3D11_DSV_DIMENSION_TEXTURE2DMS;z.Format=DXGI_FORMAT_D32_FLOAT;
        ok(d->CreateDepthStencilView(depth.Get(),&z,&ds));
    }
};

struct Readback {
    ComPtr<ID3D11Device> device;
    ComPtr<ID3D11Texture2D> packed,cpu;
    ComPtr<ID3D11RenderTargetView> target;
    ComPtr<ID3D11VertexShader> vs;
    ComPtr<ID3D11PixelShader> ps;
    void init(ID3D11DeviceContext* ctx){
        ctx->GetDevice(&device);
        const char shader[]=R"(
        Texture2DMS<float4,8> colours:register(t0);
        Texture2DMS<float,8> depths:register(t1);
        float4 vs(uint i:SV_VertexID):SV_POSITION {
            return float4(i==2 ? 3 : -1,i==1 ? 3 : -1,0,1);
        }
        uint2 ps(float4 pos:SV_POSITION):SV_TARGET {
            int2 xy=int2(pos.xy); int s=xy.x%8;xy.x/=8;
            uint4 c=uint4(round(saturate(colours.Load(xy,s))*255));
            return uint2(c.x|(c.y<<8)|(c.z<<16)|(c.w<<24),asuint(depths.Load(xy,s)));
        }
        )";
        ComPtr<ID3DBlob> v,p;
        ok(D3DCompile(shader,sizeof(shader)-1,nullptr,nullptr,nullptr,"vs","vs_4_1",0,0,&v,nullptr));
        ok(D3DCompile(shader,sizeof(shader)-1,nullptr,nullptr,nullptr,"ps","ps_4_1",0,0,&p,nullptr));
        ok(device->CreateVertexShader(v->GetBufferPointer(),v->GetBufferSize(),nullptr,&vs));
        ok(device->CreatePixelShader(p->GetBufferPointer(),p->GetBufferSize(),nullptr,&ps));
        D3D11_TEXTURE2D_DESC t{};
        t.Width=64*8;t.Height=48;t.ArraySize=t.MipLevels=t.SampleDesc.Count=1;
        t.Format=DXGI_FORMAT_R32G32_UINT;t.BindFlags=D3D11_BIND_RENDER_TARGET;
        ok(device->CreateTexture2D(&t,nullptr,&packed));
        ok(device->CreateRenderTargetView(packed.Get(),nullptr,&target));
        t.Usage=D3D11_USAGE_STAGING;t.BindFlags=0;t.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        ok(device->CreateTexture2D(&t,nullptr,&cpu));
    }
    void read(ID3D11DeviceContext* ctx,const Frame& f,void* dst){
        ComPtr<ID3D11DeviceContext> isolated;
        ok(device->CreateDeferredContext(0,&isolated));
        D3D11_SHADER_RESOURCE_VIEW_DESC v{};
        v.ViewDimension=D3D11_SRV_DIMENSION_TEXTURE2DMS;
        v.Format=DXGI_FORMAT_R8G8B8A8_UNORM;
        ComPtr<ID3D11ShaderResourceView> c,z;
        ok(device->CreateShaderResourceView(f.colour.Get(),&v,&c));
        v.Format=DXGI_FORMAT_R32_FLOAT;
        ok(device->CreateShaderResourceView(f.depth.Get(),&v,&z));
        ID3D11ShaderResourceView* inputs[]={c.Get(),z.Get()};
        D3D11_VIEWPORT vp{0,0,64*8,48,0,1};
        isolated->OMSetRenderTargets(1,target.GetAddressOf(),nullptr);
        isolated->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        isolated->VSSetShader(vs.Get(),nullptr,0);
        isolated->PSSetShader(ps.Get(),nullptr,0);
        isolated->PSSetShaderResources(0,2,inputs);
        isolated->RSSetViewports(1,&vp);
        isolated->Draw(3,0);
        isolated->OMSetRenderTargets(0,nullptr,nullptr);
        isolated->CopyResource(cpu.Get(),packed.Get());
        ComPtr<ID3D11CommandList> list;
        ok(isolated->FinishCommandList(FALSE,&list));
        ctx->ExecuteCommandList(list.Get(),TRUE);
        D3D11_MAPPED_SUBRESOURCE map{};
        ok(ctx->Map(cpu.Get(),0,D3D11_MAP_READ,0,&map));
        for(unsigned y=0;y<48;y++)std::memcpy(static_cast<BYTE*>(dst)+y*4096,
            static_cast<const BYTE*>(map.pData)+y*map.RowPitch,4096);
        ctx->Unmap(cpu.Get(),0);
    }
};
}

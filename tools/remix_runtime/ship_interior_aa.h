#pragma once
// One optional, colour-only SMAA pass per admitted frame. Only the private
// command recorder may be cleared. Execute with restoration on a host context.
#include <d3d11.h>
#include <wrl/client.h>
#include <cmath>
#include "ShipInteriorData.h"

namespace ship_interior {
using Microsoft::WRL::ComPtr;
struct Lens {float pitch,farDepth,numerator;};

class Pass {
    struct Surface {
        ComPtr<ID3D11ShaderResourceView> read;
        ComPtr<ID3D11RenderTargetView> write;
        bool create(ID3D11Device* d,UINT w,UINT h,DXGI_FORMAT format){
            D3D11_TEXTURE2D_DESC a{};a.Width=w;a.Height=h;a.Format=format;
            a.ArraySize=a.MipLevels=a.SampleDesc.Count=1;
            a.BindFlags=D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE;
            ComPtr<ID3D11Texture2D> t;
            return SUCCEEDED(d->CreateTexture2D(&a,nullptr,&t)) &&
                   SUCCEEDED(d->CreateShaderResourceView(t.Get(),nullptr,&read)) &&
                   SUCCEEDED(d->CreateRenderTargetView(t.Get(),nullptr,&write));
        }
    };
    struct Targets {
        UINT w=0,h=0;
        Surface edges,weights,colour;
    } targets;
    ComPtr<ID3D11Device> device;
    ComPtr<ID3D11DeviceContext> recorder;
    ComPtr<ID3D11VertexShader> vertex;
    ComPtr<ID3D11PixelShader> shaders[3];
    ComPtr<ID3D11Buffer> parameters;
    ComPtr<ID3D11SamplerState> linear,point;
    ComPtr<ID3D11ShaderResourceView> area,search;
    UINT selected=0;

    bool lookup(const unsigned char* data,UINT w,UINT h,UINT channels,
                ComPtr<ID3D11ShaderResourceView>& view){
        D3D11_TEXTURE2D_DESC t{};t.Width=w;t.Height=h;t.MipLevels=t.ArraySize=t.SampleDesc.Count=1;
        t.Format=channels==1?DXGI_FORMAT_R8_UNORM:DXGI_FORMAT_R8G8_UNORM;
        t.Usage=D3D11_USAGE_IMMUTABLE;t.BindFlags=D3D11_BIND_SHADER_RESOURCE;
        D3D11_SUBRESOURCE_DATA initial{data,w*channels,0};
        ComPtr<ID3D11Texture2D> texture;
        return SUCCEEDED(device->CreateTexture2D(&t,&initial,&texture)) &&
               SUCCEEDED(device->CreateShaderResourceView(texture.Get(),nullptr,&view));
    }
    bool build(ID3D11Device* d,UINT mode){
        if(!d || (mode!=1&&mode!=2) || d->GetFeatureLevel()<D3D_FEATURE_LEVEL_10_1)return false;
        device=d;
        namespace fx=ship_smaa_data;
        static_assert(sizeof(fx::area)==160*560*2 && sizeof(fx::search)==64*16);
        if(FAILED(d->CreateDeferredContext(0,&recorder)) ||
           FAILED(d->CreateVertexShader(fx::vertex,sizeof(fx::vertex),nullptr,&vertex)) ||
           FAILED(d->CreatePixelShader(fx::edge,sizeof(fx::edge),nullptr,&shaders[0])) ||
           FAILED(d->CreatePixelShader(fx::weight,sizeof(fx::weight),nullptr,&shaders[1])) ||
           FAILED(d->CreatePixelShader(mode==1?fx::adaptive:fx::bends,
               mode==1?sizeof(fx::adaptive):sizeof(fx::bends),nullptr,&shaders[2])))return false;
        D3D11_BUFFER_DESC cb{};cb.ByteWidth=32;cb.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
        D3D11_SAMPLER_DESC s{};s.AddressU=s.AddressV=s.AddressW=D3D11_TEXTURE_ADDRESS_CLAMP;
        s.Filter=D3D11_FILTER_MIN_MAG_LINEAR_MIP_POINT;s.ComparisonFunc=D3D11_COMPARISON_NEVER;
        if(FAILED(d->CreateBuffer(&cb,nullptr,&parameters))||FAILED(d->CreateSamplerState(&s,&linear)))return false;
        s.Filter=D3D11_FILTER_MIN_MAG_MIP_POINT;
        if(FAILED(d->CreateSamplerState(&s,&point))||!lookup(fx::area,160,560,2,area)||
           !lookup(fx::search,64,16,1,search))return false;
        selected=mode;
        return true;
    }
    bool resize(UINT w,UINT h){
        if(w==targets.w&&h==targets.h)return true;
        Targets next;next.w=w;next.h=h;
        if(!next.edges.create(device.Get(),w,h,DXGI_FORMAT_R8G8_UNORM) ||
           !next.weights.create(device.Get(),w,h,DXGI_FORMAT_R8G8B8A8_UNORM) ||
           !next.colour.create(device.Get(),w,h,DXGI_FORMAT_B8G8R8A8_UNORM))return false;
        targets=std::move(next);
        return true;
    }
public:
    bool init(ID3D11Device* d,UINT mode){
        if(!mode){*this=Pass{};return true;}
        if(selected==mode&&device.Get()==d)return true;
        Pass candidate;
        if(!candidate.build(d,mode))return false;
        *this=std::move(candidate);
        return true;
    }
    ID3D11ShaderResourceView* result()const{return targets.colour.read.Get();}
    // Inputs must be from one coherent lease. Only the isolated inspector
    // can omit owner IDs. It supplies a negative linear-depth numerator.
    ID3D11ShaderResourceView* apply(ID3D11DeviceContext* immediate,ID3D11ShaderResourceView* colour,
            ID3D11ShaderResourceView* depth,ID3D11ShaderResourceView* owner,Lens lens,
            ID3D11CommandList** pending=nullptr){
        if(pending)*pending=nullptr;
        if(!selected||!immediate||immediate->GetType()!=D3D11_DEVICE_CONTEXT_IMMEDIATE||
           !colour||!depth||colour==result()||!std::isfinite(lens.pitch)||lens.pitch<=0||
           !std::isfinite(lens.farDepth)||lens.farDepth<1||!std::isfinite(lens.numerator)||
           (owner?lens.numerator!=0:lens.numerator>=0))return nullptr;
        ComPtr<ID3D11Device> active;immediate->GetDevice(&active);
        if(active.Get()!=device.Get())return nullptr;
        UINT w=0,h=0;
        ID3D11ShaderResourceView* sources[]={colour,depth,owner};
        for(UINT i=0;i<(owner?3u:2u);++i){
            D3D11_SHADER_RESOURCE_VIEW_DESC s{};sources[i]->GetDesc(&s);
            if(s.ViewDimension!=D3D11_SRV_DIMENSION_TEXTURE2D||s.Texture2D.MostDetailedMip||
               s.Texture2D.MipLevels!=1||s.Format!=(i?DXGI_FORMAT_R32_FLOAT:DXGI_FORMAT_B8G8R8A8_UNORM))return nullptr;
            ComPtr<ID3D11Resource> resource;ComPtr<ID3D11Texture2D> texture;
            sources[i]->GetResource(&resource);
            if(FAILED(resource.As(&texture)))return nullptr;
            texture->GetDevice(active.ReleaseAndGetAddressOf());
            if(active.Get()!=device.Get())return nullptr;
            D3D11_TEXTURE2D_DESC t{};texture->GetDesc(&t);
            if(!i){w=t.Width;h=t.Height;}
            if(w!=t.Width||h!=t.Height||t.SampleDesc.Count!=1||t.ArraySize!=1||t.MipLevels!=1)return nullptr;
        }
        if(!w||!h||w>3840||h>2160||!resize(w,h))return nullptr;
        auto* cmd=recorder.Get();
        cmd->ClearState();
        const float params[]={1.f/w,1.f/h,float(w),float(h),lens.pitch,lens.farDepth,lens.numerator,0};
        cmd->UpdateSubresource(parameters.Get(),0,nullptr,params,0,0);
        D3D11_VIEWPORT viewport{0,0,float(w),float(h),0,1};cmd->RSSetViewports(1,&viewport);
        cmd->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        cmd->VSSetShader(vertex.Get(),nullptr,0);
        cmd->PSSetConstantBuffers(0,1,parameters.GetAddressOf());
        ID3D11SamplerState* samplers[]={linear.Get(),point.Get()};
        cmd->PSSetSamplers(0,2,samplers);
        ID3D11ShaderResourceView* inputs[]={colour,depth,owner,nullptr,area.Get(),search.Get(),nullptr};
        cmd->PSSetShaderResources(0,7,inputs);
        const float clear[4]{};cmd->ClearRenderTargetView(targets.edges.write.Get(),clear);
        auto draw=[&](UINT index,Surface& dst){
            cmd->PSSetShader(shaders[index].Get(),nullptr,0);
            cmd->OMSetRenderTargets(1,dst.write.GetAddressOf(),nullptr);
            cmd->Draw(3,0);
            cmd->OMSetRenderTargets(0,nullptr,nullptr);
        };
        draw(0,targets.edges);cmd->PSSetShaderResources(3,1,targets.edges.read.GetAddressOf());
        draw(1,targets.weights);cmd->PSSetShaderResources(6,1,targets.weights.read.GetAddressOf());
        draw(2,targets.colour);
        ComPtr<ID3D11CommandList> list;
        if(FAILED(cmd->FinishCommandList(FALSE,&list)))return nullptr;
        if(pending)*pending=list.Detach();
        else immediate->ExecuteCommandList(list.Get(),TRUE);
        return result();
    }
};
} // namespace ship_interior

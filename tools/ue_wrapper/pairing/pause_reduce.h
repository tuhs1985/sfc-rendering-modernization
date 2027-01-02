#pragma once
// Private D3D11 diagnostic. Never retain the source image, touch its bindings,
// read a game map, issue a Flush, or wait for an unfinished measurement.
#include <d3d11.h>
#include <wrl/client.h>
#include "pause_vertex.inc"
#include "pause_reduce.inc"

namespace sfc_pause {
using Microsoft::WRL::ComPtr;
using u32=uint32_t;

constexpr u32 Stride=7, MaxDraws=192, SlotCount=4;
struct Draw {
    u32 count, state;
};
struct Sample {
    u32 ordinal, flags, count, overflow;
    u32 scores[10];
    Draw draws[MaxDraws];
};
static_assert(sizeof(Sample)==1592);

struct Monitor {
    struct Slot {
        ComPtr<ID3D11Texture2D> read;
        Sample* pending{};
    } slots[SlotCount];
    ComPtr<ID3D11Texture2D> crop[4];
    ComPtr<ID3D11CommandList> commands;
    ComPtr<ID3D11Texture2D> results;
    uintptr_t deviceId{}, immediateId{}, textureOwner{};
    u32 next{}, rejected{};

    bool init(ID3D11Device* device){
        if(!device||device->GetFeatureLevel()<D3D_FEATURE_LEVEL_10_1)return false;
        deviceId=uintptr_t(device);
        ComPtr<ID3D11DeviceContext> immediate;
        device->GetImmediateContext(&immediate);
        immediateId=uintptr_t(immediate.Get());
        if(!immediateId)return false;
        // A single 10 x 1 draw, recorded only during initialization. No changes
        // to the immediate context survive ExecuteCommandList(TRUE).
        ComPtr<ID3D11DeviceContext> work;
        ComPtr<ID3D11VertexShader> vertex;
        ComPtr<ID3D11PixelShader> shader;
        if(FAILED(device->CreateDeferredContext(0,&work)) ||
           FAILED(device->CreateVertexShader(PAUSE_VS,sizeof(PAUSE_VS),nullptr,&vertex)) ||
           FAILED(device->CreatePixelShader(PAUSE_PS,sizeof(PAUSE_PS),nullptr,&shader)))return false;
        work->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        work->VSSetShader(vertex.Get(),nullptr,0);
        work->PSSetShader(shader.Get(),nullptr,0);
        for(UINT i=0;i<4;i++){
            const bool packed=i==1||i==2;
            D3D11_TEXTURE2D_DESC d{};
            d.Width=228;d.Height=48;d.MipLevels=d.ArraySize=d.SampleDesc.Count=1;
            d.Format=packed?DXGI_FORMAT_R16_UINT:DXGI_FORMAT_R8G8B8A8_UNORM;
            d.BindFlags=D3D11_BIND_SHADER_RESOURCE;
            ComPtr<ID3D11ShaderResourceView> view;
            if(FAILED(device->CreateTexture2D(&d,nullptr,&crop[i])) ||
               FAILED(device->CreateShaderResourceView(crop[i].Get(),nullptr,&view)))return false;
            work->PSSetShaderResources(i,1,view.GetAddressOf());
        }
        // A wrapped D3D11 texture can report a proxy from GetDevice even
        // though its immediate context reports the native device. Learn the
        // texture identity only from a resource we made on this device.
        ComPtr<ID3D11Device> owner;
        crop[0]->GetDevice(&owner);
        textureOwner=uintptr_t(owner.Get());
        if(!textureOwner)return false;
        D3D11_TEXTURE2D_DESC data{};
        data.Width=10;data.Height=data.ArraySize=data.MipLevels=data.SampleDesc.Count=1;
        data.Format=DXGI_FORMAT_R32_UINT;
        data.BindFlags=D3D11_BIND_RENDER_TARGET;
        ComPtr<ID3D11RenderTargetView> output;
        if(FAILED(device->CreateTexture2D(&data,nullptr,&results)) ||
           FAILED(device->CreateRenderTargetView(results.Get(),nullptr,&output)))return false;
        D3D11_VIEWPORT vp{0,0,10,1,0,1};
        work->RSSetViewports(1,&vp);
        work->OMSetRenderTargets(1,output.GetAddressOf(),nullptr);
        work->Draw(3,0);
        if(FAILED(work->FinishCommandList(FALSE,&commands)))return false;
        data.Usage=D3D11_USAGE_STAGING;
        data.BindFlags=0;
        data.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        for(auto& slot:slots)
            if(FAILED(device->CreateTexture2D(&data,nullptr,&slot.read)))return false;
        return true;
    }

    void capture(Sample& sample,ID3D11DeviceContext* c,UINT stage,ID3D11Resource* source){
        if(rejected||stage>=4||sample.flags!=((1u<<stage)-1u))return;
        if(!source||!c){rejected=10+stage;return;}
        ComPtr<ID3D11Texture2D> texture;
        if(FAILED(source->QueryInterface(IID_PPV_ARGS(&texture)))){rejected=20+stage;return;}
        D3D11_TEXTURE2D_DESC d{};
        texture->GetDesc(&d);
        if(d.Width!=1920||d.Height!=1080||d.MipLevels!=1||d.ArraySize!=1||d.SampleDesc.Count!=1){rejected=30+stage;return;}
        if(stage==1||stage==2){
            if(d.Format!=DXGI_FORMAT_R16_TYPELESS&&d.Format!=DXGI_FORMAT_R16_UINT){rejected=40+stage;return;}
        }else if(d.Format!=DXGI_FORMAT_R8G8B8A8_TYPELESS&&d.Format!=DXGI_FORMAT_R8G8B8A8_UNORM){rejected=50+stage;return;}
        ComPtr<ID3D11Device> d0,d1;
        texture->GetDevice(&d0);c->GetDevice(&d1);
        const unsigned mismatch=(uintptr_t(d0.Get())!=textureOwner&&uintptr_t(d0.Get())!=deviceId?1u:0u)|
            (uintptr_t(d1.Get())!=deviceId?2u:0u)|(uintptr_t(c)!=immediateId?4u:0u)|
            (c->GetType()!=D3D11_DEVICE_CONTEXT_IMMEDIATE?8u:0u);
        if(mismatch){rejected=100+stage*16+mismatch;return;}
        const D3D11_BOX area{896,516,0,1124,564,1};
        c->CopySubresourceRegion(crop[stage].Get(),0,0,0,0,source,0,&area);
        sample.flags|=1u<<stage;
    }

    void submit(ID3D11DeviceContext* c,Sample& sample){
        if(sample.flags!=15)return;
        auto& slot=slots[next];
        if(slot.pending){sample.flags|=32;return;}
        c->ExecuteCommandList(commands.Get(),TRUE);
        c->CopySubresourceRegion(slot.read.Get(),0,0,0,0,results.Get(),0,nullptr);
        slot.pending=&sample;
        next=(next+1)%SlotCount;
    }

    bool poll(ID3D11DeviceContext* c){
        for(auto& slot:slots)if(slot.pending){
            D3D11_MAPPED_SUBRESOURCE read{};
            const HRESULT hr=c->Map(slot.read.Get(),0,D3D11_MAP_READ,D3D11_MAP_FLAG_DO_NOT_WAIT,&read);
            if(hr==DXGI_ERROR_WAS_STILL_DRAWING)continue;
            if(FAILED(hr))return false;
            // Only the ten aggregate counters ever reach the CPU.
            std::memcpy(slot.pending->scores,read.pData,sizeof(Sample::scores));
            c->Unmap(slot.read.Get(),0);
            slot.pending->flags|=16;
            slot.pending=nullptr;
        }
        return true;
    }
};
}

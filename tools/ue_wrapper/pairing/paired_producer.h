#pragma once
#include <d3d11_4.h>
#include <dxgi1_4.h>
#include <wrl/client.h>
#include "paired_link.h"

namespace sfc_pair {
using Microsoft::WRL::ComPtr;
struct NtHandle {
    HANDLE value{};
    NtHandle()=default;
    NtHandle(const NtHandle&)=delete;
    NtHandle& operator=(const NtHandle&)=delete;
    ~NtHandle(){if(value)CloseHandle(value);}
    uint64_t bits()const{return reinterpret_cast<uintptr_t>(value);}
};

// The game never waits for UE. Only this D3D11 immediate context produces images.
class Producer {
    ComPtr<ID3D11Device5> device;
    ComPtr<ID3D11DeviceContext4> context;
    ComPtr<ID3D11Texture2D> surfaces[2];
    ComPtr<ID3D11Fence> ready,release;
    NtHandle textures[2],readyHandle,releaseHandle;
    D3D11_TEXTURE2D_DESC desc{};
    uint64_t serial=0,epochs[2]{},lastFence[2]{};
    bool fence(ComPtr<ID3D11Fence>& obj,NtHandle& shared){
        HRESULT hr=device->CreateFence(0,D3D11_FENCE_FLAG_SHARED,IID_PPV_ARGS(&obj));
        if(SUCCEEDED(hr))hr=obj->CreateSharedHandle(nullptr,GENERIC_ALL,nullptr,&shared.value);
        return SUCCEEDED(hr)||link.fail(BadDevice,hr);
    }
    bool setup(ID3D11Device* owner,D3D11_TEXTURE2D_DESC input){
        if(!input.Width||!input.Height||input.Width>4096||input.Height>4096||input.MipLevels!=1||
           input.ArraySize!=1||(input.Format!=DXGI_FORMAT_R8G8B8A8_UNORM&&input.Format!=DXGI_FORMAT_B8G8R8A8_UNORM))
            return link.fail(BadSource);
        ComPtr<IDXGIDevice> dxgi;
        ComPtr<IDXGIAdapter> gpu;
        ComPtr<ID3D11DeviceContext> base;
        DXGI_ADAPTER_DESC adapterDesc{};
        owner->GetImmediateContext(&base);
        HRESULT hr=owner->QueryInterface(IID_PPV_ARGS(&device));
        if(SUCCEEDED(hr))hr=base.As(&context);
        if(SUCCEEDED(hr))hr=device.As(&dxgi);
        if(SUCCEEDED(hr))hr=dxgi->GetAdapter(&gpu);
        if(SUCCEEDED(hr))hr=gpu->GetDesc(&adapterDesc);
        if(FAILED(hr))return link.fail(BadDevice,hr);
        link.peer.luid=adapter(adapterDesc.AdapterLuid);
        if(!fence(ready,readyHandle)||!fence(release,releaseHandle))return false;
        desc=input;
        input.SampleDesc={1,0};
        input.Usage=D3D11_USAGE_DEFAULT;
        input.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET;
        input.CPUAccessFlags=0;
        input.MiscFlags=D3D11_RESOURCE_MISC_SHARED_NTHANDLE|D3D11_RESOURCE_MISC_SHARED;
        for(uint32_t i=0;i<2;++i){
            ComPtr<IDXGIResource1> shared;
            hr=device->CreateTexture2D(&input,nullptr,&surfaces[i]);
            if(SUCCEEDED(hr))hr=surfaces[i].As(&shared);
            if(SUCCEEDED(hr))hr=shared->CreateSharedHandle(nullptr,
                DXGI_SHARED_RESOURCE_READ|DXGI_SHARED_RESOURCE_WRITE,nullptr,&textures[i].value);
            if(FAILED(hr))return link.fail(BadDevice,hr);
        }
        auto& c=link.page->control;
        word(c.width).store(input.Width);word(c.height).store(input.Height);
        word(c.format).store(input.Format);word(c.sourceReady).store(1);
        return true;
    }
public:
    Link link;
    bool submit(ID3D11Texture2D* source,uint64_t id,uint64_t start,Rect viewport,uint64_t view){
        if(!source||!link.page||link.stopping()||!link.bind(true))return false;
        if(!link.alive())return link.fail(PeerGone);
        ComPtr<ID3D11Device> owner;
        source->GetDevice(&owner);
        D3D11_TEXTURE2D_DESC input{};
        source->GetDesc(&input);
        if(!device && !setup(owner.Get(),input))return false;
        if(device.Get()!=owner.Get())return link.fail(BadDevice);
        if(desc.Width!=input.Width||desc.Height!=input.Height||desc.Format!=input.Format||
           desc.SampleDesc.Count!=input.SampleDesc.Count)return link.fail(ResizeNeeded);
        auto& c=link.page->control;
        word(c.latestSource).store(int32_t(id));
        word(c.producerAlive).fetch_add(1);
        const uint64_t done=release->GetCompletedValue();
        if(done==UINT64_MAX)return link.fail(LostFence);
        for(unsigned n=0;n<2;++n){
            uint32_t index=uint32_t((serial+n)%2);
            Slot& slot=link.page->slots[index];
            if(!reusable(word(slot.phase).load(),done,lastFence[index]))continue;
            word(slot.phase).store(Writing);
            Frame f{};
            f.peer=link.peer;f.generation=link.generation;
            f.width=desc.Width;f.height=desc.Height;f.format=desc.Format;f.viewport=viewport;
            f.slot=index;f.source=id;f.sequence=++serial;f.epoch=++epochs[index];f.view=view;
            f.image=textures[index].bits();f.readyFence=readyHandle.bits();f.releaseFence=releaseHandle.bits();
            f.readyValue=f.releaseValue=f.sequence;f.started=start;
            if(input.SampleDesc.Count==1)context->CopyResource(surfaces[index].Get(),source);
            else context->ResolveSubresource(surfaces[index].Get(),0,source,0,input.Format);
            HRESULT hr=context->Signal(ready.Get(),f.readyValue);
            if(FAILED(hr))return link.fail(LostFence,hr);
            context->Flush();
            f.copied=ticks();
            seal(f);
            if(!valid(f,link.peer,link.generation,index,serial-1,epochs[index]-1))return link.fail(BadDescriptor);
            lastFence[index]=f.releaseValue;
            if(auto* record=link.row(id)){
                record->copied=f.copied;
                record->serial=f.sequence;
                if(auto* d=link.detail(id)){
                    d->slot=index+1;
                    d->epoch=f.epoch;
                }
            }
            slot.packet=f;
            slot.observed=slot.copied=slot.submitted=slot.retired=0;
            word(slot.phase).store(Published);
            word(c.published).fetch_add(1);
            return true;
        }
        word(c.busy).fetch_add(1);
        return false;
    }
};
}

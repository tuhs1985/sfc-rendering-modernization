// Standalone developer fixture only. No windows, hooks, external handles or game surfaces.
#define NOMINMAX
#include <d3d11.h>
#include <dxgi1_4.h>
#include <wrl/client.h>
#include <cstdint>
#include <cstring>
#include <utility>
#include <vector>

using Microsoft::WRL::ComPtr;
#include "paired_marker.h"

namespace {
struct Device {
    ComPtr<ID3D11Device> gpu;
    ComPtr<ID3D11DeviceContext> context;
    ComPtr<IDXGIAdapter3> adapter;
    ComPtr<ID3D11Texture2D> input[2], surface, resolved, staging;
    ComPtr<ID3D11Query> done;
    UINT width{}, height{}, layout{}, pending{}, issued{}, ready{}, busy{}, cancelled{};

    bool create() {
        if (FAILED(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,
                D3D11_CREATE_DEVICE_BGRA_SUPPORT,nullptr,0,D3D11_SDK_VERSION,&gpu,nullptr,&context)))
            return false;
        ComPtr<IDXGIDevice> device;
        ComPtr<IDXGIAdapter> dx;
        return SUCCEEDED(gpu.As(&device)) && SUCCEEDED(device->GetAdapter(&dx)) &&
               SUCCEEDED(dx.As(&adapter));
    }

    bool resize(UINT w,UINT h,UINT format) {
        if (w<160 || h<144 || w>1920 || h>1080 || format>2) return false;
        // Discard the old ticket. D3D retains command references until the copy finishes.
        if (pending) ++cancelled;
        pending=width=height=0;
        surface.Reset(); resolved.Reset(); staging.Reset(); done.Reset();
        for (UINT i=0;i<2;++i) {
            input[i]=marked(gpu.Get(),w,h,i,format==2,format==1);
            if (!input[i]) return false;
        }
        D3D11_TEXTURE2D_DESC desc{};
        input[0]->GetDesc(&desc);
        if (FAILED(gpu->CreateTexture2D(&desc,nullptr,&surface))) return false;
        desc.SampleDesc.Count=1;
        if (format==2 && FAILED(gpu->CreateTexture2D(&desc,nullptr,&resolved))) return false;
        desc.Usage=D3D11_USAGE_STAGING;
        desc.BindFlags=0;
        desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        D3D11_QUERY_DESC q{D3D11_QUERY_EVENT,0};
        if (FAILED(gpu->CreateTexture2D(&desc,nullptr,&staging)) ||
            FAILED(gpu->CreateQuery(&q,&done))) return false;
        width=w; height=h; layout=format;
        return true;
    }

    int submit(UINT frame,bool request) {
        if (!frame || !width || !height) return -1;
        context->CopyResource(surface.Get(),input[(frame-1)&1].Get());
        if (layout!=2) {
            // Preserve the common paired marker except for 4 independently checkable ID pixels.
            uint32_t code[4]{};
            for (unsigned i=0;i<4;++i) code[i]=0xff000000u|(((frame>>(8*i))&255u)*0x010101u);
            const D3D11_BOX box{0,0,0,4,1,1};
            context->UpdateSubresource(surface.Get(),0,&box,code,16,0);
        }
        int outcome=0;
        if (request) {
            if (pending) {++busy;outcome=2;}
            else {
                if (layout==2)
                    context->ResolveSubresource(resolved.Get(),0,surface.Get(),0,DXGI_FORMAT_R8G8B8A8_UNORM);
                context->CopyResource(staging.Get(),layout==2?resolved.Get():surface.Get());
                context->End(done.Get());
                pending=frame;
                ++issued;
                outcome=1;
            }
        }
        // Equal submission in each arm. A real presenter already submits its own work.
        context->Flush();
        return outcome;
    }

    int read(uint8_t* pixels,UINT capacity,UINT* frame, bool native=false) {
        if (!pending) return 0;
        if (!pixels || !frame || capacity!=width*height*4u) return -1;
        BOOL completed=FALSE;
        HRESULT hr=context->GetData(done.Get(),&completed,sizeof(completed),D3D11_ASYNC_GETDATA_DONOTFLUSH);
        if (FAILED(hr)) return -2;
        if (hr==S_FALSE || !completed) return 0;
        D3D11_MAPPED_SUBRESOURCE map{};
        hr=context->Map(staging.Get(),0,D3D11_MAP_READ,D3D11_MAP_FLAG_DO_NOT_WAIT,&map);
        if (hr==DXGI_ERROR_WAS_STILL_DRAWING) return 0;
        if (FAILED(hr)) return -3;
        for (UINT y=0;y<height;++y) {
            auto dst=pixels+size_t(y)*width*4;
            auto src=static_cast<const uint8_t*>(map.pData)+size_t(y)*map.RowPitch;
            std::memcpy(dst,src,width*4u);
            if (!native && layout!=1) for (UINT x=0;x<width;++x) std::swap(dst[4*x],dst[4*x+2]);
        }
        context->Unmap(staging.Get(),0);
        *frame=pending;
        pending=0;
        ++ready;
        return 1;
    }
};
}

#define API extern "C" __declspec(dllexport)
API void* start_gpu() {
    auto dev=new (std::nothrow) Device;
    if (dev && dev->create()) return dev;
    delete dev;
    return nullptr;
}
API int resize_gpu(Device* dev,UINT width,UINT height,UINT mode) {
    try {return dev && dev->resize(width,height,mode);}
    catch (...) {return 0;}
}
API int step_gpu(Device* dev,UINT frame,UINT request) {
    return dev?dev->submit(frame,request!=0):-1;
}
API int poll_gpu(Device* dev,uint8_t* pixels,UINT capacity,UINT* frame) {
    return dev?dev->read(pixels,capacity,frame):-1;
}
API int poll_native(Device* dev,uint8_t* pixels,UINT capacity,UINT* frame) {
    return dev?dev->read(pixels,capacity,frame,true):-1;
}
API int stats_gpu(Device* dev,uint64_t* values,UINT count) {
    if (!dev || !values || count!=6) return 0;
    DXGI_QUERY_VIDEO_MEMORY_INFO mem{};
    if (FAILED(dev->adapter->QueryVideoMemoryInfo(0,DXGI_MEMORY_SEGMENT_GROUP_LOCAL,&mem))) return 0;
    values[0]=dev->issued; values[1]=dev->ready; values[2]=dev->busy;
    values[3]=dev->cancelled; values[4]=dev->pending; values[5]=mem.CurrentUsage;
    return 1;
}
API void end_gpu(Device* dev) { delete dev; }

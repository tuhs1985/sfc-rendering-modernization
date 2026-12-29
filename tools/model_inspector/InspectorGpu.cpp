// x64, desktop inspector only. No game process or game IPC.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <d3d11_4.h>
#include <d3d9.h>
#include <d3dcompiler.h>
#include <cmath>
#include "../remix_runtime/ship_triangle_shader.h"
#include "../remix_runtime/ship_interior_aa.h"
#include <wrl/client.h>
#include <new>
#include <cstring>
#include "InspectorChannel.h"

using Microsoft::WRL::ComPtr;
using namespace InspectorLink;
#define REQUIRE(expr) do { HRESULT result=(expr); if(FAILED(result)) return result; } while(0)
#define API extern "C" __declspec(dllexport)

namespace {
struct Handle {
    HANDLE h{};
    ~Handle(){if(h)CloseHandle(h);}
    bool from(HANDLE process,uint64_t value){
        return DuplicateHandle(process,reinterpret_cast<HANDLE>(value),GetCurrentProcess(),&h,0,FALSE,DUPLICATE_SAME_ACCESS)!=FALSE;
    }
};
#include "InspectorTriangleGpu.h"
struct Import {
    uint64_t epoch{};
    ComPtr<ID3D11Texture2D> texture;
    ComPtr<ID3D11ShaderResourceView> colour;
};
struct Reader {
    ComPtr<ID3D11Device5> device;
    ComPtr<ID3D11DeviceContext> context;
    ComPtr<ID3D11Fence> fence;
    ComPtr<ID3D11Query> copied;
    ComPtr<IDirect3D9Ex> api;
    ComPtr<IDirect3DDevice9Ex> display;
    ComPtr<IDirect3DSurface9> back;
    // D3D9 may still be reading a surface after StretchRect returns. Alternate
    // the imports and check completion before D3D11 can write one again.
    struct Surface {
        ComPtr<IDirect3DSurface9> transfer;
        ComPtr<ID3D11Texture2D> output;
        ComPtr<IDirect3DQuery9> used;
        bool reading=false;
    } surfaces[2];
    unsigned next=0;
    Handle process;
    Import imports[3];
    Slot* pending{};
    InspectorCoveragePass coverage;
    int pendingAA=0;
    uint64_t submitted{},adapter{};
    unsigned width{},height{},pid{};
    ULONGLONG started{};
    HRESULT init(HWND hwnd,const Slot& s){
        pid=s.process;
        process.h=OpenProcess(PROCESS_DUP_HANDLE,FALSE,pid);
        if(!process.h)return HRESULT_FROM_WIN32(GetLastError());
        adapter=s.luid;
        ComPtr<IDXGIFactory1> factory;
        REQUIRE(CreateDXGIFactory1(IID_PPV_ARGS(&factory)));
        ComPtr<IDXGIAdapter1> gpu;
        for(UINT n=0;;++n){
            REQUIRE(factory->EnumAdapters1(n,gpu.ReleaseAndGetAddressOf()));
            DXGI_ADAPTER_DESC1 desc{};
            REQUIRE(gpu->GetDesc1(&desc));
            if(!memcmp(&desc.AdapterLuid,&adapter,8))break;
        }
        ComPtr<ID3D11Device> base;
        REQUIRE(D3D11CreateDevice(gpu.Get(),D3D_DRIVER_TYPE_UNKNOWN,nullptr,D3D11_CREATE_DEVICE_BGRA_SUPPORT,
            nullptr,0,D3D11_SDK_VERSION,&base,nullptr,&context));
        REQUIRE(base.As(&device));
        Handle ready;
        if(!ready.from(process.h,s.fence))return HRESULT_FROM_WIN32(GetLastError());
        REQUIRE(device->OpenSharedFence(ready.h,IID_PPV_ARGS(&fence)));
        D3D11_QUERY_DESC q{D3D11_QUERY_EVENT,0};
        REQUIRE(device->CreateQuery(&q,&copied));
        REQUIRE(Direct3DCreate9Ex(D3D_SDK_VERSION,&api));
        for(UINT i=0;i<api->GetAdapterCount();i++){
            LUID id{};
            if(FAILED(api->GetAdapterLUID(i,&id))||memcmp(&id,&adapter,8))continue;
            D3DPRESENT_PARAMETERS pp{};
            pp.Windowed=TRUE;pp.SwapEffect=D3DSWAPEFFECT_DISCARD;pp.hDeviceWindow=hwnd;
            pp.BackBufferWidth=pp.BackBufferHeight=1;
            return api->CreateDeviceEx(i,D3DDEVTYPE_HAL,hwnd,D3DCREATE_MULTITHREADED|
                D3DCREATE_FPU_PRESERVE|D3DCREATE_HARDWARE_VERTEXPROCESSING,&pp,nullptr,&display);
        }
        return DXGI_ERROR_NOT_FOUND;
    }
    HRESULT resize(unsigned w,unsigned h){
        if(w==width && h==height)return S_OK;
        if(!w||!h||w>1920||h>1080)return E_INVALIDARG;
        back.Reset();
        for(auto& item:surfaces){
            HANDLE share=nullptr; // legacy D3D9 handle belongs to the resource
            item=Surface{};
            REQUIRE(display->CreateRenderTarget(w,h,D3DFMT_A8R8G8B8,D3DMULTISAMPLE_NONE,0,FALSE,&item.transfer,&share));
            REQUIRE(device->OpenSharedResource(share,IID_PPV_ARGS(&item.output)));
            REQUIRE(display->CreateQuery(D3DQUERYTYPE_EVENT,&item.used));
        }
        // UE alpha is not WPF opacity. Present a fully opaque surface.
        REQUIRE(display->CreateRenderTarget(w,h,D3DFMT_X8R8G8B8,D3DMULTISAMPLE_NONE,0,FALSE,&back,nullptr));
        width=w;height=h;
        return S_OK;
    }
    HRESULT step(Channel& link,HWND hwnd,unsigned owner,IDirect3DSurface9** surface,int* gen,int* seq,int* aa){
        if(pending){
            HRESULT ready=context->GetData(copied.Get(),nullptr,0,D3D11_ASYNC_GETDATA_DONOTFLUSH);
            if(ready==S_FALSE)return GetTickCount64()-started>3000?DXGI_ERROR_DEVICE_HUNG:S_FALSE;
            REQUIRE(ready);
            auto& done=surfaces[next];
            REQUIRE(display->StretchRect(done.transfer.Get(),nullptr,back.Get(),nullptr,D3DTEXF_NONE));
            REQUIRE(done.used->Issue(D3DISSUE_END));
            done.reading=true;
            next^=1;
            *surface=back.Get();*gen=pending->generation;*seq=pending->sequence;*aa=pendingAA;
            InterlockedExchange((volatile LONG*)&pending->phase,0);
            pending=nullptr;
        }
        Slot* newest=nullptr;
        for(auto& s:link.slots){
            if(InterlockedCompareExchange((volatile LONG*)&s.phase,2,2)!=2)continue;
            if(s.process!=owner)return E_ACCESSDENIED;
            if(!device)REQUIRE(init(hwnd,s));
            if(s.process!=pid || s.luid!=adapter)return E_INVALIDARG;
            auto complete=fence->GetCompletedValue();
            if(complete==UINT64_MAX)return DXGI_ERROR_DEVICE_REMOVED;
            if(s.value>complete)continue;
            if(s.value<=submitted || (newest && s.value<newest->value)){
                InterlockedExchange((volatile LONG*)&s.phase,0);continue;
            }
            if(newest)InterlockedExchange((volatile LONG*)&newest->phase,0);
            newest=&s;
        }
        if(!newest)return S_OK;
        auto& s=*newest;
        // Do not replace the surface being handed to WPF on this call.
        if(*surface && (width!=s.width || height!=s.height))return S_OK;
        for(auto& item:surfaces){
            if(!item.reading)continue;
            if(&item!=&surfaces[next] && width==s.width && height==s.height)continue;
            auto hr=item.used->GetData(nullptr,0,D3DGETDATA_FLUSH);
            if(hr==S_FALSE)return S_FALSE;
            REQUIRE(hr);
            item.reading=false;
        }
        InterlockedExchange((volatile LONG*)&s.phase,3);
        REQUIRE(resize(s.width,s.height));
        auto& src=imports[newest-link.slots];
        if(src.epoch!=s.epoch){
            Handle h;
            if(!h.from(process.h,s.texture))return HRESULT_FROM_WIN32(GetLastError());
            src.colour.Reset();src.texture.Reset();
            REQUIRE(device->OpenSharedResource1(h.h,IID_PPV_ARGS(&src.texture)));
            D3D11_TEXTURE2D_DESC desc{};src.texture->GetDesc(&desc);
            if(desc.Format!=DXGI_FORMAT_B8G8R8A8_UNORM||desc.Width!=width||desc.Height!=height||
               desc.SampleDesc.Count!=1||desc.MipLevels!=1||desc.ArraySize!=1)return E_INVALIDARG;
            src.epoch=s.epoch;
        }
        auto index=int(newest-link.slots);
        const auto& edge=link.coverage[index];
        pendingAA=edge.generation?1:0;
        if(pendingAA){
            if(!src.colour)REQUIRE(device->CreateShaderResourceView(src.texture.Get(),nullptr,&src.colour));
            REQUIRE(coverage.draw(device.Get(),context.Get(),process.h,index,s,edge,src.colour.Get(),surfaces[next].output.Get(),pendingAA));
        }else{
            coverage.smoothing.init(device.Get(),0);
            context->CopyResource(surfaces[next].output.Get(),src.texture.Get());
        }
        context->End(copied.Get());
        context->Flush();
        started=GetTickCount64();
        pending=newest;submitted=s.value;
        return S_OK;
    }
};
}
API Reader* CreateInspector(){return new(std::nothrow) Reader;}
API void DestroyInspector(Reader* r){delete r;}
API HRESULT PresentInspectorV2(Reader* r,char* memory,HWND hwnd,unsigned pid,IDirect3DSurface9** surface,int* gen,int* seq,int* aa){
    *surface=nullptr;*aa=0;
    return r->step(*reinterpret_cast<Channel*>(memory+Offset),hwnd,pid,surface,gen,seq,aa);
}
API HRESULT PresentInspector(Reader* r,char* memory,HWND hwnd,unsigned pid,IDirect3DSurface9** surface,int* gen,int* seq){
    int ignored=0;
    return PresentInspectorV2(r,memory,hwnd,pid,surface,gen,seq,&ignored);
}

API int PublishPose(char* memory,const char* payload){
    auto* link=reinterpret_cast<Channel*>(memory+Offset);
    auto* lock=reinterpret_cast<volatile LONG*>(&link->cameraLock);
    if(InterlockedCompareExchange(lock,1,0)!=0)return 0;
    memcpy(&link->sequence,payload,136);
    InterlockedExchange(lock,0);
    return 1;
}

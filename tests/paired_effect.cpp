// Standalone SDK add-on for the test executable. Never installed in a game.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cstdio>
#include <imgui.h>
#include <reshade.hpp>
#define SFC_PAIR_FIXTURE
#include "../tools/ue_wrapper/pairing/paired_final.h"

extern "C" __declspec(dllexport) const char* NAME="SFC final image fixture";
extern "C" __declspec(dllexport) const char* DESCRIPTION="Validates the documented post-overlay event in a test window.";

// Draw a marker late enough to distinguish the chosen event from pre-effects Present.
static void marker(reshade::api::effect_runtime* runtime){
    if(!runtime||runtime->get_device()->get_api()!=reshade::api::device_api::d3d11)return;
    auto* image=reinterpret_cast<ID3D11Texture2D*>(uintptr_t(runtime->get_current_back_buffer().handle));
    if(!image)return;
    Microsoft::WRL::ComPtr<ID3D11Device> device;
    Microsoft::WRL::ComPtr<ID3D11DeviceContext> context;
    image->GetDevice(&device);
    device->GetImmediateContext(&context);
    const D3D11_BOX region{17,205,0,18,206,1};
    uint32_t pixel=0xff796531;
    using namespace sfc_pair;
    if(presentation.available()&&presentation.link.delivery&&presentation.link.delivery->header.fixture){
        auto& c=presentation.link.page->control;
        const uint32_t source=uint32_t(word(c.nativeEvents).load())+1;
        const uint32_t releases=uint32_t(word(c.testMouse).load())/2;
        pixel=0xff000000u|((releases&255u)<<16)|source;
    }
    context->UpdateSubresource(image,0,&region,&pixel,4,0);
}

// Only this test add-on reads the two upper corners. The real chain uses
// DISCARD, so sample the native surface at the final event, before Present.
// ReShade can still have its startup banner here several hundred frames in.
static void checkImage(reshade::api::effect_runtime* runtime){
    using namespace sfc_pair;
    finished(runtime);
    static unsigned captured=0;
    if(!runtime||!presentation.available()||captured>=24||runtime->get_hwnd()!=presentation.native||
       runtime->get_device()->get_api()!=reshade::api::device_api::d3d11)return;
    auto& c=presentation.link.page->control;
    const int clicks=word(c.testMouse).load();
    if(!word(c.testDrag).load()||clicks<8||clicks>=12)return;
    const int source=word(c.nativeEvents).load();
    auto* image=reinterpret_cast<ID3D11Texture2D*>(uintptr_t(runtime->get_current_back_buffer().handle));
    if(!source||!image)return;
    D3D11_TEXTURE2D_DESC desc{};
    image->GetDesc(&desc);
    if(desc.Width!=1920||desc.Height!=1080||desc.Format!=DXGI_FORMAT_R8G8B8A8_UNORM||desc.SampleDesc.Count!=1)return;
    ++captured;
    constexpr UINT side=192;
    desc.Width=side*2;
    desc.Height=side;
    desc.Usage=D3D11_USAGE_STAGING;
    desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    desc.MiscFlags=desc.BindFlags=0;
    Microsoft::WRL::ComPtr<ID3D11Device> device;
    Microsoft::WRL::ComPtr<ID3D11DeviceContext> context;
    Microsoft::WRL::ComPtr<ID3D11Texture2D> cpu;
    image->GetDevice(&device);
    device->GetImmediateContext(&context);
    if(FAILED(device->CreateTexture2D(&desc,nullptr,&cpu)))return;
    for(UINT i=0;i<2;++i){
        const UINT x=i*(1920-side);
        const D3D11_BOX box{x,0,0,x+side,side,1};
        context->CopySubresourceRegion(cpu.Get(),0,i*side,0,0,image,0,&box);
    }
    D3D11_MAPPED_SUBRESOURCE map{};
    if(FAILED(context->Map(cpu.Get(),0,D3D11_MAP_READ,0,&map)))return;
    char name[64]{};
    sprintf_s(name,"corners-%d.rgba",source);
    FILE* out=nullptr;
    if(!fopen_s(&out,name,"wb")){
        for(UINT y=0;y<side;++y){
            if(fwrite(static_cast<const BYTE*>(map.pData)+y*map.RowPitch,4,desc.Width,out)!=desc.Width)break;
        }
        fclose(out);
    }
    context->Unmap(cpu.Get(),0);
}

// The startup fixture links this test-only query normally. Windows therefore
// initializes the observer before entry, just like the copied client's startup.
extern "C" __declspec(dllexport) BOOL FixtureGuardActive(){
    return sfc_pair::creationGuard.load()!=nullptr;
}

BOOL APIENTRY DllMain(HMODULE module,DWORD reason,void*){
    if(reason==DLL_PROCESS_ATTACH){
        if(!reshade::register_addon(module))return FALSE;
        reshade::register_event<reshade::addon_event::reshade_overlay>(marker);
        reshade::register_event<reshade::addon_event::reshade_present>(checkImage);
        reshade::register_event<reshade::addon_event::init_device>(sfc_pair::onDevice);
        reshade::register_event<reshade::addon_event::init_swapchain>(sfc_pair::onChain);
        reshade::register_event<reshade::addon_event::destroy_swapchain>(sfc_pair::endChain);
        reshade::register_event<reshade::addon_event::present>(sfc_pair::beforeNativePresent);
        reshade::register_event<reshade::addon_event::finish_present>(sfc_pair::afterNativePresent);
        reshade::register_event<reshade::addon_event::set_fullscreen_state>(sfc_pair::onFullscreen);
        sfc_pair::requestCreationGuard();
    }else if(reason==DLL_PROCESS_DETACH){
        reshade::unregister_event<reshade::addon_event::set_fullscreen_state>(sfc_pair::onFullscreen);
        reshade::unregister_event<reshade::addon_event::finish_present>(sfc_pair::afterNativePresent);
        reshade::unregister_event<reshade::addon_event::present>(sfc_pair::beforeNativePresent);
        reshade::unregister_event<reshade::addon_event::destroy_swapchain>(sfc_pair::endChain);
        reshade::unregister_event<reshade::addon_event::init_swapchain>(sfc_pair::onChain);
        reshade::unregister_event<reshade::addon_event::init_device>(sfc_pair::onDevice);
        reshade::unregister_event<reshade::addon_event::reshade_present>(checkImage);
        reshade::unregister_event<reshade::addon_event::reshade_overlay>(marker);
        reshade::unregister_addon(module);
    }
    return TRUE;
}

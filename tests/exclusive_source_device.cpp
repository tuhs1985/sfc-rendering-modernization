// Standard SDK test add-on. Only the isolated, no-swapchain translator test
// requests these callbacks. Keep the supervised game module independent.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <bit>
#include "source_survey.h"

namespace {
bool registered=false;
reshade::api::device* device=nullptr;
using ReleaseFn=void(WINAPI*)(void*);
using Slot=void*(*)(unsigned);
ReleaseFn releaseNotice=nullptr;
Slot lookup=nullptr;
void started(reshade::api::device* d){
    if(d->get_api()!=reshade::api::device_api::d3d11)return;
    device=d;
    if(GetEnvironmentVariableW(L"SFC_SOURCE_DIRECT_WITNESS",nullptr,0)){
        auto host=GetModuleHandleW(nullptr);
        lookup=std::bit_cast<Slot>(GetProcAddress(host,"NoticeSlot"));
        releaseNotice=std::bit_cast<ReleaseFn>(GetProcAddress(host,"_NoticeDone@4"));
        if(!releaseNotice)releaseNotice=std::bit_cast<ReleaseFn>(GetProcAddress(host,"NoticeDone"));
    }
}
// Extra descriptions for diagnosis only. Use the callback ordinal rather
// than taking device references or changing the resource dictionary.
using U=unsigned;
struct Info {U ordinal,usage,heap,low,high,initial,flags,state;};
Info buffers[1024]{};
U count=0,ordinal=0;
void created(reshade::api::device*,const reshade::api::resource_desc& desc,
             const reshade::api::subresource_data* data,reshade::api::resource_usage initial,
             reshade::api::resource item){
    ++ordinal;
    if(device&&lookup&&releaseNotice){
        void* slot=lookup(ordinal);
        auto* resource=reinterpret_cast<ID3D11Resource*>(static_cast<uintptr_t>(item.handle));
        ID3DDestructionNotifier* notify=nullptr;
        if(slot&&resource&&SUCCEEDED(resource->QueryInterface(IID_PPV_ARGS(&notify)))){
            UINT cookie=0;
            // Missing or duplicate notices are rejected in the offline reader.
            notify->RegisterDestructionCallback(releaseNotice,slot,&cookie);
            notify->Release();
        }
    }
    if(desc.type==reshade::api::resource_type::buffer&&count<_countof(buffers)){
        buffers[count++]={ordinal,U(desc.usage),U(desc.heap),U(desc.buffer.size),U(desc.buffer.size>>32),
                          U(data!=nullptr),U(desc.flags),U(initial)};
        if(device && GetEnvironmentVariableW(L"SFC_SOURCE_IDLE_MARKERS",nullptr,0) &&
           GetEnvironmentVariableW(L"SFC_SOURCE_IDLE",nullptr,0)){
            // Non-passive and isolated. Never install this component in a game.
            constexpr GUID key={0x5b9a33cf,0x1a9d,0x4603,{0xb0,0xb8,0xe2,0x79,0x18,0x27,0x91,0xa1}};
            auto get=std::bit_cast<IUnknown*(*)(unsigned)>(GetProcAddress(GetModuleHandleW(nullptr),"IdleMarker"));
            auto token=get?get(ordinal):nullptr;
            auto* resource=reinterpret_cast<ID3D11Resource*>(static_cast<uintptr_t>(item.handle));
            if(!token||!resource||FAILED(resource->SetPrivateDataInterface(key,token)))
                buffers[count-1].ordinal=0;
        }
    }
}
void retired(reshade::api::device*){
    if(device&&lookup&&releaseNotice)releaseNotice(lookup(0));
    device=nullptr;
    auto file=CreateFileW(L"buffer-descriptions.bin",GENERIC_WRITE,0,nullptr,CREATE_NEW,0,nullptr);
    if(file==INVALID_HANDLE_VALUE)return;
    DWORD n=0;
    WriteFile(file,buffers,DWORD(count*sizeof(Info)),&n,nullptr);
    CloseHandle(file);
}
}
BOOL WINAPI DllMain(HMODULE module,DWORD reason,LPVOID){
    if(reason==DLL_PROCESS_ATTACH){
        wchar_t token[2]{};
        if(GetEnvironmentVariableW(L"SFC_SOURCE_TEXTURE_TEST",token,2)!=1||token[0]!=L'1'||
           !GetEnvironmentVariableW(L"SFC_PAIR_LAYER_BUS",nullptr,0))return TRUE;
        if(!reshade::register_addon(module))return FALSE;
        sfc_work::events(true);
        reshade::register_event<reshade::addon_event::init_device>(started);
        reshade::register_event<reshade::addon_event::init_resource>(created);
        reshade::register_event<reshade::addon_event::destroy_device>(retired);
        registered=true;
    }else if(reason==DLL_PROCESS_DETACH&&registered){
        reshade::unregister_event<reshade::addon_event::destroy_device>(retired);
        reshade::unregister_event<reshade::addon_event::init_resource>(created);
        reshade::unregister_event<reshade::addon_event::init_device>(started);
        sfc_work::events(false);
        auto* view=sfc_work::output.exchange(nullptr);
        if(view)UnmapViewOfFile(view);
        reshade::unregister_addon(module);
    }
    return TRUE;
}
// Separate idle teardown experiment only. Never called by a live client,
// an observer callback, a timed frame, or a texture draw.
extern "C" __declspec(dllexport) BOOL EndControl(){
    if(!device||!GetEnvironmentVariableW(L"SFC_SOURCE_IDLE",nullptr,0))return FALSE;
    auto* driver=reinterpret_cast<ID3D11Device*>(device->get_native());
    ID3D11DeviceContext* ctx=nullptr;
    if(driver)driver->GetImmediateContext(&ctx);
    if(!ctx)return FALSE;
    ctx->ClearState();
    ctx->Flush();
    ctx->Release();
    return TRUE;
}

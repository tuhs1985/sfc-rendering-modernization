#pragma once
#include "paired_producer.h"
#include "paired_window.h"

// Public ReShade final-image callback, reached only for the bound graphics runtime.
// No change to the backbuffer, game draws or insertion gate.
namespace sfc_pair {
inline void finished(reshade::api::effect_runtime* runtime){
    if(!runtime||runtime->get_device()->get_api()!=reshade::api::device_api::d3d11)return;
    HWND window=static_cast<HWND>(runtime->get_hwnd());
    DWORD pid=0;
    if(!window||!GetWindowThreadProcessId(window,&pid)||pid!=GetCurrentProcessId())return;
    uint32_t width=0,height=0;
    runtime->get_screenshot_width_and_height(&width,&height);
    if(width<=1||height<=1)return; // Initial 1x1 probe is not presentation.
    static Producer output;
    static bool opened=false;
    if(!opened){
        opened=true;
        output.link.open(true);
    }
    if(output.link.stopping()){
        if(output.link.flags==StartupFlags&&presentation.native==window&&presentation.current){
            traceNative(presentation,PostStopDraw,1);
            restoreTaskSwitch(presentation);
        }
        return;
    }
    if(!output.link.bind(true))return;
    if(output.link.flags==StartupFlags&&(!presentation.available()||presentation.native!=window||
       !presentation.current)){
        output.link.fail(BadSource);return;
    }
    auto& control=output.link.page->control;
    const uint64_t start=ticks();
    const int32_t hwnd=static_cast<int32_t>(reinterpret_cast<uintptr_t>(window));
    if(!word(control.nativeWindow).load())word(control.nativeWindow).store(hwnd);
    if(word(control.nativeWindow).load()!=hwnd){
        output.link.fail(BadSource);
        return;
    }
    RECT area{};
    if(!GetClientRect(window,&area)){
        output.link.fail(BadSource);
        return;
    }
    word(control.nativeClientW).store(area.right);
    word(control.nativeClientH).store(area.bottom);
    word(control.nativeActive).store(GetForegroundWindow()==window);
    word(control.nativeOccluded).store(IsIconic(window)||!IsWindowVisible(window));
    const uint64_t id=uint32_t(word(control.nativeEvents).fetch_add(1))+1;
    deliveryObserver.record(output.link,window,id);
    if(auto* sample=output.link.row(id)){
        sample->source=id;
        sample->start=start;
    }
    if(output.link.flags&ObserveGame){
        word(control.latestSource).store(int32_t(id));
        word(control.width).store(width);word(control.height).store(height);
        word(control.sourceReady).store(1);
        return;
    }
    auto* texture=reinterpret_cast<ID3D11Texture2D*>(uintptr_t(runtime->get_current_back_buffer().handle));
    if(!texture){
        output.link.fail(BadSource);
        return;
    }
    D3D11_TEXTURE2D_DESC desc{};
    texture->GetDesc(&desc);
    if(desc.Width!=width||desc.Height!=height){
        output.link.fail(ResizeNeeded);
        return;
    }
    // The identity here is a finished native image. No tactical layer or enhanced
    // timing claim may be made from this callback's timestamp or serial number.
    word(control.generation).store(1);
    output.submit(texture,id,start,{0,0,width,height},id);
    if(output.link.flags==StartupFlags){
        if(word(control.command).load()){
            if(creationGuard.load())releaseGuard();
        }else if(word(control.hostReady).load()&&word(control.latestShown).load()>0){
            returnVacantForeground();
        }
        return;
    }
    // SFC can re-enter fullscreen during startup. Wait for a real interaction
    // in the foreground game, with its button up, before a menu handoff.
    // Only a source serial is recorded. No key or button contents are retained.
    if((output.link.flags&PresentGame)&&!word(control.command).load()&&
       !word(control.interaction).load()&&GetForegroundWindow()==window&&
       (runtime->is_mouse_button_released(0)||runtime->is_key_released(VK_RETURN))&&
       !runtime->is_mouse_button_down(0)&&!runtime->is_mouse_button_down(2))
        word(control.interaction).store(int32_t(id));
    // A one-time handoff from an already active game. Do not repeatedly
    // focus either process, and never switch while the user is elsewhere.
    if((output.link.flags&PresentGame)&&word(control.command).load()==1&&
       word(control.hostReady).load()&&word(control.controlReady).load()&&
       !word(control.switchRequest).load()&&!output.link.stopping()){
        const auto host=reinterpret_cast<HWND>(uintptr_t(uint32_t(word(control.hostWindow).load())));
        DWORD presenter=0;
        if(host&&GetWindowThreadProcessId(host,&presenter)&&presenter==output.link.peer.consumer&&
           IsWindowVisible(host)&&!IsIconic(host)){
            const HWND focused=GetForegroundWindow();
            if(focused==host)word(control.switchRequest).store(2);
            else if(focused==window)
                word(control.switchRequest).store(SetForegroundWindow(host)?1:-1);
        }
    }
}
}

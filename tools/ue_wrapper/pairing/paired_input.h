#pragma once
#include "paired_frame.h"
#include <windows.h>

namespace sfc_pair {
// Only the UE window's own events. No raw-input subscription, global hook,
// reactivation, focus assignment, or events to the desktop's current window.
struct InputRoute {
    HWND sender{},destination{};
    DWORD pid{};
    Rect image{};
    struct Size { uint32_t width{},height{}; } size;
    uint32_t sent{},released{},down{},errors{};
    LPARAM keys[256]{},point{};
    unsigned buttons{};
    bool owns() const {
        DWORD actual=0;
        return destination && sender && sender!=destination && pid &&
            GetWindowThreadProcessId(destination,&actual) && actual==pid;
    }
    bool emit(UINT msg,WPARAM w,LPARAM l){
        // These messages have no pointers. Deliver directly to the destination
        // procedure, asynchronously across threads. Posting a second queued
        // keydown would translate to text again on the game's message pump.
        if(!owns()||!SendNotifyMessageW(destination,msg,w,l)){++errors;return false;}
        ++sent;
        return true;
    }
    void release(){
        for(unsigned i=0;i<256;++i)if(keys[i]){
            if(emit(WM_KEYUP,i,(keys[i]&0x01ff0000)|LPARAM(0xc0000001u)))++released;
            keys[i]=0;
        }
        if((buttons&MK_LBUTTON)&&emit(WM_LBUTTONUP,0,point))++released;
        if((buttons&MK_RBUTTON)&&emit(WM_RBUTTONUP,0,point))++released;
        if((buttons&MK_MBUTTON)&&emit(WM_MBUTTONUP,0,point))++released;
        buttons=down=0;
    }
    bool accept(HWND eventWindow,HWND foreground,UINT msg,WPARAM w,LPARAM l){
        if(!sender||sender!=eventWindow)return false;
        if(sender!=foreground||msg==WM_KILLFOCUS||msg==WM_CANCELMODE||
           (msg==WM_ACTIVATEAPP&&!w)||(msg==WM_ACTIVATE&&LOWORD(w)==WA_INACTIVE)){
            release();return false;
        }
        if(msg==WM_KEYDOWN||msg==WM_KEYUP){
            if(w>255||w==VK_LWIN||w==VK_RWIN||w==VK_MENU)return false;
            if(msg==WM_KEYUP&&!keys[w])return false;
            if(!emit(msg,w,l))return false;
            if(msg==WM_KEYDOWN){
                if(!keys[w])++down;
                keys[w]=l|1;
            }else{keys[w]=0;--down;}
            return true;
        }
        if(msg==WM_CHAR)return emit(msg,w,l);
        unsigned button=0;
        switch(msg){
        case WM_LBUTTONDOWN: case WM_LBUTTONUP: case WM_LBUTTONDBLCLK: button=MK_LBUTTON;break;
        case WM_RBUTTONDOWN: case WM_RBUTTONUP: case WM_RBUTTONDBLCLK: button=MK_RBUTTON;break;
        case WM_MBUTTONDOWN: case WM_MBUTTONUP: case WM_MBUTTONDBLCLK: button=MK_MBUTTON;break;
        case WM_MOUSEWHEEL: case WM_MOUSEHWHEEL: case WM_MOUSEMOVE: break;
        default:return false;
        }
        const bool wheel=msg==WM_MOUSEWHEEL||msg==WM_MOUSEHWHEEL;
        const bool up=msg==WM_LBUTTONUP||msg==WM_RBUTTONUP||msg==WM_MBUTTONUP;
        if(up&&!(buttons&button))return false;
        if(!image.width||!image.height||!size.width||!size.height||
           size.width>32767||size.height>32767||!owns()){++errors;return false;}
        POINT pt{short(LOWORD(l)),short(HIWORD(l))};
        if(wheel&&!ScreenToClient(sender,&pt)){++errors;return false;}
        // The copied game draws its own cursor at the physical pointer expressed
        // in its client coordinates. The native window can gain a frame while
        // losing fullscreen focus, before the supervisor re-aligns the clients.
        // Keep the separate scaled and letterboxed route in image coordinates.
        if(!image.x&&!image.y&&image.width==size.width&&image.height==size.height){
            if(!ClientToScreen(sender,&pt)||!ScreenToClient(destination,&pt)){++errors;return false;}
        }
        int64_t x=int64_t(pt.x)-image.x,y=int64_t(pt.y)-image.y;
        if(x<0||y<0||x>=image.width||y>=image.height){
            if(!buttons||(!up&&msg!=WM_MOUSEMOVE))return false;
            x=x<0?0:x>=image.width?image.width-1:x;
            y=y<0?0:y>=image.height?image.height-1:y;
        }
        pt.x=LONG(x*size.width/image.width);
        pt.y=LONG(y*size.height/image.height);
        point=MAKELPARAM(pt.x,pt.y);
        if(wheel&&!ClientToScreen(destination,&pt)){++errors;return false;}
        if(!emit(msg,w,MAKELPARAM(pt.x,pt.y)))return false;
        if(up){buttons&=~button;--down;}
        else if(button&&!(buttons&button)){buttons|=button;++down;}
        return true;
    }
};
}

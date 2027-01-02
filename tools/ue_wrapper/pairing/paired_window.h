#pragma once
#include "paired_link.h"
#include <cstdio>
#include <commctrl.h>
#pragma comment(lib,"Comctl32.lib")
// Isolated add-on only. Window creation precedes the first graphics callback.
namespace sfc_pair {
struct PresentationWindow {
    Link link;
    HWND native{};
    UINT_PTR shellTimer{};
    LONG_PTR originalTaskBits{};
    bool sawDevice{};
    bool firstPresentReturned{};
    bool secondPresentEntered{};
    bool secondPresentReturned{};
    uint64_t firstReturnTick{},recoveryAttemptTick{},briefAttemptTick{};
    bool notifyingActivation{};
    reshade::api::swapchain* current{};

    bool available() const {
        if(!link.other||link.flags!=StartupFlags||link.stopping()||!link.alive())return false;
        auto& c=link.page->control;
        HWND host=reinterpret_cast<HWND>(uintptr_t(uint32_t(word(c.hostWindow).load())));
        DWORD owner=0;
        return word(c.startPermit).load()==1&&word(c.hostPlaced).load()==2&&
               GetWindowThreadProcessId(host,&owner)&&owner==link.peer.consumer;
    }
};
inline bool ownGameClass(HWND hwnd){
    DWORD pid=0;
    if(!hwnd||GetWindowThreadProcessId(hwnd,&pid)!=GetCurrentThreadId()||
       pid!=GetCurrentProcessId())return false;
    wchar_t name[64]{};
#ifdef SFC_PAIR_FIXTURE
    constexpr auto target=L"SfcPairFixture";
#else
    constexpr auto target=L"SFC";
#endif
    return GetClassNameW(hwnd,name,64)&&!wcscmp(name,target);
}
inline bool gameWindow(HWND hwnd){
    return ownGameClass(hwnd)&&GetAncestor(hwnd,GA_ROOT)==hwnd;
}
// Diagnostic observer for our producer window only. The native and paired
// cases see the same end of the route. Never handle a message or save input.
struct DeliveryObserver {
    reshade::api::swapchain* chain{};
    reshade::api::swapchain* watched{};
    HWND hwnd{};
    Link* link{};
    DeliverySample* sample{};
    uint64_t entry{};
    bool tried{};
    static LRESULT CALLBACK observe(HWND window,UINT msg,WPARAM w,LPARAM l,UINT_PTR id,DWORD_PTR data){
        auto& self=*reinterpret_cast<DeliveryObserver*>(data);
        DeliveryAction* action=nullptr;
        if(msg==WM_LBUTTONUP&&window==self.hwnd&&self.link&&!self.link->stopping())
            action=self.link->releaseEvent(false);
        if(msg==WM_NCDESTROY){
            RemoveWindowSubclass(window,observe,id);
            self.hwnd=nullptr;
            self.link=nullptr;
        }
        LRESULT result=DefSubclassProc(window,msg,w,l);
        if(action)action->end=ticks();
        return result;
    }
    void begin(reshade::api::swapchain* value){
        chain=value;
        entry=ticks();
        sample=nullptr;
    }
    void record(Link& source,HWND window,uint64_t id){
        if(!source.delivery)return;
        if(!chain||chain->get_hwnd()!=window||!gameWindow(window)){
            word(source.delivery->header.faults).fetch_add(1);
            return;
        }
        if(!tried){
            tried=true;
            watched=chain;
            if(SetWindowSubclass(window,observe,UINT_PTR(this),DWORD_PTR(this))){
                hwnd=window;
                link=&source;
            }else word(source.delivery->header.faults).fetch_add(1);
        }
        sample=source.detail(id);
        if(sample)sample->entered=entry;
    }
    void finish(reshade::api::swapchain* value){
        if(value!=chain)return;
        if(sample)sample->returned=ticks();
        sample=nullptr;
        chain=nullptr;
    }
    void retire(reshade::api::swapchain* value){
        if(value==chain){chain=nullptr;sample=nullptr;}
        if(value!=watched)return;
        if(hwnd)RemoveWindowSubclass(hwnd,observe,UINT_PTR(this));
        hwnd=nullptr;
        watched=nullptr;
        link=nullptr;
        tried=false;
    }
};
inline thread_local DeliveryObserver deliveryObserver;
// The activation veto ends at handoff. Shell membership is independent and
// must survive task switches until native recovery or window retirement.
inline thread_local PresentationWindow presentation;
// Native-only diagnostics in the four reserved tail words of TransitionTrace.
// No changes to the UE reader, frame contract, page length or image timings.
enum NativeTraceWord : size_t { ShellState, RetiredSource, RetiredTick, PostStopDraw };
inline void traceNative(PresentationWindow& p,NativeTraceWord field,uint32_t value){
    if(p.link.timed)std::atomic_ref<uint32_t>(p.link.timed->transition.reserved[field]).store(value);
}
constexpr LONG_PTR TaskBits=WS_EX_TOOLWINDOW|WS_EX_APPWINDOW;
inline bool setTaskBits(HWND hwnd,LONG_PTR bits){
    const auto before=GetWindowLongPtrW(hwnd,GWL_EXSTYLE);
    if((before&TaskBits)==bits)return true;
    SetLastError(ERROR_SUCCESS);
    if(!SetWindowLongPtrW(hwnd,GWL_EXSTYLE,(before&~TaskBits)|bits)&&GetLastError())return false;
    return gameWindow(hwnd)&&(GetWindowLongPtrW(hwnd,GWL_EXSTYLE)&TaskBits)==bits;
}
inline void restoreTaskSwitch(PresentationWindow& p){
    if(!p.shellTimer)return;
    KillTimer(nullptr,p.shellTimer);
    p.shellTimer=0;
    const auto hwnd=p.native;
    if(!gameWindow(hwnd)){traceNative(p,ShellState,3);return;}
    // Preserve unrelated style changes. Never activate or unminimize a
    // window here. The existing owner-checked handback handles foreground.
    const bool ok=setTaskBits(hwnd,p.originalTaskBits)&&
        SetWindowPos(hwnd,nullptr,0,0,0,0,SWP_NOACTIVATE|SWP_NOOWNERZORDER|SWP_NOZORDER|
                     SWP_NOSIZE|SWP_NOMOVE|SWP_FRAMECHANGED);
    traceNative(p,ShellState,ok?2:4);
}
inline void CALLBACK checkTaskSwitch(HWND,UINT,UINT_PTR id,DWORD){
    auto& p=presentation;
    // A windowless, game-thread timer also runs when Present is stalled.
    // Ignore queued callbacks for a timer that has already been cancelled.
    if(!id||id!=p.shellTimer)return;
    if(!p.available()||!gameWindow(p.native)){
        restoreTaskSwitch(p);
        return;
    }
    if((GetWindowLongPtrW(p.native,GWL_EXSTYLE)&TaskBits)!=WS_EX_TOOLWINDOW){
        p.link.fail(BadSource);
        restoreTaskSwitch(p);
    }
}
inline bool excludeTaskSwitch(PresentationWindow& p){
    const auto hwnd=p.native;
    if(p.shellTimer)return true;
    if(!p.available()||!gameWindow(hwnd)||GetWindow(hwnd,GW_OWNER)||IsIconic(hwnd)||
       GetForegroundWindow()==hwnd)return false;
    p.originalTaskBits=GetWindowLongPtrW(hwnd,GWL_EXSTYLE)&TaskBits;
    p.shellTimer=SetTimer(nullptr,0,50,checkTaskSwitch);
    if(!p.shellTimer)return false;
    // Windows requires a hide/style/show sequence to remove a taskbar
    // button already created during startup. Do it once behind the loading
    // view, before publishing the first usable image or forwarding input.
    constexpr UINT flags=SWP_NOACTIVATE|SWP_NOSIZE|SWP_NOMOVE|SWP_NOOWNERZORDER;
    if(IsWindowVisible(hwnd)&&!SetWindowPos(hwnd,nullptr,0,0,0,0,flags|SWP_NOZORDER|SWP_HIDEWINDOW)){
        restoreTaskSwitch(p);
        return false;
    }
    const bool changed=gameWindow(hwnd)&&setTaskBits(hwnd,WS_EX_TOOLWINDOW);
    if(!gameWindow(hwnd)||!SetWindowPos(hwnd,HWND_BOTTOM,0,0,0,0,flags|SWP_SHOWWINDOW|SWP_FRAMECHANGED)||
       !changed||!IsWindowVisible(hwnd)||!p.available()){
        if(gameWindow(hwnd)&&!IsWindowVisible(hwnd))ShowWindow(hwnd,SW_SHOWNOACTIVATE);
        restoreTaskSwitch(p);
        return false;
    }
    traceNative(p,ShellState,1);
    return true;
}
inline std::atomic<HHOOK> creationGuard{};
inline void releaseGuard(){
    if(auto hook=creationGuard.exchange(nullptr))UnhookWindowsHookEx(hook);
}
inline bool briefRequested(){
    wchar_t value[4]{};
    return GetEnvironmentVariableW(L"SFC_PAIR_BRIEF_FOCUS",value,4)==1&&value[0]==L'1';
}
inline HWND coveredHost(PresentationWindow& p){
    if(!p.available()||!gameWindow(p.native)||!creationGuard.load()||!briefRequested()||
       !IsWindowVisible(p.native)||IsIconic(p.native)||
       (GetWindowLongPtrW(p.native,GWL_EXSTYLE)&WS_EX_TOPMOST))return nullptr;
    auto& c=p.link.page->control;
    const HWND host=reinterpret_cast<HWND>(uintptr_t(uint32_t(word(c.hostWindow).load())));
    if(!IsWindowVisible(host)||IsIconic(host)||!(GetWindowLongPtrW(host,GWL_EXSTYLE)&WS_EX_TOPMOST)||
       word(c.command).load()||word(c.inputEvents).load()||word(c.held).load()||
       word(c.shown).load()!=1||word(c.skipped).load()<2||
       word(c.nativeWindow).load()!=int32_t(uintptr_t(p.native)))return nullptr;
    return host;
}
inline LRESULT CALLBACK guardActivation(int code,WPARAM w,LPARAM l){
    if(code<0)return CallNextHookEx(nullptr,code,w,l);
    auto& p=presentation;
    const HWND hwnd=reinterpret_cast<HWND>(w);
    if(code==HCBT_CREATEWND&&l&&!p.sawDevice&&ownGameClass(hwnd)){
        // Parentage may be incomplete at HCBT_CREATEWND. Only use the common
        // numeric fields of CREATESTRUCT and verify the root again on activation.
        const auto* init=reinterpret_cast<const CBT_CREATEWNDW*>(l)->lpcs;
        if(init&&!init->hwndParent&&!(init->style&WS_CHILD)&&
           (p.link.page||p.link.open(true))&&p.available()){
            auto& c=p.link.page->control;
            if(p.native&&p.native!=hwnd)p.link.fail(BadSource);
            else if(!word(c.command).load()){
                p.native=hwnd;
                word(c.windowGuard).store(2);
            }
        }
    }else if(p.native&&hwnd==p.native){
        if(code==HCBT_DESTROYWND){
            releaseGuard();
            if(p.shellTimer){
                KillTimer(nullptr,p.shellTimer);
                p.shellTimer=0;
                traceNative(p,ShellState,3);
            }
            p.native=nullptr;
        }else if(code==HCBT_SETFOCUS&&p.notifyingActivation){
            // DefWindowProc may try to move keyboard focus on WM_ACTIVATE.
            // This notification only resumes the native window's drawing.
            return 1;
        }else if(code==HCBT_ACTIVATE){
            if(!p.available()||word(p.link.page->control.command).load()){
                if(p.firstPresentReturned&&!p.secondPresentReturned&&p.link.stopping()&&!p.recoveryAttemptTick)
                    p.recoveryAttemptTick=ticks();
                releaseGuard();
            }
            else if(gameWindow(hwnd)){
                auto& c=p.link.page->control;
                int32_t offered=FocusOffered;
                if(word(c.switchRequest).load()==FocusOffered&&p.firstPresentReturned&&
                   !p.briefAttemptTick&&!p.notifyingActivation&&!p.secondPresentEntered&&
                   word(c.nativeEvents).load()==1&&word(c.published).load()==1){
                    const HWND host=coveredHost(p);
                    const HWND front=GetForegroundWindow();
                    if(host&&(!front||front==host||front==hwnd)&&!p.link.stopping()&&
                       word(c.switchRequest).compare_exchange_strong(offered,FocusAccepted)){
                        p.briefAttemptTick=ticks();
                        // Keep the veto installed for any further attempts.
                        return CallNextHookEx(nullptr,code,w,l);
                    }
                }
                if(!p.sawDevice)word(c.windowGuard).store(3);
                word(c.interaction).fetch_add(1);
                return 1;
            }
        }
    }
    return CallNextHookEx(nullptr,code,w,l);
}
inline bool startupRequested(){
    wchar_t value[4]{};
    return GetEnvironmentVariableW(L"SFC_PAIR_FIRST",value,4)==1 && value[0]==L'1';
}
inline void CALLBACK armCreationGuard(PTP_CALLBACK_INSTANCE,void* context){
    // The only possible target is our own attaching thread. No foreign,
    // desktop-wide or input hooks. Do not trust a thread ID from the wire.
    const DWORD id=DWORD(reinterpret_cast<uintptr_t>(context));
    PresentationWindow check;
    if(!id||!check.link.open(true)||!check.available())return;
    auto& c=check.link.page->control;
    const HWND host=reinterpret_cast<HWND>(uintptr_t(uint32_t(word(c.hostWindow).load())));
    HANDLE thread=OpenThread(THREAD_QUERY_LIMITED_INFORMATION|SYNCHRONIZE,FALSE,id);
    HHOOK hook=nullptr;
    if(thread&&GetProcessIdOfThread(thread)==GetCurrentProcessId()&&
       WaitForSingleObject(thread,0)==WAIT_TIMEOUT&&word(c.ack).load()>=2&&
       !word(c.command).load()&&GetForegroundWindow()==host&&IsWindowVisible(host)&&
       !IsIconic(host)&&(GetWindowLongPtrW(host,GWL_EXSTYLE)&WS_EX_TOPMOST))
        hook=SetWindowsHookExW(WH_CBT,guardActivation,nullptr,id);
    if(thread)CloseHandle(thread);
    if(!hook){word(c.windowGuard).store(-1);check.link.fail(BadSource);return;}
    creationGuard.store(hook);
    int32_t initial=0; // Creation can already have advanced the milestone.
    word(c.windowGuard).compare_exchange_strong(initial,1);
    if(!check.available()||word(c.command).load())releaseGuard();
}
inline void requestCreationGuard(){
    // Only the process-lifetime UE-first observer is loaded before UI startup.
    // Schedule once. Never wait, call USER32 or install a guard in DLL attach.
    if(startupRequested())
        TrySubmitThreadpoolCallback(armCreationGuard,
            reinterpret_cast<void*>(uintptr_t(GetCurrentThreadId())),nullptr);
}
inline void onDevice(reshade::api::device* device){
    if(startupRequested()&&device&&device->get_api()==reshade::api::device_api::d3d11)
        presentation.sawDevice=true;
}
inline void onChain(reshade::api::swapchain* chain,bool){
    if(!startupRequested()||!chain||chain->get_device()->get_api()!=reshade::api::device_api::d3d11)return;
    HWND hwnd=static_cast<HWND>(chain->get_hwnd());
    if(!gameWindow(hwnd))return;
    const auto image=chain->get_back_buffer(0);
    if(!image.handle)return;
    const auto desc=chain->get_device()->get_resource_desc(image);
    if(desc.texture.width!=1920||desc.texture.height!=1080)return;
    auto& p=presentation;
    if(!p.link.page&&!p.link.open(true))return;
    if(!p.available())return;
    if(p.native!=hwnd||!creationGuard.load()){p.link.fail(BadSource);return;}
    if(p.current&&p.current!=chain){p.link.fail(BadSource);return;}
    p.current=chain;
    if(!excludeTaskSwitch(p))p.link.fail(BadSource);
}
inline void endChain(reshade::api::swapchain* chain,bool resize){
    deliveryObserver.retire(chain);
    auto& p=presentation;
    if(!chain||chain!=p.current)return;
    // This can follow the supervisor's stop. Record evidence only, never
    // publish an image or resume a route after stop.
    if(!resize&&p.native&&p.link.page&&p.link.timed){
        auto& c=p.link.page->control;
        if(word(c.command).load()==1&&word(c.nativeWindow).load()==int32_t(uintptr_t(p.native))){
            traceNative(p,RetiredTick,GetTickCount());
            traceNative(p,RetiredSource,uint32_t(word(c.nativeEvents).load()));
        }
    }
    // A direct quit can tear down the chain just before destroying its HWND.
    // Retire the exact source before its changing geometry can look playable.
    // This is not an exit receipt. Only the supervisor can verify process exit.
    if(p.available()&&p.link.timed&&word(p.link.timed->transition.phase).load()!=Playing){
        auto& c=p.link.page->control;
        if(resize)p.link.fail(ResizeNeeded);
        else if(p.native&&word(c.nativeWindow).load()==int32_t(uintptr_t(p.native))&&
                word(c.command).load()==1&&!word(c.controlReady).load()&&!word(c.held).load()){
            word(c.sourceReady).store(0);
            p.link.fail(PeerGone);
            reshade::log::message(reshade::log::level::info,"SFC paired waiting image source retired.");
        }
    }
    restoreTaskSwitch(p);
    releaseGuard();
    p.current=nullptr;
    p.native=nullptr;
}

// Record the first attempt after a successful full-size return independently
// of the next successful return. Neither marker publishes to a retired bus.
inline void logSecondPresent(const PresentationWindow& p,const char* phase){
    const uint64_t now=ticks();
    auto elapsed=[now](uint64_t prior)->long long{
        return prior&&prior<=now ? static_cast<long long>((now-prior)*1000/frequency()) : -1LL;
    };
    char line[220]{};
    std::snprintf(line,sizeof(line),"SFC paired second Present %s gap_ms=%lld stopped=%d native_foreground=%d recovery_attempt_ms=%lld",
        phase,elapsed(p.firstReturnTick),int(p.link.stopping()),int(GetForegroundWindow()==p.native),
        elapsed(p.recoveryAttemptTick));
    reshade::log::message(reshade::log::level::info,line);
}
inline void beforeNativePresent(reshade::api::command_queue*,reshade::api::swapchain* chain,
        const reshade::api::rect*,const reshade::api::rect*,uint32_t,const reshade::api::rect*){
    deliveryObserver.begin(chain);
    auto& p=presentation;
    if(!chain||p.current!=chain||!p.firstPresentReturned||p.secondPresentEntered||p.secondPresentReturned||
       chain->get_hwnd()!=p.native||!gameWindow(p.native))return;
    p.secondPresentEntered=true;
    logSecondPresent(p,"entered");
}

inline void finishBriefFocus(PresentationWindow& p){
    if(!p.briefAttemptTick||p.link.stopping())return;
    auto& c=p.link.page->control;
    const HWND host=coveredHost(p);
    const uint64_t elapsed=ticks()-p.briefAttemptTick;
    int32_t expected=FocusAccepted;
    if(!host||elapsed>=frequency()||word(c.nativeEvents).load()!=2||
       word(c.published).load()!=2||GetActiveWindow()!=p.native||GetForegroundWindow()!=p.native||
       p.link.stopping()||!word(c.switchRequest).compare_exchange_strong(expected,FocusReturning)){
        word(c.stop).store(1);
        return;
    }
    // Only the foreground game can return the grant. Never reacquire over
    // another app or retry if Windows refuses the single request.
    const bool offered=!p.link.stopping()&&GetForegroundWindow()==p.native&&SetForegroundWindow(host);
    char line[170]{};
    std::snprintf(line,sizeof(line),"SFC paired brief focus second return after_ms=%llu offered=%d",
        static_cast<unsigned long long>(elapsed*1000/frequency()),int(offered));
    reshade::log::message(reshade::log::level::info,line);
    if(!offered)word(c.stop).store(1);
}

// Notify the game's own pause handler after the first real Present. Granting
// even one SetActiveWindow on the visible client took foreground in both
// packaged fixtures. Keep the activation veto throughout this notification.
inline void afterNativePresent(reshade::api::command_queue*,reshade::api::swapchain* chain){
    deliveryObserver.finish(chain);
    auto& p=presentation;
    if(!chain||p.current!=chain||p.secondPresentReturned)return;
    // Observe the next return even if the host has already given control
    // back. Never send a message or publish anything after the trial stops.
    if(p.firstPresentReturned){
        p.secondPresentReturned=true;
        if(chain->get_hwnd()!=p.native||!gameWindow(p.native))return;
        logSecondPresent(p,"returned");
        finishBriefFocus(p);
        return;
    }
    if(!p.available())return;
    auto& c=p.link.page->control;
    if(word(c.nativeEvents).load()!=1)return;
    p.firstPresentReturned=true;
    p.firstReturnTick=ticks();
    if(!word(c.interaction).load()||!creationGuard.load()||word(c.command).load()||
       word(c.fullscreen).load()<1||word(c.published).load()!=1||
       word(c.nativeActive).load()||word(c.nativeOccluded).load()||
       chain->get_hwnd()!=p.native||!gameWindow(p.native)||!IsWindowVisible(p.native)||
       IsIconic(p.native)||GetActiveWindow()||GetFocus()){
        reshade::log::message(reshade::log::level::info,"SFC paired first Present returned. No activation notice sent.");
        return;
    }
    const HWND host=reinterpret_cast<HWND>(uintptr_t(uint32_t(word(c.hostWindow).load())));
    DWORD owner=0;
    const DWORD hostThread=GetWindowThreadProcessId(host,&owner);
    if(!hostThread||owner!=p.link.peer.consumer||
       !IsWindowVisible(host)||IsIconic(host)||p.link.stopping()||GetForegroundWindow()!=host){
        reshade::log::message(reshade::log::level::info,"SFC paired first Present returned without UE foreground.");
        return;
    }
    // gameWindow verified the owner process and dispatch thread. Synchronous
    // delivery leaves no queued message behind if the session is cancelled.
    wchar_t value[4]{};
    if(GetEnvironmentVariableW(L"SFC_PAIR_APP_ACTIVE",value,4)==1&&value[0]==L'1'){
        // Diagnostic only. Announce application activation to this thread's
        // verified game window once, without asking Windows for input focus.
        p.notifyingActivation=true;
        SendMessageW(p.native,WM_ACTIVATEAPP,TRUE,LPARAM(hostThread));
        p.notifyingActivation=false;
        // The receiving procedure can reenter, destroy a window or end the
        // trial. In those cases never send the following window notice.
        if(p.link.stopping())return;
        if(!p.available()||p.current!=chain||!gameWindow(p.native)||!IsWindowVisible(p.native)||
           IsIconic(p.native)||!creationGuard.load()||word(c.command).load()||p.secondPresentEntered||
           word(c.nativeEvents).load()!=1||word(c.published).load()!=1||
           GetWindowThreadProcessId(host,&owner)!=hostThread||owner!=p.link.peer.consumer||
           !IsWindowVisible(host)||IsIconic(host)||GetForegroundWindow()!=host||GetActiveWindow()||GetFocus()){
            reshade::log::message(reshade::log::level::warning,"SFC paired application notice interrupted startup.");
            word(c.stop).store(1);
            return;
        }
        reshade::log::message(reshade::log::level::info,"SFC paired application activation notice delivered, UE foreground.");
    }
    p.notifyingActivation=true;
    SendMessageW(p.native,WM_ACTIVATE,WA_ACTIVE,0);
    p.notifyingActivation=false;
    if(GetForegroundWindow()!=host||GetActiveWindow()||GetFocus()){
        reshade::log::message(reshade::log::level::warning,"SFC paired focus changed during activation notice.");
        word(c.stop).store(1);
        return;
    }
    reshade::log::message(reshade::log::level::info,"SFC paired first Present returned. Activation notice delivered, UE foreground.");
}

inline void returnVacantForeground(){
    // A veto can leave the native thread with the foreground queue but no
    // active HWND. Return that vacancy once, on the verified fullscreen
    // transition or (if the gap starts later) when a real image is visible.
    // This does not arm any input or wait for another process.
    auto& p=presentation;
    if(!p.current||!p.available()||!gameWindow(p.native)||GetForegroundWindow()||
       !IsWindowVisible(p.native)||IsIconic(p.native))return;
    auto& c=p.link.page->control;
    if(word(c.command).load()||word(c.controlReady).load()||word(c.switchRequest).load()||
       word(c.interaction).load()<=0||word(c.nativeActive).load()||word(c.nativeOccluded).load()||
       word(c.ack).load()<2)return;
    const HWND host=reinterpret_cast<HWND>(uintptr_t(uint32_t(word(c.hostWindow).load())));
    DWORD owner=0;
    int32_t expected=0;
    if(GetWindowThreadProcessId(host,&owner)&&owner==p.link.peer.consumer&&
       IsWindowVisible(host)&&!IsIconic(host)&&(GetWindowLongPtrW(host,GWL_EXSTYLE)&WS_EX_TOPMOST)&&
       !p.link.stopping()&&!GetForegroundWindow()&&
       word(c.switchRequest).compare_exchange_strong(expected,3)&&!SetForegroundWindow(host))
        word(c.switchRequest).store(-3);
}
inline bool onFullscreen(reshade::api::swapchain* chain,bool full,void*){
    // Ignore the initial windowed notification and every other chain.
    auto& p=presentation;
    if(!full||!chain||p.current!=chain||!p.available()||
       chain->get_hwnd()!=p.native)return false;
    word(p.link.page->control.fullscreen).fetch_add(1);
    returnVacantForeground();
    return true;
}
}

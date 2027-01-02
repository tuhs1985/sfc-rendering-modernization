// 32-bit fixture for the copied game's public D3D11 ReShade runtime.
// It owns this window and does not start, inspect, or modify SFC.
#define NOMINMAX
#include "../tools/ue_wrapper/pairing/paired_producer.h"
#include <vector>
#include <cstdio>
#include <iostream>
#include <string>
#include <algorithm>
using namespace sfc_pair;
#include "paired_marker.h"

static Control* bus=nullptr;
static unsigned activations=0;
static unsigned appNotices=0;
static bool appOrderVerified=false;
static unsigned keyboardFocus=0;
#ifdef SFC_STARTUP_FIXTURE
extern "C" __declspec(dllimport) BOOL FixtureGuardActive();
static bool guardedAtCreation=false;
#endif
static LRESULT CALLBACK windowProc(HWND hwnd,UINT msg,WPARAM wp,LPARAM lp){
    if(bus){
        if(msg==WM_ACTIVATEAPP&&wp&&!word(bus->stop).load()&&word(bus->published).load()==1){
            ++appNotices;
            HWND host=reinterpret_cast<HWND>(uintptr_t(uint32_t(word(bus->hostWindow).load())));
            DWORD pid=0;
            const DWORD thread=GetWindowThreadProcessId(host,&pid);
            appOrderVerified=thread&&thread==DWORD(lp)&&pid==bus->consumer&&GetForegroundWindow()==host&&
                !activations&&!keyboardFocus&&!GetActiveWindow()&&!GetFocus()&&!word(bus->command).load();
        }
        if(msg==WM_ACTIVATE&&LOWORD(wp)!=WA_INACTIVE&&!HIWORD(wp))++activations;
        if(msg==WM_SETFOCUS)++keyboardFocus;
#ifdef SFC_STARTUP_FIXTURE
        if(msg==WM_NCCREATE)guardedAtCreation=word(bus->windowGuard).load()==2;
#endif
        if(msg==WM_KEYDOWN&&wp=='J')word(bus->testKeys).fetch_add(1);
        if(msg==WM_CHAR&&wp=='j')word(bus->testChars).fetch_add(1);
        if(msg==WM_KEYUP&&wp=='J')word(bus->testUp).fetch_add(1);
        if(msg==WM_LBUTTONDOWN||msg==WM_LBUTTONUP){
            word(bus->testPoint).store(int32_t(lp));
            word(bus->testMouse).fetch_add(1);
        }
        if(msg==WM_MOUSEWHEEL&&short(HIWORD(wp))==-120)word(bus->testWheel).fetch_add(1);
        if(msg==WM_MOUSEMOVE&&(wp&MK_LBUTTON)){
            word(bus->testPoint).store(int32_t(lp));
            word(bus->testDrag).fetch_add(1);
        }
    }
    if(msg==WM_DESTROY){PostQuitMessage(0);return 0;}
    return IsWindowUnicode(hwnd)?DefWindowProcW(hwnd,msg,wp,lp):DefWindowProcA(hwnd,msg,wp,lp);
}

static bool messages(){
    MSG msg{};
    while(PeekMessageW(&msg,nullptr,0,0,PM_REMOVE)){
        if(msg.message==WM_QUIT)return false;
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    return true;
}

// The test uses DXGI sequential presentation, so the application still owns
// the complete presented image after Present returns. No readback in SFC.
static bool capture(ID3D11Device* device,ID3D11DeviceContext* context,ID3D11Texture2D* back,unsigned id){
    D3D11_TEXTURE2D_DESC desc{};
    back->GetDesc(&desc);
    desc.Usage=D3D11_USAGE_STAGING;
    desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    desc.MiscFlags=desc.BindFlags=0;
    ComPtr<ID3D11Texture2D> cpu;
    if(FAILED(device->CreateTexture2D(&desc,nullptr,&cpu)))return false;
    context->CopyResource(cpu.Get(),back);
    D3D11_MAPPED_SUBRESOURCE map{};
    if(FAILED(context->Map(cpu.Get(),0,D3D11_MAP_READ,0,&map)))return false;
    FILE* out=nullptr;
    const auto path="native-"+std::to_string(id)+".rgba";
    bool ok=!fopen_s(&out,path.c_str(),"wb");
    for(UINT y=0;out&&ok&&y<desc.Height;++y)
        ok=fwrite(static_cast<const BYTE*>(map.pData)+y*map.RowPitch,4,desc.Width,out)==desc.Width;
    if(out&&fclose(out))ok=false;
    context->Unmap(cpu.Get(),0);
    return ok;
}

int wmain(int argc,wchar_t** argv){
    if(argc!=4)return 1;
    UINT width=DWORD(_wtoi(argv[2])),height=DWORD(_wtoi(argv[3]));
    const std::wstring mode=argv[1];
    const bool first=mode.rfind(L"first",0)==0;
    const bool quiet=mode==L"first-quiet";
    const bool slow=mode==L"first-slow";
    const bool transition=mode.rfind(L"first-gap",0)==0;
    const bool shell=mode==L"first-takeover"||mode==L"first-shutdown";
    const bool brief=transition||shell||mode==L"first-focus"||mode==L"first-focus-timeout"||mode==L"first-focus-cancel";
    const bool appCheck=mode==L"first-app"||mode==L"first-app-timeout"||brief;
    const bool timeout=mode==L"first-timeout"||mode==L"first-app-timeout"||
                       mode==L"first-focus-timeout"||mode==L"first-focus-cancel";
    const bool recorded=mode==L"first-early"||slow||appCheck;
    const bool early=recorded||mode==L"first-popup";
    if(width<320||height<256||width>4096||height>4096)return 1;
    Link link;
    link.open(true);
    if(!link.page)return 2;
    auto& c=link.page->control;
    const uint64_t end=ticks()+frequency()*65;
    while(!link.bind(true)&&ticks()<end&&!link.stopping())Sleep(5);
    if(!link.other)return 3;
    if(first!=(link.flags==StartupFlags))return 19;
    if(first&&(word(c.startPermit).load()!=1||word(c.ack).load()<2||word(c.command).load()))return 20;
    // First cases use a normal import, not device-time add-on discovery.
    // Keep the observed registration interval and also exercise fast cases
    // with no delay at all. No waiting on the guard in either executable.
#ifdef SFC_STARTUP_FIXTURE
    if(!first)return 39;
#else
    if(first)return 39;
#endif
    if(early)Sleep(12);
    bus=&c;
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    WNDCLASSW wc{};
    wc.lpfnWndProc=windowProc;
    wc.hInstance=GetModuleHandleW(nullptr);
    wc.lpszClassName=L"SfcPairFixture";
    const uint64_t registration=ticks();
    auto until=[&](unsigned ms){
        const uint64_t target=registration+frequency()*ms/1000;
        while(ticks()<target&&!link.stopping())Sleep(1);
    };
    if(early){
        WNDCLASSA ansi{};
        ansi.lpfnWndProc=windowProc;
        ansi.hInstance=wc.hInstance;
        ansi.lpszClassName="SfcPairFixture";
        ansi.style=0x23; // RegisterClassA in copied run 005458.
        if(!RegisterClassA(&ansi))return 4;
    }else if(!RegisterClassW(&wc))return 4;
    // SFC starts with a framed window, then changes the existing window to
    // fullscreen. The first window has no WS_VISIBLE bit.
    const DWORD styleAtStart=first&&mode!=L"first-popup"?(WS_CAPTION|WS_THICKFRAME|WS_MAXIMIZEBOX|WS_SYSMENU|
                                    WS_CLIPSIBLINGS|WS_CLIPCHILDREN):WS_POPUP;
    RECT bounds{0,0,LONG(width),LONG(height)};
    if(first&&!AdjustWindowRect(&bounds,styleAtStart,FALSE))return 34;
    const DWORD taskBits=WS_EX_APPWINDOW|WS_EX_TOOLWINDOW;
    const DWORD originalTask=shell?WS_EX_APPWINDOW:0;
    HWND hwnd=early?CreateWindowExA(originalTask,"SfcPairFixture","SFC native image test",styleAtStart,
        0,0,bounds.right-bounds.left,bounds.bottom-bounds.top,nullptr,nullptr,wc.hInstance,nullptr):
        CreateWindowExW(0,wc.lpszClassName,L"SFC native image test",styleAtStart,
        0,0,bounds.right-bounds.left,bounds.bottom-bounds.top,nullptr,nullptr,wc.hInstance,nullptr);
    if(!hwnd)return 5;
#ifdef SFC_STARTUP_FIXTURE
    if(!guardedAtCreation||!FixtureGuardActive()){
        std::cout<<"CREATION_MISSED state="<<word(c.windowGuard).load()<<std::endl;
        return 44;
    }
    std::cout<<"GUARDED_AT_NCCREATE"<<std::endl;
#endif
    const bool staged=mode==L"switch"||mode==L"framed";
    STARTUPINFOW start{};
    GetStartupInfoW(&start);
    const int initial=(start.dwFlags&STARTF_USESHOWWINDOW)?start.wShowWindow:SW_SHOWDEFAULT;
    if(early)until(29);
    ShowWindow(hwnd,first?(mode==L"first"||early?SW_SHOWNORMAL:initial):staged?SW_SHOWNORMAL:SW_SHOWNOACTIVATE);
    if(early)SetActiveWindow(hwnd);
    if(staged)SetForegroundWindow(hwnd);
    auto behind=[&](const char* stage,bool allowVacant=false){
        HWND host=reinterpret_cast<HWND>(uintptr_t(uint32_t(word(c.hostWindow).load())));
        HWND focused=GetForegroundWindow();
        // During a veto Windows may clear activation. Proceed to the
        // first Present only if UE still covers this window and no other
        // window owns foreground. Actual input always needs UE in control.
        const bool empty=!focused;
        const bool gap=allowVacant&&empty&&word(c.interaction).load()>0&&!word(c.command).load()&&
            !word(c.controlReady).load()&&(GetWindowLongPtrW(host,GWL_EXSTYLE)&WS_EX_TOPMOST);
        const bool good=host&&(focused==host||gap)&&!link.stopping()&&IsWindowVisible(host)&&!IsIconic(host)&&
                        IsWindowVisible(hwnd)&&!IsIconic(hwnd);
        // Compare only our two windows. A window can cover UE without focus.
        HWND above=hwnd;
        for(int i=0;above&&i<512;++i){
            above=GetWindow(above,GW_HWNDPREV);
            if(above==host)break;
        }
        std::cout<<stage<<" active="<<(focused==host)<<" empty="<<empty
                 <<" recovery="<<word(c.switchRequest).load()<<" stop="<<word(c.stop).load()
                 <<" order="<<(above==host)<<" visible="<<IsWindowVisible(hwnd)
                 <<" raised="<<!!(GetWindowLongPtrW(host,GWL_EXSTYLE)&WS_EX_TOPMOST)
                 <<" native_raised="<<!!(GetWindowLongPtrW(hwnd,GWL_EXSTYLE)&WS_EX_TOPMOST)
                 <<" attempts="<<word(c.interaction).load()<<std::endl;
        return good&&above==host;
    };
    if(first){
        std::cout<<"INITIAL policy="<<!!(start.dwFlags&STARTF_USESHOWWINDOW)<<" show="<<start.wShowWindow
                 <<" active="<<(GetForegroundWindow()==hwnd)<<" visible="<<IsWindowVisible(hwnd)
                 <<std::endl;
        if(!behind("FIRST_SHOW",early))return 28;
        if(early){
            if(word(c.windowGuard).load()!=3||word(c.interaction).load()<=0||word(c.nativeEvents).load()||
               word(c.nativeWindow).load()||word(c.command).load())return 40;
            std::cout<<"BEFORE_GRAPHICS_VETO"<<std::endl;
            until(158);
        }
    }
    DXGI_SWAP_CHAIN_DESC sd{};
    sd.BufferDesc.Width=width;
    sd.BufferDesc.Height=height;
    sd.BufferDesc.Format=DXGI_FORMAT_R8G8B8A8_UNORM;
    sd.SampleDesc.Count=1;
    sd.BufferUsage=DXGI_USAGE_RENDER_TARGET_OUTPUT;
    sd.BufferCount=first?2:1;
    sd.OutputWindow=hwnd;
    sd.Windowed=TRUE;
    sd.SwapEffect=first?DXGI_SWAP_EFFECT_DISCARD:DXGI_SWAP_EFFECT_SEQUENTIAL;
    ComPtr<ID3D11Device> device;
    ComPtr<ID3D11DeviceContext> context;
    ComPtr<IDXGISwapChain> swap;
    ComPtr<IDXGIFactory1> factory;
    if(FAILED(CreateDXGIFactory1(IID_PPV_ARGS(&factory))))return 6;
    if(recorded){
        // Five device checks before the device with the 1x1 swap chain.
        // Preserve the measured spacing. These are fixture waits only.
        for(unsigned at:{158u,430u,701u,935u,1172u}){
            until(at);
            ComPtr<ID3D11Device> check;
            if(link.stopping()||FAILED(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,
                D3D11_CREATE_DEVICE_BGRA_SUPPORT,nullptr,0,D3D11_SDK_VERSION,&check,nullptr,nullptr)))return 41;
            if(word(c.nativeEvents).load()||word(c.command).load()||!behind("DEVICE_CHECK",true))return 42;
        }
        until(1397);
    }
    if(first){
        DXGI_SWAP_CHAIN_DESC probe=sd;
        probe.BufferDesc.Width=probe.BufferDesc.Height=1;
        ComPtr<ID3D11Device> temporary;
        ComPtr<IDXGISwapChain> tiny;
        if(FAILED(D3D11CreateDeviceAndSwapChain(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,
             D3D11_CREATE_DEVICE_BGRA_SUPPORT,nullptr,0,D3D11_SDK_VERSION,&probe,&tiny,&temporary,nullptr,nullptr)))return 21;
        if(FAILED(tiny->Present(0,0))||word(c.nativeEvents).load()||word(c.fullscreen).load()||
           word(c.nativeWindow).load()||word(c.command).load()||GetForegroundWindow()==hwnd)return 22;
        if(!behind("PROBE",early))return 29;
        std::cout<<"PROBE_IGNORED"<<std::endl;
        if(!quiet){
            const auto prior=word(c.interaction).load();
            SetActiveWindow(hwnd);
            if(!behind("INITIAL_ACTIVATE",true)||word(c.interaction).load()<=prior)return 38;
        }
        if(!SetWindowLongPtrW(hwnd,GWL_STYLE,LONG_PTR(WS_POPUP|WS_VISIBLE|WS_CLIPCHILDREN|WS_CLIPSIBLINGS)))return 35;
        if(!SetWindowPos(hwnd,nullptr,0,0,LONG(width),LONG(height),
                          SWP_NOZORDER|SWP_FRAMECHANGED|SWP_SHOWWINDOW|(quiet?SWP_NOACTIVATE:0)))return 36;
        if(!behind("STYLE_CHANGE",true))return 37;
        std::cout<<"EARLY_TRANSITION"<<std::endl;
    }
    if(recorded)until(1708);
    if(FAILED(D3D11CreateDeviceAndSwapChain(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,
        D3D11_CREATE_DEVICE_BGRA_SUPPORT,nullptr,0,D3D11_SDK_VERSION,&sd,&swap,&device,nullptr,&context)))return 7;
    ComPtr<ID3D11Texture2D> back;
    if(FAILED(swap->GetBuffer(0,IID_PPV_ARGS(&back))))return 8;
    if(first){
        // An activation request inside this test application's own UI thread.
        if(!quiet){
            const auto attempts=word(c.interaction).load();
            SetActiveWindow(hwnd);
            if(word(c.interaction).load()<=attempts||GetForegroundWindow()==hwnd)return 23;
        }
        // ReShade must acknowledge exclusive mode without changing the physical display.
        BOOL full=FALSE;
        if(FAILED(swap->SetFullscreenState(FALSE,nullptr))||FAILED(swap->SetFullscreenState(TRUE,nullptr))||
           FAILED(swap->GetFullscreenState(&full,nullptr))||!full||word(c.fullscreen).load()!=1){
            swap->SetFullscreenState(FALSE,nullptr);
            return 24;
        }
        DXGI_SWAP_CHAIN_DESC actual{};
        if(FAILED(swap->GetDesc(&actual))||!actual.Windowed||GetForegroundWindow()==hwnd)return 25;
        std::cout<<"VIRTUAL_FULLSCREEN windowed=1"<<std::endl;
        if(!behind("FULL_OUTPUT",true))return 30;
        std::cout<<"NATIVE_BEHIND"<<std::endl;
    }
    ComPtr<ID3D11Texture2D> frames[]={marked(device.Get(),width,height,0,false,false),
                                    marked(device.Get(),width,height,1,false,false)};
    if(!frames[0]||!frames[1])return 9;
    if(recorded){
        until(2200); // 2062-2191 ms from registration to source in the four staged launches.
        const auto elapsed=(ticks()-registration)*1000/frequency();
        std::cout<<"SLOW_START ms="<<elapsed<<std::endl;
        if(elapsed<2200||word(c.command).load()||word(c.controlReady).load()||
           word(c.nativeEvents).load()||!behind("BEFORE_FRAME"))return 43;
    }
    unsigned sent=0;
    bool backgroundChecked=false,covered=false,resumed=false;
    uint64_t firstReturn=0,lastReturn=0;
    uint64_t selected=0,gapStart=0;
    unsigned pausedAt=0;
    bool framed=false,playable=false;
#ifdef SFC_STARTUP_FIXTURE
    bool released=false;
#endif
    while(messages()&&ticks()<end&&!link.stopping()&&link.alive()){
        // First verify the control notices without any OS focus.
        if(first&&sent==1&&!backgroundChecked){
            if(recorded&&!activations){Sleep(5);continue;}
            std::cout<<"APPLICATION_NOTICE count="<<appNotices<<" ordered="<<appOrderVerified<<std::endl;
            if(appNotices!=(appCheck?1u:0u)||appOrderVerified!=appCheck)return 50;
            if(activations!=(quiet?0u:1u)||keyboardFocus||GetActiveWindow()||GetFocus()||
               word(c.command).load()||!behind("BACKGROUND_READY"))return 46;
            backgroundChecked=true;
        }
        if(brief&&sent==1){
            // Only these fixtures require real Windows activation for image two.
            if(word(c.command).load()||word(c.inputEvents).load()||word(c.held).load())return 51;
            if(GetForegroundWindow()!=hwnd||GetActiveWindow()!=hwnd||GetFocus()!=hwnd){Sleep(2);continue;}
            HWND host=reinterpret_cast<HWND>(uintptr_t(uint32_t(word(c.hostWindow).load())));
            if(word(c.switchRequest).load()!=FocusAccepted||!keyboardFocus||!IsWindowVisible(host)||
               IsIconic(host)||!(GetWindowLongPtrW(host,GWL_EXSTYLE)&WS_EX_TOPMOST)||
               (GetWindowLongPtrW(hwnd,GWL_EXSTYLE)&WS_EX_TOPMOST)||
               word(c.shown).load()!=1||word(c.skipped).load()<2||word(c.controlReady).load())return 52;
            if(!covered){
                std::cout<<"COVERED_FOCUS active=1 keyboard=1 input=0"<<std::endl;
                covered=true;
                if(mode==L"first-focus-cancel"){
                    // Simulate an unexpected activation notification only in
                    // the isolated host. Never activate an unrelated HWND.
                    if(!PostMessageW(host,WM_ACTIVATEAPP,FALSE,
                                     LPARAM(GetWindowThreadProcessId(host,nullptr))))return 53;
                }
            }
            if(timeout){Sleep(2);continue;}
        }
        if(brief&&sent==2&&!resumed){
            if(word(c.command).load()||word(c.inputEvents).load())return 54;
            if(word(c.switchRequest).load()!=FocusBack){Sleep(2);continue;}
            if(GetActiveWindow()||GetFocus()||!behind("AFTER_FOCUS"))return 55;
            resumed=true;
        }
        // A loading screen can be the only image for several seconds even
        // after the first full-size Present returns. Keep servicing the UI.
        if(slow&&sent==1){
            if(word(c.command).load()||word(c.inputEvents).load()||word(c.held).load())return 47;
            const auto ms=(ticks()-firstReturn)*1000/frequency();
            if(ms<6000){Sleep(5);continue;}
            std::cout<<"LOADING_GAP ms="<<ms<<" shown="<<word(c.shown).load()
                     <<" panel="<<word(c.skipped).load()<<std::endl;
            if(word(c.shown).load()!=1||word(c.repeats).load()<=0||word(c.skipped).load()<=0||
               word(c.nativeEvents).load()!=1||word(c.published).load()!=1||
               !behind("BEFORE_SECOND"))return 48;
        }
        if(first&&!playable&&word(c.command).load()&&word(c.controlReady).load()){
            if(!behind("PLAYABLE")||
               (GetWindowLongPtrW(reinterpret_cast<HWND>(uintptr_t(uint32_t(word(c.hostWindow).load()))),
                                  GWL_EXSTYLE)&WS_EX_TOPMOST))return 39;
            playable=true;
            if((GetWindowLongPtrW(hwnd,GWL_EXSTYLE)&taskBits)!=WS_EX_TOOLWINDOW)return 57;
            std::cout<<"SHELL_EXCLUDED"<<std::endl;
        }
        if(shell&&playable&&sent>=30){
            // Request activation of this fixture's own HWND. Never send Alt+Tab
            // or any other input to the desktop. Match the last image first.
            if(unsigned(word(c.latestShown).load())!=sent){Sleep(1);continue;}
            if(!behind("BEFORE_FOCUS"))return 58;
            // Like the game's own menu/teardown path, activate only our own
            // thread's window. Require the actual event and observed foreground.
            SetActiveWindow(hwnd);
            const auto started=ticks();
            while(messages()&&ticks()-started<frequency()*55/1000)Sleep(1);
            if(GetForegroundWindow()!=hwnd||word(c.held).load()){
                std::cout<<"FOCUS_DENIED local="<<(GetActiveWindow()==hwnd)
                         <<" observed="<<(GetForegroundWindow()==hwnd)<<std::endl;
                return 59;
            }
            std::cout<<"TERMINAL_ACTIVATION source="<<sent<<std::endl;
            if(mode==L"first-takeover"){
                while(messages()&&ticks()-started<frequency()*8/10)Sleep(2);
                if(!link.stopping()||!IsWindowVisible(hwnd)||IsIconic(hwnd)||
                   (GetWindowLongPtrW(hwnd,GWL_EXSTYLE)&taskBits)!=originalTask)return 60;
                std::cout<<"SHELL_RESTORED_WITHOUT_IMAGE"<<std::endl;
            }
            break;
        }
        if(staged&&sent<18&&(word(c.command).load()||word(c.switchRequest).load()))return 13;
        // The fixture posts a complete click to its own window, never to the
        // system input stream. Only the production observer can see its release.
        if(mode==L"framed"&&sent==15&&!PostMessageW(hwnd,WM_LBUTTONDOWN,MK_LBUTTON,MAKELPARAM(195,660)))return 17;
        if(mode==L"framed"&&sent==18&&!PostMessageW(hwnd,WM_LBUTTONUP,0,MAKELPARAM(195,660)))return 18;
        if(!framed&&((mode==L"framed"&&word(c.switchRequest).load()==1&&sent>=24)||
                     (mode==L"first-repeat"&&sent>=12&&word(c.command).load()==1))){
            // After focus loss the outer corner stays put but the native image
            // acquires a non-client frame. The copied game has a second
            // two-pixel edge on the 96 DPI primary. Keep the ordinary case too.
            constexpr DWORD style=WS_OVERLAPPEDWINDOW;
            const DWORD extra=first?WS_EX_CLIENTEDGE:0;
            RECT outer{0,0,LONG(width),LONG(height)};
            if(!AdjustWindowRectExForDpi(&outer,style,FALSE,extra,GetDpiForWindow(hwnd)))return 14;
            if(extra){
                SetLastError(ERROR_SUCCESS);
                const auto extended=GetWindowLongPtrW(hwnd,GWL_EXSTYLE);
                if(!SetWindowLongPtrW(hwnd,GWL_EXSTYLE,extended|extra)&&GetLastError())return 40;
            }
            if(!SetWindowLongPtrW(hwnd,GWL_STYLE,LONG_PTR(style|WS_VISIBLE)))return 15;
            if(!SetWindowPos(hwnd,nullptr,0,0,outer.right-outer.left,outer.bottom-outer.top,
                             SWP_NOZORDER|SWP_NOACTIVATE|SWP_FRAMECHANGED|SWP_NOOWNERZORDER))return 16;
            framed=true;
        }
        // The last copied-game run aligned once, then reverted to a framed
        // origin. Exercise exactly that second change with no focus transfer.
        if(mode==L"first-repeat"&&sent==42){
            POINT origin{};
            if(!framed||!ClientToScreen(hwnd,&origin)||origin.x||origin.y||!behind("BEFORE_RESET"))return 31;
            if(!SetWindowPos(hwnd,nullptr,0,0,0,0,
                        SWP_NOZORDER|SWP_NOACTIVATE|SWP_NOSIZE|SWP_NOOWNERZORDER))return 32;
            if(!ClientToScreen(hwnd,&origin)||(!origin.x&&!origin.y))return 33;
            std::cout<<"BORDER_RESET"<<std::endl;
        }
        if(transition&&playable&&sent>=12){
            // Replay the delay between the final input burst and silence,
            // then the 10.005 s native B gap. No SFC process or game data.
            if(!selected&&word(c.testMouse).load()==2)selected=ticks();
            if(!gapStart&&(mode==L"first-gap-idle"||
               (selected&&ticks()-selected>=frequency()*1450/1000))){
                pausedAt=sent;
                gapStart=lastReturn;
            }
            if(gapStart){
                const auto age=(ticks()-gapStart)*1000/frequency();
                if(mode==L"first-gap-exit"&&age>=10218)break;
                const bool single=mode==L"first-gap-timeout";
                if((mode!=L"first-gap"&&!single)||age<(single?10800u:10005u)||
                   (single&&sent>pausedAt)){Sleep(2);continue;}
                if(sent==pausedAt){
                    if(word(c.controlReady).load()||word(c.held).load()||
                       word(c.testMouse).load()!=2||!behind("GAP_RETURN"))return 56;
                    std::cout<<"RESUME_SOURCE age_ms="<<age<<std::endl;
                }
                // Leave a measurable first-image interval for the input test.
                if(sent==pausedAt+1&&ticks()-lastReturn<frequency()/4){Sleep(2);continue;}
            }
        }
        if((mode==L"stalled"||mode==L"first-stall"||mode==L"first-after")&&sent>=12){Sleep(5);continue;}
        if((mode==L"first-one"||timeout)&&sent==1){Sleep(5);continue;}
        if((link.flags&Proof)&&(sent>=4||sent!=unsigned(word(c.ack).load()))){Sleep(2);continue;}
        context->CopyResource(back.Get(),frames[sent%2].Get());
        if(FAILED(swap->Present(1,0)))return 10;
        if(mode==L"first-after"||transition)lastReturn=ticks();
        if(first&&!sent){
            firstReturn=ticks();
            std::cout<<"AFTER_FIRST notices="<<activations<<" focus_events="<<keyboardFocus
                     <<" local="<<(GetActiveWindow()!=nullptr)<<" keyboard="<<(GetFocus()!=nullptr)
                     <<" foreground="<<(GetForegroundWindow()==hwnd)<<std::endl;
        }
#ifdef SFC_STARTUP_FIXTURE
        if(playable&&!released){
            if(FixtureGuardActive())return 45;
            std::cout<<"GUARD_RELEASED"<<std::endl;
            released=true;
        }
#endif
        ++sent;
        if((link.flags&Proof)&&!word(c.nativeEvents).load())return 11;
        if((link.flags&Proof)&&!capture(device.Get(),context.Get(),back.Get(),sent))return 12;
    }
    if(first){
        if(transition&&gapStart)
            std::cout<<"GAP_END source="<<pausedAt<<" age_ms="<<(ticks()-gapStart)*1000/frequency()<<std::endl;
        if(mode==L"first-after"&&lastReturn)
            std::cout<<"LATER_STALL ms="<<(ticks()-lastReturn)*1000/frequency()<<std::endl;
        if(!timeout&&FAILED(swap->SetFullscreenState(FALSE,nullptr)))return 26;
        if(mode==L"first-recover"||mode==L"first-stall"||mode==L"first-one"||
           timeout||mode==L"first-after"||(transition&&mode!=L"first-gap"&&mode!=L"first-gap-exit")){
            const uint64_t limit=ticks()+frequency()*3;
            while(messages()&&ticks()<limit&&(GetForegroundWindow()!=hwnd||
                  (GetWindowLongPtrW(hwnd,GWL_EXSTYLE)&taskBits)!=originalTask)){
                Sleep(5);
            }
            if(!IsWindowVisible(hwnd)||IsIconic(hwnd)||GetForegroundWindow()!=hwnd||GetActiveWindow()!=hwnd)return 27;
            if((GetWindowLongPtrW(hwnd,GWL_EXSTYLE)&taskBits)!=originalTask)return 61;
            std::cout<<"SHELL_RESTORED_WITHOUT_IMAGE"<<std::endl;
            std::cout<<"RECOVERY_VISIBLE"<<std::endl;
            if(timeout){
                // Resume drawing only after the startup stop and native
                // recovery. This second Present must never enter the bridge.
                context->CopyResource(back.Get(),frames[1].Get());
                if(FAILED(swap->Present(1,0))||word(c.nativeEvents).load()!=1||
                   word(c.inputEvents).load()||word(c.command).load())return 49;
                if(FAILED(swap->SetFullscreenState(FALSE,nullptr)))return 26;
            }
        }
    }
    back.Reset();swap.Reset();
    if(IsWindow(hwnd))DestroyWindow(hwnd);
    return 0;
}

// Development receiver. Only three invisible windows made here can participate.
// InputRoute uses a simulated foreground for these tests. No real focus is requested.
#define NOMINMAX
#include "../tools/ue_wrapper/pairing/paired_input.h"
#include <array>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <thread>
#include <atomic>
#include <cstring>

namespace {
using U=uint32_t;
using Q=uint64_t;
using Request=std::array<U,10>;
using Reply=std::array<Q,29>;
using sfc_pair::InputRoute;

struct Sink {
    HWND target{},other{};
    bool battle{},paused{},selected{},drag{},ignore{};
    U zoom{5},orbit{},x{},y{},downs{},ups{},drags{},wheels{},leaks{};

    void receive(UINT message, WPARAM w, LPARAM l) {
        if (message==WM_KEYDOWN) ++downs;
        if (message==WM_KEYUP) {
            ++ups;
            if (!ignore && battle) {
                if (w==VK_PAUSE) paused=!paused;
                if (w=='T') selected=true;
            }
        }
        if (message==WM_LBUTTONDOWN) {
            ++downs;
            drag=false;
        }
        if (message==WM_MOUSEMOVE && (w&MK_LBUTTON)) {
            ++drags;
            drag=true;
        }
        if (message==WM_MOUSEWHEEL) {
            ++wheels;
            POINT pt{short(LOWORD(l)),short(HIWORD(l))};
            if (!ScreenToClient(target,&pt)) {++leaks;return;}
            x=U(pt.x); y=U(pt.y);
            if (!ignore && battle) zoom=U(std::clamp(int(zoom)+short(HIWORD(w))/120,1,9));
        }
        if (message==WM_LBUTTONUP) {
            ++ups;
            x=LOWORD(l); y=HIWORD(l);
            if (ignore) return;
            if (drag && battle) ++orbit;
            else if (x>=720 && x<1200 && y>=400 && y<680) {
                if (battle) selected=true;
                else battle=true;
            } else if (battle && x<300 && y<180) {
                battle=paused=selected=false;
            }
        }
    }
};
Sink sink;

LRESULT CALLBACK window(HWND hwnd,UINT msg,WPARAM w,LPARAM l) {
    if ((msg>=WM_KEYFIRST && msg<=WM_KEYLAST) || (msg>=WM_MOUSEFIRST && msg<=WM_MOUSELAST)) {
        if (hwnd==sink.target) sink.receive(msg,w,l);
        else ++sink.leaks;
        return 0;
    }
    return DefWindowProcW(hwnd,msg,w,l);
}

struct Fixture {
    InputRoute route{};
    HWND host{};
    Q rate{},next{},stamp{},upAt{},expireAt{};
    U mission{1},view{4},frame{},damage{},atZoom{},retired{};
    // Only a new synthetic publication can change the client's observed visual state.
    struct Display {bool battle{},paused{},selected{}; U zoom{5},orbit{};} shown;
    bool focused{true},player{},expired{},longHold{},stopped{},freeze{};
    HDESK desktop{};

    bool create() {
        wchar_t name[96]{};
        swprintf_s(name,L"SFC_Receiver_%lu_%llu",GetCurrentProcessId(),GetTickCount64());
        // Private, unselected desktop. No enumeration, hooks or desktop switch permission.
        desktop=CreateDesktopW(name,nullptr,nullptr,0,DESKTOP_CREATEWINDOW|
                DESKTOP_READOBJECTS|DESKTOP_WRITEOBJECTS,nullptr);
        if (!desktop || !SetThreadDesktop(desktop)) return false;
        WNDCLASSW w{};
        w.lpfnWndProc=window;
        w.lpszClassName=L"SFCDevelopmentReceiver";
        w.hInstance=GetModuleHandleW(nullptr);
        if (!RegisterClassW(&w)) return false;
        auto make=[&](){
            return CreateWindowExW(WS_EX_NOACTIVATE|WS_EX_TOOLWINDOW,w.lpszClassName,L"",WS_POPUP,
                                    15,20,1920,1080,nullptr,nullptr,w.hInstance,nullptr);
        };
        host=make(); sink.target=make(); sink.other=make();
        route.sender=host; route.destination=sink.target; route.pid=GetCurrentProcessId();
        route.image={100,50,1280,720};
        route.size={1920,1080};
        LARGE_INTEGER hz{};
        if (!QueryPerformanceFrequency(&hz) || hz.QuadPart<=0) return false;
        rate=Q(hz.QuadPart);
        return host && sink.target && sink.other && isolated();
    }

    bool isolated() const {
        if (!route.owns() || route.destination!=sink.target || route.sender!=host ||
                GetThreadDesktop(GetCurrentThreadId())!=desktop) return false;
        for (HWND h : {host,sink.target,sink.other}) {
            if (!h || GetWindowThreadProcessId(h,nullptr)!=GetCurrentThreadId() ||
                IsWindowVisible(h) || GetForegroundWindow()==h) return false;
        }
        return true;
    }

    static Q clock() {
        LARGE_INTEGER t{};
        QueryPerformanceCounter(&t);
        return Q(t.QuadPart);
    }

    void retire() {
        if (route.down) route.release();
        upAt=expireAt=0;
    }

    void tick() {
        const Q now=clock();
        if (expireAt && now>=expireAt) {
            retire();
            focused=false;
            expired=true;
            ++view;
        }
        if (upAt && now>=upAt) {route.release();upAt=0;}
        if (!freeze && now>=next) {
            ++frame; stamp=now;
            if (shown.battle && !sink.battle) retired=frame;
            if (retired && frame-retired>=12) {
                ++mission; ++view;
                retired=damage=atZoom=0;
                sink.zoom=5; sink.orbit=0; sink.selected=sink.paused=false;
            }
            // Generated scenario only. Exercise a delayed observation without a damage command.
            if (sink.battle && sink.selected && !sink.paused && sink.zoom==9 && !damage) {
                if (++atZoom>=18) damage=2;
            }
            shown={sink.battle,sink.paused,sink.selected,sink.zoom,sink.orbit};
            next=now+rate/60;
        }
    }

    bool deliver(const Request& a) {
        if (!isolated() || stopped || !focused || player || expired || route.down || retired ||
                view!=a[1] || mission!=a[2] || frame<a[3] || frame-a[3]>14 ||
                clock()-stamp>rate/4 || a[0]!=1) return false;
        const auto inside=[](U x,U y){return x>=100 && x<1380 && y>=50 && y<770;};
        auto event=[&](UINT msg,WPARAM w,LPARAM l) {
            // Unit-test foreground only. The real paired window uses GetForegroundWindow().
            return isolated() && route.accept(host,focused?host:nullptr,msg,w,l);
        };
        bool sent=false;
        if (a[4]==1 || a[4]==2) {
            if (!inside(a[5],a[6]) || (a[4]==2 && (!inside(a[7],a[8]) || !sink.battle))) return false;
            sent=event(WM_LBUTTONDOWN,MK_LBUTTON,MAKELPARAM(a[5],a[6]));
            if (sent && a[4]==2) sent=event(WM_MOUSEMOVE,MK_LBUTTON,MAKELPARAM(a[7],a[8]));
        } else if ((a[4]==3 || a[4]==4) && sink.battle) {
            sent=event(WM_KEYDOWN,a[4]==3?VK_PAUSE:'T',1);
        } else if (a[4]==5 && sink.battle && inside(a[5],a[6]) &&
                   (a[9]==1 || a[9]==2 || a[9]==4 || a[9]==5)) {
            const int delta=(int(a[9])-3)*120;
            POINT pt{LONG(a[5]),LONG(a[6])};
            if (!ClientToScreen(host,&pt)) return false;
            sent=event(WM_MOUSEWHEEL,MAKEWPARAM(0,WORD(delta)),MAKELPARAM(pt.x,pt.y));
        }
        if (!sent) {retire();return false;}
        expireAt=clock()+rate/5;
        if (route.down) upAt=clock()+(longHold?rate/6:rate/32);
        return true;
    }

    bool handle(const Request& a,bool faults) {
        tick();
        if (a[0]==2 || a[0]==99) {
            retire();
            return true;
        }
        if (!isolated()) return false;
        if (a[0]==1) return deliver(a);
        if (!a[0]) {
            if (expireAt && !route.down) expireAt=0;
            return true;
        }
        if (faults && a[0]==21) return true; // owner expires before the next read
        if (!faults || a[0]<10 || a[0]>20) return false;
        if (a[0]==10) sink.battle=true;
        else if (a[0]==11) longHold=true;
        else if (a[0]==12) sink.ignore=true;
        else if (a[0]==13) freeze=true;
        else {
            retire();
            ++view;
            if (a[0]==14) focused=false;
            if (a[0]==15) player=true;
            if (a[0]==16) route.image={100,50,960,540};
            if (a[0]==17) ++mission;
            if (a[0]==18) stopped=true;
            if (a[0]==19) {focused=true;player=expired=false;}
            if (a[0]==20) {++mission;sink.battle=false;sink.paused=false;sink.selected=false;}
        }
        if (!freeze) {next=0;tick();}
        return true;
    }

    Reply report(bool ok,bool final) const {
        return {ok,GetCurrentProcessId(),view,mission,frame,stamp,rate,shown.battle,shown.paused,
                shown.selected,shown.zoom,shown.orbit,focused,player,route.down,expired,stopped,
                sink.downs,sink.ups,sink.drags,sink.wheels,sink.leaks,sink.x,sink.y,
                route.image.width,isolated(),route.errors,damage,final};
    }

    void close() {
        retire();
        for (auto h:{host,sink.target,sink.other}) if (h) DestroyWindow(h);
    }
};

struct Link {
    HANDLE go=CreateEventW(nullptr,FALSE,FALSE,nullptr);
    HANDLE done=CreateEventW(nullptr,FALSE,FALSE,nullptr);
    bool faults{};
    std::atomic<bool> abandon{};
    Request command{};
    Reply reply{};
    Fixture actor{};
};

void own(Link* bus) {
    const bool live=bus->actor.create();
    bus->reply[0]=live;
    SetEvent(bus->done);
    if (!live) return;
    for (;;) {
        DWORD state=WaitForSingleObject(bus->go,2);
        if (bus->abandon.load()) break;
        bus->actor.tick();
        if (state==WAIT_TIMEOUT) continue;
        if (state!=WAIT_OBJECT_0) break;
        const bool ok=bus->actor.handle(bus->command,bus->faults);
        const bool end=bus->command[0]==99;
        bus->reply=bus->actor.report(ok,end);
        SetEvent(bus->done);
        if (end) break;
    }
    bus->actor.close();
}
}

int main(int argc,char** argv) {
    if (argc!=2 || (strcmp(argv[1],"--isolated") && strcmp(argv[1],"--fault-check"))) return 2;
    HANDLE in=GetStdHandle(STD_INPUT_HANDLE),out=GetStdHandle(STD_OUTPUT_HANDLE);
    if (GetFileType(in)!=FILE_TYPE_PIPE || GetFileType(out)!=FILE_TYPE_PIPE) return 3;
    Link bus{};
    if (!bus.go || !bus.done) return 4;
    bus.faults=!strcmp(argv[1],"--fault-check");
    std::thread owner(own,&bus);
    int result=0;
    if (WaitForSingleObject(bus.done,4000)!=WAIT_OBJECT_0 || !bus.reply[0]) result=5;
    // Do not block indefinitely on a silent or partially written command.
    // Exactly one request may be in flight. Expiry and EOF use the same release path.
    ULONGLONG deadline=GetTickCount64()+60000;
    while (!result) {
        DWORD n{};
        DWORD available{};
        while (GetTickCount64()<deadline && PeekNamedPipe(in,nullptr,0,nullptr,&available,nullptr)
                && available<sizeof(Request)) Sleep(2);
        if (GetTickCount64()>=deadline || available<sizeof(Request) ||
                !ReadFile(in,bus.command.data(),DWORD(sizeof(Request)),&n,nullptr) ||
                n!=sizeof(Request)) bus.command[0]=99;
        if (bus.faults && bus.command[0]==21) deadline=GetTickCount64();
        SetEvent(bus.go);
        if (WaitForSingleObject(bus.done,1000)!=WAIT_OBJECT_0) {result=6;break;}
        const bool final=bus.command[0]==99;
        if ((!WriteFile(out,bus.reply.data(),DWORD(sizeof(Reply)),&n,nullptr) ||
                n!=sizeof(Reply)) && !final) {result=7;break;}
        if (final) break;
    }
    if (result) {
        bus.abandon.store(true);
        SetEvent(bus.go);
    }
    owner.join();
    if (bus.actor.desktop) CloseDesktop(bus.actor.desktop);
    CloseHandle(bus.go); CloseHandle(bus.done);
    return result;
}

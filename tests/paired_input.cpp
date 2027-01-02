// Dedicated test windows only. No system-wide input synthesis or capture.
#define NOMINMAX
#include "../tools/ue_wrapper/pairing/paired_input.h"
#include <vector>
#include <cstdio>
using namespace sfc_pair;

#define CHECK(x) do{if(!(x)){printf("failed line %d\n",__LINE__);return 1;}}while(false)
struct Seen {UINT msg; WPARAM wp; LPARAM lp;};
static std::vector<Seen> deliveries;
static HWND target{},unrelated{};
static int leaks{};
static LRESULT CALLBACK sink(HWND window,UINT msg,WPARAM w,LPARAM l){
    if((msg>=WM_KEYFIRST&&msg<=WM_KEYLAST)||(msg>=WM_MOUSEFIRST&&msg<=WM_MOUSELAST)){
        if(window==target)deliveries.push_back({msg,w,l});
        if(window==unrelated)++leaks;
        return 0;
    }
    return DefWindowProcW(window,msg,w,l);
}
int main(){
    WNDCLASSW wc{};
    wc.lpszClassName=L"PairTestInput";
    wc.lpfnWndProc=sink;wc.hInstance=GetModuleHandleW(nullptr);
    CHECK(RegisterClassW(&wc));
    auto make=[&](int x){return CreateWindowW(wc.lpszClassName,L"Test",WS_POPUP,x,25,1920,1080,nullptr,nullptr,wc.hInstance,nullptr);};
    HWND host=make(0);target=make(0);unrelated=make(0);
    CHECK(host&&target&&unrelated);
    InputRoute route;
    route.sender=host;
    route.destination=target;
    route.pid=GetCurrentProcessId();
    route.image={0,0,1920,1080};
    route.size={1920,1080};
    auto dispatch=[&](UINT m,WPARAM w,LPARAM l){return route.accept(host,host,m,w,l);};
    CHECK(!route.accept(host,unrelated,WM_KEYDOWN,'X',1));
    CHECK(!route.accept(unrelated,host,WM_KEYDOWN,'X',1));
    CHECK(dispatch(WM_KEYDOWN,'A',1));
    CHECK(dispatch(WM_CHAR,'a',1));
    CHECK(dispatch(WM_KEYUP,'A',0xc0000001));
    CHECK(!dispatch(WM_KEYUP,'A',0xc0000001));
    CHECK(deliveries.size()==3&&deliveries[1].msg==WM_CHAR&&deliveries[1].wp=='a');
    CHECK(!dispatch(WM_SYSKEYDOWN,VK_TAB,1));
    CHECK(!dispatch(WM_CLOSE,0,0));
    CHECK(dispatch(WM_MOUSEMOVE,0,MAKELPARAM(210,140)));
    CHECK(dispatch(WM_LBUTTONDOWN,MK_LBUTTON,MAKELPARAM(210,140)));
    CHECK(dispatch(WM_MOUSEMOVE,MK_LBUTTON,MAKELPARAM(225,155)));
    CHECK(dispatch(WM_LBUTTONUP,0,MAKELPARAM(225,155)));
    CHECK(deliveries.size()==7&&deliveries[5].wp==MK_LBUTTON);
    POINT scroll{299,185};
    CHECK(ClientToScreen(host,&scroll));
    CHECK(dispatch(WM_MOUSEWHEEL,MAKEWPARAM(0,-120),MAKELPARAM(scroll.x,scroll.y)));
    auto event=deliveries.back();
    POINT mapped{short(LOWORD(event.lp)),short(HIWORD(event.lp))};
    CHECK(ScreenToClient(target,&mapped)&&mapped.x==299&&mapped.y==185&&short(HIWORD(event.wp))==-120);
    // Reproduce C3. Same extent, but dgVoodoo changes the client origin on focus loss.
    // Even before placement settles, clicks and drags must land on the native cursor.
    constexpr UINT shift=SWP_NOSIZE|SWP_NOZORDER|SWP_NOACTIVATE;
    CHECK(SetWindowPos(target,nullptr,10,58,0,0,shift));
    CHECK(dispatch(WM_LBUTTONDOWN,MK_LBUTTON,MAKELPARAM(1014,459)));
    CHECK(deliveries.back().lp==MAKELPARAM(1004,426));
    CHECK(dispatch(WM_MOUSEMOVE,MK_LBUTTON,MAKELPARAM(1542,803)));
    CHECK(deliveries.back().lp==MAKELPARAM(1532,770));
    CHECK(dispatch(WM_LBUTTONUP,0,MAKELPARAM(1,2)));
    CHECK(deliveries.back().lp==MAKELPARAM(0,0)&&!route.down);
    CHECK(!dispatch(WM_LBUTTONDOWN,MK_LBUTTON,MAKELPARAM(1,2)));
    CHECK(dispatch(WM_MOUSEWHEEL,MAKEWPARAM(0,-120),MAKELPARAM(scroll.x,scroll.y)));
    CHECK(deliveries.back().lp==MAKELPARAM(scroll.x,scroll.y));
    CHECK(SetWindowPos(target,nullptr,-16,18,0,0,shift));
    CHECK(dispatch(WM_MOUSEMOVE,0,MAKELPARAM(145,645)));
    CHECK(deliveries.back().lp==MAKELPARAM(161,652));
    CHECK(SetWindowPos(target,nullptr,0,25,0,0,shift));
    for(auto packed:{MAKELPARAM(0,0),MAKELPARAM(1919,0),MAKELPARAM(0,1079),MAKELPARAM(1919,1079)}){
        CHECK(dispatch(WM_LBUTTONDOWN,MK_LBUTTON,packed));
        CHECK(dispatch(WM_LBUTTONUP,0,packed));
        CHECK(deliveries.back().lp==packed);
    }
    for(int dpi:{96,120,144,192}){
        // After WM_DPICHANGED use the physical client rectangle, never scale twice.
        route.image={0,UINT(60*dpi/96),UINT(1280*dpi/96),UINT(720*dpi/96)};
        CHECK(!dispatch(WM_LBUTTONDOWN,0,MAKELPARAM(0,2)));
        CHECK(dispatch(WM_MOUSEMOVE,0,MAKELPARAM(640*dpi/96,420*dpi/96)));
        CHECK(deliveries.back().lp==MAKELPARAM(960,540));
        CHECK(dispatch(WM_MOUSEMOVE,0,MAKELPARAM(0,60*dpi/96)));
        CHECK(deliveries.back().lp==MAKELPARAM(0,0));
    }
    // The UI is part of the final image. A changed tactical subrectangle does
    // not move a fleet button, so never subtract the game viewport twice.
    route.image={0,0,1920,1080};
    for(unsigned i=0;i<2;++i){
        CHECK(dispatch(WM_MOUSEMOVE,0,MAKELPARAM(135,985)));
        CHECK(deliveries.back().lp==MAKELPARAM(135,985));
    }
    CHECK(dispatch(WM_KEYDOWN,VK_LEFT,0x014b0001));
    CHECK(dispatch(WM_RBUTTONDOWN,MK_RBUTTON,MAKELPARAM(22,130)));
    CHECK(!route.accept(host,unrelated,WM_KEYDOWN,'U',1));
    CHECK(route.released==2&&route.down==0);
    CHECK(deliveries[deliveries.size()-2].msg==WM_KEYUP&&deliveries.back().msg==WM_RBUTTONUP);
    size_t count=deliveries.size();
    route.release();route.release();
    CHECK(deliveries.size()==count);
    CHECK(dispatch(WM_LBUTTONDOWN,MK_LBUTTON,MAKELPARAM(22,130)));
    CHECK(dispatch(WM_LBUTTONUP,0,MAKELPARAM(-3,1140)));
    CHECK(deliveries.back().lp==MAKELPARAM(0,1079)&&route.down==0);
    CHECK(!dispatch(WM_MOUSEMOVE,0,MAKELPARAM(-1,0)));
    route.pid+=1;
    CHECK(!dispatch(WM_KEYDOWN,'Q',1));
    CHECK(!leaks&&route.errors>0);
    DestroyWindow(host);DestroyWindow(target);DestroyWindow(unrelated);
    printf("PASS %zu deliveries, keyboard and text, mouse drag and wheel, releases, 4 DPI scales, UI, 0 leaks\n",deliveries.size());
    return 0;
}

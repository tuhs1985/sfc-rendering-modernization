#pragma once
// Isolated 32-bit launcher only. The normal launcher does not read this link.
#include "paired_link.h"
#include <iostream>

namespace sfc_pair {
inline void backgroundStartup(STARTUPINFOW& info){
    info.dwFlags|=STARTF_USESHOWWINDOW;
    info.wShowWindow=SW_SHOWNOACTIVATE;
}

inline bool releaseAllowed(const PROCESS_INFORMATION& child){
    Link session;
    if(!child.hProcess||!child.dwProcessId||GetProcessId(child.hProcess)!=child.dwProcessId||
       !session.mapSession())return false;
    auto& c=session.page->control;
    const ULONGLONG until=GetTickCount64()+8000;
    while(!session.stopping() && GetTickCount64()<until){
        if(word(c.phase).load()!=1||word(c.startPermit).load()!=1){Sleep(4);continue;}
        if(c.magic!=Magic||c.bytes!=sizeof(Page)||c.version!=Version||(c.flags&~uint32_t(Delivery))!=StartupFlags||
           c.session[0]!=session.peer.session[0]||c.session[1]!=session.peer.session[1]||
           c.frequency!=frequency()||c.producer!=child.dwProcessId||c.producer==c.consumer||
           !c.consumer||word(c.controlPid).load()<=0||word(c.consumerAlive).load()<=0||
           word(c.hostPlaced).load()!=2||!word(c.hostActive).load()||word(c.ack).load()<2||
           word(c.nativeEvents).load()||word(c.command).load())return false;
        HWND host=reinterpret_cast<HWND>(uintptr_t(uint32_t(word(c.hostWindow).load())));
        DWORD pid=0;
        POINT origin{};
        RECT client{};
        if(!host||!GetWindowThreadProcessId(host,&pid)||pid!=c.consumer||GetForegroundWindow()!=host||
           !IsWindowVisible(host)||IsIconic(host)||!(GetWindowLongPtrW(host,GWL_EXSTYLE)&WS_EX_TOPMOST)||
           !GetClientRect(host,&client)||
           !ClientToScreen(host,&origin)||origin.x||origin.y||client.right!=1920||client.bottom!=1080)
            return false;
        HANDLE owner=OpenProcess(SYNCHRONIZE,FALSE,DWORD(word(c.controlPid).load()));
        if(!owner)return false;
        const bool alive=WaitForSingleObject(owner,0)==WAIT_TIMEOUT;
        CloseHandle(owner);
        if(!alive||session.stopping()||WaitForSingleObject(child.hProcess,0)!=WAIT_TIMEOUT)return false;
        std::cout<<"UE_FIRST_READY pid="<<child.dwProcessId<<" host="<<pid
                 <<" loading="<<word(c.ack).load()<<" qpc="<<ticks()<<std::endl;
        return true;
    }
    return false;
}
}

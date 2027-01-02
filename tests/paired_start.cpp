// Launch only the isolated, adjacent synthetic peer. No game or control DLL.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include "../tools/ue_wrapper/pairing/paired_start.h"
#include <string>

int wmain(int argc,wchar_t** argv){
    if(argc!=2)return 1;
    const std::wstring mode=argv[1];
    if(mode!=L"first"&&mode!=L"first-early"&&mode!=L"first-popup"&&mode!=L"first-stall"&&mode!=L"first-recover"&&
       mode!=L"first-cancel"&&mode!=L"first-quiet"&&mode!=L"first-repeat"&&mode!=L"first-one"&&
       mode!=L"first-slow"&&mode!=L"first-timeout"&&mode!=L"first-after"&&
       mode!=L"first-app"&&mode!=L"first-app-timeout"&&mode!=L"first-focus"&&
       mode!=L"first-focus-timeout"&&mode!=L"first-focus-cancel"&&
       mode!=L"first-gap"&&mode!=L"first-gap-timeout"&&mode!=L"first-gap-idle"&&
       mode!=L"first-gap-cancel"&&mode!=L"first-gap-exit"&&
       mode!=L"first-takeover"&&mode!=L"first-shutdown")return 2;
    wchar_t name[1024]{};
    if(!GetModuleFileNameW(nullptr,name,1024))return 3;
    std::wstring exe=name;
    exe.resize(exe.find_last_of(L"\\")+1);
    exe+=L"native-probe.exe";
    auto args=L"\""+exe+L"\" "+mode+L" 1920 1080";
    STARTUPINFOW startup{};
    startup.cb=sizeof(startup);
    startup.dwFlags=STARTF_USESTDHANDLES;
    startup.hStdInput=GetStdHandle(STD_INPUT_HANDLE);
    startup.hStdOutput=GetStdHandle(STD_OUTPUT_HANDLE);
    startup.hStdError=GetStdHandle(STD_ERROR_HANDLE);
    sfc_pair::backgroundStartup(startup);
    PROCESS_INFORMATION child{};
    if(!CreateProcessW(exe.c_str(),args.data(),nullptr,nullptr,TRUE,
        CREATE_SUSPENDED|CREATE_NO_WINDOW,nullptr,nullptr,&startup,&child))return 4;
    std::cout<<"FIXTURE_CHILD pid="<<child.dwProcessId<<std::endl;
    DWORD result=5;
    if(!sfc_pair::releaseAllowed(child)||ResumeThread(child.hThread)==DWORD(-1)){
        TerminateProcess(child.hProcess,97);
        WaitForSingleObject(child.hProcess,3000);
    }else if(WaitForSingleObject(child.hProcess,65000)==WAIT_OBJECT_0){
        if(!GetExitCodeProcess(child.hProcess,&result))result=6;
        else std::cout<<"CHILD_EXIT code="<<result<<std::endl;
    }else{
        TerminateProcess(child.hProcess,98);
        result=7;
    }
    CloseHandle(child.hThread);CloseHandle(child.hProcess);
    return int(result);
}

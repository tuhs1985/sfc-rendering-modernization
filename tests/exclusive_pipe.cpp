// Real shared-memory publication from x86, without a graphics device or game.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <atomic>
#include <cstdint>
#include <cstring>
#include <cwchar>
#include <iostream>
namespace sfc_layers {
using u32=uint32_t;
using u64=uint64_t;
static u64 next=0;
inline u64 now(){return ++next;}
}
#include "../tools/ue_wrapper/exclusive/work_pipe.h"

int main(int argc,char** argv){
    using namespace sfc_work;
    if(argc!=2)return 2;
    const bool jam=std::strcmp(argv[1],"overflow")==0;
    if(!jam&&std::strcmp(argv[1],"wrap"))return 3;
    open();
    Page* p=output.load();
    if(!p || p->thread!=LONG(GetCurrentThreadId()))return 4;
    constexpr u32 perFrame=1024;
    const u32 frames=jam ? Limit/perFrame+1 : 4096;
    for(u32 i=1;i<=frames;++i){
        for(u32 j=1;j<perFrame;++j)note(p,BufferUpload,j,i);
        publish(p,i);
        if(!jam&&i%4==0)Sleep(3);
    }
    if(!jam)note(p,Destroy,7);
    bool ok=jam ? p->lost==LONG(perFrame)&&index==Limit :
                  !p->lost&&index==frames*perFrame+1;
    std::cout<<GetCurrentThreadId()<<" "<<p->hz<<" "<<p->written<<" "<<p->lost<<"\n";
    output.store(nullptr);
    UnmapViewOfFile(p);
    return ok?0:5;
}

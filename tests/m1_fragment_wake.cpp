// Offline x86 worker exercise. Synthetic pre-encoded packets, no game hooks.
#define main legacy_mesh_tests_main
#include "m1_mesh_export_tests.cpp"
#undef main
#include "../tools/m1_component/m1_live_scene.h"

static LiveScene sender;
int wmain(int argc,wchar_t** argv){
    if(argc!=4||!sender.start(argv[1],argv[2]))return 1;
    const auto mode=std::wstring(argv[3]);
    const bool notify=mode==L"event"||mode==L"sender";
    check_mesh(sender.fragmentReady&&sender.fragmentPublished,"worker has paired notifications");
    auto& item=sender.assets[0];
    LARGE_INTEGER stamp{};
    for(DWORD revision=1;revision<=24;++revision){
        Sleep(1+revision%4);
        item.piece.owner=0x80000000u+revision;
        item.mesh.header[MeshOwner]=item.piece.owner;
        item.encodedMesh.assign(8192,static_cast<char>(revision));
        item.encodedRefs="{}";
        item.revision=revision;
        QueryPerformanceCounter(&stamp);
        InterlockedExchange(&item.ready,1);
        if(notify)SetEvent(sender.fragmentReady);
        std::cout<<revision<<" "<<stamp.QuadPart<<"\n";
        const auto limit=GetTickCount64()+2000;
        while(InterlockedCompareExchange(&item.ready,0,0)){
            if(GetTickCount64()>=limit){sender.stop();return 2;}
            Sleep(1);
        }
    }
    return sender.stop()?0:3;
}

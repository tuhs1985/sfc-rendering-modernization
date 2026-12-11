#define main legacy_budget_stream_fixture_main
#include "m1_mesh_export_tests.cpp"
#undef main
#include "../tools/m1_component/m1_live_scene.h"
static LiveScene scene;
int wmain(int argc,wchar_t** argv){
    check_mesh(argc==3,"mapping and evidence directory required");
    check_mesh(scene.start(argv[1],argv[2]),"budgeted source startup");
    check_mesh(scene.assetBudget>2*1024*1024,"chunk capability negotiated");
    Memory x;x.id.frame=1;x.id.count=24000;x.id.list=0x100000;
    x.word(x.id.model+0x10,x.id.count);x.word(x.id.model+0x14,x.id.list);
    for(DWORD i=0;i<x.id.count;++i)x.word(x.id.list+i*4,0x11000);
    x.word(0x2154,0x50000);x.word(0x8000,0x21);x.word(0x8014,1);x.word(0x8018,0);x.word(0x801c,2);x.word(0x8020,8);
    memcpy(x.data.data()+0x2014,"Assets/Models/test/test.mod",27);memcpy(x.data.data()+0x50000,"test_a\0\0test_ai",15);
    x.word(0x60000,0x795c54);x.word(0x6000c,0x70000);x.word(0x60020,0x71000);
    memcpy(x.data.data()+0x70008,"Assets/Models/test/test_a.bmp",29);memcpy(x.data.data()+0x71008,"Assets/Models/test/test_ai.bmp",30);
    x.word(0x7f60,0x72000);x.word(0x7f64,0x73000);x.word(0x72004,123);x.word(0x73004,456);x.word(x.id.manager+0x1ed0,1);
    auto read=[&](auto address,auto* target,auto n){if(address==0x008cc620&&n==4){DWORD value=0x60000;memcpy(target,&value,4);return true;}return x.read(address,target,n);};
    scene.observe(x.id,read,[]{return true;});
    check_mesh(scene.capture_failures==0&&scene.revisions==1,"large source capture succeeds");
    x.id.owner=2;x.id.frame=2;x.id.count=2;x.word(x.id.model+0x10,2);
    scene.observe(x.id,read,[]{return true;});
    check_mesh(scene.revisions==2,"other owner captured while large transfer pending");
    const auto until=GetTickCount64()+10000;
    while(GetTickCount64()<until){bool active=false;for(const auto& a:scene.assets)active|=a.ready!=0;if(!active)break;Sleep(1);}
    bool active=false;for(const auto& a:scene.assets)active|=a.ready!=0;
    check_mesh(scene.stop(),"owned stream worker stop");check_mesh(!active,"all chunks consumed and acknowledged");
    std::cout<<"Native budget stream PASS large and small owners\n";
}

#define main legacy_mesh_tests_main
#include "m1_mesh_export_tests.cpp"
#undef main
#include "../tools/m1_component/m1_live_scene.h"
static LiveScene savedScene;
int wmain(int argc,wchar_t** argv){
    check_mesh(argc==5,"channel/output/packet/fixture required");
    check_mesh(savedScene.start(argv[1],argv[2]),"negotiated source mapping");
    check_mesh(savedScene.assetBudget!=0,"production negotiated-budget branch");
    auto& a=savedScene.assets[0];
    std::ifstream packetFile(argv[3],std::ios::binary),aux(argv[4],std::ios::binary);
    auto read=[](std::istream& in,void* out,size_t n){in.read(static_cast<char*>(out),static_cast<std::streamsize>(n));check_mesh(in.good(),"complete saved fixture input");};
    read(packetFile,a.mesh.header.data(),256);
    check_mesh(a.mesh.bounds(),"saved indexed packet bounds");
    read(packetFile,a.mesh.positions.data(),a.mesh.header[MeshVertices]*12);
    read(packetFile,a.mesh.polygons.data(),a.mesh.header[MeshPolygons]*36);
    read(packetFile,a.mesh.corners.data(),a.mesh.header[MeshCorners]*28);
    read(packetFile,a.mesh.sources.data(),a.mesh.header[MeshSources]*40);
    a.mesh.complete=true;check_mesh(a.mesh.checksum()==a.mesh.header[MeshHash],"original packet checksum");
    read(aux,&a.revision,4);
    read(aux,&a.refs.status,4);read(aux,&a.refs.count,4);read(aux,&a.refs.registry,4);
    read(aux,&a.refs.packet_hash,4);read(aux,&a.refs.secondary_path_word,4);read(aux,&a.refs.fallback_validation_mask,4);
    read(aux,&a.refs.textures_enabled,1);read(aux,&a.refs.multitexture_flag,1);read(aux,&a.refs.previous_alpha_test_flag,1);
    read(aux,a.refs.model_filename.data(),256);
    check_mesh(a.refs.count<=a.refs.resources.size(),"bounded saved resources");
    for(DWORD i=0;i<a.refs.count;++i){auto& r=a.refs.resources[i];
        read(aux,&r.id,4);read(aux,&r.object,4);read(aux,&r.entry,4);read(aux,&r.surface,4);
        read(aux,r.filename.data(),256);read(aux,r.requested.data(),256);
    }
    read(aux,&a.piece,sizeof(a.piece));
    check_mesh(a.piece.valid()&&a.piece.owner==a.mesh.header[MeshOwner],"saved parent/piece identity");
    if(aux.peek()!=std::char_traits<char>::eof())read(aux,&a.breakDamageFamily,4);
    MemoryBarrier();InterlockedExchange(&a.ready,1);
    const ULONGLONG deadline=GetTickCount64()+5000;
    while(InterlockedCompareExchange(&a.ready,0,0)&&GetTickCount64()<deadline)Sleep(1);
    const bool delivered=!a.ready;
    check_mesh(savedScene.stop(),"worker drains before unmap");
    check_mesh(delivered&&!savedScene.streamRejected,"saved fragment accepted by stream serializer");
    check_mesh(!savedScene.worker&&!savedScene.mapping&&!savedScene.view,"source handles closed");
    std::cout<<"Saved indexed packet through production native stream PASS\\n";
}

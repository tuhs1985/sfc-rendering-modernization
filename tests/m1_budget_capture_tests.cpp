#define main legacy_budget_fixture_main
#include "m1_mesh_export_tests.cpp"
#undef main
#include "../tools/m1_component/m1_budget_mesh.h"
#include "../tools/scene_bridge/asset_stream.h"
int main(){
    uint32_t descriptor[16]{};descriptor[2]=2097152;descriptor[8]=3000000;descriptor[11]=1;
    check_mesh(!asset_stream::final_chunk(descriptor),"intermediate ACK cannot select diagnostic anchor");
    descriptor[7]=2097152;descriptor[2]=3000000-2097152;descriptor[10]=1;
    check_mesh(asset_stream::final_chunk(descriptor),"final validated ACK may select diagnostic anchor");
    descriptor[7]++;check_mesh(!asset_stream::final_chunk(descriptor),"malformed final marker rejected");
    Memory x;x.id.count=13988;x.id.list=0x100000;
    x.word(x.id.model+0x10,x.id.count);x.word(x.id.model+0x14,x.id.list);
    // Reuse one valid immutable triangle; counts still exercise every corner.
    for(uint32_t i=0;i<x.id.count;++i)x.word(x.id.list+i*4,0x11000);
    BudgetMeshPacket large;large.configure(16*1024*1024);
    const auto* storage=large.corners.data();
    auto read=[&](auto a,auto* d,auto n){return x.read(a,d,n);};
    check_mesh(capture_mesh(large,x.id,read,[]{return true;})==MeshStatus::Complete,"NCL sized capture exceeds old triangle cap");
    check_mesh(large.header[MeshCorners]==41964&&large.corners.data()==storage,"preallocated capture without resize");
    std::ostringstream encoded(std::ios::binary);check_mesh(large.write(encoded),"large source packet serialization");
    BudgetMeshPacket small;small.configure(2*1024*1024);
    check_mesh(capture_mesh(small,x.id,read,[]{return true;})==MeshStatus::Complete,"fitting NCL is not rejected by pessimistic position reservation");
    x.id.count=24000;x.word(x.id.model+0x10,x.id.count);
    for(uint32_t i=0;i<x.id.count;++i)x.word(x.id.list+i*4,0x11000);
    check_mesh(capture_mesh(small,x.id,read,[]{return true;})==MeshStatus::Count,"over-budget capture remains bounded");
    check_mesh(capture_mesh(large,x.id,read,[]{return true;})==MeshStatus::Complete&&large.byte_size()>2*1024*1024,"capture larger than transfer slot");
    std::cout<<"Budget capture PASS NCL larger-than-slot no callback allocation and bounded rejection\n";
}

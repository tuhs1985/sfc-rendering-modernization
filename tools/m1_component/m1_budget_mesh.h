#pragma once
#include "m1_mesh_export.h"
#include <vector>
#include <stdexcept>
namespace sfc_m1 {
// Startup-owned storage. capture_mesh only writes within initialized arrays.
struct BudgetMeshPacket {
    static constexpr uint32_t kPositions=65536,kSources=256;
    uint32_t kPolygons=0,kCorners=0,kFileLimit=0;
    std::array<uint32_t,64> header{};
    std::vector<std::array<uint32_t,3>> positions;
    std::vector<MeshPolygon> polygons;
    std::vector<std::array<uint32_t,7>> corners;
    std::array<MeshSourceRecord,kSources> sources{};
    bool complete=false;
    static bool finite(uint32_t value){return MeshPacket::finite(value);}
    void configure(uint32_t bytes){
        if(bytes<2*1024*1024||bytes>128*1024*1024)throw std::invalid_argument("Capture byte budget");
        // Positions/source scratch are extra working storage, not reserved wire
        // payload. Do not reject a model merely because it uses fewer positions
        // than the native format maximum. Check actual total bytes after capture.
        kFileLimit=bytes;kPolygons=(bytes-uint32_t(sizeof(header)))/120;kCorners=kPolygons*3;
        positions.resize(kPositions);polygons.resize(kPolygons);corners.resize(kCorners);
    }
    bool bounds()const{return header[MeshMagic]==0x314d4653&&header[MeshVersion]==1&&
        header[MeshVertices]&&header[MeshVertices]<=kPositions&&header[MeshPolygons]&&header[MeshPolygons]<=kPolygons&&
        header[MeshCorners]>=header[MeshPolygons]*3&&header[MeshCorners]<=kCorners&&
        header[MeshSources]&&header[MeshSources]<=kSources&&byte_size()<=kFileLimit;}
    uint32_t byte_size()const{return uint32_t(sizeof(header))+header[MeshVertices]*12+
        header[MeshPolygons]*36+header[MeshCorners]*28+header[MeshSources]*40;}
    uint32_t checksum()const{
        if(!bounds())return 0;auto copy=header;copy[MeshHash]=0;
        auto h=MeshPacket::hash_block(2166136261u,copy.data(),sizeof(copy));
        h=MeshPacket::hash_block(h,positions.data(),header[MeshVertices]*12);
        h=MeshPacket::hash_block(h,polygons.data(),header[MeshPolygons]*36);
        h=MeshPacket::hash_block(h,corners.data(),header[MeshCorners]*28);
        return MeshPacket::hash_block(h,sources.data(),header[MeshSources]*40);
    }
    bool write(std::ostream& out)const{
        if(!complete||!bounds()||header[MeshBytes]!=byte_size()||checksum()!=header[MeshHash])return false;
        const auto block=[&](const void* p,uint32_t n){out.write(static_cast<const char*>(p),n);};
        block(header.data(),sizeof(header));block(positions.data(),header[MeshVertices]*12);
        block(polygons.data(),header[MeshPolygons]*36);block(corners.data(),header[MeshCorners]*28);
        block(sources.data(),header[MeshSources]*40);return out.good();
    }
};
}

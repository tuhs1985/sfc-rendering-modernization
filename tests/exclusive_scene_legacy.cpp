// Reproduce the anchor dependency at the actual protocol 4 / scene 3 boundary.
// No game, DLL installation, GPU, mapped file or transport modifications.
#include "../src/transport/source_scene_view.h"
#include "../tools/d3d9_proof/multi_scene_wire.h"
#include <cstdio>
#include <memory>

namespace view = sfc_source_view;

static live_owner::Row sample(DWORD frame, DWORD owner) {
    live_owner::Row row{};
    row[1]=owner; row[2]=frame; row[4]=1;
    row[5]=5; row[6]=6; row[7]=7; row[48]=1;
    row[89]=100+frame; row[94]=frame;
    for (const unsigned i : {8u,49u,66u}) {
        row[i]=row[i+5]=row[i+10]=row[i+15]=0x3f800000;
        row[i+16]=0x100;
    }
    const float x=float(frame);
    std::memcpy(&row[52],&x,sizeof(x));
    const float width=frame>=3 ? 1920.f : 1720.f;
    const float viewport[]{1920.f-width,30,width,1020,width*.5f,510};
    std::memcpy(&row[83],viewport,sizeof(viewport));
    return row;
}

int main(int argc,char** argv) {
    const bool baseline=argc==2 && !std::strcmp(argv[1],"--expect-anchor-gap");
    if (argc!=1 && !baseline) return 2;
    const std::array<uint32_t,4> session{12,34,56,78};
    DWORD key[4]{};
    std::memcpy(key,session.data(),sizeof(key));
    auto memory=std::make_unique<BYTE[]>(view::MappingBytes);
    auto* common=reinterpret_cast<DWORD*>(memory.get());
    common[0]=0x31424c53; common[1]=scene_capacity::Version;
    common[2]=view::MappingBytes; common[3]=1;
    std::memcpy(common+4,key,sizeof(key));
    auto* store=new(memory.get()+multi_scene::Offset) multi_scene::Store();
    store->header.bytes=sizeof(*store);
    std::memcpy(store->header.session,key,sizeof(key));
    auto source=std::make_unique<multi_scene::Source>();
    if (!source->attach(memory.get(),key)) return 3;
    auto packet=std::make_unique<view::Frame>();
    uint64_t cursor=0;
    unsigned gaps=0;
    for (DWORD frame=1;frame<=5;++frame) {
        const auto expected=sample(frame,1);
        // Owner 2 becomes concealed. Owner 1 is out of view until 5.
        const unsigned count=frame==1?2:frame==5?1:0;
        bool sent=false;
        if (frame!=4) {
            source->begin();
            for (DWORD id=1;id<=count;++id) source->offer(sample(frame,id));
            sent=source->publish(count ? ((7ull<<32)|1u) : 0);
        }
        const auto state=view::snapshot(memory.get(),view::MappingBytes,session,
                                        GetCurrentProcessId(),cursor,*packet);
        const bool fresh=state==view::Status::Ready;
        std::printf("frame=%lu expected=%s sent=%d fresh=%d latest=%u\n",frame,
                    frame==4?"missing":count?"populated":"empty",sent,fresh,packet->frame);
        if (frame==4) {
            if (sent || state!=view::Status::Unchanged) return 4;
            continue;
        }
        if (!count && !sent && state==view::Status::Unchanged) {
            ++gaps;
            continue;
        }
        if (!sent || !fresh || packet->frame!=frame || packet->count!=count) return 5;
        cursor=packet->sequence;
        view::Pose pose{};
        if (!count || !view::camera(packet->rows[0],pose) ||
            std::memcmp(packet->rows[0].data()+49,expected.data()+49,160)) return 6;
        if (frame==5 && packet->rows[0][1]!=1) return 7;
    }
    // A checksum alone cannot make an ownerless v3 packet valid.
    auto forced=std::make_unique<multi_scene::Frame>();
    forced->sequence=6; forced->offered=106; forced->frame=6;
    forced->checksum=multi_scene::checksum(*forced);
    auto& slot=store->frames[6];
    slot.packet=*forced; slot.guard=2; store->header.frame=6;
    if (view::snapshot(memory.get(),view::MappingBytes,session,GetCurrentProcessId(),
                       cursor,*packet)!=view::Status::InvalidFrame) return 8;
    std::printf("empty gaps=%u dropped=%ld forced-empty=rejected\n",gaps,store->header.dropped);
    if (baseline) return gaps==2 && store->header.dropped==2 ? 0 : 9;
    return gaps?1:0;
}

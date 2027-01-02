#pragma once
// Offline submission packer. Caller supplies the primary callback count from
// the outer scene, not a count recovered from the registry or accepted rows.
#include "passive_scene_source.h"
#include "../../src/transport/passive_instances.h"

namespace sfc_passive::instances {
class Source {
    sfc_passive::Source base;
    Packet packet{};
    std::array<Word,Capacity> ids{},revisions{};
    Word owners{};
    bool consistent{};
public:
    void begin(const Key& key,const Camera& camera,Word wrappers) {
        base.begin(key,Synthetic,1920,1080);
        base.camera(camera);
        packet={};
        packet.magic=Magic;
        packet.version=Version;
        packet.bytes=sizeof(Packet);
        packet.scope=PrimarySubset;
        packet.wrappers=wrappers;
        owners=0;
        consistent=true;
    }
    void draw(const Input& input) {
        if (packet.count>=Limit) {consistent=false;return;}
        Word slot=0;
        while (slot<owners && ids[slot]!=input.owner) ++slot;
        if (slot==owners) {
            if (owners>=Capacity) {consistent=false;return;}
            ids[slot]=input.owner;
            revisions[slot]=input.revision;
            ++owners;
            base.owner({input.owner,1,input.revision,input.revision,Intact,0,input.matrix,0},
                       Visibility::Visible);
        } else if (revisions[slot]!=input.revision) consistent=false;
        packet.positions[packet.count++]={slot,input.ordinal,input.matrix};
    }
    const Packet& close(const Key& key,Tick tick,Word expected) {
        packet.definitions=base.close(key,tick,consistent && packet.count==expected);
        packet.checksum=seal(packet);
        return packet;
    }
};
}

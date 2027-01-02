#pragma once
// SXI1. Isolated, recorded PRIMARY subset only. Never a source of authority to
// hide a native object. SXS1 still has exactly one definition for each owner.
#include "passive_scene_view.h"

namespace sfc_passive::instances {
constexpr Word Magic=0x31495853u, Version=1, PrimarySubset=1;
constexpr Word Limit=256;
using Catalog=std::array<Word,scene_capacity::Assets>; // revision - 1 -> owner
struct Input {
    Word owner,revision,ordinal;
    std::array<Word,17> matrix;
};
struct Request {
    Key key;
    Word count,wrappers;
    Tick orderedHash; // original submission tuples, independent of packing
};
struct Position {
    Word slot,ordinal;
    std::array<Word,17> matrix;
};
struct Packet {
    Word magic,version,bytes,scope;
    Frame definitions;
    Word count,wrappers;
    std::array<Position,Limit> positions;
    Tick checksum;
};
static_assert(sizeof(Input)==80 && sizeof(Request)==88 && sizeof(Position)==76);
static_assert(std::is_trivially_copyable_v<Packet> && std::is_standard_layout_v<Packet>);
static_assert(offsetof(Packet,positions)==24912 && sizeof(Packet)==44376);
inline Tick seal(const Packet& p) {
    return sfc_source_view::hash(&p,offsetof(Packet,checksum));
}
inline bool equal_location(const Position& a,const Position& b) {
    // Treat +0 and -0 as the same coordinate. Do not invent a tolerance.
    for (unsigned i:{3u,7u,11u})
        if (a.matrix[i]!=b.matrix[i] && ((a.matrix[i]|b.matrix[i])&0x7fffffffu)) return false;
    return true;
}
class Reader {
    sfc_passive::Reader base;
    Packet held{};
    bool ready=false;
    Status skip(const Key& key,Status reason) {
        const auto state=base.read(key,nullptr,0,[](Word){return 0u;});
        return state==Status::Stale?state:reason;
    }
public:
    const Packet* current() const {return ready?&held:nullptr;}
    Status read(const Request& request,const void* data,std::size_t bytes,const Catalog& catalog) {
        ready=false;
        const auto& k=request.key;
        if (!bytes) return skip(k,Status::Missing);
        if (!data || bytes!=sizeof(Packet)) return skip(k,Status::Partial);
        std::memcpy(&held,data,bytes);
        const auto& p=held;
        if (p.magic!=Magic || p.version!=Version || p.bytes!=sizeof(Packet) || p.scope!=PrimarySubset)
            return skip(k,Status::VersionMismatch);
        if (p.checksum!=seal(p)) return skip(k,Status::Checksum);
        const auto& f=p.definitions;
        const auto state=base.read(k,&f,sizeof(f),[&catalog](Word s) {
            return s && s<=catalog.size() && catalog[s-1]?s:0u;
        });
        if (state!=Status::Visible && state!=Status::EmptyView) return state;
        if (f.origin!=Synthetic || f.missing!=AllMissing) return Status::Uncertain;
        if (p.count>Limit || request.count>Limit) return Status::CapacityExceeded;
        if (p.count!=request.count || p.wrappers!=request.wrappers || !p.count ||
            p.count>p.wrappers || !f.count || f.count>p.count) return Status::Incomplete;
        for (Word i=0;i<f.count;++i) {
            const auto& o=f.owners[i];
            if (o.kind!=Intact || o.generation!=1 || o.asset!=o.revision ||
                catalog[o.asset-1]!=o.id) return Status::Asset;
        }
        Word next=0,previous=0;
        std::array<Input,Limit> ordered{};
        for (Word i=0;i<p.count;++i) {
            const auto& row=p.positions[i];
            if (row.slot>=f.count || row.slot>next || !row.ordinal || row.ordinal>p.wrappers)
                return Status::Malformed;
            if (row.ordinal<=previous) return Status::Duplicate;
            previous=row.ordinal;
            Owner o=f.owners[row.slot];
            if (row.slot==next) {
                if (o.matrix!=row.matrix) return Status::Identity;
                ++next;
            }
            o.matrix=row.matrix;
            if ((o.matrix[16]&~256u) || !valid_owner(o)) return Status::InvalidOwner;
            for (Word j=0;j<i;++j)
                if (row.slot==p.positions[j].slot && equal_location(row,p.positions[j]))
                    return Status::Duplicate;
            ordered[i]={o.id,o.revision,row.ordinal,row.matrix};
        }
        if (next!=f.count) return Status::Incomplete;
        if (sfc_source_view::hash(ordered.data(),p.count*sizeof(Input))!=request.orderedHash)
            return Status::Identity;
        for (Word i=p.count;i<Limit;++i) {
            const auto& r=p.positions[i];
            if (r.slot || r.ordinal || r.matrix!=std::array<Word,17>{}) return Status::Malformed;
        }
        ready=true;
        return Status::Visible;
    }
};
}

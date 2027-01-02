#pragma once
// Read-only attachment for an explicitly bound observation. A rejected or
// missing observation never exposes a previous camera, even on an empty view.
#include "passive_scene.h"
#include <algorithm>

namespace sfc_passive {
enum class Status { Visible,EmptyView,Missing,Partial,VersionMismatch,Identity,Stale,
    Checksum,Incomplete,Uncertain,CapacityExceeded,Duplicate,Asset,CameraInvalid,
    InvalidOwner,Late,Malformed };
inline const char* label(Status value) {
    constexpr const char* names[]{"visible","empty","missing","partial","version",
        "identity","stale","checksum","incomplete","uncertain","capacity","duplicate",
        "asset","camera","owner","late","malformed"};
    return names[static_cast<unsigned>(value)];
}
inline bool nonsingular(std::array<double,16> m,bool affine) {
    if (affine && (m[12]!=0 || m[13]!=0 || m[14]!=0 || m[15]!=1)) return false;
    for (unsigned j=0;j<4;++j) {
        unsigned p=j;
        for (unsigned i=j+1;i<4;++i)
            if (std::abs(m[4*i+j])>std::abs(m[4*p+j])) p=i;
        if (std::abs(m[4*p+j])<1e-12) return false;
        if (p!=j) for (unsigned k=j;k<4;++k) std::swap(m[4*j+k],m[4*p+k]);
        for (unsigned i=j+1;i<4;++i) {
            const double factor=m[4*i+j]/m[4*j+j];
            for (unsigned k=j+1;k<4;++k) m[4*i+k]-=factor*m[4*j+k];
        }
    }
    return true;
}
inline bool decode_camera(const Frame& f,sfc_source_view::Pose& pose) {
    // Reuse the pinned native word decoder. The scratch space contains no
    // owner and is never offered, published, or counted as a ship.
    sfc_source_view::Row words{};
    std::memcpy(words.data()+49,f.camera.data(),sizeof(f.camera));
    if (!sfc_source_view::camera(words,pose) || !nonsingular(pose.view,true) ||
        !nonsingular(pose.projection,false)) return false;
    const auto& v=pose.viewport;
    return f.width<=4096 && f.height<=4096 &&
           v[0]+v[2]<=f.width && v[1]+v[3]<=f.height;
}
inline bool valid_owner(const Owner& o) {
    if (!o.id || !o.generation || !o.asset || o.asset>scene_capacity::Assets ||
        !o.revision || (o.kind!=Intact && o.kind!=Fragment) || o.reserved || o.damage>3) return false;
    sfc_source_view::Row words{};
    std::memcpy(words.data()+8,o.matrix.data(),sizeof(o.matrix));
    std::array<double,16> matrix{};
    return sfc_source_view::matrix(words,8,matrix) && nonsingular(matrix,true);
}

class Reader {
    Frame held{};
    bool ready=false;
    Key last{};
public:
    const Frame* current() const { return ready?&held:nullptr; }
    template<class Catalog>
    Status read(const Key& expected,const void* data,std::size_t size,const Catalog& revision) {
        ready=false;
        // The supervisor consumes a request once even when it arrived late
        // or its asset was missing. A new packet cannot retry that deadline.
        const auto& e=expected;
        if (last.sequence && (e.session!=last.session || e.pid!=last.pid ||
            e.frequency!=last.frequency || e.mission<last.mission || e.device<last.device ||
            e.sequence<=last.sequence || e.start<=last.start ||
            (e.mission==last.mission && (e.frame<=last.frame ||
             (last.firstOffer && e.firstOffer!=last.firstOffer))))) return Status::Stale;
        last=expected;
        if (!size) return Status::Missing;
        if (!data || size!=sizeof(Frame)) return Status::Partial;
        std::memcpy(&held,data,sizeof(held));
        const auto& f=held;
        if (f.magic!=Magic || f.version!=Version || f.bytes!=sizeof(Frame) ||
            f.capabilities!=CameraAndVisibleSet) return Status::VersionMismatch;
        if (f.checksum!=checksum(f)) return Status::Checksum;
        const auto& k=f.key;
        if (!k.pid || !k.mission || !k.device || !k.frame || !k.sequence ||
            k.session==std::array<Word,4>{} || std::memcmp(&k,&expected,sizeof(k)) ||
            (f.faults&MixedFrame)) return Status::Identity;
        if (f.reserved || f.origin<Measured || f.origin>Synthetic ||
            (f.flags & ~Word(Sealed|CameraInstalled|VisibilityComplete|Paused)) ||
            (f.missing & ~AllMissing) || (f.missing & AlwaysMissing)!=AlwaysMissing ||
            ((f.missing&PauseState) && (f.flags&Paused)) ||
            ((f.missing&SimulationTime) && f.simulation) ||
            !deadline(k) || f.deadline!=deadline(k) || f.closed<k.offered) return Status::Malformed;
        if (f.closed>f.deadline) return Status::Late;
        if (!(f.flags&Sealed)) return Status::Incomplete;
        if ((f.faults&Overflow) || f.count>Capacity) return Status::CapacityExceeded;
        if (f.faults&DuplicateOwner) return Status::Duplicate;
        sfc_source_view::Pose pose{};
        if (!(f.flags&CameraInstalled) || (f.faults&UnstableCamera) ||
            !decode_camera(f,pose)) return Status::CameraInvalid;
        if (f.faults || !(f.flags&VisibilityComplete)) return Status::Uncertain;
        for (Word i=0;i<f.count;++i) {
            const auto& o=f.owners[i];
            if (!valid_owner(o) || ((f.missing&Damage) && o.damage)) return Status::InvalidOwner;
            for (Word j=0;j<i;++j) if (o.id==f.owners[j].id) return Status::Duplicate;
            if (revision(o.asset)!=o.revision) return Status::Asset;
        }
        // No concealed owner or previous packet tail in the unused slots.
        const auto* bytes=reinterpret_cast<const unsigned char*>(f.owners.data()+f.count);
        const std::size_t unused=(Capacity-f.count)*sizeof(Owner);
        for (std::size_t i=0;i<unused;++i) if (bytes[i]) return Status::Malformed;
        ready=true;
        return f.count?Status::Visible:Status::EmptyView;
    }
};
}

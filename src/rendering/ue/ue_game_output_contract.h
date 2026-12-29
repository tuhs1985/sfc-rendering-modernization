#pragma once
// UE front-end admission into the versioned native game-pool protocol.
// Expected source/activation data is obtained independently of the incoming GPU packet.
#include "ue_export_channel.h"
#include "ue_source_identity.h"
#include "../../transport/source_scene_view.h"
#include "../../../tools/d3d9_proof/game_output_wire.h"
#include "../../../tools/d3d9_proof/output_target.h"
#include "../../../tools/native_insertion/cohort_contract.h"
namespace sfc_ue_game {
// One-player replacement reuses the existing native gate, never replay or
// additive/all-owner authorization. The receiver independently checks this.
inline bool replacement_allowed(bool gate,bool additive,bool allShips,bool replay){
    return gate&&!additive&&!allShips&&!replay;
}
inline bool cohort_replacement_allowed(bool gate,bool additive,bool cohort,bool replay){
    return gate&&!additive&&cohort&&!replay;
}
struct Activation {
    std::array<DWORD,4> session{};
    uint32_t game{},owner{},revision{},model{},source{};
    std::array<uint8_t,32> asset{};
    uint64_t generation{};
};
inline bool same_native_target(const output_target::Notice& a,const output_target::Notice& b){
    return a.pid==b.pid&&!std::memcmp(a.session,b.session,16)&&a.width==b.width&&a.height==b.height&&
        a.device==b.device&&a.generation==b.generation;
}
inline std::array<uint64_t,2> session64(const std::array<DWORD,4>& words){
    return {uint64_t(words[0])|(uint64_t(words[1])<<32),uint64_t(words[2])|(uint64_t(words[3])<<32)};
}
inline bool qualifies(const sfc_ue_export::Packet& p,const Activation& a,const sfc_source_view::Frame& f,
                      const output_target::Notice& target,bool replay=false,bool cohort=false){
    const auto& i=p.identity;
    if(bool(p.flags&sfc_ue_export::Cohort)!=cohort||
       (cohort?!sfc_ue_export::membership_valid(p.members,f.count):sfc_ue_export::any_members(p.members)))return false;
    if(!a.game||!a.owner||!a.revision||!a.model||!a.source||!a.generation||i.session!=session64(a.session)||i.asset!=a.asset||
       i.owner_epoch!=a.owner||i.revision!=a.revision||i.activation!=a.generation||
       ((p.flags&sfc_ue_output::Replay)&&!replay)||(!(p.flags&sfc_ue_output::Replay)&&
       (p.flags&(sfc_ue_output::SourceFrame|sfc_ue_output::SourceSequence))!=(sfc_ue_output::SourceFrame|sfc_ue_output::SourceSequence))||
       !output_target::valid(target,a.session.data(),a.game)||i.device!=target.device||i.target!=target.generation||
       !p.resource_epoch||p.target_width!=target.width||p.target_height!=target.height||
       !sfc_source_view::valid(f)||f.checksum!=sfc_source_view::hash(&f,offsetof(sfc_source_view::Frame,checksum))||
       i.frame!=f.frame||i.sequence!=f.sequence||f.anchor!=a.owner||f.revision!=a.revision)return false;
    const auto* row=sfc_source_view::find(f,a.owner,a.revision,a.model,a.source);if(!row)return false;
    sfc_source_view::Pose pose;if(!sfc_source_view::pose(*row,pose))return false;
    return i.camera_pose==camera_hash(*row)&&i.cohort==f.checksum&&i.cohort&&
        p.viewport_x==pose.viewport[0]&&p.viewport_y==pose.viewport[1]&&p.width==pose.viewport[2]&&p.height==pose.viewport[3]&&
        p.p22==pose.projection[10]&&p.p23==pose.projection[11];
}
// Callbacks supply guarded native catalogue/owner samples; no incoming member
// record is its own expected identity. An omitted anchor may still schedule.
template<class AssetRead,class OwnerRead>
bool qualifies_cohort(const sfc_ue_export::Packet& p,const Activation& a,const sfc_source_view::Frame& f,
                       const output_target::Notice& target,AssetRead read_asset,OwnerRead read_owner,
                       native_cohort::Manifest& out,bool replay=false){
    if(!qualifies(p,a,f,target,replay,true))return false;
    if(!sfc_ue_export::valid_shift(p))return false;
    native_cohort::Manifest candidate{};
    candidate.comparisonViewX=p.comparisonViewX;
    std::memcpy(candidate.session,a.session.data(),16);
    candidate.frame=f.frame;candidate.anchor=f.anchor;candidate.revision=f.revision;
    candidate.sequence=f.sequence;candidate.hash=f.checksum;candidate.output=p.identity.output;
    for(uint32_t index=0;index<f.count;++index){
        if(!sfc_ue_export::member(p.members,index))continue;
        const auto& row=f.rows[index];sfc_source_view::Pose pose;
        if(row[45]>=sfc_source_view::Owners||!sfc_source_view::pose(row,pose))return false;
        sfc_source_view::Row latest{};
        if(!read_owner(row[45],latest)||latest[45]!=row[45]||latest[1]!=row[1]||latest[4]!=1)return false;
        multi_scene::Asset asset{};
        if(!row[7]||row[7]>multi_scene::Assets||!read_asset(row[7],asset)||
           asset.id!=row[7]||asset.owner!=row[1]||asset.revision!=row[7]||asset.model!=row[5]||asset.source!=row[6])return false;
        auto& member=candidate.members[candidate.count++];
        member.owner=row[1];member.revision=row[7];member.model=row[5];member.source=row[6];member.asset=asset.id;
        std::memcpy(member.content,asset.content,32);
    }
    candidate.checksum=native_cohort::checksum(candidate);
    if(!native_cohort::valid(candidate,a.session.data()))return false;
    out=candidate;return true;
}
inline output_wire::Packet packet(const sfc_ue_export::Packet& p){
    output_wire::Packet result{};result.magic_value=output_wire::magic;result.version_value=(p.flags&sfc_ue_export::Comparison)?output_wire::ComparisonVersion:output_wire::version;result.bytes=sizeof(result);
    result.producer_pid=p.producer;result.session=sfc_ue_output::hash(p.identity.session.data(),sizeof(p.identity.session));
    result.resource_epoch=p.identity.target;result.sequence=p.identity.output;result.source_frame=p.identity.frame;
    result.owner=uint32_t(p.identity.owner_epoch);result.revision=uint32_t(p.identity.revision);
    result.width=p.target_width;result.height=p.target_height;result.luid_low=uint32_t(p.adapter_luid);result.luid_high=int32_t(p.adapter_luid>>32);
    result.source_state_hash=p.identity.cohort;result.scene_hash=sfc_ue_output::hash(p.identity.asset.data(),p.identity.asset.size());
    result.published_qpc=sfc_ue_export::now();result.checksum=output_wire::checksum(result);
    // Legacy resource handles stay empty until GameOutputWriter supplies its
    // actual legacy-compatible handles. Never truncate UE NT export handles.
    return result;
}
inline game_output::Metadata metadata(const sfc_ue_export::Packet& p){
    game_output::Metadata result{};result.source_sequence=p.identity.sequence;
    std::memcpy(result.source_session,p.identity.session.data(),16);result.checksum=game_output::checksum(result);return result;
}
}

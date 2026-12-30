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
struct QualificationFailure {
    const char* reason="";
    uint32_t owner=0,slot=0,observed=0;
};
inline bool qualifies(const sfc_ue_export::Packet& p,const Activation& a,const sfc_source_view::Frame& f,
                      const output_target::Notice& target,bool replay=false,bool cohort=false,QualificationFailure* failure=nullptr,uint32_t* anchorSlot=nullptr){
    if(failure)*failure={};
    auto reject=[&](const char* reason){if(failure)*failure={reason,a.owner};return false;};
    const auto& i=p.identity;
    if(bool(p.flags&sfc_ue_export::Cohort)!=cohort||
       (cohort?!sfc_ue_export::membership_valid(p.members,f.count):sfc_ue_export::any_members(p.members)))return reject("membership");
    if(!a.game||!a.owner||!a.revision||!a.model||!a.source||!a.generation)return reject("activation");
    if(i.session!=session64(a.session)||i.asset!=a.asset)return reject("anchor_identity");
    if(i.owner_epoch!=a.owner||i.revision!=a.revision||i.activation!=a.generation)return reject("anchor_epoch");
    if(((p.flags&sfc_ue_output::Replay)&&!replay)||(!(p.flags&sfc_ue_output::Replay)&&
       (p.flags&(sfc_ue_output::SourceFrame|sfc_ue_output::SourceSequence))!=(sfc_ue_output::SourceFrame|sfc_ue_output::SourceSequence)))return reject("source_flags");
    if(!output_target::valid(target,a.session.data(),a.game)||i.device!=target.device||i.target!=target.generation)return reject("target");
    if(!p.resource_epoch||p.target_width!=target.width||p.target_height!=target.height)return reject("target_extent");
    // valid() checks the entire immutable frame checksum, including omitted rows.
    if(!sfc_source_view::valid(f))return reject("frame_checksum");
    if(i.frame!=f.frame||i.sequence!=f.sequence||f.anchor!=a.owner||f.revision!=a.revision)return reject("frame_identity");
    const auto* row=sfc_source_view::find(f,a.owner,a.revision,a.model,a.source);if(!row)return reject("anchor_row");
    if((*row)[45]>=sfc_source_view::Owners)return reject("anchor_slot");
    sfc_source_view::Pose pose;if(!sfc_source_view::pose(*row,pose))return reject("anchor_pose");
    if(i.camera_pose!=camera_hash(*row)||i.cohort!=f.checksum||!i.cohort)return reject("camera_or_cohort");
    if(p.viewport_x!=pose.viewport[0]||p.viewport_y!=pose.viewport[1]||p.width!=pose.viewport[2]||p.height!=pose.viewport[3])
        return reject("viewport");
    if(p.p22!=pose.projection[10]||p.p23!=pose.projection[11])return reject("projection");
    if(anchorSlot)*anchorSlot=(*row)[45];
    return true;
}
// Callbacks supply guarded native catalogue/owner samples; no incoming member
// record is its own expected identity. An omitted anchor may still schedule.
template<class AssetRead,class OwnerRead>
bool qualifies_cohort(const sfc_ue_export::Packet& p,const Activation& a,const sfc_source_view::Frame& f,
                       const output_target::Notice& target,AssetRead read_asset,OwnerRead read_owner,
                       native_cohort::Manifest& out,bool replay=false,QualificationFailure* failure=nullptr,uint32_t* anchorSlot=nullptr){
    uint32_t slot=0;
    if(!qualifies(p,a,f,target,replay,true,failure,&slot))return false;
    if(!sfc_ue_export::valid_shift(p)){if(failure)*failure={"comparison_shift"};return false;}
    native_cohort::Manifest candidate{};
    candidate.comparisonViewX=p.comparisonViewX;
    std::memcpy(candidate.session,a.session.data(),16);
    candidate.frame=f.frame;candidate.anchor=f.anchor;candidate.revision=f.revision;
    candidate.sequence=f.sequence;candidate.hash=f.checksum;candidate.output=p.identity.output;
    for(uint32_t index=0;index<f.count;++index){
        if(!sfc_ue_export::member(p.members,index))continue;
        const auto& row=f.rows[index];sfc_source_view::Pose pose;
        auto reject=[&](const char* reason,uint32_t observed=0){
            if(failure)*failure={reason,row[1],row[45],observed};
            return false;
        };
        if(row[45]>=sfc_source_view::Owners)return reject("member_slot");
        if(!sfc_source_view::pose(row,pose))return reject("member_pose");
        sfc_source_view::Row latest{};
        if(!read_owner(row[45],latest))return reject("owner_read");
        if(latest[45]!=row[45])return reject("owner_slot",latest[1]);
        if(latest[1]!=row[1])return reject("owner_epoch",latest[1]);
        if(latest[4]!=1)return reject("owner_inactive",latest[1]);
        multi_scene::Asset asset{};
        if(!row[7]||row[7]>multi_scene::Assets)return reject("member_revision");
        if(!read_asset(row[7],asset))return reject("asset_read");
        if(asset.id!=row[7]||asset.owner!=row[1]||asset.revision!=row[7]||asset.model!=row[5]||asset.source!=row[6])
            return reject("asset_identity",asset.owner);
        auto& member=candidate.members[candidate.count++];
        member.owner=row[1];member.revision=row[7];member.model=row[5];member.source=row[6];member.asset=asset.id;
        std::memcpy(member.content,asset.content,32);
    }
    candidate.checksum=native_cohort::checksum(candidate);
    if(!native_cohort::valid(candidate,a.session.data())){if(failure)*failure={"manifest"};return false;}
    out=candidate;if(anchorSlot)*anchorSlot=slot;return true;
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

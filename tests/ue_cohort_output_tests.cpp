#include "../src/rendering/ue/ue_game_output_contract.h"
#include "../tools/native_insertion/cohort_contract.h"
#include <cstdio>
void need(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
int main(){try{
    using namespace sfc_ue_game;
    Activation a{};a.session={1,2,3,4};a.game=17;a.owner=3;a.revision=5;a.model=53;a.source=59;a.asset[0]=7;a.generation=activation_tag(3,5);
    sfc_source_view::Frame f{};f.frame=47;f.sequence=41;f.offered=43;f.anchor=3;f.revision=5;f.count=3;
    std::array<sfc_source_view::Row,3> state{};
    std::array<multi_scene::Asset,3> assets{};
    for(unsigned n=0;n<3;++n){
        auto& r=f.rows[n];r[1]=3+n;r[2]=47;r[4]=1;r[5]=53;r[6]=59;r[7]=5+n;r[45]=n;r[48]=1;r[94]=41;
        for(unsigned o:{8u,49u}){r[o]=r[o+5]=r[o+10]=r[o+15]=0x3f800000;r[o+16]=0x100;}
        float projection[16]{2,0,0,0,0,3,0,0,0,0,-1,-2,0,0,-1,0};std::memcpy(r.data()+66,projection,64);
        const float viewport[6]{200,30,1720,1020,860,510};std::memcpy(r.data()+83,viewport,24);state[n]=r;
        auto& x=assets[n];x.id=x.path_id=x.revision=5+n;x.owner=3+n;x.model=53;x.source=59;x.content[0]=7;x.geometry_bytes=16;x.replay_hash=x.textures_hash=1;x.checksum=multi_scene::checksum(x);
    }
    f.checksum=sfc_source_view::hash(&f,offsetof(sfc_source_view::Frame,checksum));
    output_target::Notice t{};t.pid=17;std::memcpy(t.session,a.session.data(),16);t.width=1920;t.height=1080;t.device=t.generation=1;t.observed=43;output_target::seal(t);
    sfc_ue_export::Packet p{};p.flags=sfc_ue_output::SourceFrame|sfc_ue_output::SourceSequence|sfc_ue_export::Cohort;
    p.width=1720;p.height=1020;p.target_width=1920;p.target_height=1080;p.viewport_x=200;p.viewport_y=30;
    p.identity.session=session64(a.session);p.identity.asset=a.asset;p.identity.owner_epoch=3;p.identity.revision=5;
    p.identity.frame=47;p.identity.sequence=41;p.identity.camera_pose=camera_hash(f.rows[0]);p.identity.cohort=f.checksum;
    p.identity.activation=a.generation;p.identity.device=p.identity.target=p.identity.output=p.resource_epoch=1;p.p22=-1;p.p23=-2;
    sfc_ue_export::include(p.members,1); // Anchor need not be drawn; it schedules the source cohort.
    native_cohort::Manifest out{};
    auto asset=[&](unsigned revision,multi_scene::Asset& value){if(revision<5||revision>6)return false;value=assets[revision-5];return multi_scene::valid(value);};
    auto owner=[&](unsigned index,sfc_source_view::Row& value){if(index>=3)return false;value=state[index];return true;};
    QualificationFailure failure{};
    auto admitted=[&](const sfc_ue_export::Packet& packet){return qualifies_cohort(packet,a,f,t,asset,owner,out,false,&failure);};
    auto missing=[](unsigned,sfc_source_view::Row&){return false;};
    need(!qualifies_cohort(p,a,f,t,asset,missing,out,false,&failure)&&
        !std::strcmp(failure.reason,"owner_read")&&failure.owner==4&&failure.slot==1,"Missing owner not attributed");
    need(admitted(p)&&out.count==1&&out.members[0].owner==4&&out.anchor==3,"Sparse subset with omitted anchor rejected");
    need(!*failure.reason&&!failure.owner,"stale rejection on successful admission");
    uint32_t slot=999;
    need(qualifies_cohort(p,a,f,t,asset,owner,out,false,&failure,&slot)&&slot==f.rows[0][45],
         "Validated anchor slot lost with sparse mask");
    auto corrupted=f;corrupted.rows[2][45]^=1;slot=999;
    need(!qualifies_cohort(p,a,corrupted,t,asset,owner,out,false,&failure,&slot)&&
         !std::strcmp(failure.reason,"frame_checksum")&&slot==999,"Corrupt frozen row admitted");
    need(!qualifies_cohort(p,a,f,t,asset,missing,out,false,&failure,&slot)&&slot==999,
         "Failed member leaked an anchor slot");
    need(native_cohort::valid(out,a.session.data()),"Derived native proof invalid");
    auto shifted=p;shifted.flags|=sfc_ue_export::Comparison;
    need(!admitted(shifted),"Comparison without shift accepted");
    shifted.comparisonViewX=-2.5f;
    need(admitted(shifted)&&out.comparisonViewX==-2.5,"Lost comparison camera offset");
    out.comparisonViewX=-5;
    need(!native_cohort::valid(out,a.session.data()),"Tampered offset accepted");
    shifted.flags=p.flags;
    need(!admitted(shifted)&&admitted(p)&&out.comparisonViewX==0,"Comparison shift leaked into replacement");
    need(!qualifies(p,a,f,t),"Cohort packet broadened player-only admission");
    auto bad=p;sfc_ue_export::include(bad.members,2);need(!admitted(bad),"Missing member asset silently accepted");
    bad=p;sfc_ue_export::include(bad.members,3);need(!admitted(bad),"Out-of-frame member accepted");
    bad=p;++bad.identity.frame;need(!admitted(bad),"Stale source frame accepted");
    bad=p;++bad.identity.sequence;need(!admitted(bad),"Stale sequence accepted");
    bad=p;bad.identity.asset[0]++;need(!admitted(bad),"Wrong anchor asset accepted");
    state[1][4]=2;need(!admitted(p)&&!std::strcmp(failure.reason,"owner_inactive"),"Retired member accepted");state[1]=f.rows[1];
    state[1][1]=99;need(!admitted(p)&&!std::strcmp(failure.reason,"owner_epoch")&&failure.observed==99,"Recycled member slot accepted");state[1]=f.rows[1];
    // A newer observation must not invalidate an already frozen source frame.
    // Only that exact native ticket may consume its proof; a new revision cannot.
    state[1][7]+=10;state[1][5]+=10;state[1][6]+=10;
    need(admitted(p),"Newer owner observation invalidated frozen frame");
    native_gate::Ticket ticket{};ticket.frame=f.frame;ticket.sequence=f.sequence;ticket.hash=f.checksum;
    ticket.owner=f.rows[1][1];ticket.revision=f.rows[1][7];ticket.model=f.rows[1][5];ticket.source=f.rows[1][6];
    need(native_cohort::contains(out,ticket),"Exact frozen member ticket rejected");
    auto changed=ticket;++changed.revision;need(!native_cohort::contains(out,changed),"Old proof authorized a new revision");
    changed=ticket;++changed.model;need(!native_cohort::contains(out,changed),"Old proof authorized a new model");
    changed=ticket;++changed.source;need(!native_cohort::contains(out,changed),"Old proof authorized a new source");
    changed=ticket;++changed.frame;need(!native_cohort::contains(out,changed),"Old proof authorized a new native frame");
    state[1]=f.rows[1];
    assets[1].owner++;assets[1].checksum=multi_scene::checksum(assets[1]);
    need(!admitted(p),"Foreign asset binding accepted");assets[1].owner--;assets[1].checksum=multi_scene::checksum(assets[1]);
    assets[1].content[0]++;need(!admitted(p),"Corrupted asset content accepted");assets[1].content[0]--;
    bad=p;sfc_ue_export::include(bad.members,0);need(admitted(bad)&&out.count==2&&out.members[0].owner==3&&out.members[1].owner==4,"Shared content merged independent identities");
    std::puts("PASS independently derived native cohort subsets, identity, readiness omission, retired/recycled owners and mode isolation");return 0;
}catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 1;}}

#include "../src/rendering/ue/ue_export_channel.h"
#include <cstdio>
void need(bool value,const char* why){if(!value)throw std::runtime_error(why);}
int main(){try{
    using namespace sfc_ue_export;
    need(Version==4,"Private metric-depth endpoint version not advanced");
    Membership bits{};
    need(include(bits,0)&&include(bits,2),"Sparse membership selection");
    need(!include(bits,2)&&!include(bits,sfc_source_view::Owners),"Duplicate/out-of-bound selection");
    need(member(bits,0)&&!member(bits,1)&&member(bits,2),"Membership indexing");
    need(membership_valid(bits,3)&&!membership_valid(bits,2),"Source-frame count did not bound selection");
    need(!membership_valid(Membership{},3),"Empty cohort accepted");
    Membership high{};need(include(high,sfc_source_view::Owners-1)&&membership_valid(high,sfc_source_view::Owners),"Declared last row unsupported");
    Packet p{};p.flags=sfc_ue_output::SourceFrame|sfc_ue_output::SourceSequence;
    p.producer=17;p.consumer=19;p.width=p.height=p.target_width=p.target_height=64;p.adapter_luid=23;
    p.identity.session={29,31};p.identity.asset[0]=7;p.identity.owner_epoch=p.identity.revision=p.identity.frame=p.identity.sequence=1;
    p.identity.camera_pose=p.identity.cohort=p.identity.activation=p.identity.device=p.identity.target=p.identity.output=1;
    p.resource_epoch=p.slot_epoch=p.ready_fence=p.ack_fence=p.ready_value=p.ack_value=1;
    p.images[0]=1;p.images[1]=2;p.p22=-1;p.p23=-2;seal(p);
    auto good=[&](const Packet& value){return valid(value,value.identity,17,19,23);};
    need(good(p),"Player-only zero membership changed");
    p.members=bits;seal(p);need(!good(p),"Player-only packet broadened through membership");
    p.flags|=Cohort;p.images[2]=3;seal(p);need(good(p),"Qualified cohort packet rejected");
    auto bad=p;bad.members={};seal(bad);need(!good(bad),"Empty cohort packet accepted");
    bad=p;++bad.identity.frame;seal(bad);need(!valid(bad,p.identity,17,19,23),"Stale frame accepted");
    bad=p;++bad.identity.sequence;seal(bad);need(!valid(bad,p.identity,17,19,23),"Stale source sequence accepted");
    bad=p;bad.images[2]=0;seal(bad);need(!good(bad),"Cohort without owner-index image accepted");
    bad=p;bad.version=3;seal(bad);need(!good(bad),"Old native-unit depth endpoint accepted");
    bad=p;bad.version=2;seal(bad);need(!good(bad),"Old coupled-epoch endpoint accepted");
    bad=p;bad.version=1;seal(bad);need(!good(bad),"Mixed version accepted");
    bad=p;bad.members[0]^=2;need(!good(bad),"Membership not covered by packet seal");
    std::printf("PASS private cohort membership, source bounds, mode/version separation and sealed subset; packet=%zu state=%zu\n",sizeof(Packet),sizeof(State));
    return 0;
}catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 1;}}

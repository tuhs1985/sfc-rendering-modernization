// Exercise the actual live producer, not synthetic rows with prefilled slot IDs.
#include "../tools/m1_component/m1_live_scene.h"
#include "../src/rendering/ue/ue_game_output_contract.h"
#define main legacy_mesh_tests_main
#define packet legacy_mesh_fixture_packet
#include "m1_mesh_export_tests.cpp"
#undef packet
#undef main
static LiveScene scene;


int main(){
    auto* directStorage=static_cast<live_owner::Store*>(VirtualAlloc(nullptr,sizeof(live_owner::Store),MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));
    auto* cohortStorage=static_cast<multi_scene::Store*>(VirtualAlloc(nullptr,sizeof(multi_scene::Store),MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));
    check_mesh(directStorage&&cohortStorage,"zeroed mapped-store fixtures");
    auto& direct=*directStorage;auto& cohort=*cohortStorage;
    direct.header.magic=live_owner::Magic;direct.header.version=1;
    cohort.header.magic=multi_scene::Magic;cohort.header.version=multi_scene::Version;cohort.header.bytes=sizeof(cohort);
    Memory x;const DWORD session[]{1,2,3,4};
    scene.enabled=1;scene.persistent=true;scene.directSource.store=&direct;scene.cohort.store=&cohort;
    direct.header.bytes=sizeof(direct);direct.header.pid=GetCurrentProcessId();memcpy(direct.header.session,session,16);
    memcpy(cohort.header.session,session,16);cohort.header.pid=GetCurrentProcessId();
    x.word(0x2000,0x7985a4);x.word(0x2154,0x50000);x.word(0x8000,0x21);
    x.word(0x8014,1);x.word(0x8018,0);x.word(0x801c,2);x.word(0x8020,8);
    memcpy(x.data.data()+0x2014,"Assets/Models/test/test.mod",27);
    memcpy(x.data.data()+0x50000,"test_a\0\0test_ai",15);
    x.word(0x60000,0x795c54);x.word(0x6000c,0x70000);x.word(0x60020,0x71000);
    memcpy(x.data.data()+0x70008,"Assets/Models/test/test_a.bmp",29);
    memcpy(x.data.data()+0x71008,"Assets/Models/test/test_ai.bmp",30);
    x.word(0x7f60,0x72000);x.word(0x7f64,0x73000);x.word(0x72004,123);x.word(0x73004,456);
    x.word(x.id.manager+0x1ed0,1);
    const auto ident=sfc_scene::identity();
    memcpy(x.data.data()+x.id.manager+0x628,ident.data(),64);x.word(x.id.manager+0x628+64,0x100);
    sfc_scene::Matrix projection{};projection[0]=1;projection[5]=1920.f/1080;projection[10]=-1.0002f;projection[11]=-2.0002f;projection[14]=-1;
    memcpy(x.data.data()+x.id.manager+0x55c,projection.data(),64);
    const float viewport[]{0,0,1920,1080,960,540};memcpy(x.data.data()+x.id.manager+0x75c,viewport,24);
    auto read=[&](DWORD a,void* dst,DWORD n){
        if(a==0x8cc620&&n==4){DWORD registry=0x60000;memcpy(dst,&registry,4);return true;}
        if(a>=0xc6a004&&a<0xc74004&&n==4){const bool cosine=a>=0xc6c004;
            const auto index=(a-(cosine?0xc6c004:0xc6a004))/4;
            const float v=float(cosine?cos(double(index)*6.283185307179586/8192):sin(double(index)*6.283185307179586/8192));memcpy(dst,&v,4);return true;}
        return x.read(a,dst,n);
    };
    auto observe=[&](DWORD owner,DWORD ship,DWORD visual,DWORD frame){
        if(visual!=0x2000)memcpy(x.data.data()+visual,x.data.data()+0x2000,0x200);
        x.word(ship,0x796f0c);x.word(ship+0x88,visual);
        memcpy(x.data.data()+ship+0x980,ident.data(),64);x.word(ship+0x980+64,0x100);
        const float position[]{float(owner)*4,0,-10};memcpy(x.data.data()+ship+0x34,position,12);
        auto id=x.id;id.owner=owner;id.ship=ship;id.visual=visual;id.frame=frame;id.elapsed=frame*34;id.thread=GetCurrentThreadId();
        sfc_scene::Matrix world{};check_mesh(sfc_scene::pose(ship,world,read),"simulation pose fixture");
        memcpy(x.data.data()+id.manager+0x6f4,world.data(),64);x.word(id.manager+0x6f4+64,0x100);
        scene.observe(id,read,[]{return true;});
        check_mesh(scene.registry.contains(owner),"actual capture must admit each owner");
    };
    observe(1,0x1000,0x2000,1);observe(2,0x90000,0xa0000,2);
    check_mesh(scene.owner_count==2&&scene.capture_attempts==2,"two real captured instances");
    std::array<multi_scene::Asset,3> assets{};
    auto catalogue=[&](DWORD slot){
        const auto& o=scene.owners[slot];auto& a=assets[o.revision-1];a={};
        a.id=a.path_id=a.revision=o.revision;a.owner=o.identity.owner;a.model=o.identity.model;a.source=o.identity.source;
        a.content[0]=BYTE(o.revision);a.geometry_bytes=16;a.replay_hash=a.textures_hash=1;a.checksum=multi_scene::checksum(a);
    };
    catalogue(0);catalogue(1);
    auto asset=[&](uint32_t revision,multi_scene::Asset& a){if(!revision||revision>assets.size())return false;a=assets[revision-1];return multi_scene::valid(a);};
    bool mappedFragment=false;
    auto owner=[&](uint32_t slot,sfc_source_view::Row& row){
        if(mappedFragment&&slot==0)return sfc_source_view::owner_state(scene.view,kSceneBytes,slot,row)==sfc_source_view::Status::Ready;
        if(slot>=scene.owner_count)return false;memcpy(row.data(),scene.pending[slot].data(),sizeof(row));return true;
    };
    auto admit=[&](const multi_scene::Frame& native){
        sfc_source_view::Frame frame{};static_assert(sizeof(frame)==sizeof(native));memcpy(&frame,&native,sizeof(frame));
        const auto* anchor=&frame.rows[0];for(uint32_t i=0;i<frame.count;++i)if(frame.rows[i][1]==frame.anchor)anchor=&frame.rows[i];
        sfc_ue_game::Activation a{};memcpy(a.session.data(),session,16);a.game=GetCurrentProcessId();a.owner=frame.anchor;a.revision=frame.revision;
        a.model=(*anchor)[5];a.source=(*anchor)[6];memcpy(a.asset.data(),assets[a.revision-1].content,32);a.generation=sfc_ue_game::activation_tag(a.owner,a.revision);
        output_target::Notice target{};target.pid=a.game;memcpy(target.session,session,16);target.width=1920;target.height=1080;target.device=target.generation=1;target.observed=1;output_target::seal(target);
        sfc_source_view::Pose pose{};check_mesh(sfc_source_view::pose(*anchor,pose),"published source pose");
        sfc_ue_export::Packet p{};p.flags=sfc_ue_output::SourceFrame|sfc_ue_output::SourceSequence|sfc_ue_export::Cohort;
        p.width=p.target_width=1920;p.height=p.target_height=1080;p.p22=pose.projection[10];p.p23=pose.projection[11];p.resource_epoch=1;
        p.identity.session=sfc_ue_game::session64(a.session);p.identity.asset=a.asset;p.identity.owner_epoch=a.owner;p.identity.revision=a.revision;
        p.identity.frame=frame.frame;p.identity.sequence=frame.sequence;p.identity.camera_pose=sfc_ue_game::camera_hash(*anchor);p.identity.cohort=frame.checksum;
        p.identity.activation=a.generation;p.identity.device=p.identity.target=p.identity.output=1;
        for(uint32_t i=0;i<frame.count;++i)sfc_ue_export::include(p.members,i);
        native_cohort::Manifest result{};return sfc_ue_game::qualifies_cohort(p,a,frame,target,asset,owner,result);
    };
    direct.header.selected=static_cast<LONG64>(live_owner::selection(2,2));scene.directSource.begin(3);
    scene.updatePersistent(x.id.manager,3,102,read);
    check_mesh(scene.cohort.pending.count==2,"actual full-rate cohort publication");
    const auto old=scene.cohort.pending;
    check_mesh(admit(old),"actual live producer cohort must pass existing receiver admission");
    check_mesh(old.rows[0][45]==0&&old.rows[1][45]==1,"source rows identify independent owner-table slots");
    // Let a BRK transfer and pose beat the next state-worker tick. Use
    // the actual guarded owner slot, never the producer's pending mailbox.
    auto breakup=old;
    auto& fragment=breakup.rows[0];
    fragment[1]=0x80000002u;
    breakup.checksum=sfc_source_view::hash(&breakup,offsetof(multi_scene::Frame,checksum));
    const auto original=assets[0];
    assets[0].owner=fragment[1];assets[0].checksum=multi_scene::checksum(assets[0]);
    scene.view=static_cast<BYTE*>(VirtualAlloc(nullptr,kSceneBytes,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));
    check_mesh(scene.view!=nullptr,"test owner mapping");
    mappedFragment=true;
    check_mesh(!admit(breakup),"empty owner state must fail closed");
    scene.offer(0,fragment);
    mappedFragment=false;check_mesh(admit(breakup),"fixture rejected independently of state slot");mappedFragment=true;
    check_mesh(admit(breakup),"new BRK owner missing before next worker tick");
    check_mesh(!admit(old),"retired owner cannot authorize its old frame");
    auto stale=fragment;stale[0]=scene.owners[0].sequence-1;stale[1]=1;
    AcquireSRWLockExclusive(&scene.mailbox);
    scene.publishOwnerLocked(0,stale);
    ReleaseSRWLockExclusive(&scene.mailbox);
    check_mesh(admit(breakup),"delayed worker overwrote first pose");
    auto retired=fragment;retired[4]=2;
    scene.offer(0,retired);
    check_mesh(!admit(breakup),"retired fragment authorized");
    fragment[1]++;scene.offer(0,fragment);
    check_mesh(!admit(breakup),"recycled fragment authorized");
    mappedFragment=false;assets[0]=original;
    VirtualFree(scene.view,0,MEM_RELEASE);scene.view=nullptr;
    uint64_t watermark=0;DWORD malformed=0;live_owner::Packet raw{};
    check_mesh(live_owner::take(direct.input,direct.header,raw,watermark,malformed)&&raw.row==old.rows[1]&&raw.row[45]==1,"nonzero anchor slot identical across direct and cohort seals");
    scene.retire(1,4,136);scene.directSource.begin(4);scene.updatePersistent(x.id.manager,4,136,read);
    check_mesh(scene.cohort.pending.count==1&&scene.cohort.pending.rows[0][45]==1&&admit(scene.cohort.pending),"compacted cohort index is not owner-table slot");
    // The producer reuses retired slots only after its table reaches capacity.
    scene.owner_count=kSceneOwners;
    observe(3,0xb0000,0xc0000,5);catalogue(0);
    direct.header.selected=static_cast<LONG64>(live_owner::selection(3,3));scene.directSource.begin(6);scene.updatePersistent(x.id.manager,6,204,read);
    check_mesh(scene.owners[0].identity.owner==3&&admit(scene.cohort.pending),"recycled slot carries its new owner epoch");
    check_mesh(!admit(old),"retired or recycled owner cannot admit old frame");
    VirtualFree(cohortStorage,0,MEM_RELEASE);VirtualFree(directStorage,0,MEM_RELEASE);
    std::cout<<"PASS actual live producer -> cohort receiver admission; nonzero anchors, compacted rows and recycled slots\n";
}

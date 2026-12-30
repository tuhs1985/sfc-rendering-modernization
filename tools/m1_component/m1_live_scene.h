#pragma once
#include "m1_live_bridge.h"
#include "m1_budget_mesh.h"
#include "../scene_bridge/asset_stream.h"
#include <memory>
#include "../scene_bridge/scene_capacity.h"
#include "m1_present_calibration.h"
#include "../d3d9_proof/live_owner_wire.h"
#include "../scene_bridge/persistent_scene.h"
#include "../d3d9_proof/multi_scene_wire.h"
#include "../d3d9_proof/pipeline_mode.h"
#include "../scene_bridge/break_piece.h"
#include "../scene_bridge/break_pose.h"
#include "../scene_bridge/break_registry.h"
#include "../scene_bridge/break_metadata.h"
#ifdef SFC_EFFECT_JOIN_PRODUCER
#include "../effect_probe/retained_frame_join.h"
#endif
#ifdef SFC_NATIVE_LIGHT_DISCOVERY
#include "native_light_observer.h"
#include "m1_light_transport.h"
#include "../scene_bridge/effect_lights.h"
#endif

namespace sfc_m1 {
constexpr DWORD kSceneBytes=16*1024*1024,kSceneOwners=scene_capacity::Owners,kSceneRevisions=scene_capacity::Assets;
constexpr DWORD kSceneAssetBytes=2*1024*1024,kSceneAssets=4,kSceneData=65536;
// Protocol4 state table: scene_capacity::StateOffset + owner*512.
// Asset descriptors:256 + slot*64; generation,ack,meshbytes,refsbytes,owner,revision.
struct SceneAsset {
    LiveMeshPacket mesh;
    std::unique_ptr<BudgetMeshPacket> budgetMesh;
    std::string encodedMesh,encodedRefs;
    DWORD streamSlot=0xffffffffu,streamOffset=0;
    template<class F>decltype(auto) visit(F f){if(budgetMesh)return f(*budgetMesh);return f(mesh);}
    LiveTextureReferences refs;
    DWORD revision=0;
    sfc_break::Metadata piece{};
    DWORD breakDamageFamily=UINT32_MAX;
    volatile LONG ready=0;
    // Capture scratch can be budget-sized while an indexed piece lives in mesh.
    // Select the published variant independently of scratch allocation.
    template<class F>decltype(auto) payload(F f){if(piece.owner)return f(mesh);return visit(f);}
    bool write(std::ostream& meshOut,std::ostream& refsOut){
        std::ostringstream texture;
        bool good=payload([&](auto& packet){return packet.write(meshOut)&&write_texture_references(texture,refs,packet,false);});
        auto text=texture.str();
        if(piece.owner){
            const auto close=text.find_last_of('}');
            if(close==std::string::npos)return false;
            text.resize(close);refsOut<<text<<",\"break_piece\":";
            good=piece.write(refsOut)&&good;
            if(breakDamageFamily<3&&mesh.header[MeshDamageVersion]==1)
                refsOut<<",\"break_damage\":{\"schema\":\"sfc.break.damage.v1\",\"owner_epoch\":"<<piece.owner
                       <<",\"family\":"<<breakDamageFamily<<",\"level\":2}";
            refsOut<<"}\n";
        }else refsOut<<text;
        return good&&meshOut.good()&&refsOut.good();
    }
};
struct SceneOwner {
    MeshIdentity identity{};
    std::array<DWORD,3> lod{};
    DWORD revision=0,last_ms=0,sequence=0;
    bool retired=false,failed=false,damageVerified=false;
    bool breakPiece=false;
    std::uint64_t breakEpoch=0;
};
struct LiveScene {
    std::array<SceneAsset,kSceneAssets> assets{};
    std::array<SceneOwner,kSceneOwners> owners{};
    std::array<std::array<DWORD,96>,kSceneOwners> pending{};
    // Only touched under mailbox. The worker still logs inline publications.
    std::array<DWORD,kSceneOwners> publishedSequence{};
    SRWLOCK mailbox=SRWLOCK_INIT;
    HANDLE mapping=nullptr,worker=nullptr,stop_event=nullptr;
    HANDLE fragmentReady=nullptr,fragmentPublished=nullptr;
    bool waitForWork(){
        if(!fragmentReady)return WaitForSingleObject(stop_event,10)==WAIT_TIMEOUT;
        HANDLE events[]={stop_event,fragmentReady};
        const auto state=WaitForMultipleObjects(2,events,FALSE,10);
        return state==WAIT_TIMEOUT||state==WAIT_OBJECT_0+1;
    }
    BYTE* view=nullptr;
    std::wstring output;
    DWORD owner_count=0,revisions=0,last_capture_frame=0xffffffffu;
    DWORD capture_attempts=0,capture_failures=0,owner_overflow=0,dropped=0,invalid=0;
    LONGLONG max_capture_ticks=0;LARGE_INTEGER frequency{};
    volatile LONG enabled=0;
    bool lightTuning=false,sourceTiming=false,lifecycleCapture=false,performance=false,damageEnabled=false,playSession=false;
    DWORD damageUnqualified=0,damageDisagreements=0;
    DWORD calibrationMisses=0;
    DWORD assetBudget=0,streamRejected=0;
    DWORD polygonBudget()const{return assetBudget&&assets[0].budgetMesh?assets[0].budgetMesh->kPolygons:8192;}
    // Default-off diagnostic journal, protected by the existing nonwaiting mailbox.
    // Independent of the latest-state table: a retirement cannot be coalesced away.
    std::array<std::array<DWORD,96>,256> lifecycle{};
    DWORD lifecycleRead=0,lifecycleWrite=0,lifecycleDropped=0;
    sfc_calibration::Mailbox* calibration=nullptr;
    live_owner::Source directSource;
    bool persistent=false,breakEnabled=false;
    sfc_scene::Registry registry;
    sfc_break::Registry breaks;
    DWORD breakBornCount=0,breakRetiredCount=0,breakRejected=0;
    multi_scene::Source cohort;
    DWORD persistentFrame=0,persistentPublications=0,persistentFailures=0;
    DWORD persistentFrames=0;LONGLONG persistentTicks=0,persistentMaxTicks=0;
#ifdef SFC_EFFECT_JOIN_PRODUCER
    uint64_t effectJoinSceneStart=0;
    DWORD effectJoinSceneFrame=0,effectJoinThread=0,effectJoinManager=0;
#endif
#ifdef SFC_NATIVE_LIGHT_DISCOVERY
    sfc_native_lights::Observer lights;
    sfc_light_transport::Raw* sharedLights=nullptr;
    sfc_effect_lights::Store* effectLights=nullptr;
    sfc_effect_lights::Frame effectScratchA{},effectScratchB{};
#endif
    bool start(const std::wstring& name,const std::wstring& directory) {
        performance=pipeline_mode::performance();
        playSession=pipeline_mode::play_session();
        wchar_t damageMode[2]{};damageEnabled=GetEnvironmentVariableW(L"SFC_DAMAGE_TEXTURES",damageMode,2)==1&&damageMode[0]==L'1';
        if(!LiveBridge::name_ok(name) || worker)return false;
        mapping=OpenFileMappingW(FILE_MAP_READ|FILE_MAP_WRITE,FALSE,name.c_str());
        if(!mapping)return false;
        view=static_cast<BYTE*>(MapViewOfFile(mapping,FILE_MAP_READ|FILE_MAP_WRITE,0,0,kSceneBytes));
        if(!view){close();return false;}
        const auto* h=reinterpret_cast<DWORD*>(view);
        if(h[0]!=kLiveMagic || h[1]!=scene_capacity::Version || h[2]!=kSceneBytes || h[3]!=0){close();return false;}
        asset_stream::Capability capability{};memcpy(&capability,view+asset_stream::Offset,sizeof(capability));
        if(capability.magic){
            if(!asset_stream::valid(capability)){close();return false;}
            assetBudget=capability.budget;
            try{for(auto& a:assets){a.budgetMesh=std::make_unique<BudgetMeshPacket>();a.budgetMesh->configure(assetBudget);}}
            catch(const std::exception&){close();return false;}
        }
        const auto hex=name.substr(name.size()-32);
        for(DWORD i=0;i<4;++i)if(h[4+i]!=std::stoul(hex.substr(i*8,8),nullptr,16)){close();return false;}
        output=directory;stop_event=CreateEventW(nullptr,TRUE,FALSE,nullptr);
        if(!stop_event){close();return false;}
        fragmentPublished=OpenEventW(EVENT_MODIFY_STATE,FALSE,(name+L"_BRK").c_str());
        if(fragmentPublished)fragmentReady=CreateEventW(nullptr,FALSE,FALSE,nullptr);
        wchar_t calibration_name[128]{};
        if(GetEnvironmentVariableW(L"SFC_REMIX_CALIBRATION_SCENE",calibration_name,128) && name==calibration_name){
            calibration=reinterpret_cast<sfc_calibration::Mailbox*>(view+sfc_calibration::Offset);
            calibration->snapshot={};std::memcpy(calibration->snapshot.session,h+4,16);
            InterlockedExchange(&calibration->active,1);
        }
        QueryPerformanceFrequency(&frequency);
        wchar_t sourceMode[2]{};
        sourceTiming=calibration&&GetEnvironmentVariableW(L"SFC_D3D9_SOURCE_TIMING",sourceMode,2)==1&&sourceMode[0]==L'1';
        wchar_t liveMode[2]{};
        if(GetEnvironmentVariableW(L"SFC_D3D9_LIVE_TIMING",liveMode,2)==1&&liveMode[0]==L'1'){
            if(!calibration||!sourceTiming||!directSource.attach(view,h+4)){close();return false;}
        }
        persistent=GetEnvironmentVariableW(L"SFC_PERSISTENT_SCENE",liveMode,2)==1&&liveMode[0]==L'1';
        breakEnabled=GetEnvironmentVariableW(L"SFC_BREAK_SCENE",liveMode,2)==1&&liveMode[0]==L'1';
        if(breakEnabled)for(DWORD n=0;n<sizeof(breaks);n+=4096){auto* page=reinterpret_cast<volatile BYTE*>(&breaks)+n;*page=*page;}
        if(persistent&&(!directSource.store||directSource.store->header.version!=2)){close();return false;}
        if(GetEnvironmentVariableW(L"SFC_D3D9_MULTISCENE",liveMode,2)==1&&liveMode[0]==L'1'){
            if(!persistent||!cohort.attach(view,h+4)){close();return false;}
            cohort.begin(); // prefault the fixed multi-owner publication before hooks
        }
        wchar_t tuningMode[4]{};
        lightTuning=GetEnvironmentVariableW(L"SFC_LIGHT_TUNING",tuningMode,4)==1&&tuningMode[0]==L'1';
        lifecycleCapture=GetEnvironmentVariableW(L"SFC_LIFECYCLE_CAPTURE",tuningMode,4)==1&&tuningMode[0]==L'1';
        if(performance)lifecycleCapture=false;
        if(lifecycleCapture)for(auto& row:lifecycle)row={}; // prefault before hooks
#ifdef SFC_NATIVE_LIGHT_DISCOVERY
        wchar_t lightMode[4]{};
        if(GetEnvironmentVariableW(L"SFC_NATIVE_LIGHT_DISCOVERY",lightMode,4)==1&&lightMode[0]==L'1'){
            std::array<sfc_native_lights::Word,4> words{};
            std::memcpy(words.data(),h+4,16);lights.start(words.data());
            lights.tuning=lightTuning;
            lights.playSession=playSession;
            wchar_t gameOutput[2]{};
            lights.followEpochs=directSource.store&&GetEnvironmentVariableW(L"SFC_D3D9_GAME_OUTPUT",gameOutput,2)==1&&gameOutput[0]==L'1';
            wchar_t sharedMode[2]{};
            if(GetEnvironmentVariableW(L"SFC_D3D9_SHARED_LIGHTS",sharedMode,2)==1&&sharedMode[0]==L'1'){
                sharedLights=reinterpret_cast<sfc_light_transport::Raw*>(view+sfc_light_transport::RawOffset);
                if(!lights.followEpochs||!sfc_light_transport::valid(sharedLights->header,sfc_light_transport::RawMagic,sizeof(*sharedLights),h+4,0)){sharedLights=nullptr;close();return false;}
                sharedLights->header.pid=GetCurrentProcessId();
                effectLights=reinterpret_cast<sfc_effect_lights::Store*>(view+sfc_effect_lights::Offset);
                if(!sfc_effect_lights::valid(*effectLights,h+4,0)){effectLights=nullptr;close();return false;}
                effectLights->header.pid=GetCurrentProcessId();effectScratchA={};effectScratchB={};
                for(DWORD n=0;n<sizeof(*sharedLights);n+=4096){auto* page=reinterpret_cast<volatile BYTE*>(sharedLights)+n;*page=*page;}
            }
        }
#endif
        // Fault in fixed storage before hook installation, not during first asset.
        for(auto& a:assets){a.mesh.positions={};a.mesh.corners={};a.mesh.polygons={};a.refs={};}
        InterlockedExchange(&enabled,1);worker=CreateThread(nullptr,0,run,this,0,nullptr);
        if(!worker){enabled=0;close();return false;}return true;
    }
    void close(){cohort.close();directSource.close();if(calibration){InterlockedExchange(&calibration->active,0);calibration=nullptr;}
#ifdef SFC_NATIVE_LIGHT_DISCOVERY
        if(effectLights)InterlockedExchange(&effectLights->header.stopped,1);
        effectLights=nullptr;sharedLights=nullptr;
#endif
        if(view){UnmapViewOfFile(view);view=nullptr;}if(mapping){CloseHandle(mapping);mapping=nullptr;}
        if(fragmentReady){CloseHandle(fragmentReady);fragmentReady=nullptr;}
        if(fragmentPublished){CloseHandle(fragmentPublished);fragmentPublished=nullptr;}
        if(stop_event){CloseHandle(stop_event);stop_event=nullptr;}
        for(auto& a:assets){a.budgetMesh.reset();a.encodedMesh.clear();a.encodedRefs.clear();a.streamSlot=0xffffffffu;a.streamOffset=0;}
        assetBudget=0;}
    bool stop(){InterlockedExchange(&enabled,0);
#ifdef SFC_NATIVE_LIGHT_DISCOVERY
        InterlockedExchange(&lights.active,0);
#endif
        if(calibration)InterlockedExchange(&calibration->active,0);
        if(!worker){close();return true;}
        SetEvent(stop_event);if(WaitForSingleObject(worker,5000)!=WAIT_OBJECT_0)return false;
        CloseHandle(worker);worker=nullptr;close();return true;}
    // Hold the existing nonblocking mailbox lock through the guarded copy.
    // A worker that sampled an older epoch must never overwrite a new one.
    void publishOwnerLocked(DWORD index,const std::array<DWORD,96>& r){
        if(!view||r[0]<=publishedSequence[index])return;
        auto* guard=reinterpret_cast<LONG*>(view+scene_capacity::StateOffset+index*scene_capacity::StateStride);
        InterlockedIncrement(guard);
        std::memcpy(guard+1,r.data(),sizeof(r));
        MemoryBarrier();InterlockedIncrement(guard);
        auto* high=reinterpret_cast<LONG*>(view+128);
        if(DWORD(*high)<index+1)InterlockedExchange(high,LONG(index+1));
        publishedSequence[index]=r[0];
    }
    bool offer(DWORD index,std::array<DWORD,96> r){
        if(!TryAcquireSRWLockExclusive(&mailbox)){++dropped;return false;}
        r[0]=++owners[index].sequence;r[45]=index;
        const auto& previous=pending[index];
        if(lifecycleCapture && (r[1]!=previous[1] || r[4]!=previous[4] || r[7]!=previous[7])){
            if(lifecycleWrite-lifecycleRead<lifecycle.size())lifecycle[lifecycleWrite++%lifecycle.size()]=r;
            else ++lifecycleDropped;
        }
        // The BRK packet worker can wake before the first simulation pose.
        // Publish the independent liveness proof before sealing this cohort.
        if((r[1]&0x80000000u)&&(previous[1]!=r[1]||previous[4]!=r[4]))
            publishOwnerLocked(index,r);
        pending[index]=r;ReleaseSRWLockExclusive(&mailbox);return true;
    }
    void retire(DWORD owner,DWORD frame,DWORD elapsed){
        if(!enabled)return;
        if(auto* e=registry.find(owner))registry.destroy(e->id.ship);
        directSource.retire(owner,frame);
#ifdef SFC_NATIVE_LIGHT_DISCOVERY
        lights.retire(owner);
#endif
        for(DWORD i=0;i<owner_count;++i)if(owners[i].identity.owner==owner){
            auto& o=owners[i];o.retired=true;std::array<DWORD,96> r{};
            r[1]=owner;r[2]=frame;r[3]=elapsed;r[4]=2;r[7]=o.revision;offer(i,r);return;}
    }
    template<class Read,class Validate>
    void observe(const MeshIdentity& id,Read read,Validate valid,DWORD damageScalar=0,DWORD damageFamily=0){
        // Functional capture follows the live controller/session lifetime.
        // Optional recording windows must not reject later mission assets.
        if(!enabled || id.caller!=0x0042E55D)return;
        std::array<DWORD,3> lod{};
        if(!read(id.visual+0x11c,lod.data(),12)){++invalid;return;}
        DWORD index=0;for(;index<owner_count;++index)if(owners[index].identity.owner==id.owner)break;
        if(index==owner_count){
            if(owner_count==kSceneOwners){
                for(index=0;index<owner_count;++index)if(owners[index].retired)break;
                if(index==owner_count){++owner_overflow;return;}
                // Preserve monotonically increasing per-slot sequence across owner epochs.
                const auto seq=owners[index].sequence;owners[index]={};owners[index].sequence=seq;
            }else ++owner_count;
            owners[index].identity=id;owners[index].lod=lod;
        }
        auto& o=owners[index];
        if(o.retired)return; // owner epoch must be newly qualified by existing owner table
#ifdef SFC_NATIVE_LIGHT_DISCOVERY
        lights.observe(id,read,valid);
#endif
        if(!o.identity.same_epoch(id) || o.lod!=lod){o.identity=id;o.lod=lod;o.revision=0;o.failed=false;o.last_ms=0;o.damageVerified=false;}
        if(damageEnabled){sfc_damage::Word scalar=0,family=0;
            o.damageVerified=sfc_damage::source(id.ship,scalar,family,read)&&family==damageFamily&&
                std::fabs(double(sfc_damage::value(scalar))-sfc_damage::value(damageScalar))<=1e-6;
            if(!o.damageVerified)++damageDisagreements;
        }
        if(!o.revision && !o.failed && id.frame!=last_capture_frame){
            if(revisions==((calibration&&!cohort.store)?8:kSceneRevisions)){o.failed=true;++capture_failures;}
            else for(auto& a:assets)if(InterlockedCompareExchange(&a.ready,0,0)==0){
                last_capture_frame=id.frame;++capture_attempts;LARGE_INTEGER before{},after{};QueryPerformanceCounter(&before);
                const bool triangles=a.visit([&](auto& mesh){
                    bool good=capture_mesh(mesh,id,read,valid,damageEnabled)==MeshStatus::Complete;
                    if(good)for(DWORD p=0;p<mesh.header[MeshPolygons];++p)good &= mesh.polygons[p].header[0]==3;
                    if(good&&std::memcmp(mesh.header.data()+MeshLodCount,lod.data(),12))good=false;
                    if(good)capture_texture_references(a.refs,mesh,read,valid);return good;
                });
                QueryPerformanceCounter(&after);if(after.QuadPart-before.QuadPart>max_capture_ticks)max_capture_ticks=after.QuadPart-before.QuadPart;
                if(!triangles || a.refs.status!=1){o.failed=true;++capture_failures;break;}
                a.piece={};a.breakDamageFamily=UINT32_MAX;a.revision=++revisions;o.revision=a.revision;MemoryBarrier();InterlockedExchange(&a.ready,1);break;
            }
        }
        const bool sampled=o.sequence && id.elapsed-o.last_ms<34;
        if(sampled && !calibration)return;
        std::array<DWORD,96> r{};r[1]=id.owner;r[2]=id.frame;r[3]=id.elapsed;
        r[4]=o.failed?3:1;r[5]=id.model;r[6]=id.source;r[7]=o.revision;r[45]=index;
        std::array<DWORD,34> check{};std::array<DWORD,40> camera{};std::array<DWORD,3> lod_check{};
        if(!read(id.manager+0x6f4,&r[8],68) || !read(id.manager+0x6b0,&r[25],68) ||
           !read(0x00C69FF0,&r[42],4) || !read(0x00C69FF4,&r[43],4) || !read(0x00C74058,&r[44],4) ||
           !read(id.manager+0x628,&r[49],68) || !read(id.manager+0x55c,&r[66],68) || !read(id.manager+0x75c,&r[83],24) ||
           !read(id.manager+0x628,camera.data(),68) || !read(id.manager+0x55c,camera.data()+17,68) ||
           !read(id.manager+0x75c,camera.data()+34,24) || std::memcmp(camera.data(),&r[49],160) ||
           !read(id.manager+0x6f4,check.data(),68) || !read(id.manager+0x6b0,check.data()+17,68) ||
           std::memcmp(check.data(),&r[8],136) || !read(id.visual+0x11c,lod_check.data(),12) || lod_check!=lod || !valid()){++invalid;return;}
        for(DWORD i=8;i<89;++i)if(i!=24 && i!=41 && i!=65 && i!=82 && !(i>=42 && i<=48) &&
            !MeshPacket::finite(r[i])){++invalid;return;}
        r[46]=lod[1]!=0xffffffffu?lod[1]:(lod[0]>1?lod[2]:0);
        r[48]=1;
        bool registered=false;
        if(persistent && o.revision && !o.failed){
            const std::array<sfc_scene::Word,3> registryLod{lod[0],lod[1],lod[2]};
            registered=registry.admit(id,o.revision,registryLod,r.data()+8,read);}
        if(calibration && !registered){auto exact=r;exact[47]=GetCurrentThreadId();
            if(sourceTiming){LARGE_INTEGER q{};if(QueryPerformanceCounter(&q))sfc_calibration::stamp(exact,static_cast<ULONGLONG>(q.QuadPart));}
            directSource.offer(exact);
            if(index<sfc_calibration::Owners&&!sfc_calibration::offer(calibration,index,exact))++calibrationMisses;}
        if(sampled)return;
        o.last_ms=id.elapsed;offer(index,r);
    }
    // Called once per scene frame at the first qualified semantic wrapper,where
    // the active game camera is already installed. No fixed-Hz state throttle.
    template<class Read>void updatePersistent(DWORD manager,DWORD frame,DWORD elapsed,Read read){
        if(!persistent||persistentFrame==frame||!frame)return;persistentFrame=frame;
        DWORD vt=0;if(!read(manager,&vt,4)||vt!=0x007b8d4c)return;
#ifdef SFC_NATIVE_LIGHT_DISCOVERY
        // World light bank observed once per source frame BEFORE scene wake-up.
        // Fixed double-copy;no 5Hz discovery limit,owner dependency,or disk output.
        if(effectLights)sfc_effect_lights::capture(*effectLights,manager,frame,effectScratchA,effectScratchB,read);
#endif
        std::array<DWORD,40> camera{},check{};
        if(!read(manager+0x628,camera.data(),68)||!read(manager+0x55c,camera.data()+17,68)||!read(manager+0x75c,camera.data()+34,24)||
           !read(manager+0x628,check.data(),68)||!read(manager+0x55c,check.data()+17,68)||!read(manager+0x75c,check.data()+34,24)||camera!=check)return;
        LARGE_INTEGER started{};QueryPerformanceCounter(&started);
        cohort.begin();
        live_owner::Packet anchor{};bool anchorPrepared=false;
        for(auto& e:registry.entries)if(e.live){
            if(!registry.update(e,frame,read)){++persistentFailures;
                if(directSource.store&&static_cast<DWORD>(InterlockedCompareExchange64(&directSource.store->header.selected,0,0))==e.id.owner)directSource.reject(frame);
                continue;}
            DWORD slot=0;for(;slot<owner_count;++slot)if(owners[slot].identity.owner==e.id.owner)break;
            if(slot==owner_count){directSource.reject(frame);continue;} // Functional registry association remains required.
            std::array<DWORD,96> r{};r[1]=e.id.owner;r[2]=frame;r[3]=elapsed;r[4]=1;r[5]=e.id.model;r[6]=e.id.source;r[7]=e.revision;
            // Stamp the owner-table slot before either immutable publication.
            // offer() below updates only its diagnostic copy of the row.
            r[45]=slot;
            memcpy(r.data()+8,e.world.data(),64);r[24]=0x100;memcpy(r.data()+49,camera.data(),160);
            if(!read(0x00c69ff0,&r[42],4)||!read(0x00c69ff4,&r[43],4)||!read(0x00c74058,&r[44],4)||r[42]||r[43]||r[44]){++persistentFailures;continue;}
            sfc_scene::Matrix v{},p{};memcpy(v.data(),camera.data(),64);memcpy(p.data(),camera.data()+17,64);
            auto s=sfc_scene::identity();float viewport[6]{};memcpy(viewport,camera.data()+34,24);
            s[0]=viewport[4];s[5]=-viewport[5];s[3]=viewport[0]+viewport[4];s[7]=viewport[1]+viewport[5];
            const auto composed=sfc_scene::multiply(s,sfc_scene::multiply(p,sfc_scene::multiply(v,e.world)));memcpy(r.data()+25,composed.data(),64);r[41]=0;
            r[46]=e.lod[1]!=0xffffffffu?e.lod[1]:(e.lod[0]>1?e.lod[2]:0);r[47]=GetCurrentThreadId();r[48]=1;
            LARGE_INTEGER q{};if(!QueryPerformanceCounter(&q))continue;sfc_calibration::stamp(r,static_cast<ULONGLONG>(q.QuadPart));
            // Prepare identity/sequence now;the wake-up must follow the complete
            // tracked-set publication,not expose half a producer iteration.
            if(cohort.store){if(directSource.prepare(r,anchor))anchorPrepared=true;}
            else directSource.offer(r);
            if(slot<sfc_calibration::Owners&&!sfc_calibration::offer(calibration,slot,r))++calibrationMisses;
            sfc_damage::State damage{};
            if(damageEnabled){damage.owner=e.id.owner;damage.revision=e.revision;
                if(owners[slot].damageVerified&&sfc_damage::source(e.id.ship,damage.scalar,damage.family,read))damage.qualified=1;
                else ++damageUnqualified;
            }
            cohort.offer(r,damage);
            // Only low-volume diagnostic state is rate limited;frame publication above isn't.
            if(elapsed-owners[slot].last_ms>=34){owners[slot].last_ms=elapsed;offer(slot,r);}
            ++persistentPublications;
        }
        appendBreakRows(camera,frame,elapsed,read,anchor,anchorPrepared);
        if(cohort.store){const bool ready=cohort.publish(static_cast<uint64_t>(InterlockedCompareExchange64(&directSource.store->header.selected,0,0)));
            if(ready&&anchorPrepared){
                const bool committed=directSource.commit(anchor);
#ifdef SFC_EFFECT_JOIN_PRODUCER
                if(committed&&frame==effectJoinSceneFrame&&manager==effectJoinManager&&
                   GetCurrentThreadId()==effectJoinThread){
                    LARGE_INTEGER now{};
                    if(QueryPerformanceCounter(&now)){
                        effect_probe::FrameStamp stamp{};
                        memcpy(stamp.session,cohort.store->header.session,sizeof(stamp.session));
                        stamp.pid=GetCurrentProcessId();stamp.thread=effectJoinThread;stamp.manager=manager;stamp.frame=frame;
                        stamp.sequence=cohort.pending.sequence;stamp.checksum=cohort.pending.checksum;
                        stamp.scene_start=effectJoinSceneStart;stamp.observed=now.QuadPart;
                        effect_probe::publish_stamp(*reinterpret_cast<effect_probe::StampSlot*>(view+effect_probe::StampOffset),stamp);
                    }
                }
#else
                (void)committed;
#endif
            }}
        LARGE_INTEGER finished{};QueryPerformanceCounter(&finished);const auto ticks=finished.QuadPart-started.QuadPart;
        ++persistentFrames;persistentTicks+=ticks;if(ticks>persistentMaxTicks)persistentMaxTicks=ticks;
    }
#include "m1_break_scene_methods.h"
    void sendStream(SceneAsset& a,std::array<DWORD,4>& generations,bool& failed,DWORD& transfers){
        if(a.encodedMesh.empty()){
            std::ostringstream mesh(std::ios::binary),refs;
            const bool good=a.write(mesh,refs);
            a.encodedMesh=mesh.str();a.encodedRefs=refs.str();
            if(!good||a.encodedMesh.size()+a.encodedRefs.size()>assetBudget){
                ++streamRejected;
                std::ofstream reason(output+L"\\LIVE-SCENE-001-unavailable-"+std::to_wstring(a.revision)+L".json");
                reason<<"{\"revision\":"<<a.revision<<",\"reason\":\"Asset exceeds negotiated byte budget or unsupported stream variant\"}";
                a.encodedMesh.clear();a.encodedRefs.clear();InterlockedExchange(&a.ready,0);return;
            }
            const auto stem=output+L"\\LIVE-SCENE-001-asset-"+std::to_wstring(a.revision);
            std::ofstream mf(stem+L".bin",std::ios::binary),rf(stem+L".json",std::ios::binary);
            mf.write(a.encodedMesh.data(),static_cast<std::streamsize>(a.encodedMesh.size()));
            rf.write(a.encodedRefs.data(),static_cast<std::streamsize>(a.encodedRefs.size()));
            if(!mf||!rf)failed=true;
        }
        if(a.streamSlot==0xffffffffu){
            for(DWORD slot=0;slot<4;++slot){
                bool held=false;for(const auto& other:assets)held|=other.streamSlot==slot;
                auto* d=reinterpret_cast<DWORD*>(view+256+slot*64);
                if(!held&&DWORD(InterlockedCompareExchange(reinterpret_cast<LONG*>(d+1),0,0))==generations[slot]){a.streamSlot=slot;break;}
            }
            if(a.streamSlot==0xffffffffu)return;
        }
        const DWORD slot=a.streamSlot;auto* d=reinterpret_cast<DWORD*>(view+256+slot*64);
        if(DWORD(InterlockedCompareExchange(reinterpret_cast<LONG*>(d+1),0,0))!=generations[slot])return;
        const DWORD mesh=static_cast<DWORD>(a.encodedMesh.size()),refs=static_cast<DWORD>(a.encodedRefs.size()),total=mesh+refs;
        if(a.streamOffset==total){
            a.encodedMesh.clear();a.encodedRefs.clear();a.streamSlot=0xffffffffu;a.streamOffset=0;
            ++transfers;InterlockedExchange(&a.ready,0);return;
        }
        const DWORD offset=a.streamOffset,n=(total-offset)<kSceneAssetBytes?total-offset:kSceneAssetBytes;
        auto* out=view+kSceneData+slot*kSceneAssetBytes;
        const DWORD fromMesh=offset<mesh?((mesh-offset)<n?mesh-offset:n):0;
        if(fromMesh)memcpy(out,a.encodedMesh.data()+offset,fromMesh);
        if(n>fromMesh)memcpy(out+fromMesh,a.encodedRefs.data()+(offset+fromMesh-mesh),n-fromMesh);
        const DWORD owner=a.payload([](const auto& packet){return packet.header[MeshOwner];});
        d[2]=n;d[3]=mesh;d[4]=owner;d[5]=a.revision;d[6]=refs;d[7]=offset;d[8]=total;d[9]=a.revision;
        d[10]=(offset+n==total)?1u:0u;d[11]=1;for(DWORD i=12;i<16;++i)d[i]=0;
        a.streamOffset+=n;MemoryBarrier();InterlockedExchange(reinterpret_cast<LONG*>(d),++generations[slot]);
        if((owner&0x80000000u)&&fragmentPublished)SetEvent(fragmentPublished);
    }
    static DWORD WINAPI run(void* raw){
        auto& b=*static_cast<LiveScene*>(raw);
        InterlockedExchange(reinterpret_cast<LONG*>(b.view+12),1);
        std::array<DWORD,kSceneOwners> last{},counts{},loggedMs{};std::array<DWORD,4> generations{};
        DWORD bytes=0,records=0,transfers=0;bool failed=false,saturated=false;
        std::ofstream log;
        if(!b.performance)log.open(b.output+L"\\LIVE-SCENE-001-updates.jsonl",std::ios::binary|std::ios::trunc);
        std::ofstream events;DWORD eventBytes=0,eventRecords=0,eventOmitted=0;
        if(b.lifecycleCapture){events.open(b.output+L"\\LIFECYCLE-001-events.jsonl",std::ios::binary|std::ios::trunc);if(!events)failed=true;}
#ifdef SFC_NATIVE_LIGHT_DISCOVERY
        const bool lightRequested=InterlockedCompareExchange(&b.lights.active,0,0)!=0;
        std::ofstream lightFile;
        if(lightRequested&&!b.performance){lightFile.open(b.output+L"\\native-lights.bin",std::ios::binary|std::ios::trunc);
            if(!lightFile){b.lights.ioFailed=true;InterlockedExchange(&b.lights.active,0);}}
#endif
        if(!b.performance&&!log)failed=true;
        auto drainLifecycle=[&](){
            if(b.lifecycleCapture){
                for(DWORD n=0;n<256;++n){
                    std::array<DWORD,96> r{};bool found=false;
                    if(TryAcquireSRWLockExclusive(&b.mailbox)){
                        if(b.lifecycleRead!=b.lifecycleWrite){r=b.lifecycle[b.lifecycleRead++%b.lifecycle.size()];found=true;}
                        ReleaseSRWLockExclusive(&b.mailbox);
                    }
                    if(!found)break;
                    std::ostringstream row;row<<'[';for(DWORD w=0;w<96;++w){if(w)row<<',';row<<r[w];}row<<"]\n";
                    const auto text=row.str();
                    if(eventBytes+text.size()>1024*1024){++eventOmitted;saturated=true;continue;}
                    events<<text;if(!events)failed=true;eventBytes+=static_cast<DWORD>(text.size());++eventRecords;
                }
            }
        };
        do{
#ifdef SFC_EFFECT_JOIN_PRODUCER
            if(b.directSource.store&&!InterlockedCompareExchange64(&b.directSource.store->header.selected,0,0)){
                for(DWORD slot=0;slot<kSceneAssets;++slot){
                    auto* d=reinterpret_cast<DWORD*>(b.view+256+slot*64);
                    const auto ack=static_cast<DWORD>(InterlockedCompareExchange(reinterpret_cast<LONG*>(d+1),0,0));
                    if(b.assetBudget&&!asset_stream::final_chunk(d))continue;
                    if(effect_probe::select_acknowledged_anchor(b.directSource.store->header,generations[slot],ack,d[4],d[5]))break;
                }
            }
#endif
            drainLifecycle();
#ifdef SFC_NATIVE_LIGHT_DISCOVERY
            if(lightRequested){
                if(!b.lightTuning&&!b.playSession)b.lights.drain(lightFile);
                else {sfc_native_lights::Snapshot snapshot{};
                    ULONGLONG captured=0;
                    for(unsigned n=0;n<8&&b.lights.take(snapshot,&captured);++n){
                        if(b.sharedLights)sfc_light_transport::publish(b.sharedLights->header,b.sharedLights->cells[snapshot.header[8]%sfc_light_transport::Owners],snapshot,captured);
                        if(b.performance)continue; // Shared light transport remains;file mirror is evidence only.
                        const auto target=b.output+L"\\native-light-latest-"+std::to_wstring(snapshot.header[8])+L".bin";
                        const auto temp=target+L".pending";
                        {std::ofstream f(temp,std::ios::binary|std::ios::trunc);
                         f.write(reinterpret_cast<const char*>(&snapshot),sizeof(snapshot));
                         if(!f){b.lights.ioFailed=true;continue;}}
                        if(MoveFileExW(temp.c_str(),target.c_str(),MOVEFILE_REPLACE_EXISTING))++b.lights.written;
                        else ++b.lights.dropped;
                    }
                }
            }
#endif
            for(auto& a:b.assets)if(InterlockedCompareExchange(&a.ready,0,0)==1){
                if(b.assetBudget){b.sendStream(a,generations,failed,transfers);continue;}
                for(DWORD slot=0;slot<4;++slot){
                    auto* d=reinterpret_cast<DWORD*>(b.view+256+slot*64);
                    if(InterlockedCompareExchange(reinterpret_cast<LONG*>(d+1),0,0)!=static_cast<LONG>(generations[slot]))continue;
                    std::ostringstream mesh(std::ios::binary),refs;
                    const bool good=a.write(mesh,refs);
                    const auto m=mesh.str(),r=refs.str();
                    if(!good || m.size()+r.size()>kSceneAssetBytes){failed=true;InterlockedExchange(&a.ready,0);break;}
                    auto* base=b.view+kSceneData+slot*kSceneAssetBytes;
                    std::memcpy(base,m.data(),m.size());std::memcpy(base+m.size(),r.data(),r.size());
                    d[2]=static_cast<DWORD>(m.size());d[3]=static_cast<DWORD>(r.size());d[4]=a.mesh.header[MeshOwner];d[5]=a.revision;
                    MemoryBarrier();InterlockedExchange(reinterpret_cast<LONG*>(d),++generations[slot]);++transfers;
                    if((d[4]&0x80000000u)&&b.fragmentPublished)SetEvent(b.fragmentPublished);
                    const auto stem=b.output+L"\\LIVE-SCENE-001-asset-"+std::to_wstring(a.revision);
                    std::ofstream mf(stem+L".bin",std::ios::binary),rf(stem+L".json",std::ios::binary);
                    mf.write(m.data(),static_cast<std::streamsize>(m.size()));rf.write(r.data(),static_cast<std::streamsize>(r.size()));
                    if(!mf || !rf)failed=true;
                    InterlockedExchange(&a.ready,0);break;
                }
            }
            for(DWORD i=0;i<kSceneOwners;++i){
                std::array<DWORD,96> r{};
                if(TryAcquireSRWLockExclusive(&b.mailbox)){
                    r=b.pending[i];
                    if(r[0]>last[i])b.publishOwnerLocked(i,r);
                    ReleaseSRWLockExclusive(&b.mailbox);
                }
                if(r[0]<=last[i])continue;last[i]=r[0];
                if(b.performance)continue; // Latest state is functional;JSONL is optional.
                if(failed || counts[i]>=((b.lightTuning&&!b.lifecycleCapture)?100u:2700u))continue;
                // 20Hz detail spans the full120s watchdog; event journal is independent.
                if(b.lifecycleCapture && counts[i] && r[4]==1 && r[3]-loggedMs[i]<50)continue;
                std::ostringstream row;row<<'[';for(DWORD w=0;w<96;++w){if(w)row<<',';row<<r[w];}row<<"]\n";
                const auto text=row.str();
                if(bytes+text.size()>16*1024*1024){saturated=true;continue;}
                log<<text;if(!log)failed=true;bytes+=static_cast<DWORD>(text.size());++counts[i];++records;loggedMs[i]=r[3];
            }
        }while(b.waitForWork());
        drainLifecycle(); // producer disabled and callbacks drained by caller before stop
        log.close();if(b.lifecycleCapture)events.close();
#ifdef SFC_NATIVE_LIGHT_DISCOVERY
        if(lightRequested){if(!b.performance){b.lights.drain(lightFile);lightFile.close();}
            if(b.sharedLights)InterlockedExchange(&b.sharedLights->header.stopped,1);
            std::ofstream ls(b.output+L"\\native-lights-summary.json");
            ls<<"{\"written\":"<<b.lights.written<<",\"captured\":"<<b.lights.sequence
              <<",\"dropped\":"<<b.lights.dropped<<",\"rejected\":"<<b.lights.rejected
              <<",\"queued\":"<<b.lights.queued<<",\"io_failed\":"<<(b.lights.ioFailed?"true":"false")<<"}";}
#endif
        DWORD unsent=0;for(const auto& a:b.assets)if(a.ready==1)++unsent;
        std::ofstream summary(b.output+L"\\LIVE-SCENE-001-worker.json");
        summary<<"{\"records\":"<<records<<",\"bytes\":"<<bytes<<",\"warning\":"<<(bytes>=8*1024*1024?"true":"false")
          <<",\"saturated\":"<<(saturated?"true":"false")<<",\"transfers\":"<<transfers<<",\"capture_attempts\":"<<b.capture_attempts
          <<",\"capture_failures\":"<<b.capture_failures<<",\"owner_overflow\":"<<b.owner_overflow<<",\"dropped\":"<<b.dropped
          <<",\"invalid\":"<<b.invalid<<",\"max_capture_ticks\":"<<b.max_capture_ticks<<",\"qpc_frequency\":"<<b.frequency.QuadPart
          <<",\"break_enabled\":"<<(b.breakEnabled?"true":"false")<<",\"break_born\":"<<b.breakBornCount
          <<",\"break_retired\":"<<b.breakRetiredCount<<",\"break_rejected\":"<<b.breakRejected
          <<",\"lifecycle_capture\":"<<(b.lifecycleCapture?"true":"false")<<",\"lifecycle_records\":"<<eventRecords
          <<",\"lifecycle_bytes\":"<<eventBytes<<",\"lifecycle_dropped\":"<<b.lifecycleDropped
          <<",\"lifecycle_omitted\":"<<eventOmitted<<",\"lifecycle_pending\":"<<(b.lifecycleWrite-b.lifecycleRead)
          <<",\"unsent_assets\":"<<unsent<<",\"io_failed\":"<<(failed?"true":"false")<<",\"stopped\":true}";
        if(b.persistent){std::ofstream persistent(b.output+L"\\PERSISTENT-SCENE-001.json");
            persistent<<"{\"schema\":1,\"admitted\":"<<b.registry.admitted<<",\"destroyed\":"<<b.registry.destroyed
              <<",\"rejected\":"<<b.registry.rejected<<",\"pose_updates\":"<<b.registry.updated<<",\"offscreen_updates\":"<<b.registry.offscreen
              <<",\"publications\":"<<b.persistentPublications<<",\"failed_updates\":"<<b.persistentFailures<<",\"calibration_misses\":"<<b.calibrationMisses
              <<",\"frames\":"<<b.persistentFrames<<",\"update_ticks\":"<<b.persistentTicks<<",\"max_update_ticks\":"<<b.persistentMaxTicks<<",\"qpc_frequency\":"<<b.frequency.QuadPart
              <<",\"damage_enabled\":"<<b.damageEnabled<<",\"damage_source_disagreements\":"<<b.damageDisagreements<<",\"damage_unqualified\":"<<b.damageUnqualified<<",\"stopped\":true}";}
        InterlockedExchange(reinterpret_cast<LONG*>(b.view+12),failed?3:2);return 0;
    }
};
}

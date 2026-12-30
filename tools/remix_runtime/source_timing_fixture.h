// Synthetic source rows for the standalone D3D11 fixture ONLY,never SFC.
#include "../d3d9_proof/output_target.h"
#pragma once
#include "../m1_component/m1_present_calibration.h"
#include "../d3d9_proof/live_owner_wire.h"
#include "../d3d9_proof/owner_rebind.h"
#include "../d3d9_proof/multi_scene_wire.h"
#include "../d3d9_proof/replacement_transaction.h"
#include "../native_insertion/gate_contract.h"
#include "../scene_bridge/persistent_scene.h"
#include "../scene_bridge/effect_lights.h"
#include <vector>
#include <fstream>
struct SourceTimingFixture {
 sfc_calibration::Reader source;bool enabled=false;
 bool liveEnabled=false,rebindFixture=false,lateAssetFixture=false;live_owner::Source live;multi_scene::Source cohort;std::vector<live_owner::Row> rows;
 DWORD ueViewportPhase=0;bool ueViewportFixture=false;
 DWORD ueZoomStep=0;
 DWORD ueCohortPhase=0; // Standalone fixture-owned progress; never an injected-game cadence.
 bool effectFixture=false,damageFixture=false;
 SourceTimingFixture(){
  wchar_t effectMode[2]{};effectFixture=GetEnvironmentVariableW(L"SFC_EFFECT_LIGHT_FIXTURE",effectMode,2)==1&&effectMode[0]==L'1';
  damageFixture=GetEnvironmentVariableW(L"SFC_DAMAGE_TEXTURES",effectMode,2)==1&&effectMode[0]==L'1';
  wchar_t mode[2]{};enabled=GetEnvironmentVariableW(L"SFC_D3D9_SOURCE_TIMING",mode,2)==1&&mode[0]==L'1';
  if(enabled){if(!source.prepare()||!source.requested)throw std::runtime_error("fixture source channel");source.mailbox->snapshot={};memcpy(source.mailbox->snapshot.session,source.session,16);InterlockedExchange(&source.mailbox->active,1);}
  wchar_t liveMode[2]{},path[1024]{};liveEnabled=GetEnvironmentVariableW(L"SFC_D3D9_LIVE_TIMING",liveMode,2)==1&&liveMode[0]==L'1';
  if(liveEnabled){
   wchar_t rebindMode[2]{};rebindFixture=GetEnvironmentVariableW(L"SFC_D3D9_REBIND_FIXTURE",rebindMode,2)==1&&rebindMode[0]==L'1';
   if(!enabled||!live.attach(reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset,source.session)||!GetEnvironmentVariableW(L"SFC_D3D9_FIXTURE_ROWS",path,1024))throw std::runtime_error("live fixture input");
   std::ifstream f(path,std::ios::binary|std::ios::ate);const auto bytes=f.tellg();if(bytes<=0||bytes>384*scene_capacity::Owners||bytes%384)throw std::runtime_error("live fixture row bound");
   rows.resize(static_cast<size_t>(bytes)/384);f.seekg(0);f.read(reinterpret_cast<char*>(rows.data()),static_cast<std::streamsize>(bytes));if(!f)throw std::runtime_error("live fixture rows");
   wchar_t multi[2]{};if(GetEnvironmentVariableW(L"SFC_D3D9_MULTISCENE",multi,2)==1&&multi[0]==L'1'){
    if(rows.empty()||rows.size()>scene_capacity::Owners||!cohort.attach(reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset,source.session))throw std::runtime_error("multi-scene fixture input");
    wchar_t late[2]{};lateAssetFixture=GetEnvironmentVariableW(L"SFC_MULTISCENE_LATE_ASSET",late,2)==1&&late[0]==L'1';}
  }
  // Standalone startup experiment only: publish the verified PID, but no
  // geometry/state until the requested menu-like idle has elapsed.
  wchar_t idle[16]{};
  if(GetEnvironmentVariableW(L"SFC_FIXTURE_MENU_IDLE_MS",idle,16)){
   const auto delay=_wtol(idle);if(!liveEnabled||!cohort.store||delay<0||delay>60000)throw std::runtime_error("fixture menu idle bound");
   const auto end=GetTickCount64()+static_cast<uint64_t>(delay);while(GetTickCount64()<end)Sleep(25);
  }
 }
 ~SourceTimingFixture(){cohort.close();live.close();source.close();}
 void publish(DWORD frame){
  if(!enabled)return;
  if(liveEnabled){frame+=200000;sfc_calibration::begin(source.mailbox,frame);live.begin(frame);
   if(native_gate::requested()){auto* base=reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset;
    auto* gate=reinterpret_cast<native_gate::Store*>(base+native_gate::Offset);if(gate->header.magic==native_gate::Magic)native_gate::begin(*gate,frame,GetCurrentThreadId());}
   if(cohort.store){cohort.begin();live_owner::Packet anchor{};bool prepared=false;auto* base=reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset;
    auto* replacementStore=reinterpret_cast<replacement::Store*>(base+replacement::Offset);
    if(replacement::requested()&&replacement::valid(replacementStore,source.session,GetCurrentProcessId())){InterlockedExchange(&replacementStore->native_capable,1);replacement::begin(*replacementStore,frame,GetCurrentThreadId());}
    wchar_t lifetimeMode[2]{};
    const bool lifetimes=GetEnvironmentVariableW(L"SFC_UE_NATIVE_FIXTURE_LIFETIMES",lifetimeMode,2)==1&&lifetimeMode[0]==L'1';
    const DWORD lifetime=lifetimes?(std::min)(2ul,static_cast<DWORD>(InterlockedCompareExchange(&reinterpret_cast<native_gate::Store*>(base+native_gate::Offset)->header.commits,0,0))/20):0;
    if(lifetimes&&(!native_gate::requested()||rows.size()!=3))throw std::runtime_error("UE lifetime fixture requires three source bindings");
    wchar_t cohortLifetimeMode[2]{};
    const bool cohortLifetimes=GetEnvironmentVariableW(L"SFC_UE_COHORT_FIXTURE_LIFETIMES",cohortLifetimeMode,2)==1&&cohortLifetimeMode[0]==L'1';
    const DWORD cohortPhase=cohortLifetimes?(std::min)(4ul,ueCohortPhase):0;
    constexpr DWORD phaseRows[5][2]{{0,1},{2,1},{3,1},{4,1},{4,5}};
    if(cohortLifetimes&&(!native_gate::requested()||rows.size()!=6||lifetimes))throw std::runtime_error("UE cohort lifetime fixture requires six bindings");
    for(DWORD i=0;i<rows.size();++i){
     if(cohortLifetimes&&i!=phaseRows[cohortPhase][0]&&i!=phaseRows[cohortPhase][1])continue;
     if(lifetimes&&i!=lifetime)continue;
#ifdef SFC_TEST_FRAGMENT_ARRIVAL
     // Only the dedicated two-owner replay. Do not announce a child pose
     // during parent warm-up. The feed keeps its final slot descriptor.
     if(i==1&&(rows[i][1]&0x80000000u)){
      bool released=false;
      for(unsigned slot=0;slot<4;++slot){
       const auto* words=reinterpret_cast<const volatile DWORD*>(base+256+64*slot);
       if(words[0]&&words[4]==rows[i][1]&&words[5]==rows[i][7])released=true;
      }
      if(!released)continue;
     }
#endif
     const DWORD stateIndex=cohortLifetimes?(i==phaseRows[cohortPhase][0]?0:1):(lifetimes?0:i);
     if(lateAssetFixture&&i==2&&InterlockedCompareExchange(reinterpret_cast<LONG*>(base+11*1024*1024+128*1024+512),0,0)<120)continue;
     auto row=rows[i];row[2]=frame;row[45]=stateIndex;row[47]=GetCurrentThreadId();row[94]=row[95]=0;
     if(output_target::requested()){
      auto& target=*reinterpret_cast<output_target::Store*>(base+output_target::Offset);output_target::Notice notice{};
      if(output_target::read(target,notice)&&output_target::valid(notice,source.session,GetCurrentProcessId())){
       float viewport[6]{};memcpy(viewport,row.data()+83,24);
       for(unsigned k=0;k<4;++k)viewport[k]=roundf(viewport[k]*(k%2?float(notice.height)/1080.f:float(notice.width)/1920.f));
       if(ueViewportFixture){
        if(ueViewportPhase==1)viewport[3]-=200; // Fleet menu, same native target.
        else if(ueViewportPhase==2){viewport[0]=viewport[1]=0;viewport[2]=float(notice.width);viewport[3]=float(notice.height);}
        else if(ueViewportPhase==4){viewport[0]=10;viewport[1]=5;}
       }
       viewport[4]=viewport[2]/2;viewport[5]=viewport[3]/2;
       memcpy(row.data()+83,viewport,24);
       sfc_scene::Matrix world{},view{},projection{};memcpy(world.data(),row.data()+8,64);memcpy(view.data(),row.data()+49,64);memcpy(projection.data(),row.data()+66,64);
       projection[0]=projection[5]*viewport[3]/viewport[2];memcpy(row.data()+66,projection.data(),64);
       auto screen=sfc_scene::identity();screen[0]=viewport[4];screen[5]=-viewport[5];screen[3]=viewport[0]+viewport[4];screen[7]=viewport[1]+viewport[5];
       const auto composed=sfc_scene::multiply(screen,sfc_scene::multiply(projection,sfc_scene::multiply(view,world)));memcpy(row.data()+25,composed.data(),64);
      }
     }
     if(native_gate::requested()&&!damageFixture){
      // Fixture-only changing rigid pose. Recompute the independently checked
      // engine-composed projection rather than pairing old pixels with a pose.
      sfc_scene::Matrix world{},view{},projection{};memcpy(world.data(),row.data()+8,64);memcpy(view.data(),row.data()+49,64);memcpy(projection.data(),row.data()+66,64);
      wchar_t ueFixture[2]{};const bool phased=GetEnvironmentVariableW(L"SFC_UE_NATIVE_FIXTURE_PHASES",ueFixture,2)==1&&ueFixture[0]==L'1';
      const auto delivered=phased?static_cast<DWORD>(InterlockedCompareExchange(&reinterpret_cast<native_gate::Store*>(base+native_gate::Offset)->header.commits,0,0)):0;
      auto turn=sfc_scene::identity();const float angle=phased?(delivered<20?0.f:float(delivered-20)*.025f):float(frame%600)*.002f;turn[0]=turn[10]=cosf(angle);turn[2]=sinf(angle);turn[8]=-sinf(angle);
      wchar_t zoom[2]{};
      if(phased&&GetEnvironmentVariableW(L"SFC_UE_FIXTURE_ZOOM",zoom,2)==1&&zoom[0]==L'1'){
       // Vary camera distance as one rigid rig. Use the same anchor for all owners.
       sfc_scene::Matrix anchorWorld{};memcpy(anchorWorld.data(),rows[0].data()+8,64);
       const auto camera=sfc_scene::multiply(view,anchorWorld);
       const float amount=.22f*(1.f-cosf(float(ueZoomStep)*.105f));
       view[11]-=camera[11]*amount;memcpy(row.data()+49,view.data(),64);
      }
      world=sfc_scene::multiply(world,turn);world[3]+=sinf(angle)*.1f;memcpy(row.data()+8,world.data(),64);
      if(phased&&delivered>=40){view[3]+=.25f*sinf(float(delivered-40)*.1f);memcpy(row.data()+49,view.data(),64);}
      auto screen=sfc_scene::identity();float viewport[6]{};memcpy(viewport,row.data()+83,24);screen[0]=viewport[4];screen[5]=-viewport[5];screen[3]=viewport[0]+viewport[4];screen[7]=viewport[1]+viewport[5];
      const auto composed=sfc_scene::multiply(screen,sfc_scene::multiply(projection,sfc_scene::multiply(view,world)));memcpy(row.data()+25,composed.data(),64);
     }
     if(!native_gate::requested()&&replacement::requested()&&replacement::valid(replacementStore,source.session,GetCurrentProcessId()))replacement::suppress(*replacementStore,frame,row[1],row[7],row[5],row[6],GetCurrentThreadId(),true,replacement::now()); // SYNTHETIC source only; not an installed engine hook.
     LARGE_INTEGER q{};QueryPerformanceCounter(&q);sfc_calibration::stamp(row,static_cast<ULONGLONG>(q.QuadPart));if(live.prepare(row,anchor))prepared=true;
     if(!sfc_calibration::offer(source.mailbox,i,row))live.reject(frame);
     sfc_damage::State damage{};wchar_t damageMode[2]{};
     if(GetEnvironmentVariableW(L"SFC_DAMAGE_TEXTURES",damageMode,2)==1&&damageMode[0]==L'1'){
      constexpr float stages[]{0,.2f,.5f,.9f,.5f,0};
      // Start the damage progression after actual returned images, not while
      // asset preparation is still advancing the native fixture frame count.
      const auto delivered=InterlockedCompareExchange(reinterpret_cast<LONG*>(base+11*1024*1024+128*1024+512),0,0);
      const unsigned stage=delivered<30?0:static_cast<unsigned>((delivered-30)/100)%6;
      damage={row[1],row[7],sfc_damage::bits(stages[stage]),0,1};
      wchar_t ueDamage[2]{};
      if(GetEnvironmentVariableW(L"SFC_UE_DAMAGE_FIXTURE",ueDamage,2)==1&&ueDamage[0]==L'1'){
       constexpr float ueStages[]{0,.2f,.5f,.9f,.5f,.2f,0};
       const unsigned phase=static_cast<unsigned>((std::max)(0l,delivered-4)/8)%7;
       damage.scalar=sfc_damage::bits(i?0.f:ueStages[phase]);
      }
      // Negative case: an unavailable optional damage observation must still
      // deliver the qualified base hull. Later stages resume valid damage.
      if(i==0&&stage==0)damage.qualified=0;
     }
     cohort.offer(row,damage);
     auto* guard=reinterpret_cast<LONG*>(base+scene_capacity::StateOffset+stateIndex*512);InterlockedIncrement(guard);memcpy(base+scene_capacity::StateOffset+4+stateIndex*512,row.data(),sizeof(row));InterlockedIncrement(guard);InterlockedExchange(reinterpret_cast<LONG*>(base+128),LONG(stateIndex+1));}
    if(effectFixture){auto* effects=reinterpret_cast<sfc_effect_lights::Store*>(base+sfc_effect_lights::Offset);
     if(!sfc_effect_lights::valid(*effects,source.session,0))throw std::runtime_error("Synthetic effect bank not initialized");
     effects->header.pid=GetCurrentProcessId();sfc_effect_lights::Frame light{};light.frame=frame;light.thread=GetCurrentThreadId();light.manager=1;light.gate=1;
     light.enables[0]=light.enables[1]=1;light.enables[2]=BYTE((frame/30)%2==0);light.records[2][0]=(frame/60)%2?1u:5u;
     float pos[3]{},rgb[]{.75f,.25f,0},range=100;
     // Convert captured float bit words before synthetic offset;never treat bits as numbers.
     memcpy(pos,rows[0].data()+11,4);memcpy(pos+1,rows[0].data()+15,4);memcpy(pos+2,rows[0].data()+19,4);pos[0]+=float(frame%20);pos[2]+=20;
     memcpy(light.records[2]+4,pos,12);memcpy(light.records[2]+7,rgb,12);memcpy(light.records[2]+10,&range,4);
     LARGE_INTEGER tick{};QueryPerformanceCounter(&tick);light.captured=tick.QuadPart;
     sfc_light_transport::publish(effects->header,effects->frames[frame%4],light,light.captured);
    }
    if(cohort.publish(static_cast<uint64_t>(InterlockedCompareExchange64(&live.store->header.selected,0,0)))&&prepared)live.commit(anchor);
    if(!native_gate::requested())Sleep(GetEnvironmentVariableW(L"SFC_SYNC_FIXTURE_SHORT_LEAD",nullptr,0)?3:16);return;
   }
   auto row=rows[(frame-200001)%rows.size()];row[0]=0;row[2]=frame;row[4]=1;row[45]=0;row[47]=GetCurrentThreadId();row[94]=row[95]=0;
   if(rebindFixture){
    auto* base=reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset;
    auto& binding=*reinterpret_cast<owner_rebind::Control*>(base+owner_rebind::Offset);owner_rebind::Target t{};
    // Explicit synthetic producer follows ACK,never injected into SFC.
    if(owner_rebind::read(binding,live.store->header,t)&&static_cast<DWORD>(InterlockedCompareExchange(&binding.acknowledged,0,0))==t.generation){
     row[1]=t.owner;row[7]=t.revision;row[5]=t.model;row[6]=t.source;
    }
   }
   LARGE_INTEGER q{};QueryPerformanceCounter(&q);sfc_calibration::stamp(row,static_cast<ULONGLONG>(q.QuadPart));live.offer(row);
   if(!sfc_calibration::offer(source.mailbox,0,row))live.reject(frame);
   auto* base=reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset;
   auto* guard=reinterpret_cast<LONG*>(base+scene_capacity::StateOffset);InterlockedIncrement(guard);memcpy(base+scene_capacity::StateOffset+4,row.data(),sizeof(row));InterlockedIncrement(guard);InterlockedExchange(reinterpret_cast<LONG*>(base+128),1);
   Sleep(GetEnvironmentVariableW(L"SFC_SYNC_FIXTURE_SHORT_LEAD",nullptr,0)?3:16);return; // STANDALONE only;never inserted into SFC
  }
  sfc_calibration::begin(source.mailbox,frame);
  std::array<DWORD,96> row{};row[1]=7;row[2]=frame;row[4]=1;row[5]=99;row[6]=98;row[7]=1;row[47]=GetCurrentThreadId();row[48]=1;
  LARGE_INTEGER q{};QueryPerformanceCounter(&q);sfc_calibration::stamp(row,static_cast<ULONGLONG>(q.QuadPart));sfc_calibration::offer(source.mailbox,0,row);
  QueryPerformanceCounter(&q);sfc_calibration::stamp(row,static_cast<ULONGLONG>(q.QuadPart));sfc_calibration::offer(source.mailbox,0,row);
 }
};

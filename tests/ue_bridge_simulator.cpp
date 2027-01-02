// Standalone actual native coordinator consumer. Never hooks or launches SFC.
#include <d3d11_4.h>
#include <dxgi1_6.h>
#include <wrl/client.h>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <memory>
#include <vector>
#include "../tools/remix_runtime/return_wire.h"
#define SFC_STANDALONE_TRIANGLE_PROBE
static void simulatorBeforeSignal();
#include "simulator_receiver.h"
#include "../tools/scene_bridge/damage_state.h"
// Negative control only. Keep the second fragment in the sealed frame
// but delay its independent live owner row for exactly one simulation step.
static bool holdSecondOwner=false;
static const BYTE* damageRow=nullptr;
static void simulatorDamage(DWORD index,sfc_damage::State& d){
 if(!damageRow)return;
 d.qualified=1;
 d.scalar=sfc_damage::bits(damageRow[index]==3?.9f:damageRow[index]==2?.5f:damageRow[index]==1?.125f:0.f);
}
#include "simulator_source.h"
static d3d9_game::Receiver* fixtureReceiver=nullptr;
#include "ue_triangle_reference.h"
#include "simulator_gate.h"
#include "ue_bridge_cost_probe.h"
#ifdef SFC_SIM_DUPLEX
#include "paired_duplex.h"
#include <cstdlib>
#endif
using Microsoft::WRL::ComPtr;
static CommitProbe* measure=nullptr;
static void simulatorBeforeSignal(){if(measure)measure->complete();}
static DWORD WINAPI dispatch(DWORD action,const native_gate::Ticket* t,native_gate::Reply* r){
 const bool commit=measure&&action==DWORD(native_gate::Action::Commit)&&t;
 if(commit)measure->begin(t->frame);
 const DWORD result=fixtureReceiver?fixtureReceiver->nativeInsertion(action,t,r):DWORD(native_gate::Result::Original);
 return result;
}
static void need(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}

// Only the transform fields of the recorded owner enter the fresh session.
struct Pose { DWORD ms; live_owner::Row row; };
static_assert(sizeof(Pose)==388);
int wmain(int argc,wchar_t** argv){
 try{
  need(argc==2 && native_cohort::requested() && replacement::requested(),"Standalone cohort required");
  std::filesystem::path out(argv[1]);
  std::filesystem::create_directories(out);
  auto source=std::make_unique<SourceTimingFixture>();
  need(source->enabled && source->cohort.store && source->damageFixture,"Missing standalone source");
  const auto recorded=source->rows;
  size_t expected=recorded.size();
  // Isolated sequential BRK replay. Preserve packet identities and projection
  // from each recorded viewport, without changing any playback deadlines.
  std::ifstream schedule(out.parent_path()/"break-sequence.txt");
  const bool breakup=bool(schedule);
#ifdef SFC_SIM_DUPLEX
  DuplexProbe duplex;
  const bool pauseSource=GetEnvironmentVariableW(L"SFC_SIM_PAUSE_SOURCE",nullptr,0)!=0;
  bool paused=false;
#endif
  unsigned resizeAt=0, step=0, prewarm=0, projectionOnly=0;
  const unsigned fleet=expected==10?5u:3u;
  unsigned keepKfts=0;
  std::array<live_owner::Row,8> uiViews{};
  std::ifstream ui(out.parent_path()/"ui-views.bin",std::ios::binary);
  const bool uiTrial=bool(ui);
  const bool parentFirst=std::filesystem::exists(out.parent_path()/"parent-first");
  const bool delayedOwner=std::filesystem::exists(out.parent_path()/"late-owner");
  need((!parentFirst||uiTrial)&&(!delayedOwner||parentFirst),"Invalid owner-order fixture");
  if(uiTrial)need(breakup && fleet==3 && ui.read(reinterpret_cast<char*>(uiViews.data()),sizeof(uiViews)) && ui.peek()==EOF,"Invalid UI views");
  if(breakup){
   need((expected==8 || expected==10) && (schedule>>resizeAt>>prewarm>>projectionOnly) && resizeAt<=30 && prewarm<=1 && projectionOnly<=1,"Invalid break sequence");
   if(fleet==5)need((schedule>>keepKfts)&&keepKfts<=1&&!resizeAt&&!prewarm&&!projectionOnly,"Invalid five-ship control");
   for(unsigned i=0;i<expected;++i)need(recorded[i][7]==i+1,"Break revision order");
  }
  need(expected>=1 && expected<=64,"Fleet size");
  std::ifstream plan(out.parent_path()/"damage-plan.bin",std::ios::binary|std::ios::ate);
  need(plan && (plan.tellg()==0 || plan.tellg()==std::streamoff(expected*120)),"Invalid damage plan");
  std::vector<BYTE> tiers(static_cast<size_t>(plan.tellg()));
  std::vector<BYTE> medium(expected,2);
  if(!tiers.empty()){
   plan.seekg(0);
   need(bool(plan.read(reinterpret_cast<char*>(tiers.data()),std::streamsize(tiers.size()))),"Damage plan read");
#ifdef SFC_SIM_DUPLEX
   for(BYTE tier:tiers)need(tier<=3,"Invalid control tier");
#else
   for(BYTE tier:tiers)need(tier==2||tier==3,"Invalid control tier");
#endif
  }
  unsigned sample=0;
  std::array<sfc_damage::State,64> previous{};
  std::ifstream stream(out.parent_path()/"motion.bin",std::ios::binary|std::ios::ate);
  const auto length=stream.tellg();
  need(length>=0 && length<=512*388 && length%388==0,"Motion length");
  std::vector<Pose> poses(static_cast<size_t>(length)/388);
#ifdef SFC_SIM_DUPLEX
  std::vector<Pose> second(poses.size());
  need(!poses.empty() && expected==2 && !breakup,"Two complete source tracks required");
  std::ifstream file(out.parent_path()/"second.bin",std::ios::binary);
  need(file.read(reinterpret_cast<char*>(second.data()),length) && file.peek()==EOF,"Secondary track mismatch");
#endif
  if(!poses.empty()){
   stream.seekg(0);
#ifdef SFC_SIM_DUPLEX
   need(bool(stream.read(reinterpret_cast<char*>(poses.data()),length)),"Motion data");
#else
   need(expected==1 && stream.read(reinterpret_cast<char*>(poses.data()),length),"Motion data");
#endif
   need(!poses.front().ms && poses.back().ms<=10000,"Motion time");
   for(size_t i=1;i<poses.size();++i)need(poses[i].ms>poses[i-1].ms,"Motion order");
  }
  auto* base=reinterpret_cast<BYTE*>(source->source.mailbox)-sfc_calibration::Offset;
  auto& gate=*reinterpret_cast<native_gate::Store*>(base+native_gate::Offset);
  auto& ledger=*reinterpret_cast<replacement::Store*>(base+replacement::Offset);
  ComPtr<ID3D11Device> device;
  ComPtr<ID3D11DeviceContext> context;
  need(SUCCEEDED(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,nullptr,0,
       D3D11_SDK_VERSION,&device,nullptr,&context)),"D3D11");
  auto fixture=std::make_unique<native_gate::Fixture>();
  fixture->w=1920;fixture->h=1080;
  fixture->init(device.Get(),context.Get(),base,source->source.session,nullptr,dispatch);
  D3D11_TEXTURE2D_DESC desc{};
  desc.Width=fixture->w;desc.Height=fixture->h;desc.MipLevels=desc.ArraySize=1;
  desc.SampleDesc.Count=8;desc.Format=DXGI_FORMAT_R32_TYPELESS;desc.BindFlags=D3D11_BIND_DEPTH_STENCIL;
  D3D11_DEPTH_STENCIL_VIEW_DESC dv{};
  dv.Format=DXGI_FORMAT_D32_FLOAT;dv.ViewDimension=D3D11_DSV_DIMENSION_TEXTURE2DMS;
  ComPtr<ID3D11Texture2D> depth;
  ComPtr<ID3D11DepthStencilView> view;
  need(SUCCEEDED(device->CreateTexture2D(&desc,nullptr,&depth)) &&
       SUCCEEDED(device->CreateDepthStencilView(depth.Get(),&dv,&view)),"Depth");
  return_path::Mapping mapping(true);
  InterlockedExchange(&mapping.state->armed,1);InterlockedExchange(&mapping.state->enabled,1);
  auto receiver=std::make_unique<d3d9_game::Receiver>(mapping,device.Get(),fixture->colour.Get());
  fixtureReceiver=receiver.get();
  need(gate.header.adaptive && gate.header.frequency,"Timing policy");
  const bool costs=GetEnvironmentVariableW(L"SFC_SIM_COSTS",nullptr,0)>0;
  wchar_t seconds[8]{};
  const auto lengthSeconds=GetEnvironmentVariableW(L"SFC_SIM_SETTLE",seconds,8);
  need(lengthSeconds<8,"Invalid settle time");
  const auto settle=std::wcstoul(seconds,nullptr,10);
  need(settle<=30,"Long settle time");
  CommitProbe probe;
  if(costs)probe.init(device.Get(),context.Get(),expected);
  const auto freq=gate.header.frequency;
  const auto ms=[freq](uint64_t delta){return double(delta)*1000.0/double(freq);};
  std::ofstream log(out/"frames.csv");
  log.precision(15);
  HANDLE timer=CreateWaitableTimerExW(nullptr,nullptr,CREATE_WAITABLE_TIMER_HIGH_RESOLUTION,TIMER_ALL_ACCESS);
  need(timer!=nullptr,"High resolution pacing timer");
  log<<"elapsed_ms,pose,outcome,members,cost_ms,frame,start,entered,ready,inserted,presented,source_ms,sequence,hash,offered,deadline,begin,finish,damage_changes,damage_medium,damage_heavy,drawn_before\n";
  static_assert(offsetof(game_output::Pool,stats)==512 && game_output::Offset==11*1024*1024+128*1024);
  auto& drawn=reinterpret_cast<game_output::Pool*>(base+game_output::Offset)->stats.drawn;
  const auto boot=native_gate::now();
  uint64_t steady=0,eligible=0;
  unsigned frames=0,full=0,warmBypass=0,steadyBypass=0;
  size_t index=0;
  double first=-1;
  const auto duration=poses.empty()?4000u:poses.back().ms+100u;
  while(frames<3600){
   const auto start=native_gate::now();
   need(ms(start-boot)<58000,"Admission or trial timed out");
   const double elapsed=steady?ms(start-steady):-1.;
   if(elapsed>=duration)break;
#ifdef SFC_SIM_DUPLEX
   if(steady){
#else
   if(!poses.empty()){
#endif
    while(index+1<poses.size() && poses[index+1].ms<=elapsed)++index;
    for(unsigned field:{8u,49u,66u,83u}){
     memcpy(source->rows[0].data()+field,poses[index].row.data()+field,(field==83?6:16)*sizeof(DWORD));
#ifdef SFC_SIM_DUPLEX
     need(poses[index].ms==second[index].ms,"Source time mismatch");
     memcpy(source->rows[1].data()+field,second[index].row.data()+field,(field==83?6:16)*sizeof(DWORD));
#endif
    }
   }
#ifdef SFC_SIM_DUPLEX
   if(!tiers.empty())damageRow=tiers.data()+expected*(sample++%120);
#else
   if(!tiers.empty())damageRow=steady?tiers.data()+expected*(sample++%120):medium.data();
#endif
   const auto drawnBefore=InterlockedCompareExchange(&drawn,0,0);
   if(breakup){
    if(steady)++step;
    auto& active=source->rows;
    holdSecondOwner=delayedOwner&&step==12;
    active={recorded[parentFirst?1:0],recorded[parentFirst?2:(uiTrial?1:2)]};
    // In the five-ship trace both KFTs disappear from the returned
    // membership at the first fragment. Retain them for the load control.
    if(fleet==5 && (step<11||keepKfts)){
     active.push_back(recorded[3]);active.push_back(recorded[4]);
    }
    // Drop the last slot first. Moving a surviving owner between slots
    // would signal retirement and invalidate that owner's identity.
    if(step<10)active.push_back(recorded[parentFirst?0:(uiTrial?2:1)]);
    const size_t intact=active.size();
    for(unsigned i=0;i<5 && step>=11+i;++i)active.push_back(recorded[fleet+i]);
    expected=active.size();
    const bool large=(prewarm && !step) || (resizeAt && step>=resizeAt);
    const unsigned startView=parentFirst?11:5;
    const auto& camera=uiTrial?uiViews[step<=startView?0:(std::min)(7u,step-startView)]:recorded[large?6:fleet];
    for(auto& row:active){
     for(unsigned field:{49u,66u,83u})
      memcpy(row.data()+field,(projectionOnly && field==83?recorded[3]:camera).data()+field,(field==83?6:16)*sizeof(DWORD));
    }
    damageRow=medium.data();
    for(size_t i=0;i<expected;++i)medium[i]=i>=intact||(step<10&&i+1==intact)?3:2;
    index=step;
   }
   source->publish(++frames);
   measure=steady&&costs?&probe:nullptr;
   const bool check=full>=20 && !fixture->verified;
   const bool inserted=fixture->frame(source->cohort.pending,view.Get(),fixture->target.Get(),check);
   if(measure){measure->finish();measure=nullptr;}
   receiver->step(fixture->target.Get());
   const auto finish=native_gate::now();
#ifdef SFC_SIM_DUPLEX
   duplex.publish(context.Get(),*fixture,frames,finish);
#endif
   const auto& pending=source->cohort.pending;
   need(pending.count==expected,"Unexpected source owner count");
   unsigned changes=0,mediumCount=0,heavyCount=0;
   for(size_t i=0;i<expected;++i){
    const auto& d=pending.damage[i];
    if(d.qualified!=previous[i].qualified || d.scalar!=previous[i].scalar || d.family!=previous[i].family)++changes;
    if(d.qualified && sfc_damage::severity(d.scalar)==1)++mediumCount;
    if(d.qualified && sfc_damage::severity(d.scalar)==2)++heavyCount;
    previous[i]=d;
   }
   const auto& r=gate.current;
   log<<elapsed<<','<<index<<','<<r.outcome<<','<<fixture->frameOwnerCount<<','<<ms(finish-start)
      <<','<<r.frame<<','<<r.start<<','<<r.entered<<','<<r.ready<<','<<r.inserted<<','<<r.presented
      <<','<<(poses.empty()?0:poses[index].ms)<<','<<r.sequence<<','<<r.hash<<','<<r.offered
      <<','<<native_gate::deadline(gate.header,r.start)<<','<<start<<','<<finish
      <<','<<changes<<','<<mediumCount<<','<<heavyCount<<','<<drawnBefore<<'\n';
   if(inserted && fixture->frameOwnerCount==expected){
    if(!full++){
     first=ms(finish-boot);
     if(costs)std::ofstream(out/"warm")<<frames;
    }
    if(ship_triangle::requested() && !receiver->triangleProbe()){
     if(steady)++steadyBypass;else ++warmBypass;
    }else if(check)fixture->verify(source->cohort.pending.anchor);
   }
   if(breakup && step>=9 && step<=30){
    std::cout<<"COVERAGE "<<step<<" "<<(receiver->triangleProbe()?1:0)<<"\n";
    std::cout<<"BREAK "<<step<<" "<<r.frame<<" "<<expected<<" "<<r.outcome;
    for(unsigned i=0;i<fixture->frameOwnerCount;++i)std::cout<<" "<<fixture->frameOwners[i];
    std::cout<<"\n";
   }
#ifdef SFC_SIM_DUPLEX
   // Deliberate interruption between requests only. Never relax a gate.
   if(pauseSource && !paused && elapsed>=300.){paused=true;Sleep(400);}
#endif
   const auto target=start+freq/60;
   const auto now=native_gate::now();
   if(now<target){
    LARGE_INTEGER delay{};
    delay.QuadPart=-1-static_cast<LONGLONG>(ms(target-now)*10000.);
    need(SetWaitableTimer(timer,&delay,0,nullptr,nullptr,FALSE) &&
         WaitForSingleObject(timer,1000)==WAIT_OBJECT_0,"Pacing failed");
   }
   if(!eligible && fixture->verified && full>=35)eligible=native_gate::now();
   if(!steady && eligible && native_gate::now()>=eligible+settle*freq)steady=native_gate::now();
  }
  log.close();
#ifdef SFC_SIM_DUPLEX
  duplex.save(out);
#endif
  if(costs)probe.save(out);
  auto writeResult=[&](bool departed){
   need(steady && frames<3600 && fixture->verified && !gate.header.partial && !gate.header.invalid
        && ledger.suppressed==LONG(fixture->draws),"Incomplete simulator verification");
   std::ofstream report(out/"result.json");
   report<<"{\"first_full_ms\":"<<first<<",\"seen_owners\":"<<fixture->seenOwnerCount
         <<",\"verified\":"<<fixture->verified<<",\"requests\":"<<gate.header.requests
         <<",\"warm_aa_bypass\":"<<warmBypass<<",\"steady_aa_bypass\":"<<steadyBypass
         <<",\"frequency\":"<<freq<<",\"readback_excluded\":true";
   if(departed)report<<",\"departure_without_stop\":true";
   report<<"}";
   report.close();
   need(report.good(),"Simulator receipt failed");
  };
  CloseHandle(timer);
#ifdef SFC_SIM_DUPLEX
  // Only the isolated two-channel fixture may simulate a disappearing source.
  // Receiver::stop and its destructor otherwise signal graceful shutdown on
  // the ship channel before the final-image consumer can observe process loss.
  if(GetEnvironmentVariableW(L"SFC_SIM_DEPART_SOURCE",nullptr,0) &&
     GetEnvironmentVariableW(L"SFC_PAIR_LINK",nullptr,0)){
   writeResult(true);
   std::cout.flush();
   std::_Exit(0);
  }
#endif
  receiver->stop();fixtureReceiver=nullptr;receiver.reset();
  writeResult(false);
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

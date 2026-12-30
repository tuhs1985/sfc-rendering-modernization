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
#include "../tools/remix_runtime/d3d9_game_receiver.h"
#include "../tools/remix_runtime/source_timing_fixture.h"
static d3d9_game::Receiver* fixtureReceiver=nullptr;
#include "ue_triangle_reference.h"
#include "../tools/native_insertion/gate_fixture.h"
using Microsoft::WRL::ComPtr;
static DWORD WINAPI dispatch(DWORD action,const native_gate::Ticket* t,native_gate::Reply* r){return fixtureReceiver?fixtureReceiver->nativeInsertion(action,t,r):DWORD(native_gate::Result::Original);}
static void need(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
int wmain(int argc,wchar_t** argv){try{
 need(argc==2||(argc==3&&(std::wstring(argv[2])==L"--disconnect"||std::wstring(argv[2])==L"--resize")),"Fixture output directory required");const bool disconnect=argc==3&&std::wstring(argv[2])==L"--disconnect";const bool resize=argc==3&&std::wstring(argv[2])==L"--resize";bool recreated=false;std::filesystem::path output(argv[1]);std::filesystem::create_directories(output);
 wchar_t lifecycleMode[2]{};
 const bool lifecycle=GetEnvironmentVariableW(L"SFC_UE_COHORT_FIXTURE_LIFETIMES",lifecycleMode,2)==1&&lifecycleMode[0]==L'1';
 wchar_t timingMode[2]{};
 const bool pipelineTiming=GetEnvironmentVariableW(L"SFC_UE_NATIVE_FIXTURE_TIMING",timingMode,2)==1&&timingMode[0]==L'1';
 std::vector<double> pipelineMs;uint64_t sampledOutputs[2]{};
 std::ofstream stages;
 if(pipelineTiming)stages.open(output/"stages.csv");
 auto observedSource=std::make_unique<multi_scene::Frame>();
 unsigned lifecycleCommits[5]{};
 wchar_t viewportMode[2]{};const bool viewport=GetEnvironmentVariableW(L"SFC_UE_VIEWPORT_FIXTURE",viewportMode,2)==1&&viewportMode[0]==L'1';
 unsigned viewportCommits[5]{},viewportTicks=0,viewportPhase=0;uint64_t viewportHandle=0;

 const bool replacementMode=replacement::requested();const bool cohortMode=native_cohort::requested();
 need(native_gate::additive()!=replacementMode,"Explicit additive or replacement fixture required");
 wchar_t expectedText[16]{};GetEnvironmentVariableW(L"SFC_UE_NATIVE_FIXTURE_OWNERS",expectedText,16);
 const unsigned expectedOwners=cohortMode?unsigned(_wtoi(expectedText)):1;
 need(expectedOwners&&expectedOwners<=multi_scene::Owners,"Expected fixture member count");
 ComPtr<ID3D11Device> device;ComPtr<ID3D11DeviceContext> context;
 need(SUCCEEDED(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,nullptr,0,D3D11_SDK_VERSION,&device,nullptr,&context)),"Native D3D11 device");
 SourceTimingFixture source;source.ueViewportFixture=viewport;need(source.enabled&&source.cohort.store,"Existing source fixture required");
 auto* base=reinterpret_cast<BYTE*>(source.source.mailbox)-sfc_calibration::Offset;
 auto fixture=std::make_unique<native_gate::Fixture>();fixture->w=1280;fixture->h=720;fixture->init(device.Get(),context.Get(),base,source.source.session,nullptr,dispatch);
 wchar_t oraclePath[2048]{};if(GetEnvironmentVariableW(L"SFC_UE_NATIVE_FIXTURE_ORACLE",oraclePath,2048)){
  need(replacementMode&&cohortMode&&expectedOwners<=6,"Oracle requires bounded replacement cohort fixture");
  fixture->oracleDirectory=oraclePath;
 }
 D3D11_TEXTURE2D_DESC desc{};desc.Width=1280;desc.Height=720;desc.MipLevels=desc.ArraySize=1;desc.SampleDesc.Count=8;desc.Format=DXGI_FORMAT_R32_TYPELESS;desc.BindFlags=D3D11_BIND_DEPTH_STENCIL;
 ComPtr<ID3D11Texture2D> depth;ComPtr<ID3D11DepthStencilView> depthView;
 D3D11_DEPTH_STENCIL_VIEW_DESC dv{};dv.Format=DXGI_FORMAT_D32_FLOAT;dv.ViewDimension=D3D11_DSV_DIMENSION_TEXTURE2DMS;
 need(SUCCEEDED(device->CreateTexture2D(&desc,nullptr,&depth))&&SUCCEEDED(device->CreateDepthStencilView(depth.Get(),&dv,&depthView)),"Native D32 target");
 return_path::Mapping mapping(true);InterlockedExchange(&mapping.state->armed,1);InterlockedExchange(&mapping.state->enabled,1);
 auto receiver=std::make_unique<d3d9_game::Receiver>(mapping,device.Get(),fixture->colour.Get());fixtureReceiver=receiver.get();
 auto& gate=*reinterpret_cast<native_gate::Store*>(base+native_gate::Offset);
 need(bool(gate.header.adaptive)==(cohortMode&&replacementMode),"UE deadline policy mismatch");
 if(native_gate_diagnostics::requested()){
  native_gate::begin(gate,1,GetCurrentThreadId());native_gate::Ticket t{};
  memcpy(t.session,source.source.session,16);t.pid=GetCurrentProcessId();t.thread=GetCurrentThreadId();t.frame=1;t.owner=7;t.revision=4;
  t.model=10;t.source=11;t.manager=12;t.count=1;t.primary=13;t.generation=gate.header.generation;t.sequence=1;t.hash=123;
  t.offered=native_gate::now();t.frameStart=gate.header.frameStart;t.deadline=native_gate::deadline(gate.header,t.frameStart);
  native_gate::Reply reply{};InterlockedExchange(&mapping.state->enabled,0);
  need(receiver->nativeInsertion(DWORD(native_gate::Action::Acquire),&t,&reply)==DWORD(native_gate::Result::Original),"Disabled receiver prefilter");
  InterlockedExchange(&mapping.state->enabled,1);reply={};
  need(receiver->nativeInsertion(DWORD(native_gate::Action::Acquire),&t,&reply)==DWORD(native_gate::Result::Original),"Passive peer prefilter");
  const auto& d=*reinterpret_cast<const native_gate_diagnostics::Data*>(gate.header.recovery.reserved);
  need(d.receiverCalls==2&&d.precheckRejected==1&&d.peerRejected==1&&!gate.header.requests,"Actual prefilters differ from wait requests");
  std::ofstream(output/"admission-prefilters.json")<<"{\"receiver_calls\":"<<d.receiverCalls<<",\"disabled_rejected\":"<<d.precheckRejected
   <<",\"peer_rejected\":"<<d.peerRejected<<",\"wait_requests\":"<<gate.header.requests<<"}";
 }
 auto& ledger=*reinterpret_cast<replacement::Store*>(base+replacement::Offset);
 const auto end=GetTickCount64()+60000;unsigned frames=0,committed=0,missesAfterReady=0,longest=0,currentMiss=0;uint64_t first=0;const auto started=GetTickCount64();unsigned firstFrame=0,maxOccupied=0;DWORD maxReceiptMembers=0,maxReceiptAgeFrames=0;std::vector<double> elapsed;
 wchar_t damageTest[2]{};const unsigned targetCommits=GetEnvironmentVariableW(L"SFC_UE_DAMAGE_FIXTURE",damageTest,2)==1&&damageTest[0]==L'1'?120u:60u;
 while(GetTickCount64()<end&&committed<targetCommits){
  if(resize&&!recreated&&committed==20){
   receiver->stop();fixtureReceiver=nullptr;receiver.reset();
   context->ClearState();
   fixture->w=1600;fixture->h=900;
   fixture->init(device.Get(),context.Get(),base,source.source.session,nullptr,dispatch);
   depthView.Reset();depth.Reset();desc.Width=fixture->w;desc.Height=fixture->h;
   need(SUCCEEDED(device->CreateTexture2D(&desc,nullptr,&depth))&&SUCCEEDED(device->CreateDepthStencilView(depth.Get(),&dv,&depthView)),"Resized native D32 target");
   InterlockedIncrement(&mapping.state->epoch);
   receiver=std::make_unique<d3d9_game::Receiver>(mapping,device.Get(),fixture->colour.Get());fixtureReceiver=receiver.get();recreated=true;viewportHandle=0;
   output_target::Notice notice{};need(output_target::read(*reinterpret_cast<output_target::Store*>(base+output_target::Offset),notice),"Actual recreated target notice");
   need(notice.device==2&&notice.generation==2&&notice.width==1600&&notice.height==900,"Recreated target identity/extent");
   std::cout<<"NATIVE_RECREATED device="<<notice.device<<" target="<<notice.generation<<std::endl;
  }
  if(viewport){
   const unsigned phase=committed/12;if(phase!=viewportPhase){viewportPhase=phase;viewportTicks=0;}
   source.ueViewportPhase=phase;
   // Exercise coalescing while allocation/retirement may still be in flight.
   if(phase==1&&viewportTicks++<6)source.ueViewportPhase=(viewportTicks%2)?1:2;
  }
  source.ueZoomStep=committed;
  const auto start=native_gate::now();if(lifecycle)source.ueCohortPhase=committed/12;source.publish(++frames);
  if(lifecycle){
   constexpr unsigned phaseRows[5][2]{{0,1},{2,1},{3,1},{4,1},{4,5}};
   const auto& snapshot=source.cohort.pending;need(snapshot.count==2,"Lifecycle source member count");
   for(unsigned member=0;member<2;++member){
    const auto& expected=source.rows[phaseRows[source.ueCohortPhase][member]];bool found=false;
    for(unsigned row=0;row<snapshot.count;++row){const auto& actual=snapshot.rows[row];found|=actual[1]==expected[1]&&actual[7]==expected[7]&&actual[5]==expected[5]&&actual[6]==expected[6];}
    need(found,"Lifecycle phase has different immutable source members");
   }
  }
  const bool inserted=fixture->frame(source.cohort.pending,depthView.Get(),fixture->target.Get(),(lifecycle||viewport)?committed%12<2:(committed<2||(replacementMode&&((committed>=20&&committed<22)||(committed>=40&&committed<42)))));
  receiver->step(fixture->target.Get());
#ifdef SFC_TEST_FRAGMENT_ARRIVAL
  static bool recorded=false;
  const auto& offered=source.cohort.pending;
  if(!recorded&&offered.count==2&&(offered.rows[1][1]&0x80000000u)){
   recorded=true;
   std::cout<<"BRK_FIRST "<<offered.frame<<" "<<offered.sequence<<" "<<offered.checksum<<" "<<fixture->frameOwnerCount<<" "<<gate.current.outcome<<'\n';
  }
#endif
  if(pipelineTiming&&frames<=3600){
   const auto& r=gate.current;
   stages<<r.frame<<','<<r.sequence<<','<<r.hash<<','<<r.offered<<','<<r.inserted<<','<<r.presented<<','<<committed<<'\n';
  }
  if(cohortMode){
   auto* proof=reinterpret_cast<native_cohort::Store*>(base+native_cohort::Offset);native_cohort::Manifest observed{};
   if(native_cohort::read(proof->upstream,observed)){
    maxReceiptMembers=(std::max)(maxReceiptMembers,observed.count);
    if(source.cohort.pending.frame>=observed.frame)maxReceiptAgeFrames=(std::max)(maxReceiptAgeFrames,source.cohort.pending.frame-observed.frame);
   }
  }
  if(pipelineTiming)for(unsigned slot=0;slot<2;++slot){
   const auto packet=fixture->pool->slots[slot].packet;const auto metadata=game_output::metadata(fixture->pool->slots[slot]);
   if(packet.sequence==sampledOutputs[slot]||!output_wire::valid(packet,packet.session,fixture->pool->header.receiver_pid)||!game_output::valid(metadata,source.source.session))continue;
   if(!multi_scene::read(*source.cohort.store,DWORD(packet.source_frame),metadata.source_sequence,*observedSource)||packet.source_state_hash!=observedSource->checksum||packet.published_qpc<observedSource->offered)continue;
   need(pipelineMs.size()<3600,"Fixture timing sample bound");
   pipelineMs.push_back(double(packet.published_qpc-observedSource->offered)*1000/gate.header.frequency);sampledOutputs[slot]=packet.sequence;
  }
  if(!cohortMode||fixture->frameOwnerCount==expectedOwners)fixture->verify(source.cohort.pending.anchor);
  if(frames%120==0)std::cout<<"GATE_PROGRESS frame="<<frames<<" commits="<<gate.header.commits<<" requests="<<gate.header.requests<<" outcome="<<gate.current.outcome<<" invalid="<<gate.header.invalid<<" ready="<<fixture->pool->header.ready<<" output="<<fixture->pool->header.published<<" source="<<source.cohort.pending.sequence<<" selected="<<source.live.store->header.selected<<std::endl;
  if(inserted&&(!cohortMode||fixture->frameOwnerCount==expectedOwners)){if(!first){first=GetTickCount64();firstFrame=frames;}if(lifecycle)++lifecycleCommits[source.ueCohortPhase];
   if(viewport){
    ++viewportCommits[viewportPhase];
    if(!viewportHandle)viewportHandle=fixture->pool->slots[0].packet.handles[0];
    need(fixture->pool->reserved[1]==(recreated?2u:1u)&&fixture->pool->slots[0].packet.handles[0]==viewportHandle,"Viewport-only change recreated native pool");
   }
   ++committed;currentMiss=0;}
  else if(first){++missesAfterReady;++currentMiss;longest=(std::max)(longest,currentMiss);}
  unsigned occupied=0;for(auto& slot:fixture->pool->slots){const LONG state=InterlockedCompareExchange(&slot.state,0,0);occupied+=state==game_output::Writing||state==output_wire::ready||state==output_wire::acquired;}
  maxOccupied=(std::max)(maxOccupied,occupied);
  const auto duration=double(native_gate::now()-start)*1000/gate.header.frequency;elapsed.push_back(duration);
  // Synthetic source cadence only; production waits exclusively on gate events.
  const auto target=start+gate.header.frequency/60;while(native_gate::now()<target)Sleep(1);
 }
 bool disconnectSafe=false;
 if(disconnect&&committed==60){
  HANDLE peer=OpenProcess(PROCESS_TERMINATE|SYNCHRONIZE,FALSE,fixture->pool->header.receiver_pid);
  need(peer!=nullptr,"Owned receiver fault handle");need(TerminateProcess(peer,7)&&WaitForSingleObject(peer,5000)==WAIT_OBJECT_0,"Owned receiver fault completion");CloseHandle(peer);
  source.publish(++frames);const auto before=ledger.suppressed;
  const bool inserted=fixture->frame(source.cohort.pending,depthView.Get(),fixture->target.Get(),false);
  receiver->step(fixture->target.Get());disconnectSafe=!inserted&&ledger.suppressed==before;
  need(disconnectSafe,"Receiver death caused a new commit/suppression");
 }
 const auto& final=source.cohort.pending;
 std::ofstream report(output/L"result.json");
 report<<"{\"viewport_commits\":["<<viewportCommits[0]<<","<<viewportCommits[1]<<","<<viewportCommits[2]<<","<<viewportCommits[3]<<","<<viewportCommits[4]<<"],\"lifecycle_commits\":["<<lifecycleCommits[0]<<","<<lifecycleCommits[1]<<","<<lifecycleCommits[2]<<","<<lifecycleCommits[3]<<","<<lifecycleCommits[4]<<"],\"recreated\":"<<int(recreated)<<",\"final_width\":"<<fixture->w<<",\"final_height\":"<<fixture->h<<",\"final_owner\":"<<final.anchor<<",\"final_revision\":"<<final.revision<<",\"seen_owners\":"<<fixture->seenOwnerCount<<",";

 report<<"\"comparison_draws\":"<<fixture->comparisonDraws<<",";
 report<<"\"disconnect_test\":"<<int(disconnect)<<",\"disconnect_no_commit\":"<<int(disconnectSafe)<<",\"frames\":"<<frames<<",\"commits\":"<<committed<<",\"verified\":"<<fixture->verified<<",\"misses_after_first\":"<<missesAfterReady<<",\"longest_misses\":"<<longest<<",\"suppressed\":"<<ledger.suppressed<<",\"output_generation\":"<<fixture->pool->reserved[1]<<",\"first_commit_frame\":"<<firstFrame<<",\"first_commit_ms\":"<<(first?first-started:0)<<",\"max_occupied_slots\":"<<maxOccupied<<",\"pool_busy\":"<<fixture->pool->header.busy<<",\"max_receipt_members\":"<<maxReceiptMembers<<",\"max_receipt_age_frames\":"<<maxReceiptAgeFrames<<",\"pool_version\":"<<fixture->pool->header.version<<",\"partial\":"<<gate.header.partial<<",\"requests\":"<<gate.header.requests<<",\"invalid\":"<<gate.header.invalid<<",\"timing_ms\":[";
 for(size_t i=0;i<elapsed.size();++i){if(i)report<<',';report<<elapsed[i];}report<<"],\"pipeline_ms\":[";
 for(size_t i=0;i<pipelineMs.size();++i){if(i)report<<',';report<<pipelineMs[i];}report<<"]}";report.close();
 receiver->stop();fixtureReceiver=nullptr;receiver.reset();
 if(viewport)for(auto count:viewportCommits)need(count==12,"Viewport fixture phase incomplete");
 if(lifecycle)for(auto count:lifecycleCommits)need(count==12,"Cohort lifecycle phase incomplete");
 need(committed==targetCommits&&fixture->verified==((lifecycle||viewport)?10u:(replacementMode?6u:2u))&&ledger.suppressed==(replacementMode?LONG(fixture->draws):0)&&!gate.header.partial,"Native coordinator completion/ownership");
 std::cout<<"PASS actual native Acquire/Commit, UE output leases, native effects and explicit qualified owner policy\n";return 0;
}catch(const std::exception& e){std::cerr<<"UE native gate fixture: "<<e.what()<<'\n';return 1;}}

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
#include "simulator_gate.h"
using Microsoft::WRL::ComPtr;
static DWORD WINAPI dispatch(DWORD action,const native_gate::Ticket* t,native_gate::Reply* r){return fixtureReceiver?fixtureReceiver->nativeInsertion(action,t,r):DWORD(native_gate::Result::Original);}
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
  const size_t expected=source->rows.size();
  need(expected>=1 && expected<=64,"Fleet size");
  std::ifstream stream(out.parent_path()/"motion.bin",std::ios::binary|std::ios::ate);
  const auto length=stream.tellg();
  need(length>=0 && length<=512*388 && length%388==0,"Motion length");
  std::vector<Pose> poses(static_cast<size_t>(length)/388);
  if(!poses.empty()){
   stream.seekg(0);
   need(expected==1 && stream.read(reinterpret_cast<char*>(poses.data()),length),"Motion data");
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
  const auto freq=gate.header.frequency;
  const auto ms=[freq](uint64_t delta){return double(delta)*1000.0/double(freq);};
  std::ofstream log(out/"frames.csv");
  log.precision(15);
  HANDLE timer=CreateWaitableTimerExW(nullptr,nullptr,CREATE_WAITABLE_TIMER_HIGH_RESOLUTION,TIMER_ALL_ACCESS);
  need(timer!=nullptr,"High resolution pacing timer");
  log<<"elapsed_ms,pose,outcome,members,cost_ms,frame,start,entered,ready,inserted,presented,source_ms\n";
  const auto boot=native_gate::now();
  uint64_t steady=0;
  unsigned frames=0,full=0,warmBypass=0,steadyBypass=0;
  size_t index=0;
  double first=-1;
  const auto duration=poses.empty()?4000u:poses.back().ms+100u;
  while(frames<3600){
   const auto start=native_gate::now();
   need(ms(start-boot)<58000,"Admission or trial timed out");
   const double elapsed=steady?ms(start-steady):-1.;
   if(elapsed>=duration)break;
   if(!poses.empty()){
    while(index+1<poses.size() && poses[index+1].ms<=elapsed)++index;
    for(unsigned field:{8u,49u,66u,83u})
     memcpy(source->rows[0].data()+field,poses[index].row.data()+field,(field==83?6:16)*sizeof(DWORD));
   }
   source->publish(++frames);
   const bool check=full>=20 && !fixture->verified;
   const bool inserted=fixture->frame(source->cohort.pending,view.Get(),fixture->target.Get(),check);
   receiver->step(fixture->target.Get());
   const auto finish=native_gate::now();
   const auto& r=gate.current;
   log<<elapsed<<','<<index<<','<<r.outcome<<','<<fixture->frameOwnerCount<<','<<ms(finish-start)
      <<','<<r.frame<<','<<r.start<<','<<r.entered<<','<<r.ready<<','<<r.inserted<<','<<r.presented
      <<','<<(poses.empty()?0:poses[index].ms)<<'\n';
   if(inserted && fixture->frameOwnerCount==expected){
    if(!full++)first=ms(finish-boot);
    if(ship_triangle::requested() && !receiver->triangleProbe()){
     if(steady)++steadyBypass;else ++warmBypass;
    }else if(check)fixture->verify(source->cohort.pending.anchor);
   }
   const auto target=start+freq/60;
   const auto now=native_gate::now();
   if(now<target){
    LARGE_INTEGER delay{};
    delay.QuadPart=-1-static_cast<LONGLONG>(ms(target-now)*10000.);
    need(SetWaitableTimer(timer,&delay,0,nullptr,nullptr,FALSE) &&
         WaitForSingleObject(timer,1000)==WAIT_OBJECT_0,"Pacing failed");
   }
   if(!steady && fixture->verified && full>=35)steady=native_gate::now();
  }
  log.close();
  CloseHandle(timer);
  receiver->stop();fixtureReceiver=nullptr;receiver.reset();
  need(steady && frames<3600 && fixture->verified && !gate.header.partial && !gate.header.invalid
       && ledger.suppressed==LONG(fixture->draws),"Incomplete simulator verification");
  std::ofstream report(out/"result.json");
  report<<"{\"first_full_ms\":"<<first<<",\"seen_owners\":"<<fixture->seenOwnerCount
        <<",\"verified\":"<<fixture->verified<<",\"requests\":"<<gate.header.requests
        <<",\"warm_aa_bypass\":"<<warmBypass<<",\"steady_aa_bypass\":"<<steadyBypass
        <<",\"frequency\":"<<freq<<",\"readback_excluded\":true}";
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

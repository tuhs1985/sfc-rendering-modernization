// Standalone receiver worker ONLY. No game callback allocation,waits or file IO.
#pragma once
#include "replacement_transaction.h"
#include "../native_insertion/gate_events.h"
#include "../native_insertion/cohort_contract.h"
#include "game_output_wire.h"
#include "output_target.h"
#include "live_owner_wire.h"
#include <cmath>
#include "../m1_component/m1_present_calibration.h"
struct GameOutputWriter {
 native_gate::Events gateEvents;native_gate::Store* gateStore=nullptr;
 native_cohort::Store* cohortStore=nullptr;native_cohort::Manifest members{};
 sfc_calibration::Reader source;game_output::Pool* pool=nullptr;
 Microsoft::WRL::ComPtr<ID3D11Texture2D> textures[2][3];uint64_t handles[2][3]{};
 bool nativePixels=false,enabled=false,retainReady=false,replacementMode=false,prepared=false;uint64_t session=0;
 BYTE activatedAsset[32]{};float activatedOffset=0;bool identityBound=false;
 void bind(const BYTE (&asset)[32],float offset){check(!identityBound&&std::isfinite(offset),"one late output identity");memcpy(activatedAsset,asset,32);activatedOffset=offset;identityBound=true;}
 // Receiver-worker only. An idle slot has no outstanding native GPU lease.
 // Keep target resources/imports alive when only the retained source changes.
 bool try_rebind(const BYTE (&asset)[32]){
  check(identityBound,"Reactivation needs an initial output identity");
  if(pool){
   check(!pool->header.error&&!pool->header.stopped,"Reactivation needs a live game pool");
   for(auto& slot:pool->slots)if(InterlockedCompareExchange(&slot.state,0,0)!=output_wire::idle)return false;
  }
  memcpy(activatedAsset,asset,32);
  if(pool){memcpy(pool->asset,asset,32);MemoryBarrier();}
  return true;
 }
 ~GameOutputWriter(){if(pool){InterlockedExchange(&pool->header.stopped,1);InterlockedExchange(&pool->header.ready,0);}source.close();}
 void start(){wchar_t mode[2]{};enabled=GetEnvironmentVariableW(L"SFC_D3D9_GAME_OUTPUT",mode,2)==1&&mode[0]==L'1';replacementMode=replacement::requested();
  retainReady=GetEnvironmentVariableW(L"SFC_D3D9_SYNC_BUFFER",mode,2)==1&&mode[0]==L'1';}
 void prepare(ID3D11Device* device,const output_wire::Packet& input,unsigned scale=100){
  check(scale==100||(nativePixels&&(scale==125||scale==150||scale==200)),"Unsupported native output scale");
  if(!enabled||prepared)return;
  check((source.mailbox||source.prepare())&&source.requested,"game pool explicit semantic mapping");
  auto* base=reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset;
  if(native_gate::requested()&&!gateStore){
   gateStore=reinterpret_cast<native_gate::Store*>(base+native_gate::Offset);
   check(native_gate::valid(gateStore->header,source.session,reinterpret_cast<live_owner::Store*>(base+live_owner::Offset)->header.pid),"native gate pool session");
   gateEvents.open(source.session);
   if(native_cohort::requested()){cohortStore=reinterpret_cast<native_cohort::Store*>(base+native_cohort::Offset);check(native_cohort::valid(cohortStore->header,source.session,reinterpret_cast<live_owner::Store*>(base+live_owner::Offset)->header.pid),"Native cohort pool identity");}
  }
  const auto& live=reinterpret_cast<live_owner::Store*>(base+live_owner::Offset)->header;
  const auto game=live.pid;check(game&&live_owner::header_valid(live,source.session),"game pool source PID/session");
  pool=reinterpret_cast<game_output::Pool*>(base+game_output::Offset);
  check(pool->header.magic==0||(output_target::requested()&&game_output::valid(pool->header,source.session,game)&&pool->header.stopped&&!pool->header.error),"game pool fresh or fully retired generation required");
  for(unsigned slot=0;slot<2;++slot)for(unsigned i=0;i<3;++i){
   D3D11_TEXTURE2D_DESC d{};d.Width=(input.width*scale+99)/100;d.Height=(input.height*scale+99)/100;d.MipLevels=d.ArraySize=d.SampleDesc.Count=1;
   d.Format=i?DXGI_FORMAT_R32_FLOAT:DXGI_FORMAT_B8G8R8A8_UNORM;d.BindFlags=D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE;d.MiscFlags=D3D11_RESOURCE_MISC_SHARED;
   hr(device->CreateTexture2D(&d,nullptr,&textures[slot][i]),"game pool GPU texture");
   Microsoft::WRL::ComPtr<IDXGIResource> r;hr(textures[slot][i].As(&r),"game pool shared interface");HANDLE handle=nullptr;hr(r->GetSharedHandle(&handle),"game pool handle");handles[slot][i]=reinterpret_cast<uintptr_t>(handle);
  }
  memset(pool,0,sizeof(*pool));auto& h=pool->header;h.magic=game_output::Magic;h.version=nativePixels?game_output::NativeTargetVersion:game_output::Version;h.bytes=sizeof(*pool);h.game_pid=game;
  if(identityBound)memcpy(pool->asset,activatedAsset,32);
  else {wchar_t asset[66]{};check(GetEnvironmentVariableW(L"SFC_D3D9_ASSET_SHA256",asset,66)==64,"game pool content identity required");
  for(unsigned i=0;i<32;++i){unsigned byte=0;for(unsigned j=0;j<2;++j){const auto c=asset[2*i+j];check((c>=L'0'&&c<=L'9')||(c>=L'a'&&c<=L'f'),"game pool asset hex");byte=byte*16+unsigned(c<=L'9'?c-L'0':c-L'a'+10);}pool->asset[i]=static_cast<BYTE>(byte);}}
  wchar_t offset[64]{};if(!identityBound)check(GetEnvironmentVariableW(L"SFC_D3D9_OFFSET_X",offset,64)>0,"diagnostic world offset required");
  wchar_t multi[2]{};const bool cohort=GetEnvironmentVariableW(L"SFC_D3D9_MULTISCENE",multi,2)==1&&multi[0]==L'1';
  pool->camera_offset[0]=identityBound?activatedOffset:static_cast<float>(_wtof(offset));
  check(std::isfinite(pool->camera_offset[0])&&(cohort?(pool->camera_offset[0]<=0&&pool->camera_offset[0]>=-1e6f):(pool->camera_offset[0]<-1e-5f&&pool->camera_offset[0]>=-1e6f)),"explicit aligned-cohort or camera-left diagnostic offset");
  pool->diagnostic_mode=pool->camera_offset[0]==0?0u:1u;pool->reserved[2]=(cohort?game_output::CohortFlag:0u)|(nativePixels?game_output::NativePixelsFlag:0u); // Union coverage,not a native per-owner picking map.
  pool->reserved[3]=retainReady?1u:0u;
  pool->reserved[1]=output_target::requested()?static_cast<DWORD>(input.resource_epoch):0;
  memcpy(h.session,source.session,16);h.receiver_pid=GetCurrentProcessId();h.host_pid=input.producer_pid;session=input.session;
  if(replacementMode){
   auto* r=reinterpret_cast<replacement::Store*>(base+replacement::Offset);
   check(replacement::valid(r,source.session,game),"replacement ledger capability");InterlockedExchange(&r->renderer_capable,1);
  }
  check(game_output::valid(h,source.session,game),"game pool header");prepared=true;InterlockedExchange(&h.ready,1);
 }
 bool retire(){
  if(!enabled||!pool)return true;
  check(output_target::requested(),"Fixed-target game pool cannot change generations");
  if(!InterlockedCompareExchange(&pool->header.stopped,0,0))return false;
  check(!pool->header.error,"Failed GPU read drain cannot retire output resources");
  InterlockedExchange(&pool->header.ready,0);
  for(auto& slot:textures)for(auto& image:slot)image.Reset();
  memset(handles,0,sizeof(handles));pool=nullptr;prepared=false;return true;
 }
 int reserve(const output_wire::Packet& input,const game_output::Metadata& metadata){
  check(prepared&&pool,"game pool must be prepared before reserving");
  if(cohortStore){auto* base=reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset;auto* catalog=reinterpret_cast<multi_scene::Store*>(base+multi_scene::Offset);multi_scene::Frame snapshot{};
   if(!native_cohort::read(cohortStore->upstream,members)||members.output!=input.sequence||members.frame!=input.source_frame||members.anchor!=input.owner||members.revision!=input.revision||members.sequence!=metadata.source_sequence||members.hash!=input.source_state_hash||
      !multi_scene::read(*catalog,members.frame,members.sequence,snapshot)||!native_cohort::qualifies(members,*catalog,snapshot))return -1;
  }
  if(!game_output::valid(metadata,source.session))return -1; // Bootstrap is never displayed.
  check(input.session==session&&input.producer_pid==pool->header.host_pid,"game pool source identity changed");
  // Buffered presentation still needs READY images;never replace one before
  // the game acquires it. Busy skips this publication,never waits on SFC.
  int slot=game_output::reserve(*pool,retainReady);if(slot<0)return -1;
  return slot;
 }
 int copy(ID3D11Device* device,ID3D11DeviceContext* context,const output_wire::Packet& input,const game_output::Metadata& metadata,ID3D11Texture2D* const (&images)[3]){
  prepare(device,input);const int slot=reserve(input,metadata);if(slot<0)return -1;
  for(unsigned i=0;i<3;++i)context->CopyResource(textures[slot][i].Get(),images[i]);
  return slot;
 }
 void publish(int slot,output_wire::Packet packet,const game_output::Metadata& metadata){
  if(slot<0)return;
  // Standalone comparison ONLY:the gameplay runner explicitly removes this
  // fixture switch. Delay occurs outside SFC after the real GPU copy finishes.
  wchar_t fixtureDelay[2]{};
  if(native_gate::requested()&&GetEnvironmentVariableW(L"SFC_NATIVE_GATE_FIXTURE_DELAYS",fixtureDelay,2)==1&&fixtureDelay[0]==L'1'){
   if(packet.source_frame%37==0)Sleep(32);else if(packet.source_frame%19==0)Sleep(12);
  }
  auto& out=pool->slots[slot];packet.producer_pid=GetCurrentProcessId();packet.resource_epoch=game_output::slot_epoch(pool->reserved[1],static_cast<unsigned>(slot));
  memcpy(packet.handles,handles[slot],sizeof(packet.handles));packet.checksum=output_wire::checksum(packet);
  if(replacementMode){
   auto* base=reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset;
   auto* r=reinterpret_cast<replacement::Store*>(base+replacement::Offset);replacement::Receipt receipt{};replacement::Control control{};
   if(!replacement::valid(r,source.session,pool->header.game_pid)||!replacement::sample(*r,static_cast<DWORD>(packet.source_frame),receipt)||!replacement::read(r->control,control)){
    InterlockedExchange(&out.state,output_wire::idle);return;
   }
   replacement::Binding binding{};binding.output=packet.sequence;binding.sourceSequence=metadata.source_sequence;binding.stateHash=packet.source_state_hash;
   binding.frame=static_cast<DWORD>(packet.source_frame);binding.generation=receipt.generation;binding.owner=packet.owner;binding.revision=packet.revision;binding.epoch=control.epoch;
   replacement::write(r->output[slot],binding);
  }
  out.packet=packet;game_output::metadata(out,metadata);
  if(cohortStore)native_cohort::write(cohortStore->slots[slot],members);
  if(gateStore){gateStore->header.ready[slot]={packet.sequence,native_gate::now()};}
  InterlockedIncrement(&pool->header.published);InterlockedExchange(&out.state,output_wire::ready);
  if(gateStore)SetEvent(gateEvents.ready);
 }
};

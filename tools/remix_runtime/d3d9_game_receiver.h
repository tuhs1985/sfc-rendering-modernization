// Exact-current-frame additive display. Shared GPU leases,NO stale-image hold.
// Imports happen on an owned worker;immediate context is render-thread-only.
#pragma once
#include "../d3d9_proof/game_output_wire.h"
#include "../d3d9_proof/output_target.h"
#include "../d3d9_proof/live_owner_wire.h"
#include "../d3d9_proof/camera_left.h"
#include "ship_triplet_compositor.h"
#include "ship_scene_depth.h"
#include "scene_frame_buffer.h"
#include "game_gpu_read_lease.h"
#include "replacement_presentation.h"
#include "../d3d9_proof/multi_scene_wire.h"
#include "../d3d9_proof/pipeline_mode.h"
#include "../native_foreground/shield_controller.h"
#include "../native_insertion/observer.h"
#include "../native_insertion/gate_wait.h"
#include "../native_insertion/gate_diagnostics.h"
#include "ship_replacement_compositor.h"
#ifdef SFC_INTERIOR_AA
#include "ship_interior_aa.h"
#endif
#include "../../src/rendering/ue/ue_spatial.h"
#include "../native_insertion/cohort_contract.h"
#include <thread>
#include <atomic>
namespace d3d9_game {
class Receiver {
 static bool wantsComparison(){wchar_t value[2]{};return GetEnvironmentVariableW(L"SFC_UE_COMPARISON",value,2)==1&&value[0]==L'1';}
 static bool wantsBuffer(){wchar_t value[2]{};return GetEnvironmentVariableW(L"SFC_D3D9_SYNC_BUFFER",value,2)==1&&value[0]==L'1';}
 struct Source:sfc_calibration::Reader{~Source(){close();}};
 return_path::Mapping& mapping;Source source;game_output::Pool* pool=nullptr;
 Microsoft::WRL::ComPtr<ID3D11Device> device;Microsoft::WRL::ComPtr<ID3D11DeviceContext> context;
 ship_triplet::Compositor compositor;ship_scene_depth::Source depth;
 struct Import {Microsoft::WRL::ComPtr<ID3D11Texture2D> textures[3];Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> views[3];Microsoft::WRL::ComPtr<ID3D11Query> query;game_gpu::ReadLease lease;output_wire::Packet identity{};std::atomic<bool> ready{false},held{false};bool pending=false;};
 Import imported[2];std::atomic<bool> stopping{false};std::thread worker;HANDLE receiver=nullptr;
 DWORD thread=GetCurrentThreadId();sfc_calibration::Snapshot snapshot{};
 const bool nativeSize=output_target::requested();DWORD targetWidth=1920,targetHeight=1080,targetGeneration=0;
 output_target::Store* targetStore=nullptr;output_target::Notice targetNotice{};
 bool buffered=false;const bool diagnosticTiming=!pipeline_mode::play_session();std::unique_ptr<scene_frame_buffer::History> history;synchronized_frame::Store* bufferAudit=nullptr;
 Microsoft::WRL::ComPtr<ID3D11DeviceContext4> fencedContext;
 multi_scene::Store* cohort=nullptr;multi_scene::Frame cohortFrame{};
 bool replacementMode=false;replacement::Store* replacementLedger=nullptr;std::unique_ptr<replacement::Presentation> presentation;
 DWORD replacementEpoch=0;
 std::unique_ptr<native_foreground::ShieldController> foreground;
 std::unique_ptr<native_insertion::Observer> insertionProbe;
 bool nativeGateMode=false;native_gate::Store* gateStore=nullptr;native_gate::Events gateEvents;
 const bool comparisonCalibration=wantsComparison();
 const bool admissionDiagnostics=native_gate_diagnostics::requested();
 replacement::Store* nativePassiveLedger=nullptr;
 std::unique_ptr<ship_replacement::DepthCompositor> nativeCompositor;
 int gateSlot=-1;uint64_t gateToken=0,nextGateToken=0;native_gate::Ticket gateTicket{};live_owner::Row gateRow{};
 std::atomic<HANDLE> gatePeer{nullptr};
 std::unique_ptr<ship_triangle::Pass> coverage;
 bool coverageRequested=false,coverageSelected=false;
#ifdef SFC_INTERIOR_AA
 ship_interior::Pass interior;
 UINT interiorMode=0;
 // The window owns the mapping. Read only the optional AA extension and
 // acknowledge only after a successful replacement draw, never on admission.
 struct LiveAA {
  volatile LONG* words=nullptr;
  LONG request=0;
  ~LiveAA(){if(words)UnmapViewOfFile(const_cast<LONG*>(words));}
  void attach(){
   wchar_t name[96]{},flag[2]{};
   constexpr wchar_t prefix[]=L"Local\\SFCUEAppearance-";
   constexpr size_t n=_countof(prefix)-1;
   if(GetEnvironmentVariableW(L"SFC_UE_LIVE_AA",flag,2)!=1||flag[0]!=L'1'||
      GetEnvironmentVariableW(L"SFC_UE_APPEARANCE_LIVE",name,96)!=n+32||wcsncmp(name,prefix,n))return;
   DWORD token[4]{};
   for(size_t i=0;i<32;++i){
    const wchar_t ch=name[n+i];
    if(!(ch>=L'0'&&ch<=L'9')&&!(ch>=L'a'&&ch<=L'f'))return;
    token[i/8]=token[i/8]*16+DWORD(ch<=L'9'?ch-L'0':ch-L'a'+10);
   }
   HANDLE h=OpenFileMappingW(FILE_MAP_READ|FILE_MAP_WRITE,FALSE,name);
   if(!h)return;
   auto* p=static_cast<LONG*>(MapViewOfFile(h,FILE_MAP_READ|FILE_MAP_WRITE,0,0,131392));
   CloseHandle(h);
   if(!p)return;
   if(p[0]!=0x31414c55||p[1]!=1||p[2]!=131392||!p[3]||memcmp(p+4,token,16)){
    UnmapViewOfFile(p);return;
   }
   words=p;
  }
  LONG read()const{
   if(!words||words[12])return 0;
   const LONG value=words[13];
   return value>=0x41410000&&value<=0x41410005?value:0;
  }
 } liveAA;
 void selectLiveAA(){
  const LONG value=liveAA.read();
  if(!value||value==liveAA.request)return;
  coverageRequested=(value&1)!=0;
  const UINT desired=UINT(value&6)>>1;
  if(desired!=interiorMode){
   if(!interior.init(device.Get(),desired)){
    interiorMode=0;liveAA.request=value;return;
   }
   interiorMode=desired;
  }
  liveAA.request=value;
 }
 bool filteredLease=false;
 ship_interior::Lens filterLens(const ship_triplet::Key& key,UINT scale)const{
  sfc_source_view::Row raw{};memcpy(raw.data(),gateRow.data(),sizeof(raw));
  sfc_source_view::Pose pose{};
  if(!sfc_source_view::pose(raw,pose))return {};
  const auto& p=pose.projection;
  if(p[0]<=0||p[5]<=0||p[10]>-1||p[11]>=0||p[12]!=0||p[13]!=0||p[14]!=-1||p[15]!=0)return {};
  return {float(.5*(std::min)(p[0]*((key.viewport[2]*scale+99)/100),
                              p[5]*((key.viewport[3]*scale+99)/100))),float(-p[10]),0};
 }
#endif
 bool cohortGate=false,cohortWrites=false;DWORD cohortAttempt=0;native_cohort::Store* cohortProof=nullptr;native_cohort::Manifest cohortMembers{};
 void finishCohortLease(){if(gateSlot<0)return;imported[gateSlot].held.store(false,std::memory_order_release);if(!cohortWrites)InterlockedExchange(&pool->slots[gateSlot].state,output_wire::idle);gateSlot=-1;gateToken=0;cohortWrites=false;}
 void gateCancel(){if(gateSlot>=0){imported[gateSlot].held.store(false,std::memory_order_release);InterlockedExchange(&pool->slots[gateSlot].state,output_wire::idle);gateSlot=-1;gateToken=0;}}
 bool gateSource(const native_gate::Ticket& t){
  return cohort&&multi_scene::read(*cohort,t.frame,t.sequence,cohortFrame)&&native_cohort::retainedRow(cohortFrame,t,gateRow);
 }
 bool gateTry(const native_gate::Ticket& t){
  if(stopping.load()||!game_output::valid(pool->header,source.session,GetCurrentProcessId())||!pool->header.ready||pool->header.stopped||pool->header.error)return false;
  for(unsigned i=0;i<2;++i){auto& item=imported[i];auto& wire=pool->slots[i];
   if(!item.ready.load(std::memory_order_acquire)||item.lease.pending()||
      InterlockedCompareExchange(&wire.state,output_wire::acquired,output_wire::ready)!=output_wire::ready)continue;
   const auto p=wire.packet;const auto meta=game_output::metadata(wire);
   const bool joined=cohortGate?(game_output::valid(meta,source.session)&&meta.source_sequence==t.sequence&&p.owner==cohortFrame.anchor&&p.revision==cohortFrame.revision&&p.source_frame==t.frame&&p.source_state_hash==t.hash&&
       native_cohort::read(cohortProof->slots[i],cohortMembers)&&cohortMembers.output==p.sequence&&
       (p.version_value==output_wire::ComparisonVersion?
          (std::isfinite(cohortMembers.comparisonViewX)&&cohortMembers.comparisonViewX<0):cohortMembers.comparisonViewX==0)&&
       native_cohort::qualifies(cohortMembers,*cohort,cohortFrame)):game_output::matches(p,meta,gateRow.data(),source.session,t.hash,t.sequence);
   const bool identity=output_wire::valid(p,p.session,pool->header.receiver_pid,nativeGateMode&&comparisonCalibration)&&p.width==targetWidth&&p.height==targetHeight&&pool->reserved[1]==targetGeneration&&p.resource_epoch==game_output::slot_epoch(targetGeneration,i)&&
       !memcmp(p.handles,item.identity.handles,sizeof(p.handles))&&joined&&
       gateStore->header.ready[i].sequence==p.sequence&&gateStore->header.ready[i].qpc>=t.offered;
   if(identity){gateSlot=static_cast<int>(i);gateToken=++nextGateToken;gateTicket=t;if(cohortGate)item.held.store(true,std::memory_order_release);
    gateStore->current.ready=gateStore->header.ready[i].qpc;gateStore->current.resourceEpoch=DWORD(p.resource_epoch);return true;}
   if(p.source_frame<t.frame)InterlockedIncrement(&gateStore->header.stale);else InterlockedIncrement(&gateStore->header.invalid);
   InterlockedExchange(&wire.state,output_wire::idle);
  }return false;
 }
 void replacementControl(replacement::Mode mode,const live_owner::Row* row=nullptr,DWORD frame=0,DWORD reason=UINT32_MAX){
  if(!replacementLedger)return;replacement::Control c{};replacement::read(replacementLedger->control,c);
  c.mode=mode;c.epoch=replacementEpoch;c.permit=mode==replacement::Active?frame+1:0;
  if(reason!=UINT32_MAX){c.reason=reason;if(reason&&(reason&~replacement::Terminal)!=replacement::Shutdown)InterlockedExchange(&replacementLedger->recovery_reason,static_cast<LONG>(reason));}
  if(row){c.owner=(*row)[1];c.revision=(*row)[7];c.model=(*row)[5];c.source=(*row)[6];c.thread=thread;}
  c.expires=replacement::now()+mapping.state->qpcFrequency/20;replacement::write(replacementLedger->control,c);
 }
 void replacementStep(ID3D11RenderTargetView* target){
  if(!replacementLedger||!presentation||!target||GetCurrentThreadId()!=thread){replacementControl(replacement::Recovering);return;}
  if(!replacement::valid(replacementLedger,source.session,GetCurrentProcessId()))throw std::runtime_error("Replacement ledger changed");
  auto& tx=*presentation;Microsoft::WRL::ComPtr<ID3D11Resource> resource;target->GetResource(&resource);
  struct ForegroundRetain {Receiver* self;~ForegroundRetain(){if(self->foreground&&self->presentation){auto& h=self->presentation->history;
   self->foreground->retain(0,h.slot(0).valid?h.slot(0).row[2]:0,h.slot(1).valid?h.slot(1).row[2]:0);}}} foregroundRetain{this};
  Microsoft::WRL::ComPtr<ID3D11Texture2D> back;if(FAILED(resource.As(&back))){replacementControl(replacement::Recovering);return;}
  const auto time=replacement::now();replacement::Control control{};
  if(!replacement::read(replacementLedger->control,control)||control.mode>replacement::NativeFallback){replacementControl(replacement::Recovering,nullptr,0,replacement::ResourceFailure|replacement::Terminal);control.mode=replacement::Recovering;}
  sfc_calibration::Snapshot current{};const live_owner::Row* row=nullptr;uint64_t hash=0;
  bool sourceGood=sfc_calibration::read(source.mailbox,current);
  auto* base=reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset;
  auto* live=reinterpret_cast<live_owner::Store*>(base+live_owner::Offset);
  const auto chosen=static_cast<uint64_t>(InterlockedCompareExchange64(&live->header.selected,0,0));
  if(sourceGood)for(const auto& r:current.owner)if(r[1]==DWORD(chosen)&&r[7]==DWORD(chosen>>32)&&r[2]==current.frame&&r[4]==1&&r[48]==1&&r[47]==thread&&!r[42]&&!r[43]&&!r[44]){row=&r;break;}
  sourceGood=row&&live_owner::header_valid(live->header,source.session)&&live->header.pid==GetCurrentProcessId()&&
    !frame_ingress::state(&live->header.stopped)&&static_cast<DWORD>(frame_ingress::state(&live->header.bad_frame))!=current.frame;
  if(sourceGood&&cohort&&multi_scene::read(*cohort,current.frame,live_owner::sequence(*row),cohortFrame))hash=cohortFrame.checksum;else sourceGood=false;
  replacement::Receipt receipt{};const auto nativeFrame=static_cast<DWORD>(InterlockedCompareExchange(&replacementLedger->native_frame,0,0));
  const bool hasReceipt=replacement::sample(*replacementLedger,nativeFrame,receipt)&&receipt.thread==thread;
  const bool intact=hasReceipt&&!(receipt.flags&replacement::Suppressed);
  const bool healthy=!replacementLedger->native_stop&&game_output::valid(pool->header,source.session,GetCurrentProcessId())&&pool->header.ready&&!pool->header.error&&!pool->header.stopped&&
    return_path::read(mapping.state->armed)&&return_path::read(mapping.state->enabled)&&!return_path::read(mapping.state->stop);
  // Menus/initial source discovery are entirely native. Missing bootstrap data
  // must not latch recovery before replacement has ever been armed.
  if(control.mode==replacement::Priming&&(!healthy||!hasReceipt||!sourceGood)){
   if(!replacementLedger->suppressed)tx.native(back.Get(),nativeFrame,time);depth.discardFrame();return;
  }
  if(control.mode==replacement::LatchedOriginal){depth.discardFrame();return;}
  if(control.mode==replacement::NativeFallback){
   // A real intact source frame has already acknowledged recovery. Keep drawing
   // native while probing the existing retained renderer;never rebuild the ship.
   InterlockedIncrement(&replacementLedger->native_presentations);
   if(intact){
    tx.native(back.Get(),nativeFrame,time);
    if(healthy&&sourceGood&&replacementLedger->native_capable&&replacementLedger->renderer_capable){
     ++control.generation;control.mode=replacement::Priming;control.permit=0;control.reason=0;
     replacement::write(replacementLedger->control,control);tx.discard();tx.policy.mode=replacement::Priming;
     replacementControl(replacement::Priming,row,current.frame,0);
    }
   }
   if(cohort&&nativeFrame)InterlockedExchange(&cohort->header.closed_frame,static_cast<LONG>(nativeFrame-1));
   depth.discardFrame();return;
  }
  if(control.mode==replacement::Recovering||!healthy||!hasReceipt||!sourceGood||
     (control.mode==replacement::Active&&(!row||control.owner!=(*row)[1]||control.revision!=(*row)[7]||control.model!=(*row)[5]||control.source!=(*row)[6]||
       receipt.flags&replacement::Invalid||((receipt.flags&replacement::Seen)&&!(receipt.flags&replacement::Suppressed))))){
   if(control.mode==replacement::Priming&&intact){tx.native(back.Get(),current.frame,time);depth.discardFrame();return;}
   DWORD reason=control.reason;
   if(replacementLedger->native_stop||return_path::read(mapping.state->stop)||!return_path::read(mapping.state->enabled))reason=replacement::Shutdown|replacement::Terminal;
   else if(control.mode!=replacement::Recovering){
    if(!healthy)reason=replacement::RendererUnavailable;
    else if(!hasReceipt||!sourceGood)reason=replacement::SourceGap;
    else if(receipt.flags&replacement::Invalid||((receipt.flags&replacement::Seen)&&!(receipt.flags&replacement::Suppressed)))reason=replacement::NativeRefusal;
    else reason=replacement::IdentityChange;
   }
   replacementControl(replacement::Recovering,nullptr,0,reason);tx.policy.mode=replacement::Recovering;tx.discard();
   if(intact){tx.native(back.Get(),nativeFrame,time);tx.policy.nativeRecovery((reason&replacement::Terminal)!=0);replacementControl(tx.policy.mode);InterlockedIncrement(&replacementLedger->recovered);InterlockedExchange(&replacementLedger->native_restored_frame,static_cast<LONG>(nativeFrame));}
   else if(tx.policy.complete)tx.show(back.Get());
   depth.discardFrame();return;
  }
  bool committed=false,canary=false,hadPrevious=false;
  // Newest eligible source first. Composition changes ONLY that pending texture.
  const unsigned first=tx.history.slot(0).row[2]>=tx.history.slot(1).row[2]?0u:1u;
  for(unsigned pass=0;pass<2&&!committed;++pass){const unsigned index=first^pass;auto& f=tx.history.slot(index);auto& r=tx.receipts[index];
   if(!f.valid||f.row[2]>=current.frame)continue;hadPrevious=true;
   if(time<f.captured||time-f.captured>mapping.state->qpcFrequency/20||r.flags&replacement::Invalid){f.valid=false;continue;}
   if(control.mode==replacement::Active&&f.row[2]>tx.committedFrame&&r.generation==control.generation&&!(r.flags&(replacement::Seen|replacement::Suppressed))){tx.commit(index,time);committed=true;break;}
   for(unsigned slot=0;slot<2;++slot){auto& item=imported[slot];auto& wire=pool->slots[slot];
    if(!item.ready.load(std::memory_order_acquire)||item.pending||item.lease.pending()||
      InterlockedCompareExchange(&wire.state,output_wire::acquired,output_wire::ready)!=output_wire::ready)continue;
    const auto packet=wire.packet;const auto metadata=game_output::metadata(wire);const auto& expected=item.identity;
    const bool resourceGood=output_wire::valid(packet,expected.session,pool->header.receiver_pid)&&packet.scene_hash==expected.scene_hash&&packet.resource_epoch==expected.resource_epoch&&
      packet.width==1920&&packet.height==1080&&memcmp(packet.handles,expected.handles,sizeof(packet.handles))==0;
    if(!resourceGood){InterlockedIncrement(&pool->stats.invalid);InterlockedExchange(&wire.state,output_wire::idle);continue;}
    if(!game_output::matches(packet,metadata,f.row.data(),source.session,f.stateHash,live_owner::sequence(f.row))){
     InterlockedExchange(&wire.state,packet.source_frame>tx.committedFrame?output_wire::ready:output_wire::idle);continue;
    }
    if(foreground&&!foreground->frameGood(r)){f.valid=false;InterlockedExchange(&wire.state,output_wire::idle);break;}
    if(control.mode==replacement::Priming){canary=true;InterlockedExchange(&wire.state,output_wire::idle);break;}
    replacement::Binding binding{};
    if(f.row[2]<=tx.committedFrame||!replacement::read(replacementLedger->output[slot],binding)||
       !replacement::bindingMatches(binding,r,packet.sequence,metadata.source_sequence,f.stateHash,replacementEpoch)){
      InterlockedIncrement(&pool->stats.invalid);InterlockedExchange(&wire.state,output_wire::idle);continue;
    }
    ship_triplet::Key key{};memcpy(key.session,source.session,16);memcpy(key.sourceSession,source.session,16);memcpy(key.asset,pool->asset,32);
    key.owner=packet.owner;key.objectId=packet.owner;key.revision=packet.revision;key.frame=DWORD(packet.source_frame);key.pose=key.camera=packet.source_state_hash;
    key.width=1920;key.height=1080;key.resourceEpoch=DWORD(packet.resource_epoch);key.depthConvention=1;key.sourcePid=GetCurrentProcessId();
    float viewport[4]{};memcpy(viewport,f.row.data()+83,16);bool good=true;
    for(unsigned i=0;i<4;++i){good&=std::isfinite(viewport[i])&&viewport[i]>=0&&viewport[i]<=1920&&fabs(viewport[i]-round(viewport[i]))<.001f;if(good)key.viewport[i]=static_cast<DWORD>(viewport[i]);}
    ID3D11ShaderResourceView* views[]={item.views[0].Get(),item.views[1].Get(),item.views[2].Get()};const D3D11_VIEWPORT full{0,0,1920,1080,0,1};
    native_viewport::Mapping nativeMap{};bool composed=false;
    if(good){if(foreground){if(native_viewport::mapping(key.width,key.height,key.viewport,nativeMap))
      composed=foreground->assemble(r,f.colorTarget.Get(),f.foregroundDepth.Get(),views,key.objectId,nativeMap.origin,nativeMap.scale);
     }else composed=compositor.draw(f.colorTarget.Get(),views,key,full,f.depthView.Get());}
    if(!composed){
      f.valid=false;replacementControl(replacement::Recovering,nullptr,0,replacement::ResourceFailure);InterlockedExchange(&wire.state,output_wire::idle);break;
    }
    try{item.lease.signal(fencedContext.Get());}catch(...){f.valid=false;replacementControl(replacement::Recovering,nullptr,0,replacement::ResourceFailure);InterlockedExchange(&pool->header.error,1);break;}
    tx.commit(index,time);committed=true;pool->stats.frame=key.frame;InterlockedIncrement(&replacementLedger->committed);InterlockedIncrement(&pool->stats.drawn);InterlockedIncrement(&mapping.state->drawCount);break;
   }
  }
  auto* nativeDepth=depth.finish(current.frame,1920,1080);
  if(control.mode==replacement::Priming){
   tx.native(back.Get(),current.frame,time);
   if(canary&&replacementLedger->native_capable&&replacementLedger->renderer_capable&&nativeDepth&&(!foreground||foreground->frameGood(receipt))){
    ++control.generation;control.mode=replacement::Active;control.reason=0;replacement::write(replacementLedger->control,control);tx.policy.mode=replacement::Active;tx.discard();
    if(replacementLedger->recovered)InterlockedIncrement(&replacementLedger->rearmed);
   }
  }else if(!committed&&(hadPrevious||(foreground&&tx.policy.complete&&uint64_t(tx.committedFrame)+1<current.frame))){
   // 50ms qualifies a PENDING input above. An already complete whole picture
   // has the separately approved two-presentation hold; it is never composited
   // onto newer native pixels. Do not turn a slow presentation into two misses.
   if(tx.policy.miss()){InterlockedIncrement(&replacementLedger->repeated);replacementLedger->repeat_max=(std::max)(static_cast<LONG>(replacementLedger->repeat_max),static_cast<LONG>(tx.policy.repeats));if(tx.policy.mode==replacement::Recovering)replacementControl(replacement::Recovering,nullptr,0,replacement::OutputMiss);}
  }
  replacement::Control latest{};replacement::read(replacementLedger->control,latest);
  const bool foregroundMissing=foreground&&latest.mode==replacement::Active&&(receipt.flags&replacement::Suppressed)&&!foreground->frameGood(receipt);
  if(latest.mode!=replacement::Recovering&&nativeDepth){
   if(receipt.generation==latest.generation&&!foregroundMissing){const unsigned index=tx.freeSlot();tx.history.captureAt(index,back.Get(),nativeDepth,*row,time,hash);tx.receipts[index]=receipt;}
   replacementControl(static_cast<replacement::Mode>(latest.mode),row,current.frame);
  }else if(!nativeDepth)replacementControl(replacement::Recovering,nullptr,0,replacement::DepthGap);
  const DWORD oldest=tx.oldest();if(cohort)InterlockedExchange(&cohort->header.closed_frame,static_cast<LONG>(oldest?oldest-1:current.frame));
  if(tx.policy.complete)tx.show(back.Get());
 }
 void resetHistory(){if(history)history->reset();}
 void audit(synchronized_frame::Audit a){if(bufferAudit)synchronized_frame::append(*bufferAudit,a);}
 void imports(){
  try{while(!stopping.load()){
   if(nativeSize&&pool->reserved[1]!=targetGeneration){Sleep(1);continue;}
   if(InterlockedCompareExchange(&pool->header.ready,0,0)&&game_output::valid(pool->header,source.session,GetCurrentProcessId())){
    if(!receiver){receiver=OpenProcess(SYNCHRONIZE,FALSE,pool->header.receiver_pid);if(!receiver)throw std::runtime_error("D3D9 receiver lifetime");gatePeer.store(receiver,std::memory_order_release);}
    if(InterlockedCompareExchange(&pool->header.stopped,0,0))break;
    if(WaitForSingleObject(receiver,0)!=WAIT_TIMEOUT){InterlockedExchange(&pool->header.ready,0);InterlockedExchange(&pool->header.stopped,1);break;}
    for(unsigned slot=0;slot<2;++slot){auto& item=imported[slot];auto& wire=pool->slots[slot];
     if(item.ready.load(std::memory_order_acquire)){
      if(buffered&&!item.held.load(std::memory_order_acquire)&&item.lease.retire()){InterlockedIncrement(reinterpret_cast<volatile LONG*>(&pool->reserved[0]));InterlockedExchange(&wire.state,output_wire::idle);}
      continue;
     }
     if(InterlockedCompareExchange(&wire.state,output_wire::acquired,output_wire::ready)!=output_wire::ready)continue;
     try{const auto p=wire.packet;
      if(!game_output::valid_layout(*pool)||!output_wire::valid(p,p.session,pool->header.receiver_pid,nativeGateMode&&comparisonCalibration)||p.width!=targetWidth||p.height!=targetHeight||p.resource_epoch!=game_output::slot_epoch(targetGeneration,slot))throw std::runtime_error("D3D9 imported descriptor/generation");
      Microsoft::WRL::ComPtr<IDXGIDevice> dx;Microsoft::WRL::ComPtr<IDXGIAdapter> adapter;DXGI_ADAPTER_DESC desc{};
      ship_triplet::checked(device.As(&dx),"game GPU interface");ship_triplet::checked(dx->GetAdapter(&adapter),"game GPU");ship_triplet::checked(adapter->GetDesc(&desc),"game GPU identity");
      if(desc.AdapterLuid.LowPart!=p.luid_low||desc.AdapterLuid.HighPart!=p.luid_high)throw std::runtime_error("D3D9/game GPU mismatch");
      for(unsigned i=0;i<3;++i){ship_triplet::checked(device->OpenSharedResource(reinterpret_cast<HANDLE>(static_cast<uintptr_t>(p.handles[i])),IID_PPV_ARGS(&item.textures[i])),"game shared image");
       D3D11_TEXTURE2D_DESC d{};item.textures[i]->GetDesc(&d);
       if(d.Width!=sfc_spatial::extent(p.width)||d.Height!=sfc_spatial::extent(p.height)||d.Format!=(i?DXGI_FORMAT_R32_FLOAT:DXGI_FORMAT_B8G8R8A8_UNORM)||d.MipLevels!=1||d.ArraySize!=1||d.SampleDesc.Count!=1)throw std::runtime_error("game shared image shape");
       ship_triplet::checked(device->CreateShaderResourceView(item.textures[i].Get(),nullptr,&item.views[i]),"game image view");
      }
      if(buffered)item.lease.prepare(device.Get());
      else{D3D11_QUERY_DESC q{D3D11_QUERY_EVENT,0};ship_triplet::checked(device->CreateQuery(&q,&item.query),"game GPU lease fence");}item.identity=p;
      item.ready.store(true,std::memory_order_release);
      InterlockedExchange(&wire.state,nativeGateMode?output_wire::ready:output_wire::idle);
      if(nativeGateMode)SetEvent(gateEvents.ready);
     }catch(...){InterlockedExchange(&wire.state,output_wire::idle);throw;}
    }
   }
   if(coverage)coverage->poll();
   Sleep(1);
  }
  if(nativeGateMode){
   const auto until=GetTickCount64()+2000;bool pending=false;
   do{pending=false;for(unsigned i=0;i<2;++i){auto& item=imported[i];if(item.lease.pending()){
     if(item.lease.retire())InterlockedExchange(&pool->slots[i].state,output_wire::idle);else pending=true;}}
    if(pending&&GetTickCount64()<until)Sleep(1);else break;
   }while(true);
   if(pending)throw std::runtime_error("Native insertion GPU read drain incomplete");
  }
  }catch(...){InterlockedIncrement(&pool->stats.resource_failed);InterlockedExchange(&pool->header.error,1);
   if(nativeGateMode){if(gateStore){native_gate::terminal(*gateStore,native_gate::TerminalReason::OutputResourceFailure,0);SetEvent(gateEvents.stop);}
    // This session cannot restart. Preserve the fixed imported resources on a
    // terminal failure;no unsafe slot ACK or hot-path rollback is attempted.
    for(auto& item:imported){item.lease.retainOnTerminalFailure();for(auto& view:item.views)view.Detach();for(auto& texture:item.textures)texture.Detach();}
    nativeCompositor.release();
   }
  }
 }
public:
#ifdef SFC_STANDALONE_TRIANGLE_PROBE
 const ship_triangle::Pass* triangleProbe()const{return coverageSelected?coverage.get():nullptr;}
#endif
 Receiver(return_path::Mapping& m,ID3D11Device* d,ID3D11Texture2D* back=nullptr):mapping(m),device(d),compositor(d,true,true,wantsBuffer()),depth(d,ship_scene_depth::data(m)){
  if(d->GetCreationFlags()&D3D11_CREATE_DEVICE_SINGLETHREADED)throw std::runtime_error("Game device disallows worker imports");
  if(!source.prepare()||!source.requested)throw std::runtime_error("Explicit semantic source required for D3D9 insertion");
  pool=reinterpret_cast<game_output::Pool*>(reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset+game_output::Offset);d->GetImmediateContext(&context);
  if(nativeSize){
   if(!back)throw std::runtime_error("Native output requires an actual game target");
   D3D11_TEXTURE2D_DESC shape{};back->GetDesc(&shape);targetWidth=shape.Width;targetHeight=shape.Height;
   targetGeneration=static_cast<DWORD>(return_path::read(mapping.state->epoch)+1);
   if(!targetGeneration||targetGeneration>INT32_MAX)throw std::runtime_error("Native target generation exhausted");
   auto* base=reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset;targetStore=reinterpret_cast<output_target::Store*>(base+output_target::Offset);
   targetNotice.pid=GetCurrentProcessId();memcpy(targetNotice.session,source.session,16);targetNotice.observed=native_gate::now();
   targetNotice.width=targetWidth;targetNotice.height=targetHeight;targetNotice.device=targetNotice.generation=targetGeneration;
   output_target::publish(*targetStore,targetNotice);
  }
  nativeGateMode=native_gate::requested();replacementMode=replacement::requested()&&!native_insertion::requested()&&!nativeGateMode;buffered=wantsBuffer();if(buffered){
   ship_triplet::checked(context.As(&fencedContext),"Buffered game context fence support");
   if(!back)throw std::runtime_error("Buffered scene requires explicit game target");
   auto* base=reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset;bufferAudit=reinterpret_cast<synchronized_frame::Store*>(base+synchronized_frame::Offset);
   auto& h=bufferAudit->header;
   if(!h.magic){memset(bufferAudit,0,sizeof(*bufferAudit));h.magic=synchronized_frame::Magic;h.version=1;h.bytes=sizeof(*bufferAudit);h.pid=GetCurrentProcessId();memcpy(h.session,source.session,16);}
   else if(h.magic!=synchronized_frame::Magic||h.version!=1||h.bytes!=sizeof(*bufferAudit)||h.pid!=GetCurrentProcessId()||memcmp(h.session,source.session,16))throw std::runtime_error("Buffered scene audit identity");
   D3D11_TEXTURE2D_DESC shape{};back->GetDesc(&shape);
   if(!replacementMode&&!native_insertion::requested()&&!nativeGateMode&&shape.Width==1920&&shape.Height==1080)history=std::make_unique<scene_frame_buffer::History>(d,back);
   // Unsupported resize remains original drawing only,until a fresh runtime.
  }
  wchar_t multi[2]{};if(GetEnvironmentVariableW(L"SFC_D3D9_MULTISCENE",multi,2)==1&&multi[0]==L'1'){
   if(!buffered)throw std::runtime_error("Multi-scene requires paired buffer");
   cohort=reinterpret_cast<multi_scene::Store*>(reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset+multi_scene::Offset);
   const auto& h=cohort->header;
   // Presentation initializes BEFORE the native semantic component attaches.
   // Only the native producer claims pid;step requires its confirmed identity.
   if(h.magic!=multi_scene::Magic||h.version!=multi_scene::Version||h.bytes!=sizeof(*cohort)||memcmp(h.session,source.session,16)||
      (h.pid&&h.pid!=GetCurrentProcessId()))throw std::runtime_error("Multi-scene game mapping identity");
  }
  if(replacementMode){
   if(!buffered||!cohort||!back)throw std::runtime_error("Replacement requires qualified buffered cohort");
   auto* base=reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset;replacementLedger=reinterpret_cast<replacement::Store*>(base+replacement::Offset);
   const bool fresh=replacementLedger->magic==0;
   if(fresh)replacement::initialize(*replacementLedger,source.session,GetCurrentProcessId());
   if(!replacement::valid(replacementLedger,source.session,GetCurrentProcessId()))throw std::runtime_error("Replacement ledger identity");
   replacement::Control c{};replacement::read(replacementLedger->control,c);replacementEpoch=c.epoch+1;
   replacementControl(fresh?replacement::Priming:replacement::LatchedOriginal);
   const bool nativeForeground=native_foreground::source_notice::requested();
   presentation=std::make_unique<replacement::Presentation>(d,back,nativeForeground);
   if(nativeForeground)foreground=std::make_unique<native_foreground::ShieldController>(d,replacementLedger,
       reinterpret_cast<native_foreground::source_notice::Store*>(base+native_foreground::source_notice::Offset),source.session);
  }
  if(native_insertion::requested()){
   auto* base=reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset;
   if(!buffered||!cohort||!native_insertion::preparePassiveLedger(base,source.session,GetCurrentProcessId()))
       throw std::runtime_error("Native insertion passive ledger identity/state");
   insertionProbe=std::make_unique<native_insertion::Observer>(d,base,source.session);
  }
  if(nativeGateMode){
   auto* base=reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset;
   nativePassiveLedger=reinterpret_cast<replacement::Store*>(base+replacement::Offset);
   gateStore=reinterpret_cast<native_gate::Store*>(base+native_gate::Offset);
   if(!buffered||!cohort)throw std::runtime_error("Native gate requires paired cohort");
   if(gateStore->header.magic){auto& h=gateStore->header;
    if(!nativeSize||!native_gate::valid(h,source.session,GetCurrentProcessId())||!h.stop||h.error||h.partial||h.active)throw std::runtime_error("Native gate prior device not drained");
    // A live session's receipt counters are deliberately nonzero after the
    // first target. Preserve them; a fully drained gate is the resize permit.
    if(!replacement::valid(nativePassiveLedger,source.session,GetCurrentProcessId()))throw std::runtime_error("Native target ledger identity");
    ++h.generation;h.thread=0;h.frame=0;h.ready[0]={};h.ready[1]={};
   }else {
    if(!native_insertion::preparePassiveLedger(base,source.session,GetCurrentProcessId()))throw std::runtime_error("Native gate passive ledger");
    native_gate::initialize(*gateStore,source.session,GetCurrentProcessId(),native_gate::policy());
   }
   gateEvents.create(source.session);nativeCompositor=std::make_unique<ship_replacement::DepthCompositor>(d,sfc_spatial::percent()!=100);
   if(nativeSize){ResetEvent(gateEvents.stop);InterlockedExchange(&gateStore->header.stop,0);}
   cohortGate=native_cohort::requested();if(cohortGate){cohortProof=reinterpret_cast<native_cohort::Store*>(base+native_cohort::Offset);
    if(cohortProof->header.magic){if(!nativeSize||!native_cohort::valid(cohortProof->header,source.session,GetCurrentProcessId()))throw std::runtime_error("Native cohort session mismatch on target change");}
    else native_cohort::initialize(*cohortProof,source.session,GetCurrentProcessId());
    coverageRequested=!native_gate::additive()&&ship_triangle::requested();
#ifdef SFC_INTERIOR_AA
    if(!native_gate::additive())liveAA.attach();
    wchar_t mode[2]{};
    if(!native_gate::additive()&&GetEnvironmentVariableW(L"SFC_UE_INTERIOR_AA",mode,2)==1&&
       (mode[0]==L'1'||mode[0]==L'2')){
     interiorMode=UINT(mode[0]-L'0');
     const bool ready=interior.init(d,interiorMode);
     InterlockedOr(&cohortProof->header.interiorAA,LONG(interiorMode)|(ready?0:8));
    }
#endif
    if(coverageRequested
#ifdef SFC_INTERIOR_AA
       ||liveAA.words
#endif
    ){
     uint32_t words[4];memcpy(words,source.session,sizeof(words));
     try{coverage=std::make_unique<ship_triangle::Pass>(d,words,GetCurrentProcessId());}
     catch(...){InterlockedIncrement(&cohortProof->header.triangleInitErrors);}
    }
   }
  }
  worker=std::thread([this]{imports();});
 }
 ~Receiver(){stop();source.close();if(receiver)CloseHandle(receiver);}
 void stop(){if(stopping.exchange(true))return;
  if(targetStore){targetNotice.width=targetNotice.height=0;targetNotice.observed=native_gate::now();output_target::publish(*targetStore,targetNotice);}
  if(gateStore){InterlockedExchange(&gateStore->header.stop,1);SetEvent(gateEvents.stop);}
  replacementControl(replacement::Recovering,nullptr,0,replacement::Shutdown|replacement::Terminal);if(worker.joinable())worker.join();
  // Stop, publish the final ACK and destroy while the source mapping is valid.
  // Member destruction follows the destructor body, after source.close().
  if(foreground){if(foreground->stop())foreground.reset();else{foreground.release();if(pool)InterlockedExchange(&pool->header.error,1);}}
  if(pool)InterlockedExchange(&pool->header.stopped,1);}
 void nativeShieldDraw(uint64_t native,UINT count,UINT instances,UINT first,INT base,UINT firstInstance){if(!stopping&&foreground)foreground->draw(native,count,instances,first,base,firstInstance);}
 void nativeUnsupportedDraw(){if(!stopping&&foreground)foreground->unsupportedDraw();}
 void nativeInsertionFailed(){if(gateStore){native_gate::terminal(*gateStore,native_gate::TerminalReason::DispatchException,gateTicket.owner);SetEvent(gateEvents.stop);}}
 DWORD nativeInsertion(DWORD action,const native_gate::Ticket* ticket,native_gate::Reply* reply){
  using namespace native_gate;
  const auto diagnostic=[&](native_gate_diagnostics::Stage stage,DWORD detail=0){
   if(admissionDiagnostics&&gateStore)native_gate_diagnostics::record(*gateStore,stage,ticket?ticket->frame:0,ticket?ticket->owner:0,detail);
  };
  diagnostic(native_gate_diagnostics::Receiver);
  if(!reply||reply->bytes!=sizeof(Reply)||reply->version!=Version||!nativeGateMode||!gateStore||GetCurrentThreadId()!=thread){
   diagnostic(native_gate_diagnostics::Invalid,GetCurrentThreadId()==thread?1u:0u);return DWORD(Result::Invalid);}
  if(action==DWORD(Action::Cancel)){if(!cohortGate)gateCancel();reply->result=Result::Original;return DWORD(reply->result);}
  if(!ticket||!valid(*ticket,gateStore->header)||ticket->thread!=thread||ticket->frame!=DWORD(gateStore->header.frame)||
     stopping.load()||gateStore->header.stop||!return_path::read(mapping.state->armed)||!return_path::read(mapping.state->enabled)||return_path::read(mapping.state->stop)){
   if(admissionDiagnostics)diagnostic(native_gate_diagnostics::Disabled,(return_path::read(mapping.state->armed)?1u:0u)|(return_path::read(mapping.state->enabled)?2u:0u)|
    (return_path::read(mapping.state->stop)?4u:0u)|(ticket&&valid(*ticket,gateStore->header)?8u:0u)|
    (gateStore->header.stop?16u:0u)|(ticket&&ticket->thread==thread?32u:0u)|(ticket&&ticket->frame==DWORD(gateStore->header.frame)?64u:0u));return DWORD(Result::Original);}
  if(action==DWORD(Action::Acquire)){
   if(cohortGate&&gateSlot>=0&&gateTicket.frame!=ticket->frame)finishCohortLease();
   const auto peer=gatePeer.load(std::memory_order_acquire);if((gateSlot>=0&&!cohortGate)||!peer){
    if(admissionDiagnostics)diagnostic(native_gate_diagnostics::NoPeer,(peer?1u:0u)|(pool->header.ready?2u:0u)|
     (pool->header.game_pid==GetCurrentProcessId()?4u:0u)|(pool->reserved[1]==targetGeneration?8u:0u)|
     (pool->header.error?16u:0u)|(pool->header.stopped?32u:0u));return DWORD(Result::Original);}
   if(cohortGate&&gateSlot>=0){if(!native_cohort::contains(cohortMembers,*ticket)||!native_cohort::retainedRow(cohortFrame,*ticket,gateRow))return DWORD(Result::Original);gateTicket=*ticket;reply->result=Result::Acquired;reply->token=gateToken;reply->generation=gateStore->header.generation;return DWORD(reply->result);}
   if(cohortGate&&cohortAttempt==ticket->frame){diagnostic(native_gate_diagnostics::AlreadyAttempted);return DWORD(Result::Original);}
   if(!gateSource(*ticket)){
    if(admissionDiagnostics){DWORD detail=(cohort?1u:0u)|(cohortFrame.frame==ticket->frame?2u:0u)|
      (cohortFrame.sequence==ticket->sequence?4u:0u)|(cohortFrame.checksum==ticket->hash?8u:0u);
     for(DWORD i=0;i<cohortFrame.count&&i<multi_scene::Owners;++i){const auto& r=cohortFrame.rows[i];
      if(r[1]==ticket->owner&&r[7]==ticket->revision&&r[5]==ticket->model&&r[6]==ticket->source){detail|=16u;if(r[47]==ticket->thread)detail|=32u;}}
     diagnostic(native_gate_diagnostics::SourceMismatch,detail);
    }return DWORD(Result::Original);}
   if(cohortGate)cohortAttempt=ticket->frame;
   const auto result=acquire(*ticket,*gateStore,gateEvents,peer,[&]{return gateTry(*ticket);});
   if(result!=Result::Acquired)gateCancel();reply->result=result;reply->token=gateToken;reply->generation=gateStore->header.generation;
   if(cohortGate&&result==Result::Acquired&&!native_cohort::contains(cohortMembers,*ticket)){reply->result=Result::Original;native_cohort::count(*cohortProof,*ticket,false,false);}
   return DWORD(reply->result);
  }
  if(action!=DWORD(Action::Commit)||gateSlot<0||reply->token!=gateToken||!same(*ticket,gateTicket))return DWORD(Result::Invalid);
  const auto peer=gatePeer.load(std::memory_order_acquire);
  if(!peer||WaitForSingleObject(peer,0)!=WAIT_TIMEOUT||!pool->header.ready||pool->header.stopped||pool->header.error){if(!cohortGate)gateCancel();gateStore->current.outcome=DWORD(Result::Disconnected);gateStore->current.ended=now();reply->result=Result::Disconnected;return DWORD(reply->result);}
  if(!cohortGate&&now()>=ticket->deadline){gateCancel();InterlockedIncrement(&gateStore->header.misses);gateStore->current.outcome=DWORD(Result::Timeout);gateStore->current.ended=now();reply->result=Result::Timeout;return DWORD(reply->result);}
  auto& item=imported[gateSlot];const auto& packet=pool->slots[gateSlot].packet;
  const auto disposition=packet.version_value==output_wire::ComparisonVersion?Result::Displayed:Result::Inserted;
  Microsoft::WRL::ComPtr<ID3D11RenderTargetView> target;Microsoft::WRL::ComPtr<ID3D11DepthStencilView> z;context->OMGetRenderTargets(1,&target,&z);
  ship_triplet::Key key{};memcpy(key.session,source.session,16);memcpy(key.sourceSession,source.session,16);memcpy(key.asset,pool->asset,32);
  key.owner=key.objectId=ticket->owner;key.revision=ticket->revision;key.frame=ticket->frame;key.pose=key.camera=ticket->hash;
  key.width=packet.width;key.height=packet.height;key.resourceEpoch=DWORD(packet.resource_epoch);key.depthConvention=1;key.sourcePid=GetCurrentProcessId();
  float viewport[4]{};memcpy(viewport,gateRow.data()+83,16);bool good=true;
  for(unsigned i=0;i<4;++i){good&=std::isfinite(viewport[i])&&viewport[i]>=0&&viewport[i]<=(i%2?key.height:key.width)&&fabs(viewport[i]-round(viewport[i]))<.001f;if(good)key.viewport[i]=DWORD(viewport[i]);}
  ID3D11ShaderResourceView* views[]{item.views[0].Get(),item.views[1].Get(),item.views[2].Get()};
  const bool nativePixels=game_output::native_pixels(*pool);
  const UINT scale=sfc_spatial::percent();
  // Select once for this sealed output lease. An upload that finishes between
  // two owners cannot change this frame's silhouette or depth convention.
#ifdef SFC_INTERIOR_AA
  if(cohortGate&&!cohortWrites)selectLiveAA();
#endif
  const bool aaEligible=nativePixels&&(disposition==Result::Inserted||(comparisonCalibration&&cohortGate));
  if(!cohortWrites)coverageSelected=good&&coverageRequested&&coverage&&aaEligible&&
      coverage->prepare(cohortMembers,cohortFrame,key,scale);
  ID3D11ShaderResourceView* adaptiveSource=nullptr;
  const auto* triangles=coverageSelected&&coverage->matches(key,scale)?coverage.get():nullptr;
  Microsoft::WRL::ComPtr<ID3D11CommandList> filter;
#ifdef SFC_INTERIOR_AA
  // Filter the sealed triplet exactly once. All subsequent owners read the
  // same colour plane until finishCohortLease. Never reuse a prior frame.
  if(interiorMode&&cohortGate){
   if(!cohortWrites){
    filteredLease=good&&aaEligible&&
     interior.apply(context.Get(),views[0],views[1],views[2],filterLens(key,scale),filter.GetAddressOf());
   }
   if(filteredLease){
    if(interiorMode==1&&scale==200&&triangles)adaptiveSource=views[0];
    views[0]=interior.result();
   }
  }
#endif
  if(!good||!nativeCompositor->draw(target.Get(),z.Get(),views,key,nativePixels?ship_replacement::ImageLayout::NativeTarget:ship_replacement::ImageLayout::CameraSurface,scale,triangles,filter.Get(),adaptiveSource)){if(!cohortGate)gateCancel();gateStore->current.outcome=DWORD(Result::Original);gateStore->current.ended=now();reply->result=Result::Original;return DWORD(reply->result);}
#ifdef SFC_INTERIOR_AA
  if(interiorMode&&cohortGate&&!cohortWrites)
   InterlockedOr(&cohortProof->header.interiorAA,filteredLease?4:8);
  if(!cohortWrites&&liveAA.request&&liveAA.words&&!liveAA.words[12]){
   const bool ok=(!coverageRequested||triangles)&&(!(liveAA.request&6)||(interiorMode&&filteredLease));
   InterlockedExchange(liveAA.words+14,ok?liveAA.request:-1);
  }
#endif
  if(coverageRequested)InterlockedIncrement(triangles?&cohortProof->header.triangleDraws:&cohortProof->header.triangleBypasses);
  // From this point submission is committed:retain ownership through GPU use.
  item.lease.signal(fencedContext.Get(),cohortGate);if(cohortGate){cohortWrites=true;native_cohort::count(*cohortProof,*ticket,true,false);}gateStore->current.inserted=now();gateStore->current.ended=now();
  gateStore->current.outcome=DWORD(disposition);InterlockedIncrement(&gateStore->header.commits);
  if(cohortGate){InterlockedIncrement(&pool->stats.drawn);InterlockedIncrement(&mapping.state->drawCount);}
  if(nativePassiveLedger)InterlockedIncrement(&nativePassiveLedger->committed);
  if(!cohortGate){gateSlot=-1;gateToken=0;}reply->result=disposition;return DWORD(reply->result);
 }
 void observe(uint64_t native){if(!nativeGateMode&&!stopping.load()){if(insertionProbe)insertionProbe->draw(native,pool);else depth.observe(native,source.mailbox);}}
 void cleared(uint64_t native){if(!nativeGateMode&&!stopping.load())depth.cleared(native);}
 void retire(){
  if(buffered||GetCurrentThreadId()!=thread)return;
  for(unsigned i=0;i<2;++i){auto& item=imported[i];if(!item.ready.load(std::memory_order_acquire)||!item.pending)continue;
   BOOL done=FALSE;const auto status=context->GetData(item.query.Get(),&done,sizeof(done),D3D11_ASYNC_GETDATA_DONOTFLUSH);
   if(FAILED(status)){InterlockedIncrement(&pool->stats.invalid);InterlockedExchange(&pool->header.error,1);continue;}
   if(status==S_OK&&done){item.pending=false;InterlockedExchange(&pool->slots[i].state,output_wire::idle);}else InterlockedIncrement(&pool->stats.gpu_busy);
  }
 }
 void step(ID3D11RenderTargetView* target){
  if(cohortGate&&GetCurrentThreadId()==thread)finishCohortLease();
  if(nativeGateMode){if(gateStore&&!gateStore->header.stop&&return_path::read(mapping.state->armed)&&!return_path::read(mapping.state->stop)&&
      gateStore->current.frame&&!gateStore->current.presented&&GetCurrentThreadId()==thread){
    gateStore->current.queue=0;for(unsigned i=0;i<2;++i){auto& slot=pool->slots[i];const auto state=output_wire::state(&slot);if(state==output_wire::ready||state==output_wire::acquired)++gateStore->current.queue;
     if(InterlockedCompareExchange(&slot.state,output_wire::acquired,output_wire::ready)==output_wire::ready){
      if(slot.packet.source_frame==gateStore->current.frame&&gateStore->header.ready[i].sequence==slot.packet.sequence)gateStore->current.ready=gateStore->header.ready[i].qpc;
      InterlockedIncrement(&gateStore->header.stale);InterlockedExchange(&slot.state,output_wire::idle);}}
    auto* live=reinterpret_cast<live_owner::Store*>(reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset+live_owner::Offset);
    gateStore->current.reserved[0]=0;for(auto& slot:live->input)if(frame_ingress::state(&slot.state)!=frame_ingress::Free)++gateStore->current.reserved[0];
    gateStore->current.reserved[1]=static_cast<DWORD>(InterlockedCompareExchange(&pool->header.busy,0,0));
    gateStore->current.presented=native_gate::now();if(diagnosticTiming)native_gate::append(*gateStore);
    if(cohort)InterlockedExchange(&cohort->header.closed_frame,static_cast<LONG>(gateStore->current.frame));
   }
   return;}
  if(insertionProbe){if(!stopping.load()&&GetCurrentThreadId()==thread&&return_path::read(mapping.state->armed)&&
      !return_path::read(mapping.state->stop))insertionProbe->present(pool);return;}
  if(replacementMode){try{replacementStep(target);}catch(...){
    replacementControl(replacement::Recovering,nullptr,0,replacement::ResourceFailure);InterlockedIncrement(&pool->stats.resource_failed);
    if(presentation&&presentation->policy.complete&&target){Microsoft::WRL::ComPtr<ID3D11Resource> r;target->GetResource(&r);Microsoft::WRL::ComPtr<ID3D11Texture2D> back;
     if(SUCCEEDED(r.As(&back))){D3D11_TEXTURE2D_DESC d{};back->GetDesc(&d);if(d.Width==1920&&d.Height==1080&&d.SampleDesc.Count==1)presentation->show(back.Get());}}
   }return;}
  retire();if(stopping.load()||GetCurrentThreadId()!=thread||!target||!return_path::read(mapping.state->armed)||!return_path::read(mapping.state->enabled)||return_path::read(mapping.state->stop)){resetHistory();return;}
  if(!InterlockedCompareExchange(&pool->header.ready,0,0)){InterlockedIncrement(&pool->stats.not_ready);depth.discardFrame();resetHistory();return;}
  if(!game_output::valid(pool->header,source.session,GetCurrentProcessId())||pool->header.stopped||pool->header.error){depth.discardFrame();resetHistory();return;}
  if(!sfc_calibration::read(source.mailbox,snapshot)){InterlockedIncrement(&pool->stats.not_ready);depth.discardFrame();resetHistory();return;}
  auto* base=reinterpret_cast<BYTE*>(source.mailbox)-sfc_calibration::Offset;
  auto* live=reinterpret_cast<live_owner::Store*>(base+live_owner::Offset);const auto chosen=static_cast<uint64_t>(InterlockedCompareExchange64(&live->header.selected,0,0));
  if(!live_owner::header_valid(live->header,source.session)||live->header.pid!=GetCurrentProcessId()||frame_ingress::state(&live->header.stopped)||static_cast<DWORD>(frame_ingress::state(&live->header.bad_frame))==snapshot.frame){InterlockedIncrement(&pool->stats.retired);depth.discardFrame();resetHistory();return;}
  const live_owner::Row* row=nullptr;for(const auto& r:snapshot.owner)if(r[1]==DWORD(chosen)&&r[7]==DWORD(chosen>>32)&&r[2]==snapshot.frame&&r[4]==1&&r[47]==thread&&r[48]==1&&!r[42]&&!r[43]&&!r[44]){row=&r;break;}
  const auto* currentRow=row;
    uint64_t currentHash=row?live_owner::row_hash(*row):0;
    if(cohort&&row){if(!multi_scene::valid(cohort->header,source.session,GetCurrentProcessId())||!multi_scene::read(*cohort,(*row)[2],live_owner::sequence(*row),cohortFrame)){row=nullptr;currentRow=nullptr;currentHash=0;}else currentHash=cohortFrame.checksum;}
    uint64_t expectedHash=currentHash;
  auto* nativeDepth=depth.finish(snapshot.frame,1920,1080);
  synchronized_frame::Audit delayed{};
  if(buffered){
   try{
   LARGE_INTEGER q{};QueryPerformanceCounter(&q);delayed.current=snapshot.frame;delayed.qpc=static_cast<uint64_t>(q.QuadPart);
   // The saved N-1 scene is being consumed now. Never start new work for that
   // scene after its actual callback;N remains eligible until the next callback.
   if(cohort&&snapshot.frame)InterlockedExchange(&cohort->header.closed_frame,static_cast<LONG>(snapshot.frame-1));
   if(!history||!row||!nativeDepth){resetHistory();delayed.status=4;audit(delayed);return;}
   auto* previous=history->prior();const auto current=*row;
   const bool valid=previous&&synchronized_frame::adjacent(previous->row,current,previous->captured,delayed.qpc,mapping.state->qpcFrequency);
   if(!valid){if(previous)++pool->stats.reserved[3];resetHistory();previous=nullptr;}
   Microsoft::WRL::ComPtr<ID3D11Resource> resource;target->GetResource(&resource);Microsoft::WRL::ComPtr<ID3D11Texture2D> back;
   ship_triplet::checked(resource.As(&back),"Buffered game target texture");
   history->capture(back.Get(),nativeDepth,current,delayed.qpc,currentHash);
   if(!previous){++pool->stats.reserved[2];delayed.status=3;audit(delayed);return;}
   // Capture CURRENT untouched frame before replacing it with the complete
   // PREVIOUS scene. HUD/background/depth/camera/ship identity now move together.
   history->restore(back.Get(),*previous);row=&previous->row;nativeDepth=previous->depthView.Get();
   expectedHash=previous->stateHash;
   delayed.scene=(*row)[2];delayed.owner=(*row)[1];delayed.revision=(*row)[7];delayed.input_sequence=live_owner::sequence(*row);delayed.expected_hash=expectedHash;
   delayed.age_us=static_cast<DWORD>((delayed.qpc-previous->captured)*1000000/mapping.state->qpcFrequency);delayed.status=2;
   ++pool->stats.reserved[0];pool->stats.reserved[5]=(std::max)(pool->stats.reserved[5],static_cast<uint32_t>(delayed.age_us));pool->stats.reserved[6]=delayed.scene;
   }catch(...){
    // A failed history resource/command must never escape into the game's
    // Present callback. Park this instance;leave subsequent native frames alone.
    if(bufferAudit)++bufferAudit->header.failed;InterlockedIncrement(&pool->stats.resource_failed);history.reset();depth.discardFrame();return;
   }
  }
  for(unsigned slot=0;slot<2;++slot){auto& item=imported[slot];if(!item.ready.load(std::memory_order_acquire)||item.pending||item.lease.pending())continue;auto& wire=pool->slots[slot];
   if(InterlockedCompareExchange(&wire.state,output_wire::acquired,output_wire::ready)!=output_wire::ready)continue;
   const auto p=wire.packet;const auto meta=game_output::metadata(wire);
   const auto& expected=item.identity;
   const bool resource=output_wire::valid(p,expected.session,pool->header.receiver_pid)&&p.scene_hash==expected.scene_hash&&p.resource_epoch==expected.resource_epoch&&p.width==expected.width&&p.height==expected.height&&memcmp(p.handles,expected.handles,sizeof(p.handles))==0;
   // The next matching frame may already be ready. Keep its lease for the next
   // presentation instead of discarding it merely because we display N-1 now.
   if(buffered&&resource&&currentRow&&game_output::matches(p,meta,currentRow->data(),source.session,currentHash,live_owner::sequence(*currentRow))){InterlockedExchange(&wire.state,output_wire::ready);continue;}
   if(!resource||!row||!game_output::matches(p,meta,row->data(),source.session,expectedHash,live_owner::sequence(*row))){InterlockedIncrement(resource?&pool->stats.stale:&pool->stats.invalid);InterlockedExchange(&wire.state,output_wire::idle);continue;}
   if(!nativeDepth){InterlockedIncrement(&pool->stats.depth_missing);InterlockedExchange(&wire.state,output_wire::idle);continue;}
   ship_triplet::Key key{};memcpy(key.session,source.session,16);memcpy(key.sourceSession,source.session,16);memcpy(key.asset,pool->asset,32);
   key.owner=p.owner;key.objectId=p.owner;key.revision=p.revision;key.frame=DWORD(p.source_frame);key.pose=key.camera=p.source_state_hash;
   key.width=p.width;key.height=p.height;key.resourceEpoch=DWORD(p.resource_epoch);key.depthConvention=1;key.sourcePid=GetCurrentProcessId();key.diagnosticMode=pool->diagnostic_mode;
   float view[16]{};memcpy(view,row->data()+49,64);
   const bool aligned=cohort&&pool->reserved[2]==1&&pool->diagnostic_mode==0&&pool->camera_offset[0]==0;
   if(pool->camera_offset[1]!=0||pool->camera_offset[2]!=0||(!aligned&&!diagnostic_offset::camera_left(view,-pool->camera_offset[0],key.worldOffset))){InterlockedIncrement(&pool->stats.invalid);InterlockedExchange(&wire.state,output_wire::idle);continue;}
   float viewport[4]{};memcpy(viewport,row->data()+83,16);bool valid=true;for(unsigned i=0;i<4;++i){valid&=std::isfinite(viewport[i])&&viewport[i]>=0&&viewport[i]<=1920&&fabs(viewport[i]-round(viewport[i]))<.001f;key.viewport[i]=valid?static_cast<DWORD>(viewport[i]):0;}
   ID3D11ShaderResourceView* views[]={item.views[0].Get(),item.views[1].Get(),item.views[2].Get()};const D3D11_VIEWPORT full{0,0,1920,1080,0,1};
   if(!valid||!compositor.draw(target,views,key,full,nativeDepth)){InterlockedIncrement(&pool->stats.invalid);InterlockedExchange(&wire.state,output_wire::idle);continue;}
   if(buffered){try{item.lease.signal(fencedContext.Get());}catch(...){InterlockedExchange(&pool->header.error,1);InterlockedIncrement(&pool->stats.resource_failed);resetHistory();return;}}
   else{context->End(item.query.Get());item.pending=true;}pool->stats.frame=key.frame;InterlockedIncrement(&pool->stats.drawn);InterlockedIncrement(&mapping.state->drawCount);
   if(buffered){++pool->stats.reserved[1];delayed.status=1;delayed.output=static_cast<DWORD>(p.source_frame);delayed.output_sequence=meta.source_sequence;delayed.returned_hash=p.source_state_hash;audit(delayed);}
   return;
  }
  if(buffered){++pool->stats.reserved[4];audit(delayed);}
 }
};
}

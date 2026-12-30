#include "gate_wait.h"
#include "gate_diagnostics.h"
#include <iostream>
#include <thread>
#include <atomic>
#include <vector>
#include <memory>
#include <fstream>
using namespace native_gate;
static unsigned checks=0;
static void test(bool b){++checks;if(!b){std::cerr<<"Gate check "<<checks<<" failed\n";std::exit(1);}}
static Ticket ticket(Store& s,DWORD frame){begin(s,frame,GetCurrentThreadId());Ticket t{};
 memcpy(t.session,s.header.session,16);t.pid=s.header.pid;t.thread=GetCurrentThreadId();t.frame=frame;t.owner=7;t.revision=4;t.model=10;t.source=11;t.manager=12;t.count=1;t.primary=13;
 t.generation=s.header.generation;t.sequence=frame;t.hash=123;t.frameStart=s.header.frameStart;t.offered=now();t.deadline=deadline(s.header,t.frameStart);return t;}
static void budgetTests(){
 Header h{};h.frequency=10000000;h.policy=DWORD(Policy::ExtraFrame);h.generation=1;
 Record r{};r.frame=1;r.generation=1;r.start=100;r.ready=260100;r.outcome=DWORD(Result::Inserted);
 observeDelivery(h,r);test(deadline(h,0)==333334);
 h.adaptive=1;
 for(int i=0;i<32;++i)observeDelivery(h,r);
 test(deadline(h,0)==400000);
 h.policy=DWORD(Policy::Strict);test(deadline(h,0)==166667);
 h.policy=DWORD(Policy::ExtraFrame);r.ready=90000;
 for(int i=0;i<24;++i)observeDelivery(h,r);
 test(deadline(h,0)==333334);
 h.deliveryUs=30000;r.generation=2;observeDelivery(h,r);test(deadline(h,0)==333334);
 h.deliveryUs=30000;r.generation=1;r.ready=0;observeDelivery(h,r);test(deadline(h,0)==333334);
 h.deliveryUs=25000;r.outcome=DWORD(Result::Timeout);
 for(int i=0;i<102;++i)observeDelivery(h,r);
 test(h.deliveryUs==25000&&deadline(h,0)==400000);
 h.deliveryUs=11000;observeDelivery(h,r);test(h.deliveryUs==11000&&deadline(h,0)==333334);
 r.generation=2;observeDelivery(h,r);test(!h.deliveryUs);
 h.deliveryUs=25000;r.generation=1;r.ready=r.start-1;observeDelivery(h,r);test(!h.deliveryUs);
}
static void missionTests(){
 auto require=[](bool ok){if(!ok)throw std::runtime_error("Mission timing regression");};
 Store s{};auto& h=s.header;h.policy=DWORD(Policy::ExtraFrame);h.frequency=10000000;h.adaptive=MissionTiming;
 MissionWindow window{};
 auto request=[&](uint64_t offered,DWORD owner,bool reachedWait=true){
  Ticket t{};t.frameStart=h.frameStart=offered-100;t.offered=offered;t.owner=owner;
  t.deadline=deadline(h,t.frameStart);s.current.flags=7;
  window.request(s,t);
  if(reachedWait)InterlockedIncrement(&h.requests);
  require(t.deadline==deadline(h,t.frameStart)&&(s.current.flags&65535)==7);
  require((s.current.flags>>16)==(t.deadline-t.frameStart)*1000000/h.frequency);
  return t.deadline-t.frameStart;
 };
 window.scene(1,h.frequency,true); // menus before any request
 require(request(10000000,2,false)==500000); // peer still loading
 require(request(30000000,2,false)==500000);
 require(request(50000000,2)==500000);
 require(request(59999999,3)==500000);
 require(request(60000000,3)==333334);
 require(request(60010000,0x80000001)==333334);
 ++h.generation;require(request(61000000,4)==333334);
 window.scene(62000000,h.frequency,false);
 window.scene(92000000,h.frequency,false); // pause with live roster
 require(request(92001000,5)==333334);
 window.scene(92100000,h.frequency,true); // transient empty roster
 require(request(92101000,6)==333334);
 window.scene(192100000,h.frequency,true);
 require(request(192101000,0x80000002)==333334); // debris cannot restart
 require(request(192201000,6)==333334); // same epoch
 window.scene(192300000,h.frequency,false);
 window.scene(292300000,h.frequency,true);
 require(request(292301000,7)==500000);
 require(request(302301000,7)==333334);
 h.policy=DWORD(Policy::Strict);require(deadline(h,0)==166667);
 std::cout<<"Mission startup boundary, teardown, pause, arrival, fragment and resize PASS\n";
}
int main(int argc,char** argv){
 budgetTests();missionTests();
 if(argc==2){
  std::ifstream file(argv[1],std::ios::binary);test(bool(file));
  Header h{};h.frequency=10000000;h.policy=DWORD(Policy::ExtraFrame);h.adaptive=1;h.generation=1;
  Record r{};unsigned misses=0,potential=0,unknown=0;
  while(file.read(reinterpret_cast<char*>(&r),sizeof(r))){
   const auto limit=deadline(h,r.start);
   test(limit-r.start>=333334&&limit-r.start<=400000);
   if(r.outcome==DWORD(Result::Timeout)){
    ++misses;if(!r.ready)++unknown;else if(r.ready<limit)++potential;
   }
   observeDelivery(h,r);
  }
  test(file.eof()&&!file.gcount());
  std::cout<<"timeouts "<<misses<<" ready within revised budget "<<potential<<" unknown "<<unknown<<"\n";return 0;
 }
 auto s=std::make_unique<Store>();DWORD session[]{1,2,3,4};initialize(*s,session,GetCurrentProcessId(),Policy::Strict);
 Events e;e.create(session);HANDLE process=CreateEventW(nullptr,TRUE,FALSE,nullptr);test(process!=nullptr);
 test(valid(s->header,session,GetCurrentProcessId()));auto t=ticket(*s,1);test(valid(t,s->header));
 native_gate_diagnostics::record(*s,native_gate_diagnostics::Dispatch,1,7);
 native_gate_diagnostics::record(*s,native_gate_diagnostics::Receiver,1,7);
 native_gate_diagnostics::record(*s,native_gate_diagnostics::NoPeer,1,7);
 auto& diagnostic=*reinterpret_cast<native_gate_diagnostics::Data*>(s->header.recovery.reserved);
 test(diagnostic.magic==native_gate_diagnostics::Magic&&diagnostic.dispatches==1&&diagnostic.receiverCalls==1&&diagnostic.peerRejected==1&&!s->header.requests);
 test(!(diagnostic.guard&1)&&diagnostic.lastStage==native_gate_diagnostics::NoPeer&&diagnostic.owner==7);
 native_gate_diagnostics::record(*s,native_gate_diagnostics::Unselected,2,0);
 test(diagnostic.lastStage==native_gate_diagnostics::NoPeer&&diagnostic.frame==1&&(diagnostic.rejectMask&(1u<<native_gate_diagnostics::Unselected)));
 const auto calls=diagnostic.dispatches;diagnostic.guard|=1;
 native_gate_diagnostics::record(*s,native_gate_diagnostics::Dispatch,1,7);test(diagnostic.dispatches==calls);++diagnostic.guard;
 test(t.deadline==t.frameStart+(s->header.frequency+59)/60);
 auto result=acquire(t,*s,e,process,[]{return true;});test(result==Result::Acquired&&s->header.active==0&&s->header.maxActive==1);
 auto bad=t;++bad.revision;bad.hash=0;test(acquire(bad,*s,e,process,[]{return true;})==Result::Invalid);
 t=ticket(*s,2);t.frameStart-=s->header.frequency;t.deadline=deadline(s->header,t.frameStart);t.offered=t.frameStart;
 test(acquire(t,*s,e,process,[]{return true;})==Result::Timeout);
 // Exercise event/stop/recycle behavior with the supported ExtraFrame policy.
 // Windows Sleep/thread startup can consume a 16.667ms Strict window even
 // when asked for 2-3ms; Strict deadline arithmetic/expiry remain tested above.
 s->header.policy=DWORD(Policy::ExtraFrame);
 t=ticket(*s,3);std::atomic<bool> available{false};
 std::thread producer([&]{Sleep(3);available.store(true,std::memory_order_release);SetEvent(e.ready);});
 result=acquire(t,*s,e,process,[&]{return available.load(std::memory_order_acquire);});producer.join();test(result==Result::Acquired);
 t=ticket(*s,4);std::thread stopping([&]{Sleep(2);SetEvent(e.stop);});
 result=acquire(t,*s,e,process,[]{return false;});stopping.join();test(result==Result::Stopped);ResetEvent(e.stop);
 t=ticket(*s,5);SetEvent(process);test(acquire(t,*s,e,process,[]{return false;})==Result::Disconnected);ResetEvent(process);
 // A stream of stale wakeups cannot extend this frame's fixed deadline.
 t=ticket(*s,6);std::atomic<bool> done{false};std::thread spurious([&]{while(!done.load()){SetEvent(e.ready);Sleep(1);}});
 const auto began=now();result=acquire(t,*s,e,process,[]{return false;});done=true;spurious.join();
 test(result==Result::Timeout&&now()-began<s->header.frequency/5);
 t=ticket(*s,7);std::thread recycled([&]{Sleep(2);InterlockedIncrement(reinterpret_cast<volatile LONG*>(&s->header.generation));SetEvent(e.ready);});
 result=acquire(t,*s,e,process,[]{return false;});recycled.join();test(result==Result::Invalid&&s->header.active==0);
 // Reproduce an already elapsed 36 ms on the real wait path. No intentional
 // sleep before acquisition, so the comparison does not depend on timer jitter.
 MissionWindow window{};
 s->header.adaptive=MissionTiming;
 auto delayed=[&](DWORD frame){
  auto request=ticket(*s,frame);
  request.frameStart-=s->header.frequency*36/1000;
  s->header.frameStart=s->current.start=request.frameStart;
  window.request(*s,request);
  return acquire(request,*s,e,process,[]{return true;});
 };
 test(delayed(8)==Result::Acquired);
 window.firstOffer-=s->header.frequency;
 test(delayed(9)==Result::Timeout);
 // Deterministic deadline arithmetic/replay:600 source frames per policy, with
 // identical ready/continuation costs and no backlog hidden by resetting time.
 for(Policy p:{Policy::Strict,Policy::ExtraFrame}){
  initialize(*s,session,GetCurrentProcessId(),p);unsigned misses=0;uint64_t lastPresent=0,maxBacklog=0;
  for(unsigned frame=1;frame<=600;++frame){
   const uint64_t nominal=uint64_t(frame)*16667,start=(std::max)(nominal,lastPresent),ready=start+((frame%37)==0?24000:((frame%19)==0?18000:10000));
   Header model{};model.frequency=1000000;model.policy=DWORD(p);
   const auto limit=deadline(model,start);const bool late=ready>=limit;misses+=late;
   const auto finish=(late?limit:ready)+1500;maxBacklog=(std::max)(maxBacklog,start-nominal);
   lastPresent=finish;test(limit-start==(p==Policy::Strict?16667u:33334u));
  }
  test(misses==(p==Policy::Strict?47u:0u)&&maxBacklog>0&&lastPresent<601ull*16667);
  std::cout<<"POLICY_ARITHMETIC policy="<<DWORD(p)<<" misses="<<misses<<" maximum_start_drift_us="<<maxBacklog<<" final_backlog=0 synthetic_only=1\n";
 }
 // Explicit60Hz budgets:late samples are rejected by Strict,admitted by ExtraFrame.
 Header h{};h.frequency=1000000;h.policy=1;test(deadline(h,0)==16667);h.policy=2;test(deadline(h,0)==33334);
 CloseHandle(process);std::cout<<"Native gate core PASS "<<checks<<" checks;event wait deadline stop disconnect and600frame policy arithmetic\n";
}

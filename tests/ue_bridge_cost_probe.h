// Standalone simulator only. Keep the rendering thread free of query readback
// until the complete steady window has finished.
#pragma once
#include <array>

struct CommitProbe {
 using Query=Microsoft::WRL::ComPtr<ID3D11Query>;
 struct Sample {
  Query clock,a,first,b;
  DWORD frame=0;
  unsigned calls=0;
  uint64_t begin=0,end=0;
 };
 std::array<Sample,256> samples{};
 ID3D11DeviceContext* context=nullptr;
 size_t used=0,expected=0;
 Sample* active=nullptr;

 void init(ID3D11Device* d,ID3D11DeviceContext* c,size_t owners){
  context=c;
  expected=owners;
  const auto make=[d](Query& q,D3D11_QUERY kind){
   D3D11_QUERY_DESC desc{kind,0};
   if(FAILED(d->CreateQuery(&desc,&q)))throw std::runtime_error("Simulator timestamp query unavailable");
  };
  for(auto& s:samples){
   make(s.clock,D3D11_QUERY_TIMESTAMP_DISJOINT);
   if(owners>1)make(s.first,D3D11_QUERY_TIMESTAMP);
   make(s.a,D3D11_QUERY_TIMESTAMP);make(s.b,D3D11_QUERY_TIMESTAMP);
  }
 }
 void begin(DWORD frame){
  if(active)return;
  if(used>=samples.size())throw std::runtime_error("Steady query capacity");
  active=&samples[used++];
  active->frame=frame;
  context->Begin(active->clock.Get());
  context->End(active->a.Get());
  active->begin=native_gate::now();
 }
 void finish(){
  if(!active)return;
  active->end=native_gate::now();
  context->End(active->b.Get());
  context->End(active->clock.Get());
  active=nullptr;
 }
 void complete(){
  if(!active)throw std::runtime_error("Unexpected simulator submission");
  if(!active->calls&&expected>1)context->End(active->first.Get());
  if(++active->calls==expected)finish();
 }
 void save(const std::filesystem::path& folder){
  std::ofstream log(folder/"commit.csv");
  context->Flush();
  const auto limit=GetTickCount64()+3000;
  const auto read=[&](Query& q,auto& value){
   for(;;){
    const HRESULT hr=context->GetData(q.Get(),&value,static_cast<UINT>(sizeof(value)),D3D11_ASYNC_GETDATA_DONOTFLUSH);
    if(hr==S_OK)return true;
    if(hr!=S_FALSE||GetTickCount64()>=limit)return false;
    Sleep(1);
   }
  };
  for(size_t i=0;i<used;++i){
   auto& s=samples[i];
   D3D11_QUERY_DATA_TIMESTAMP_DISJOINT d{};
   UINT64 a=0,b=0,first=0;
   const bool valid=read(s.clock,d)&&read(s.a,a)&&read(s.b,b)&&!d.Disjoint&&
                    (expected==1||read(s.first,first));
   log<<s.frame<<','<<d.Frequency<<','<<a<<','<<b<<','<<(!valid)<<','<<s.begin<<','<<s.end
      <<','<<s.calls<<','<<(expected==1?b:first)<<'\n';
  }
  if(!log)throw std::runtime_error("Cannot record insertion measurements");
 }
};

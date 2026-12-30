// Standalone fixture only. Native effects draw normally AFTER genuine Remix
// insertion;no shield capture/replay and no SFC launch.
#pragma once
#include "../../src/rendering/ue/ue_spatial.h"
#include "gate_contract.h"
#include "cohort_contract.h"
#include "../d3d9_proof/game_output_wire.h"
#include "../d3d9_proof/multi_scene_wire.h"
#include <d3d11.h>
#include <d3dcompiler.h>
#include <wrl/client.h>
#include <iostream>
#include <vector>
#include <filesystem>
#include <fstream>
namespace native_gate {
using Microsoft::WRL::ComPtr;
struct Fixture {
 MissionWindow missionWindow{};
#ifdef SFC_STANDALONE_TRIANGLE_PROBE
 const bool probeAA=ship_triangle::requested()||GetEnvironmentVariableW(L"SFC_TEST_AA_CHANNEL",nullptr,0)>0;
 struct SwitchTest {
  LONG* view=nullptr;
  int mode=0;
  ~SwitchTest(){if(view)UnmapViewOfFile(view);}
 } cycle;
#ifdef SFC_INTERIOR_AA
 ship_interior::Pass referenceFilter;
#endif
 triangle_reference::Oracle edge;
#else
 static constexpr bool probeAA=false;
#endif
 ComPtr<ID3D11Device> d;ComPtr<ID3D11DeviceContext> c;
 ComPtr<ID3D11Texture2D> colour,resolved,readNative,expected[3],rawColour;bool checkCrease=false;ComPtr<ID3D11RenderTargetView> target;
 ComPtr<ID3D11ShaderResourceView> resolvedView;ComPtr<ID3D11VertexShader> vertex;ComPtr<ID3D11PixelShader> effect,nearEffect,text,blit;
 ComPtr<ID3D11BlendState> additive;
 ComPtr<ID3D11ShaderResourceView> sampleView;
 ComPtr<ID3D11PixelShader> sampleReader;
 ComPtr<ID3D11Texture2D> sampleTarget,sampleStage;
 ComPtr<ID3D11RenderTargetView> sampleRT;
 ComPtr<ID3D11Query> expectedCopied;
 ComPtr<ID3D11DepthStencilState> farState,noDepth;ComPtr<ID3D11RasterizerState> raster;
 Store* store=nullptr;game_output::Pool* pool=nullptr;replacement::Store* ledger=nullptr;DWORD* session=nullptr;
 Dispatch dispatch=nullptr;bool baseline=false,armedVerification=false,rejectedTickets=false;unsigned checks=0,verified=0,draws=0;DWORD w=1920,h=1080;
 std::filesystem::path oracleDirectory;unsigned oracleSamples=0;multi_scene::Frame oracleSource{};
 float mappedViewport[4]{0,0,1920,1080};
 std::array<DWORD,multi_scene::Owners> frameOwners{},seenOwners{};unsigned frameOwnerCount=0,seenOwnerCount=0,comparisonDraws=0;
 void check(bool b,const char* why){++checks;if(!b)throw std::runtime_error(why);}
 void init(ID3D11Device* device,ID3D11DeviceContext* context,BYTE* base,DWORD* s,HMODULE addon,Dispatch provided=nullptr){
  d=device;c=context;session=s;store=reinterpret_cast<Store*>(base+Offset);pool=reinterpret_cast<game_output::Pool*>(base+game_output::Offset);ledger=reinterpret_cast<replacement::Store*>(base+replacement::Offset);
  wchar_t baselineValue[4]{};GetEnvironmentVariableW(L"SFC_NATIVE_GATE_BASELINE",baselineValue,4);baseline=baselineValue[0]==L'1';dispatch=provided?provided:reinterpret_cast<Dispatch>(GetProcAddress(addon,"SFCNativeInsertionV1"));check(dispatch!=nullptr,"Native gate fixture export");
  D3D11_TEXTURE2D_DESC t{};t.Width=w;t.Height=h;t.MipLevels=t.ArraySize=1;t.SampleDesc.Count=8;t.Format=DXGI_FORMAT_R8G8B8A8_TYPELESS;t.BindFlags=D3D11_BIND_RENDER_TARGET|(sfc_spatial::percent()==100&&!probeAA?0:D3D11_BIND_SHADER_RESOURCE);
  check(SUCCEEDED(d->CreateTexture2D(&t,nullptr,&colour)),"Native gate fixture colour");
  D3D11_RENDER_TARGET_VIEW_DESC rv{};rv.Format=DXGI_FORMAT_R8G8B8A8_UNORM;rv.ViewDimension=D3D11_RTV_DIMENSION_TEXTURE2DMS;
  check(SUCCEEDED(d->CreateRenderTargetView(colour.Get(),&rv,&target)),"Native gate fixture view");
  t.SampleDesc.Count=1;t.Format=DXGI_FORMAT_R8G8B8A8_UNORM;t.BindFlags=D3D11_BIND_SHADER_RESOURCE;
  check(SUCCEEDED(d->CreateTexture2D(&t,nullptr,&resolved)),"Native gate resolved colour");check(SUCCEEDED(d->CreateShaderResourceView(resolved.Get(),nullptr,&resolvedView)),"Native gate resolved view");
  t.BindFlags=0;t.Usage=D3D11_USAGE_STAGING;t.CPUAccessFlags=D3D11_CPU_ACCESS_READ;check(SUCCEEDED(d->CreateTexture2D(&t,nullptr,&readNative)),"Native gate fixture staging");
  t.Width=sfc_spatial::extent(w);t.Height=sfc_spatial::extent(h);
  for(unsigned i=0;i<3;++i){t.Format=i?DXGI_FORMAT_R32_FLOAT:DXGI_FORMAT_B8G8R8A8_UNORM;check(SUCCEEDED(d->CreateTexture2D(&t,nullptr,&expected[i])),"Native gate expected staging");}
  t.Width=w;t.Height=h;
  if(sfc_spatial::percent()!=100||probeAA){
   D3D11_SHADER_RESOURCE_VIEW_DESC sv{};sv.Format=DXGI_FORMAT_R8G8B8A8_UNORM;sv.ViewDimension=D3D11_SRV_DIMENSION_TEXTURE2DMS;
   check(SUCCEEDED(d->CreateShaderResourceView(colour.Get(),&sv,&sampleView)),"Sample input");
   const char* shader=R"(Texture2DMS<float4,8> pixels:register(t0);
   float4 main(float4 p:SV_Position):SV_Target{uint2 q=uint2(p.xy);return pixels.Load(q/uint2(4,2),(q.x%4)+4*(q.y%2));})";
#ifdef SFC_STANDALONE_TRIANGLE_PROBE
   if(probeAA)shader=triangle_reference::sampleShader;
#endif
   ComPtr<ID3DBlob> code;
   check(SUCCEEDED(D3DCompile(shader,strlen(shader),nullptr,nullptr,nullptr,"main","ps_5_0",0,0,&code,nullptr)),"Sample shader");
   check(SUCCEEDED(d->CreatePixelShader(code->GetBufferPointer(),code->GetBufferSize(),nullptr,&sampleReader)),"Sample reader");
   auto a=t;a.Width=w*4;a.Height=h*2;a.Format=probeAA?DXGI_FORMAT_R32G32_UINT:DXGI_FORMAT_R8G8B8A8_UNORM;
   check(SUCCEEDED(d->CreateTexture2D(&a,nullptr,&sampleStage)),"Sample staging");
   a.Usage=D3D11_USAGE_DEFAULT;a.CPUAccessFlags=0;a.BindFlags=D3D11_BIND_RENDER_TARGET;
   check(SUCCEEDED(d->CreateTexture2D(&a,nullptr,&sampleTarget))&&SUCCEEDED(d->CreateRenderTargetView(sampleTarget.Get(),nullptr,&sampleRT)),"Sample output");
  }
  const char* source=R"(
float4 vs(uint i:SV_VertexID):SV_Position{float2 p[3]={float2(-1,-1),float2(-1,3),float2(3,-1)};return float4(p[i],0,1);}
struct O{float4 c:SV_Target;float z:SV_Depth;};
O fx(float4 p:SV_Position){O o;o.c=float4(0,1,0,1);o.z=1;return o;}
O nearFX(float4 p:SV_Position){if(uint(p.y)%64>=4)discard;O o;o.c=float4(0,0,.125,0);o.z=0;return o;}
float4 hud(float4 p:SV_Position):SV_Target{if(uint(p.x)%64>=8)discard;return float4(0,1,0,1);}
Texture2D<float4> image:register(t0);float4 copy(float4 p:SV_Position):SV_Target{return image.Load(int3(p.xy,0));}
)";
  ComPtr<ID3DBlob> v,f,b;check(SUCCEEDED(D3DCompile(source,strlen(source),nullptr,nullptr,nullptr,"vs","vs_4_1",0,0,&v,nullptr)),"Fixture VS");
  check(SUCCEEDED(D3DCompile(source,strlen(source),nullptr,nullptr,nullptr,"fx","ps_4_1",0,0,&f,nullptr)),"Fixture FX");
  check(SUCCEEDED(D3DCompile(source,strlen(source),nullptr,nullptr,nullptr,"copy","ps_4_1",0,0,&b,nullptr)),"Fixture blit");
  check(SUCCEEDED(d->CreateVertexShader(v->GetBufferPointer(),v->GetBufferSize(),nullptr,&vertex)),"Fixture VS create");
  check(SUCCEEDED(d->CreatePixelShader(f->GetBufferPointer(),f->GetBufferSize(),nullptr,&effect)),"Fixture FX create");
  check(SUCCEEDED(d->CreatePixelShader(b->GetBufferPointer(),b->GetBufferSize(),nullptr,&blit)),"Fixture blit create");
  ComPtr<ID3DBlob> nearCode,textCode;check(SUCCEEDED(D3DCompile(source,strlen(source),nullptr,nullptr,nullptr,"nearFX","ps_4_1",0,0,&nearCode,nullptr)),"Fixture near FX");
  check(SUCCEEDED(D3DCompile(source,strlen(source),nullptr,nullptr,nullptr,"hud","ps_4_1",0,0,&textCode,nullptr)),"Fixture native text");
  check(SUCCEEDED(d->CreatePixelShader(nearCode->GetBufferPointer(),nearCode->GetBufferSize(),nullptr,&nearEffect)),"Fixture near PS");
  check(SUCCEEDED(d->CreatePixelShader(textCode->GetBufferPointer(),textCode->GetBufferSize(),nullptr,&text)),"Fixture text PS");
  D3D11_BLEND_DESC a{};a.RenderTarget[0].BlendEnable=TRUE;a.RenderTarget[0].SrcBlend=a.RenderTarget[0].DestBlend=D3D11_BLEND_ONE;
  a.RenderTarget[0].BlendOp=a.RenderTarget[0].BlendOpAlpha=D3D11_BLEND_OP_ADD;a.RenderTarget[0].SrcBlendAlpha=a.RenderTarget[0].DestBlendAlpha=D3D11_BLEND_ONE;a.RenderTarget[0].RenderTargetWriteMask=15;
  check(SUCCEEDED(d->CreateBlendState(&a,&additive)),"Fixture native additive blend");
  D3D11_DEPTH_STENCIL_DESC z{};z.DepthEnable=TRUE;z.DepthWriteMask=D3D11_DEPTH_WRITE_MASK_ZERO;z.DepthFunc=D3D11_COMPARISON_LESS_EQUAL;
  check(SUCCEEDED(d->CreateDepthStencilState(&z,&farState)),"Fixture read-only depth");z.DepthEnable=FALSE;check(SUCCEEDED(d->CreateDepthStencilState(&z,&noDepth)),"Fixture HUD depth");
  D3D11_RASTERIZER_DESC r{};r.FillMode=D3D11_FILL_SOLID;r.CullMode=D3D11_CULL_NONE;r.DepthClipEnable=TRUE;r.ScissorEnable=TRUE;r.MultisampleEnable=TRUE;
  check(SUCCEEDED(d->CreateRasterizerState(&r,&raster)),"Fixture raster");
  D3D11_QUERY_DESC query{D3D11_QUERY_EVENT,0};check(SUCCEEDED(d->CreateQuery(&query,&expectedCopied)),"Fixture verification fence");
 }
 bool frame(const multi_scene::Frame& source,ID3D11DepthStencilView* depth,ID3D11RenderTargetView* back,bool verify){
#if defined(SFC_INTERIOR_AA) && defined(SFC_STANDALONE_TRIANGLE_PROBE)
  if(!cycle.view&&probeAA){
   wchar_t name[96]{};
   if(GetEnvironmentVariableW(L"SFC_TEST_AA_CHANNEL",name,96)==54){
    HANDLE handle=OpenFileMappingW(FILE_MAP_WRITE,FALSE,name);
    check(handle!=nullptr,"Live AA channel");
    cycle.view=static_cast<LONG*>(MapViewOfFile(handle,FILE_MAP_WRITE,0,0,256));
    CloseHandle(handle);
    check(cycle.view!=nullptr,"Live AA header");
   }
  }
  if(cycle.view){
   // First two samples use colour only. The first triangle request then
   // starts the asynchronous mesh upload ahead of the next verified frame.
   constexpr int modes[]={2,4,3,1,5,0};
   cycle.mode=verified<6?modes[verified]:0;
   InterlockedExchange(cycle.view+13,0x41410000|cycle.mode);
  }
#endif
  const float blue[]{0,0,1,1};c->ClearRenderTargetView(target.Get(),blue);c->ClearDepthStencilView(depth,D3D11_CLEAR_DEPTH,1,0);
  auto* rt=target.Get();c->OMSetRenderTargets(1,&rt,depth);c->OMSetDepthStencilState(nullptr,0);
  D3D11_VIEWPORT vp{0,0,float(w),float(h),0,1};c->RSSetViewports(1,&vp);
  bool inserted=false;armedVerification=false;frameOwnerCount=0;
  if(source.frame%37==0)store->current.flags|=4;else if(source.frame%19==0)store->current.flags|=8;
  if(!baseline&&valid(source)){
   for(DWORD member=0;member<source.count;++member){const auto& row=source.rows[member];Ticket t{};Reply reply{};
    if(!native_cohort::requested()&&(row[1]!=source.anchor||row[7]!=source.revision))continue;
    memcpy(t.session,session,16);t.pid=GetCurrentProcessId();t.thread=GetCurrentThreadId();t.frame=source.frame;t.owner=row[1];t.revision=row[7];t.model=row[5];t.source=row[6];
    t.manager=1;t.count=1;t.primary=1;t.secondary=1;t.generation=store->header.generation;t.sequence=source.sequence;t.hash=source.checksum;t.offered=source.offered;t.frameStart=store->header.frameStart;t.deadline=deadline(store->header,t.frameStart);memcpy(mappedViewport,row.data()+83,16);
   if(!rejectedTickets&&valid(t,store->header)){
    auto wrong=t;wrong.hash^=1;check(dispatch(DWORD(Action::Acquire),&wrong,&reply)!=DWORD(Result::Acquired),"Wrong camera/cohort ticket admitted");
    wrong=t;++wrong.generation;check(dispatch(DWORD(Action::Acquire),&wrong,&reply)!=DWORD(Result::Acquired),"Stale generation admitted");
    wrong=t;--wrong.frame;check(dispatch(DWORD(Action::Acquire),&wrong,&reply)!=DWORD(Result::Acquired),"Stale source frame admitted");
    wrong=t;wrong.session[0]^=1;check(dispatch(DWORD(Action::Acquire),&wrong,&reply)!=DWORD(Result::Acquired),"Foreign session admitted");
    wrong=t;++wrong.owner;check(dispatch(DWORD(Action::Acquire),&wrong,&reply)!=DWORD(Result::Acquired),"Wrong owner epoch admitted");
    wrong=t;++wrong.revision;check(dispatch(DWORD(Action::Acquire),&wrong,&reply)!=DWORD(Result::Acquired),"Wrong asset revision admitted");
    rejectedTickets=true;std::cout<<"NATIVE_GATE_REJECTIONS wrong_cohort_generation_frame_revision=1\n";
   }
   if(valid(t,store->header))missionWindow.request(*store,t);
   if(valid(t,store->header)&&dispatch(DWORD(Action::Acquire),&t,&reply)==DWORD(Result::Acquired)){
    // Snapshot expected triplet while the acquired lease prevents overwrite.
    // GPU copies precede Commit's read fence;CPU readback happens after Present.
    if(verify&&!armedVerification){
     for(auto& slot:pool->slots)if(output_wire::state(&slot)==output_wire::acquired&&slot.packet.source_frame==t.frame){
#if defined(SFC_INTERIOR_AA) && defined(SFC_STANDALONE_TRIANGLE_PROBE)
      // Replay from independently opened ORIGINAL textures before the receiver
      // commits. The sample oracle still tests the exact final colour and depth.
      wchar_t selection[2]{};
      if(cycle.view)selection[0]=wchar_t(L'0'+(cycle.mode>>1));
      const bool filter=(cycle.view||GetEnvironmentVariableW(L"SFC_UE_INTERIOR_AA",selection,2)==1)&&
          (selection[0]==L'1'||selection[0]==L'2');
      checkCrease=filter&&selection[0]==L'1'&&sfc_spatial::percent()==200&&probeAA;
      ComPtr<ID3D11ShaderResourceView> input[3];
      for(unsigned i=0;i<3;++i){
       ComPtr<ID3D11Texture2D> image;
       check(SUCCEEDED(d->OpenSharedResource(reinterpret_cast<HANDLE>(uintptr_t(slot.packet.handles[i])),IID_PPV_ARGS(&image))),"Fixture leased output");
       if(filter)check(SUCCEEDED(d->CreateShaderResourceView(image.Get(),nullptr,&input[i])),"Fixture reference input");
       if(!i&&checkCrease){
        if(!rawColour){D3D11_TEXTURE2D_DESC desc{};expected[0]->GetDesc(&desc);
         check(SUCCEEDED(d->CreateTexture2D(&desc,nullptr,&rawColour)),"Raw colour staging");}
        c->CopyResource(rawColour.Get(),image.Get());
       }
       if(i||!filter)c->CopyResource(expected[i].Get(),image.Get());
      }
      if(filter){
       float p[16];memcpy(p,row.data()+66,sizeof(p));
       const UINT s=sfc_spatial::percent();
       const auto pitch=.5f*(std::min)(p[0]*((UINT(mappedViewport[2])*s+99)/100),p[5]*((UINT(mappedViewport[3])*s+99)/100));
       check(referenceFilter.init(d.Get(),UINT(selection[0]-L'0')),"Fixture interior resources");
       auto* reference=referenceFilter.apply(c.Get(),input[0].Get(),input[1].Get(),input[2].Get(),{pitch,-p[10],0});
       check(reference!=nullptr,"Missing independently filtered reference");
       ComPtr<ID3D11Resource> result;reference->GetResource(&result);
       c->CopyResource(expected[0].Get(),result.Get());
      }
#else
      for(unsigned i=0;i<3;++i){ComPtr<ID3D11Texture2D> image;check(SUCCEEDED(d->OpenSharedResource(reinterpret_cast<HANDLE>(uintptr_t(slot.packet.handles[i])),IID_PPV_ARGS(&image))),"Fixture leased output");c->CopyResource(expected[i].Get(),image.Get());}
#endif
      oracleSource=source;armedVerification=true;break;
     }
     if(armedVerification){c->End(expectedCopied.Get());c->Flush();BOOL done=FALSE;const auto until=GetTickCount64()+1000;
      while(c->GetData(expectedCopied.Get(),&done,sizeof(done),0)==S_FALSE||!done){check(GetTickCount64()<until,"Fixture expected copy deadline");Sleep(1);}
      store->current.flags|=2; // Diagnostic readback frame,not a clean timing sample.
     }
    }
    const auto disposition=dispatch(DWORD(Action::Commit),&t,&reply);
    const bool comparisonNow=disposition==DWORD(Result::Displayed);
#if defined(SFC_INTERIOR_AA) && defined(SFC_STANDALONE_TRIANGLE_PROBE)
    if(comparisonNow&&armedVerification&&cycle.view&&!inserted)
     std::cout<<"COMPARISON_AA mode="<<cycle.mode<<std::endl;
#endif
    const bool suppressNow=disposition==DWORD(Result::Inserted);
    const bool insertedNow=suppressNow||comparisonNow;inserted|=insertedNow;
    if(!insertedNow&&!comparisonNow){dispatch(DWORD(Action::Cancel),&t,&reply);if(!inserted)armedVerification=false;}
    if(insertedNow){if(suppressNow){++draws;store->current.primary=store->current.secondary=1;}else ++comparisonDraws;check(frameOwnerCount<multi_scene::Owners,"Fixture owner bound");frameOwners[frameOwnerCount++]=t.owner;
     bool known=false;for(unsigned k=0;k<seenOwnerCount;++k)known|=seenOwners[k]==t.owner;if(!known){check(seenOwnerCount<multi_scene::Owners,"Fixture seen owner bound");seenOwners[seenOwnerCount++]=t.owner;}
     if(suppressNow&&native_cohort::requested())native_cohort::count(*reinterpret_cast<native_cohort::Store*>(reinterpret_cast<BYTE*>(store)-Offset+native_cohort::Offset),t,false,true);
     replacement::Receipt r{};if(suppressNow&&!native_gate::additive()&&replacement::sample(*ledger,t.frame,r)){r.owner=t.owner;r.revision=t.revision;r.flags|=replacement::Seen|replacement::Suppressed;replacement::write(ledger->receipt[t.frame%replacement::Frames],r);InterlockedIncrement(&ledger->suppressed);}}
   }
   }
  }
  // A normal native far effect with depth testing ON and writes OFF. It must
  // remain behind covered ship pixels,without any effect replay machinery.
  c->VSSetShader(vertex.Get(),nullptr,0);c->PSSetShader(effect.Get(),nullptr,0);c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
  c->OMSetBlendState(nullptr,nullptr,0xffffffff);c->OMSetDepthStencilState(farState.Get(),0);c->RSSetState(raster.Get());D3D11_RECT full{0,0,LONG(w),LONG(h)};c->RSSetScissorRects(1,&full);c->Draw(3,0);
  if(inserted&&armedVerification&&sampleReader){
   c->OMSetRenderTargets(0,nullptr,nullptr);
   D3D11_VIEWPORT large{0,0,float(w*4),float(h*2),0,1};D3D11_RECT rect{0,0,LONG(w*4),LONG(h*2)};
   auto* sampleOutput=sampleRT.Get();c->OMSetRenderTargets(1,&sampleOutput,nullptr);c->RSSetViewports(1,&large);c->RSSetScissorRects(1,&rect);
#ifdef SFC_STANDALONE_TRIANGLE_PROBE
   if(probeAA){
    edge.pass=fixtureReceiver->triangleProbe();
#ifdef SFC_INTERIOR_AA
    if(cycle.view){
     check(bool(edge.pass)==bool(cycle.mode&1),"Live triangle selection");
     check(cycle.view[14]==(0x41410000|cycle.mode),"Live AA acknowledgement");
     InterlockedOr(cycle.view+15,1L<<cycle.mode);
     std::cout<<"LIVE_AA mode="<<cycle.mode<<'\n';
    }
#endif
    ID3D11ShaderResourceView* views[2]{};
    if(edge.pass)edge.pass->probeViews(views);
    c->PSSetShaderResources(1,2,views);
   }
#endif
   c->PSSetShader(sampleReader.Get(),nullptr,0);auto* input=sampleView.Get();c->PSSetShaderResources(0,1,&input);c->Draw(3,0);
   if(probeAA){ID3D11ShaderResourceView* empty[2]{};c->PSSetShaderResources(1,2,empty);}
   c->CopyResource(sampleStage.Get(),sampleTarget.Get());c->RSSetViewports(1,&vp);c->RSSetScissorRects(1,&full);
   ID3D11ShaderResourceView* unbind=nullptr;c->PSSetShaderResources(0,1,&unbind);c->OMSetRenderTargets(1,&rt,depth);
  }
  // Near additive geometry uses native depth testing but does not write depth.
  c->OMSetBlendState(additive.Get(),nullptr,0xffffffff);c->PSSetShader(nearEffect.Get(),nullptr,0);c->Draw(3,0);
  // Depth-disabled text surrogate crosses returned and native pixels.
  c->OMSetBlendState(nullptr,nullptr,0xffffffff);c->OMSetDepthStencilState(noDepth.Get(),0);c->PSSetShader(text.Get(),nullptr,0);c->Draw(3,0);
  c->OMSetRenderTargets(0,nullptr,nullptr);
  c->ResolveSubresource(resolved.Get(),0,colour.Get(),0,DXGI_FORMAT_R8G8B8A8_UNORM);
  if(inserted&&armedVerification)c->CopyResource(readNative.Get(),resolved.Get());
  c->OMSetRenderTargets(1,&back,nullptr);c->OMSetDepthStencilState(noDepth.Get(),0);c->RSSetScissorRects(1,&full);c->PSSetShader(blit.Get(),nullptr,0);
  auto* view=resolvedView.Get();c->PSSetShaderResources(0,1,&view);c->Draw(3,0);ID3D11ShaderResourceView* none=nullptr;c->PSSetShaderResources(0,1,&none);
  return inserted;
 }
 void verify(DWORD owner){if(!armedVerification)return;D3D11_MAPPED_SUBRESOURCE actual{},ref[3]{},unfiltered{};
  if(checkCrease)check(SUCCEEDED(c->Map(rawColour.Get(),0,D3D11_MAP_READ,0,&unfiltered)),"Raw colour readback");
  check(SUCCEEDED(c->Map(readNative.Get(),0,D3D11_MAP_READ,0,&actual)),"Native fixture readback");
  for(unsigned i=0;i<3;++i)check(SUCCEEDED(c->Map(expected[i].Get(),0,D3D11_MAP_READ,0,&ref[i])),"Reference fixture readback");
  if(!oracleDirectory.empty()&&oracleSamples<2&&(verified==0||verified>=4)){
   std::filesystem::create_directories(oracleDirectory);const auto prefix=oracleDirectory/std::to_wstring(oracleSamples++);
   std::ofstream sourceFile(prefix.wstring()+L"-source.bin",std::ios::binary);sourceFile.write(reinterpret_cast<const char*>(&oracleSource),sizeof(oracleSource));
   check(bool(sourceFile),"Oracle source write");
   for(unsigned plane=0;plane<3;++plane){
    std::ofstream file(prefix.wstring()+L"-"+std::to_wstring(plane)+L".raw",std::ios::binary);
    for(unsigned y=0;y<h;++y)file.write(static_cast<const char*>(ref[plane].pData)+y*ref[plane].RowPitch,w*4);
    check(bool(file),"Oracle raw write");
   }
  }
  wchar_t snapshot[2048]{};
  if(verified==0&&GetEnvironmentVariableW(L"SFC_UE_EDGE_SNAPSHOT",snapshot,2048)>0){
   std::ofstream file(snapshot,std::ios::binary);
   for(unsigned y=0;y<h;++y)file.write(static_cast<const char*>(actual.pData)+y*actual.RowPitch,w*4);
   check(bool(file),"Spatial fixture snapshot write");
  }
  D3D11_MAPPED_SUBRESOURCE samples{};
  if(sampleStage)check(SUCCEEDED(c->Map(sampleStage.Get(),0,D3D11_MAP_READ,0,&samples)),"Individual samples");
  unsigned peakErr=0;unsigned mismatches=0,covered=0,textCovered=0;std::array<unsigned,multi_scene::Owners> ownerPixels{};
  const unsigned scale=sfc_spatial::percent();
#ifdef SFC_STANDALONE_TRIANGLE_PROBE
  if(edge.pass)edge.begin(oracleSource,mappedViewport);
  unsigned quantizationChecks=0;
#endif
  for(unsigned y=0;y<h;++y)for(unsigned x=0;x<w;++x){
   if(scale!=100||probeAA){
    // D3D11 standard eight sample positions in sixteenths from pixel origin.
    constexpr int px[8]={9,7,13,5,3,1,11,15},py[8]={5,11,9,3,13,7,15,1};
    unsigned sum[3]{};
#ifdef SFC_STANDALONE_TRIANGLE_PROBE
    DWORD control[8]{};
#endif
    for(unsigned n=0;n<8;++n){
     auto coord=[&](unsigned v,unsigned axis,int sample){
      const int a=int(mappedViewport[axis]),size=int(mappedViewport[axis+2]),local=int(v)-a;
      if(local<0||local>=size)return -1;
      return int(sfc_spatial::origin(a)+(16*local+sample)*sfc_spatial::extent(size)/(16*size));
     };
     int sx=coord(x,0,px[n]),sy=coord(y,1,py[n]);
     DWORD value=0xff00ff00;
     if(sx>=0&&sy>=0){
      auto get=[&](int plane,void* dest){memcpy(dest,static_cast<BYTE*>(ref[plane].pData)+sy*ref[plane].RowPitch+sx*4,4);};
      DWORD id;float z;get(2,&id);get(1,&z);
      for(unsigned k=0;k<frameOwnerCount;++k)if(id==frameOwners[k]&&std::isfinite(z)&&z>=0&&z<1){
       ++ownerPixels[k];++covered;if(x%64<8)++textCovered;
       DWORD b;get(0,&b);value=(b&0xff00ff00u)|((b&255)<<16)|((b>>16)&255);break;
      }
     }
     const auto* raw=static_cast<const BYTE*>(samples.pData)+(y*2+n/4)*samples.RowPitch+(4*x+n%4)*(probeAA?8:4);
     DWORD observed;memcpy(&observed,raw,4);
#ifdef SFC_STANDALONE_TRIANGLE_PROBE
     if(probeAA){
      const unsigned slot=observed>>24;observed|=0xff000000;
      float sampleZ;memcpy(&sampleZ,raw+4,4);
      if(edge.pass){
       value=edge.lookup(ref,sx,sy,slot,sampleZ,x,y,px[n],py[n],mappedViewport,value);
       if(checkCrease)value=edge.crease(ref,unfiltered,samples,sx,sy,slot,sampleZ,x,y,value);
      }
     }
#endif
     if(observed!=value){if(!mismatches)std::cout<<"sample mismatch "<<x<<","<<y<<" n="<<n<<" actual="<<std::hex<<observed<<" expected="<<value<<std::dec<<'\n';++mismatches;}
     if(y%64<4)value=(value&0xff00ffffu)|((std::min<DWORD>)(255,((value>>16)&255)+32)<<16);
     if(x%64<8)value=0xff00ff00;
#ifdef SFC_STANDALONE_TRIANGLE_PROBE
     control[n]=value;
#endif
     for(int k=0;k<3;++k)sum[k]+=(value>>(8*k))&255;
    }
    DWORD got;memcpy(&got,static_cast<BYTE*>(actual.pData)+y*actual.RowPitch+x*4,4);
    unsigned err=0;
    for(int k=0;k<3;++k)err=(std::max)(err,unsigned(abs(int((got>>(8*k))&255)*8-int(sum[k]))));
    // Compare individual samples exactly before post effects and the actual native resolve after.
    if(err>0&&x%64<8)++mismatches;
    if(err>=8&&y%64>=4){
#ifdef SFC_STANDALONE_TRIANGLE_PROBE
     // Direct byte equality still applies to each of the eight input samples.
     // Only accept an outlying final average if independent same-size hardware
     // replay of those eight expected bytes gives exactly the observed colour.
     if(++quantizationChecks>96||err>16||x%64<8||
        !triangle_reference::replay(d.Get(),c.Get(),vertex.Get(),control,got,w,h,x,y))++mismatches;
#else
     ++mismatches;
#endif
    }
    if(err>16&&y%64<4)++mismatches;
    if(err>peakErr){peakErr=err;std::cout<<"resolve error "<<x<<","<<y<<" eighths="<<err<<" got="<<std::hex<<got<<std::dec<<" sums="<<sum[0]<<","<<sum[1]<<","<<sum[2]<<'\n';}
    continue;
   }
   DWORD id{};float z=1;
   const auto qx=game_output::native_pixels(*pool)?int(x):static_cast<int>(floor((float(x)+.5f-mappedViewport[0])*w/mappedViewport[2]));
   const auto qy=game_output::native_pixels(*pool)?int(y):static_cast<int>(floor((float(y)+.5f-mappedViewport[1])*h/mappedViewport[3]));
   if(qx>=0&&qy>=0&&qx<int(w)&&qy<int(h)){memcpy(&id,static_cast<BYTE*>(ref[2].pData)+qy*ref[2].RowPitch+qx*4,4);memcpy(&z,static_cast<BYTE*>(ref[1].pData)+qy*ref[1].RowPitch+qx*4,4);}
   DWORD expectedColour=0xff00ff00; // native green background/effect
   bool accepted=id==owner;if(native_cohort::requested()){accepted=false;for(unsigned k=0;k<frameOwnerCount;++k)if(id==frameOwners[k]){accepted=true;++ownerPixels[k];break;}}
   if(accepted&&std::isfinite(z)&&z>=0&&z<1){++covered;if(x%64<8)++textCovered;DWORD bgra{};memcpy(&bgra,static_cast<BYTE*>(ref[0].pData)+qy*ref[0].RowPitch+qx*4,4);expectedColour=(bgra&0xff00ff00u)|((bgra&0xff)<<16)|((bgra>>16)&0xff);expectedColour|=0xff000000;}
   if(y%64<4){const auto blue=(std::min<DWORD>)(255,((expectedColour>>16)&255)+32);expectedColour=(expectedColour&0xff00ffffu)|(blue<<16);}
   if(x%64<8)expectedColour=0xff00ff00;
   DWORD pixel{};memcpy(&pixel,static_cast<BYTE*>(actual.pData)+y*actual.RowPitch+x*4,4);if(pixel!=expectedColour)++mismatches;
  }
#ifdef SFC_STANDALONE_TRIANGLE_PROBE
  if(edge.pass){
   std::cout<<"TRIANGLE_CHECK samples="<<edge.probed<<" changed="<<edge.changed<<" added="<<edge.added<<" removed="<<edge.removed<<'\n';
   check(edge.probed==w*h*8&&edge.added&&edge.removed,"Triangle fixture must change silhouette");
  }
#endif
  if(sampleStage)c->Unmap(sampleStage.Get(),0);
  if(checkCrease)c->Unmap(rawColour.Get(),0);
  c->Unmap(readNative.Get(),0);for(unsigned i=0;i<3;++i)c->Unmap(expected[i].Get(),0);
  std::cout<<"NATIVE_GATE_PIXELS mismatches="<<mismatches<<" covered="<<covered<<" native_depth_and_text=1\n";
  if(native_cohort::requested()){unsigned present=0;for(auto pixels:ownerPixels)present+=pixels>10;for(unsigned k=0;k<frameOwnerCount;++k)std::cout<<"NATIVE_MEMBER_PIXELS owner="<<frameOwners[k]<<" pixels="<<ownerPixels[k]<<'\n';std::cout<<"NATIVE_COHORT_PIXELS owners_with_pixels="<<present<<" seen_owners="<<seenOwnerCount<<'\n';if(verified)check(present>=2,"Multiple independent ship pixels required");}
  check(covered>100&&textCovered>10&&mismatches==0,"Native gate colour/depth/coverage/native text mismatch");++verified;armedVerification=false;
 }
};
}

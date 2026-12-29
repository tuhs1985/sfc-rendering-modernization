// Offline only. Real D3D11 8x resolve with foreground, uncovered and mixed-owner samples.
#include <windows.h>
#include <cstdio>
#include <stdexcept>
#include "../tools/remix_runtime/ship_replacement_compositor.h"
using Microsoft::WRL::ComPtr;
static void ok(bool b){if(!b)throw std::runtime_error("spatial assertion");}
static void hr(HRESULT h){ok(SUCCEEDED(h));}
int main(){
 try{
 for(const auto level:{D3D_FEATURE_LEVEL_10_1,D3D_FEATURE_LEVEL_11_0}){
 ComPtr<ID3D11Device>d;ComPtr<ID3D11DeviceContext>c;
 hr(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,&level,1,D3D11_SDK_VERSION,&d,nullptr,&c));
 auto image=[&](UINT w,DXGI_FORMAT f,UINT n,UINT bind,const void* data=nullptr){
 D3D11_TEXTURE2D_DESC desc{};desc.Width=w;desc.Height=w;desc.MipLevels=desc.ArraySize=1;desc.Format=f;desc.SampleDesc.Count=n;desc.BindFlags=bind;
 if(!bind&&!data){desc.Usage=D3D11_USAGE_STAGING;desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;}
 D3D11_SUBRESOURCE_DATA src{data,w*4,0};ComPtr<ID3D11Texture2D> t;hr(d->CreateTexture2D(&desc,data?&src:nullptr,&t));return t;};
 auto dst=image(4,DXGI_FORMAT_B8G8R8A8_UNORM,8,D3D11_BIND_RENDER_TARGET);
 auto z=image(4,DXGI_FORMAT_R32_TYPELESS,8,D3D11_BIND_DEPTH_STENCIL);
 ComPtr<ID3D11RenderTargetView>rt;hr(d->CreateRenderTargetView(dst.Get(),nullptr,&rt));
 D3D11_DEPTH_STENCIL_VIEW_DESC ds{};ds.Format=DXGI_FORMAT_D32_FLOAT;ds.ViewDimension=D3D11_DSV_DIMENSION_TEXTURE2DMS;
 ComPtr<ID3D11DepthStencilView>dv;hr(d->CreateDepthStencilView(z.Get(),&ds,&dv));
 ship_triplet::Key k{};k.session[0]=k.sourceSession[0]=k.asset[0]=1;k.sourcePid=k.owner=k.objectId=k.revision=k.frame=k.resourceEpoch=k.depthConvention=1;
 k.pose=k.camera=1;k.width=k.height=4;k.viewport[0]=k.viewport[1]=1;k.viewport[2]=k.viewport[3]=2;
 ship_replacement::DepthCompositor draw(d.Get(),true);
 auto resolve=image(4,DXGI_FORMAT_B8G8R8A8_UNORM,1,D3D11_BIND_RENDER_TARGET);
 auto cpu=image(4,DXGI_FORMAT_B8G8R8A8_UNORM,1,0);
 for(UINT scale:{100u,150u,200u}){
 // Synthetic temporal inputs: alpha alone, then red prefiltered over black.
 // These characterize the current insertion contract, not a TAA implementation.
 for(UINT input:{0xffff0000u,0x80ff0000u,0x80800000u}){
 UINT w=4*scale/100,colors[64]{},ids[64]{};float depth[64]{};
 for(UINT y=0;y<w;++y)for(UINT x=0;x<w;++x){
 auto i=y*w+x;ids[i]=1;depth[i]=0.25f;colors[i]=input;
 if(x>=w/2)depth[i]=0.75f;
 if(scale>100&&x==w/2-1){ids[i]=y<w/2?0:2;colors[i]=0xff00ff00;}
 }
 auto a=image(w,DXGI_FORMAT_B8G8R8A8_UNORM,1,D3D11_BIND_SHADER_RESOURCE,colors);
 auto b=image(w,DXGI_FORMAT_R32_FLOAT,1,D3D11_BIND_SHADER_RESOURCE,depth);
 auto e=image(w,DXGI_FORMAT_R32_FLOAT,1,D3D11_BIND_SHADER_RESOURCE,ids);
 ComPtr<ID3D11ShaderResourceView>s[3];hr(d->CreateShaderResourceView(a.Get(),nullptr,&s[0]));hr(d->CreateShaderResourceView(b.Get(),nullptr,&s[1]));hr(d->CreateShaderResourceView(e.Get(),nullptr,&s[2]));
 ID3D11ShaderResourceView* v[]{s[0].Get(),s[1].Get(),s[2].Get()};
 float bg[]={0,0,1,1};c->ClearRenderTargetView(rt.Get(),bg);c->ClearDepthStencilView(dv.Get(),D3D11_CLEAR_DEPTH,0.5f,0);
 for(UINT id:{1u,2u}){k.objectId=k.owner=id;
 ok(draw.draw(rt.Get(),dv.Get(),v,k,ship_replacement::ImageLayout::NativeTarget,scale));}
 c->ResolveSubresource(resolve.Get(),0,dst.Get(),0,DXGI_FORMAT_B8G8R8A8_UNORM);c->CopyResource(cpu.Get(),resolve.Get());
 D3D11_MAPPED_SUBRESOURCE map{};hr(c->Map(cpu.Get(),0,D3D11_MAP_READ,0,&map));
 for(UINT y=0;y<4;++y)for(UINT x=0;x<4;++x){
 UINT pixel=reinterpret_cast<UINT*>(static_cast<BYTE*>(map.pData)+y*map.RowPitch)[x];
 UINT expected=x!=1||y==0||y==3?0xff0000ff:scale==100?0xffff0000:y==1?0xff800080:0xff808000;
 // At 150% the 2x2 viewport spans three texels. The left column gets
 // five red samples. Two samples per bottom pixel see the second owner.
 if(scale==150&&x==1&&y==1)expected=0xff9f0060;
 if(scale==150&&x==1&&y==2)expected=0xff9f4020;
 if(scale==150&&x==2&&y==2)expected=0xff0040bf;
 if(input==0x80800000u&&x==1&&(y==1||y==2)){
    const UINT red=scale==100?128:scale==150?80:64;
    expected=(expected&0xff00ffff)|(red<<16);
 }
 // A half-intensity 8-bit resolve may round 127.5 either way.
 for(int shift=0;shift<32;shift+=8){int want=(expected>>shift)&255,got=(pixel>>shift)&255;
 ok(got==want||(want==128&&got==127));}}
 c->Unmap(cpu.Get(),0);printf("PASS FL %x %u%% input=%08x native viewport, depth, mixed edges\n",level,scale,input);
 }
 }
 }
 }catch(const std::exception& e){puts(e.what());return 1;}
}

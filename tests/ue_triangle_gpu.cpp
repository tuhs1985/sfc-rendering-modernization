// Real current-user IPC, x86 receiver and native D3D11 sample coverage. No game.
#include <windows.h>
#include <cstdio>
#include <stdexcept>
#include "../tools/remix_runtime/ship_replacement_compositor.h"
#include "../tools/remix_runtime/ship_triangle_coverage.h"
using Microsoft::WRL::ComPtr;
static void require(bool b,int line){if(!b){printf("line %d\n",line);throw std::runtime_error("triangle regression");}}
#define EXPECT(x) require((x),__LINE__)
static void check(HRESULT h){if(FAILED(h)){printf("HRESULT %08x\n",unsigned(h));throw std::runtime_error("GPU");}}

static void test(D3D_FEATURE_LEVEL level,UINT scale){
    ComPtr<ID3D11Device>d;ComPtr<ID3D11DeviceContext>c;
    check(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,&level,1,D3D11_SDK_VERSION,&d,nullptr,&c));
    auto image=[&](UINT w,DXGI_FORMAT format,UINT samples,UINT bind,const void* data=nullptr){
        D3D11_TEXTURE2D_DESC desc{};desc.Width=w;desc.Height=w;desc.MipLevels=desc.ArraySize=1;
        desc.Format=format;desc.SampleDesc.Count=samples;desc.BindFlags=bind;
        if(!bind){desc.Usage=D3D11_USAGE_STAGING;desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;}
        D3D11_SUBRESOURCE_DATA src{data,w*4,0};ComPtr<ID3D11Texture2D> t;
        check(d->CreateTexture2D(&desc,data?&src:nullptr,&t));return t;
    };
    constexpr auto format=DXGI_FORMAT_B8G8R8A8_UNORM;
    auto dst=image(16,format,8,D3D11_BIND_RENDER_TARGET),z=image(16,DXGI_FORMAT_R32_TYPELESS,8,D3D11_BIND_DEPTH_STENCIL);
    auto temp=image(16,format,1,D3D11_BIND_RENDER_TARGET),read=image(16,format,1,0);
    ComPtr<ID3D11RenderTargetView>rt;check(d->CreateRenderTargetView(dst.Get(),nullptr,&rt));
    D3D11_DEPTH_STENCIL_VIEW_DESC ds{};ds.Format=DXGI_FORMAT_D32_FLOAT;ds.ViewDimension=D3D11_DSV_DIMENSION_TEXTURE2DMS;
    ComPtr<ID3D11DepthStencilView>dv;check(d->CreateDepthStencilView(z.Get(),&ds,&dv));
    ship_triplet::Key key{};key.session[0]=key.sourceSession[0]=key.asset[0]=1;
    key.sourcePid=GetCurrentProcessId();key.revision=key.frame=key.resourceEpoch=key.depthConvention=1;
    key.width=key.height=16;key.viewport[0]=key.viewport[1]=1;key.viewport[2]=key.viewport[3]=12;
    // A shared mesh. Two visible owners touch at x=7.5, exactly four samples each.
    const DWORD ids[2]={0x12345u,0x51234u};
    multi_scene::Frame f{};f.frame=f.revision=1;f.sequence=f.offered=1;f.anchor=ids[0];f.count=2;
    native_cohort::Manifest m{};m.session[0]=1;m.anchor=f.anchor;m.frame=m.revision=1;m.sequence=m.output=1;m.count=2;
    for(unsigned i=0;i<2;++i){
        auto& r=f.rows[i];r[1]=ids[i];r[2]=r[4]=r[5]=r[6]=r[47]=r[48]=r[94]=1;r[7]=i+1;
        const float model[]={1,0,0,i?13.f/3:0.f,0,1,0,0,0,0,1,0,0,0,0,1};
        const float view[]={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1};
        const float projection[]={1,0,0,0,0,1,0,0,0,0,-1,-2,0,0,-1,0};
        const float vp[]={1,1,12,12,6,6};
        memcpy(r.data()+8,model,64);memcpy(r.data()+49,view,64);memcpy(r.data()+66,projection,64);memcpy(r.data()+83,vp,24);
        m.members[i]={ids[i],i+1,1,1,i+1,{}};memset(m.members[i].content,0x44,32);
    }
    auto seal=[&]{key.camera=key.pose=m.hash=f.checksum=multi_scene::checksum(f);m.checksum=native_cohort::checksum(m);};
    seal();key.owner=key.objectId=ids[0];
    ship_triangle::Pass pass(d.Get(),key.session,key.sourcePid);
    ship_replacement::DepthCompositor compositor(d.Get(),true);
    EXPECT(!pass.prepare(m,f,key,scale)); // schedules only, waiting must never block
    pass.poll();pass.poll();
    EXPECT(pass.prepare(m,f,key,scale));
    EXPECT(pass.uploads()==1);
    const UINT w=16*scale/100,edge=scale/100+6*scale/100;
    auto draw=[&](float foreground,bool coverage,bool noDonor){
        UINT rgba[1024]{},id[1024]{};float depth[1024]{};
        for(UINT y=0;y<w;++y)for(UINT x=0;x<w;++x){
            // Leave a one-texel hole for numeric donor search. Exclude a distant same-owner magenta pixel.
            const UINT i=y*w+x;const bool right=x>edge;
            rgba[i]=right?0xff00ff00:0xffff0000;id[i]=right?ids[1]:ids[0];depth[i]=.5f;
            if(x==edge){rgba[i]=0xffff00ff;depth[i]=.99f;}
            if(noDonor&&x<=edge)id[i]=0;
        }
        ComPtr<ID3D11ShaderResourceView> srv[3];
        for(int k=0;k<3;++k){
            auto t=image(w,k?DXGI_FORMAT_R32_FLOAT:format,1,D3D11_BIND_SHADER_RESOURCE,
                         k==0?static_cast<void*>(rgba):k==1?static_cast<void*>(depth):static_cast<void*>(id));
            check(d->CreateShaderResourceView(t.Get(),nullptr,&srv[k]));
        }
        ID3D11ShaderResourceView* views[]{srv[0].Get(),srv[1].Get(),srv[2].Get()};
        const float blue[]{0,0,1,1};c->ClearRenderTargetView(rt.Get(),blue);
        c->ClearDepthStencilView(dv.Get(),D3D11_CLEAR_DEPTH,foreground,0);
        for(unsigned i:{1u,0u}){
            key.owner=key.objectId=ids[i];key.revision=i+1;
            EXPECT(compositor.draw(rt.Get(),dv.Get(),views,key,ship_replacement::ImageLayout::NativeTarget,
                                   scale,coverage?&pass:nullptr));
        }
        c->ResolveSubresource(temp.Get(),0,dst.Get(),0,format);c->CopyResource(read.Get(),temp.Get());
        D3D11_MAPPED_SUBRESOURCE map{};check(c->Map(read.Get(),0,D3D11_MAP_READ,0,&map));
        auto pixel=[&](int x,int y){return reinterpret_cast<UINT*>(static_cast<BYTE*>(map.pData)+y*map.RowPitch)[x];};
        EXPECT(pixel(0,5)==0xff0000ff && pixel(13,10)==0xff0000ff && pixel(9,0)==0xff0000ff);
        DWORD p=pixel(7,7);
        if(coverage && foreground>.5f&&!noDonor){
            EXPECT(pixel(1,8)==0xffff0000 && pixel(12,10)==0xff00ff00);
            EXPECT((p&255)==0 && abs(int((p>>16)&255)-128)<=1 && abs(int((p>>8)&255)-128)<=1);
        }
        if(coverage && (foreground<.5f||noDonor))EXPECT(pixel(2,3)==0xff0000ff);
        c->Unmap(read.Get(),0);return p;
    };
    DWORD smooth=draw(.8f,true,false);
    draw(.4f,true,false);draw(.8f,true,true);
    EXPECT(draw(.8f,false,false)!=smooth);
    // Replacing the current ticket can never expose the preceding private pass.
    auto wrong=m;wrong.session[1]=2;wrong.checksum=native_cohort::checksum(wrong);
    EXPECT(!pass.prepare(wrong,f,key,scale));EXPECT(!pass.matches(key,scale));
    wrong=m;wrong.members[1].content[1]^=2;wrong.checksum=native_cohort::checksum(wrong);
    EXPECT(!pass.prepare(wrong,f,key,scale));
    f.rows[0][8]=0x7fc00000;seal();EXPECT(!pass.prepare(m,f,key,scale));
    printf("PASS FL%x %u%% shared upload, off, 4+4 owners, viewport, foreground, missing donor and stale frames\n",level,scale);
}

int main(){
    try{
        if(getchar()!='1')return 2;
        for(const auto level:{D3D_FEATURE_LEVEL_10_1,D3D_FEATURE_LEVEL_11_0})
            for(UINT scale:{100u,125u,150u,200u})test(level,scale);
    }catch(const std::exception& e){puts(e.what());return 1;}
}

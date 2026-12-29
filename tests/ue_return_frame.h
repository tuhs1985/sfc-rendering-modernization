// Standalone scene triplets and native target shared by the AA and player timing labs.
#pragma once
#include "ue_coverage_mesh_wire.h"
#include "ship_replacement_compositor.h"
#include <filesystem>
#include <algorithm>
#include <memory>
#include <dxgi1_4.h>
using namespace coverage_lab;
namespace {
constexpr UINT W=1920,H=1080;
constexpr UINT clearColour=0xff15213du;
struct Record{UINT packed,colour;float depth;};
struct Frame{
    UINT scale,w,h,tick,ships;
    std::vector<UINT> colours,ids;
    std::vector<float> depths;
    Views views;
    Frame(Device& gpu,const std::filesystem::path& lab,UINT pct,UINT t):
        scale(pct),w(W*pct/100),h(H*pct/100),tick(t),ships(t<69?1:6),
        colours(w*h,0xffff00ff),ids(w*h),depths(w*h,1.f){
        auto path=lab/("scale"+std::to_string(scale))/("frame-"+std::to_string(t)+".bin");
        const auto bytes=std::filesystem::file_size(path);
        need(bytes && bytes%sizeof(Record)==0 && bytes<=w*h*sizeof(Record),"sparse frame size");
        std::vector<Record> records(size_t(bytes/sizeof(Record)));
        std::ifstream f(path,std::ios::binary);need(bool(f.read(reinterpret_cast<char*>(records.data()),bytes)),"frame");
        for(const auto& r:records){
            auto id=r.packed>>24, i=r.packed&0xffffff;
            need(id>0 && id<=ships && i<w*h && !ids[i] && isfinite(r.depth) && r.depth>0,"frame entry");
            depths[i]=1.0000666379928589f-2.0000667572021484f*(30500.f/15.89772272f)/r.depth;
            need(depths[i]>=0 && depths[i]<1,"depth");
            ids[i]=id;colours[i]=r.colour|0xff000000;
        }
        const void* planes[]={colours.data(),depths.data(),ids.data()};
        for(int i=0;i<3;++i){
            auto tex=gpu.texture(w,h,i?DXGI_FORMAT_R32_FLOAT:bgra,1,D3D11_BIND_SHADER_RESOURCE);
            gpu.c->UpdateSubresource(tex.Get(),0,nullptr,planes[i],w*4,0);
            check(gpu.d->CreateShaderResourceView(tex.Get(),nullptr,&views[i]));
        }
    }
};
std::vector<UINT> read(Device& gpu,ID3D11Resource* resource,UINT w,UINT h){
    auto stage=gpu.texture(w,h,bgra,1,0);
    gpu.c->CopyResource(stage.Get(),resource);
    D3D11_MAPPED_SUBRESOURCE image{};
    check(gpu.c->Map(stage.Get(),0,D3D11_MAP_READ,0,&image));
    std::vector<UINT> pixels(w*h);
    for(UINT y=0;y<h;++y)memcpy(pixels.data()+y*w,static_cast<BYTE*>(image.pData)+y*image.RowPitch,w*4);
    gpu.c->Unmap(stage.Get(),0);return pixels;
}
struct Target {
    Device& gpu;
    ship_replacement::DepthCompositor compositor;
    ComPtr<ID3D11Texture2D> target,resolved,z;
    ComPtr<ID3D11RenderTargetView> rt;
    ComPtr<ID3D11DepthStencilView> dv;
    Target(Device& g,bool inspect=false):gpu(g),compositor(g.d.Get(),true){
        // Use separate, sample-readable targets only for the native layer test.
        // Extra bind flags can affect fixed-function UNORM resolve rounding.
        const UINT extra=inspect?D3D11_BIND_SHADER_RESOURCE:0;
        target=gpu.texture(W,H,bgra,8,D3D11_BIND_RENDER_TARGET|extra);
        z=gpu.texture(W,H,DXGI_FORMAT_R32_TYPELESS,8,D3D11_BIND_DEPTH_STENCIL|extra);
        resolved=gpu.texture(W,H,bgra,1,D3D11_BIND_RENDER_TARGET);
        check(gpu.d->CreateRenderTargetView(target.Get(),nullptr,&rt));
        D3D11_DEPTH_STENCIL_VIEW_DESC dd{};dd.Format=DXGI_FORMAT_D32_FLOAT;dd.ViewDimension=D3D11_DSV_DIMENSION_TEXTURE2DMS;
        check(gpu.d->CreateDepthStencilView(z.Get(),&dd,&dv));
    }
    void draw(const Frame& f,ID3D11ShaderResourceView* view,float limit=1,const UINT* viewport=nullptr){
        float bg[4]={21.f/255,33.f/255,61.f/255,1};
        gpu.c->ClearRenderTargetView(rt.Get(),bg);gpu.c->ClearDepthStencilView(dv.Get(),D3D11_CLEAR_DEPTH,limit,0);
        ship_triplet::Key k{};k.session[0]=k.sourceSession[0]=k.asset[0]=1;
        k.sourcePid=k.revision=k.resourceEpoch=k.depthConvention=1;k.frame=f.tick;
        k.pose=k.camera=1;k.width=k.viewport[2]=W;k.height=k.viewport[3]=H;
        if(viewport)for(unsigned j=0;j<4;++j)k.viewport[j]=viewport[j];
        ID3D11ShaderResourceView* src[]={view,f.views[1].Get(),f.views[2].Get()};
        for(UINT i=1;i<=f.ships;++i){
            k.objectId=k.owner=i;
            need(compositor.draw(rt.Get(),dv.Get(),src,k,ship_replacement::ImageLayout::NativeTarget,f.scale),"draw rejected");
        }
        gpu.c->ResolveSubresource(resolved.Get(),0,target.Get(),0,bgra);
    }

    void verify(const Frame& f,const std::vector<UINT>& src,float limit,const std::string& name){
        const auto image=read(gpu,resolved.Get(),W,H);
        std::ofstream file;
        if(!name.empty())file.open(name,std::ios::binary);
        constexpr UINT sx[]={9,7,13,5,3,1,11,15},sy[]={5,11,9,3,13,7,15,1};
        UINT blocked=0,covered=0;
        for(UINT y=0;y<H;++y)for(UINT x=0;x<W;++x){
            UINT i=y*W+x;int sums[3]={};unsigned mask=0;
            for(UINT n=0;n<8;++n){
                UINT j=((y*16+sy[n])*f.scale/1600)*f.w+((x*16+sx[n])*f.scale/1600);
                bool show=f.ids[j]!=0 && f.depths[j]<=limit;
                if(show)mask|=1<<n;
                if(!show&&f.ids[j])++blocked;
                auto pixel=show?src[j]:clearColour;
                for(UINT k=0;k<3;k++)sums[k]+=(pixel>>(8*k))&255;
            }
            for(UINT k=0;k<3;++k){
                int value=(image[i]>>(8*k))&255;
                if(abs(8*value-sums[k])>8){
                    printf("pixel %u,%u scale %u tick %u limit %.4f channel %u got %d expected %.3f mask %x pixel %08x\n",
                           x,y,f.scale,f.tick,limit,k,value,sums[k]/8.,mask,image[i]);

                    throw std::runtime_error("resolve mismatch");
                }
            }
            if(mask){
                ++covered;
                if(!name.empty()){
                    UINT record[]={i|(mask<<24),image[i]};
                    file.write(reinterpret_cast<char*>(record),8);
                }
            }else need(image[i]==clearColour,"background");
        }
        if(limit==1)need(covered>0,"empty resolve");
        if(limit<1 && f.tick==64)need(blocked && covered,"foreground not exercised");
        if(!name.empty())need(bool(file),"evidence");
    }
};
UINT64 memory(Device& gpu){
    ComPtr<IDXGIDevice> dx;check(gpu.d.As(&dx));
    ComPtr<IDXGIAdapter> adapter;check(dx->GetAdapter(&adapter));
    ComPtr<IDXGIAdapter3> info;check(adapter.As(&info));
    DXGI_QUERY_VIDEO_MEMORY_INFO m{};check(info->QueryVideoMemoryInfo(0,DXGI_MEMORY_SEGMENT_GROUP_LOCAL,&m));
    return m.CurrentUsage;
}
}

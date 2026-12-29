// Independent read-back oracle for isolated ship colour. All comparisons are
// against unchanged CPU copies of the saved UE triplet, before native insertion.
#pragma once
#include "ue_return_frame.h"
#include "ue_smaa_pass.h"
namespace {
struct Lens {
    float pitch,farDepth;
    bool compatible(float a,float b)const{
        return b>=0 && b<1 && fabsf(b-a)*pitch<=4.f*(farDepth-(std::max)(a,b));
    }
};

UINT checkSource(Device& g,const Frame& f,Lens lens,ID3D11ShaderResourceView* result,
                 std::vector<UINT>* saved=nullptr){
    need(result && result!=f.views[0].Get(),"unexpected SMAA bypass");
    ComPtr<ID3D11Resource> res;
    result->GetResource(&res);
    auto pixels=read(g,res.Get(),f.w,f.h);
    UINT changed=0,leaks=0;
    for(UINT i=0;i<f.w*f.h;++i){
        if(pixels[i]==f.colours[i])continue;
        ++changed;
        need(f.ids[i] && i%f.w && i%f.w+1<f.w && i>=f.w && i+f.w<f.w*f.h,"changed clear or border");
        const UINT taps[]={i-1,i+1,i-f.w,i+f.w};
        bool safe=true;
        for(UINT j:taps)safe&=f.ids[i]==f.ids[j] && lens.compatible(f.depths[i],f.depths[j]);
        leaks+=!safe;
        need((pixels[i]>>24)==(f.colours[i]>>24),"changed alpha");
        for(UINT k=0;k<24;k+=8){
            auto ch=[&](UINT j){return (f.colours[j]>>k)&255;};
            UINT low=ch(i),high=low;
            for(UINT j:taps){low=(std::min)(low,ch(j));high=(std::max)(high,ch(j));}
            UINT value=(pixels[i]>>k)&255;
            need(value>=low && value<=high,"SMAA colour outside local range");
        }
    }
    printf("source %u %u\n",changed,leaks);
    need(changed && !leaks,"filter changed a protected source pixel");
    if(saved)*saved=std::move(pixels);
    return changed;
}
} // namespace

namespace {
// Both moving layers deliberately belong to the same owner at similar device
// depths. A fixed epsilon admits colour from the occluded layer at this distance.
void crossing(Device& g,Frame& f,Lens lens,SMAA& filter){
    constexpr UINT x0=20,y0=40,n=180;
    for(UINT shift:{0,5,9}){
        UINT boundary=0;
        for(UINT y=0;y<n;++y)for(UINT x=0;x<n;++x){
            UINT i=(y+y0)*f.w+x0+x;
            bool left=3*x<2*y+59+shift;
            f.ids[i]=y<60 && left?2:1;
            // An in-range shallow fold provides the positive control even
            // for the crease-only test. The two outer regions stay isolated.
            f.depths[i]=left?.962f:(y<60?.962f:y<120?.96202f:.9625f);
            f.colours[i]=left?0xffffb000:0xff0022ff;
        }
        const void* planes[]={f.colours.data(),f.depths.data(),f.ids.data()};
        for(UINT j=0;j<3;++j){
            ComPtr<ID3D11Resource> r;
            f.views[j]->GetResource(&r);
            g.c->UpdateSubresource(r.Get(),0,nullptr,planes[j],4*f.w,0);
        }
        std::vector<UINT> out;
        checkSource(g,f,lens,filter.apply(g,f.views,true,true),&out);
        for(UINT y=4;y<n-4;++y)for(UINT x=4;x<n-4;++x){
            UINT i=(y+y0)*f.w+x0+x;
            if(y<56 || y>=124)need(out[i]==f.colours[i],"distinct surface bled");
            else if(y>=64 && y<116)boundary+=out[i]!=f.colours[i];
        }
        need(boundary>0,"compatible fold control was not filtered");
    }
}
} // namespace

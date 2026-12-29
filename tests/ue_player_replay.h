// Feed recorded triplets and live geometry mappings through the actual x86 player compositor.
#pragma once
#include "ue_return_frame.h"
#include <fcntl.h>
#include <io.h>
namespace {
void take(void* out,size_t size){need(fread(out,1,size,stdin)==size,"short pose input");}

struct Receipt{
    ship_triplet::Key key{};
    multi_scene::Frame f{};
    native_cohort::Manifest m{};
    Receipt(const Frame& image){
        BYTE content[32];
        float view[16], projection[16], vp[]={0,0,W,H,W/2,H/2};
        take(key.session,16);take(&key.sourcePid,4);take(content,32);
        take(view,64);take(projection,64);
        memcpy(m.session,key.session,16);memcpy(key.sourceSession,key.session,16);
        key.asset[0]=1;key.resourceEpoch=key.depthConvention=1;
        key.width=key.viewport[2]=W;key.height=key.viewport[3]=H;
        f.frame=m.frame=key.frame=image.tick;
        f.anchor=m.anchor=f.revision=m.revision=key.revision=key.owner=key.objectId=1;
        f.sequence=f.offered=m.sequence=m.output=1;
        f.count=m.count=image.ships;
        for(UINT i=0;i<m.count;++i){
            auto& row=f.rows[i];
            row[1]=row[7]=i+1;row[2]=image.tick;
            row[4]=row[5]=row[6]=row[47]=row[48]=row[94]=1;
            take(row.data()+8,64);
            memcpy(row.data()+49,view,64);memcpy(row.data()+66,projection,64);memcpy(row.data()+83,vp,24);
            m.members[i]={i+1,i+1,1,1,i+1,{}};
            memcpy(m.members[i].content,content,32);
        }
        key.camera=key.pose=m.hash=f.checksum=multi_scene::checksum(f);
        m.checksum=native_cohort::checksum(m);
    }
};

struct PlayerReplay {
    Target& t;
    const Frame& f;
    std::unique_ptr<Receipt> receipt;
    std::unique_ptr<ship_triangle::Pass> edges;

    PlayerReplay(Target& target,const Frame& frame,bool aa):
        t(target),f(frame),receipt(std::make_unique<Receipt>(frame)){
        if(!aa)return;
        auto& key=receipt->key;
        edges=std::make_unique<ship_triangle::Pass>(t.gpu.d.Get(),key.session,key.sourcePid);
        need(!edges->prepare(receipt->m,receipt->f,key,f.scale),"expected asynchronous geometry");
        for(UINT i=0;i<f.ships;++i)edges->poll();
        need(edges->uploads()==1,"shared FCA upload");
    }
    void draw(ID3D11ShaderResourceView* colour,bool coverage,float limit=1.f,bool adaptive=false){
        auto& key=receipt->key;
#ifdef SFC_DISABLE_DEPTH_BLEND
        adaptive=false;
#endif
        auto& g=t.gpu;
        float bg[4]={21.f/255,33.f/255,61.f/255,coverage?0.f:1.f};
        g.c->ClearRenderTargetView(t.rt.Get(),bg);
        g.c->ClearDepthStencilView(t.dv.Get(),D3D11_CLEAR_DEPTH,limit,0);
        key.owner=key.objectId=key.revision=1;
        if(edges)need(edges->prepare(receipt->m,receipt->f,key,f.scale),"coverage rejected");
        ID3D11ShaderResourceView* src[]={colour,f.views[1].Get(),f.views[2].Get()};
        for(UINT i=1;i<=f.ships;++i){
            key.objectId=key.owner=key.revision=i;
            need(t.compositor.draw(t.rt.Get(),t.dv.Get(),src,key,ship_replacement::ImageLayout::NativeTarget,
                                   f.scale,edges.get(),nullptr,adaptive?f.views[0].Get():nullptr),"player draw rejected");
        }
        g.c->ResolveSubresource(t.resolved.Get(),0,t.target.Get(),0,bgra);
    }
};
} // namespace

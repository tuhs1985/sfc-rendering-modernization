#include "ue_smaa_pass.h"
#include "ue_mesh_shader.h"
#include "ue_return_frame.h"
namespace {
UINT verify_filter(Device& gpu,Frame& f,ID3D11ShaderResourceView* filtered,std::vector<UINT>& out){
    ComPtr<ID3D11Resource> tex;filtered->GetResource(&tex);out=read(gpu,tex.Get(),f.w,f.h);
    UINT changed=0;
    for(UINT i=0;i<f.w*f.h;++i){
        if(out[i]==f.colours[i])continue;
        ++changed;
        need(f.ids[i] && i%f.w && i%f.w+1<f.w && i>=f.w && i+f.w<f.w*f.h,"changed clear or border");
        UINT taps[]={i-1,i+1,i-f.w,i+f.w};
        for(UINT j:taps)need(f.ids[i]==f.ids[j] && fabsf(f.depths[i]-f.depths[j])<.001f,"unsafe edge");
        for(unsigned shift=0;shift<24;shift+=8){
            auto ch=[&](UINT v){return int((v>>shift)&255);};
            int lo=ch(f.colours[i]),hi=lo;
            for(UINT j:taps){lo=std::min(lo,ch(f.colours[j]));hi=std::max(hi,ch(f.colours[j]));}
            int value=ch(out[i]);need(value>=lo-1 && value<=hi+1,"halo");
        }
    }
    need(changed>0,"filter did not run");return changed;
}
#include "ue_smaa_indexed.h"
#include "ue_smaa_layers.h"
void benchmark(Device& gpu,Target& target,SMAA& smaa,Frame& f,bool on,UINT pass,Indexed* indexed=nullptr){
    if(indexed)indexed->load(f);
    auto disjoint=gpu.query(D3D11_QUERY_TIMESTAMP_DISJOINT);
    std::array<ComPtr<ID3D11Query>,49> qs;
    for(auto& q:qs)q=gpu.query(D3D11_QUERY_TIMESTAMP);
    for(int i=0;i<5;++i){
        auto* value=smaa.apply(gpu,f.views,on,true);
        if(indexed)indexed->render(target,f,value,true);else target.draw(f,value);
    }
    gpu.c->Begin(disjoint.Get());gpu.c->End(qs[0].Get());
    for(UINT i=0;i<24;++i){
        auto* result=smaa.apply(gpu,f.views,on,true);gpu.c->End(qs[i*2+1].Get());
        if(indexed)indexed->render(target,f,result,true);else target.draw(f,result);
        gpu.c->End(qs[i*2+2].Get());
    }
    gpu.c->End(disjoint.Get());gpu.c->Flush();
    auto freq=gpu.wait<D3D11_QUERY_DATA_TIMESTAMP_DISJOINT>(disjoint.Get());
    need(!freq.Disjoint && freq.Frequency,"timestamp");
    auto prev=gpu.wait<UINT64>(qs[0].Get());
    for(UINT i=0;i<24;++i){
        auto mid=gpu.wait<UINT64>(qs[2*i+1].Get()),end=gpu.wait<UINT64>(qs[2*i+2].Get());
        printf("%s,%u,%u,%u,%u,%.6f,%.6f\n",indexed?(indexed->guarded()?"guardms":"meshms"):"ms",pass,f.scale,f.tick,on,1000.*(mid-prev)/freq.Frequency,1000.*(end-prev)/freq.Frequency);
        prev=end;
    }
}
// Test the active resources in a fresh process, without staging readbacks or
// the optional diagnostic target. DXGI reports local process residency at query time.
void residency(const std::filesystem::path& lab,UINT mode){
    need(mode<6,"residency arguments");
    Device gpu(D3D_FEATURE_LEVEL_10_1);
    const auto base=memory(gpu);
    Target target(gpu);
    auto sync=gpu.query(D3D11_QUERY_EVENT);
    auto flush=[&]{
        gpu.c->End(sync.Get());gpu.c->Flush();
        need(gpu.wait<BOOL>(sync.Get())!=0,"residency timeout");
        return memory(gpu);
    };
    float bg[4]={};
    gpu.c->ClearRenderTargetView(target.rt.Get(),bg);
    gpu.c->ClearDepthStencilView(target.dv.Get(),D3D11_CLEAR_DEPTH,1,0);
    gpu.c->ResolveSubresource(target.resolved.Get(),0,target.target.Get(),0,bgra);
    const auto targets=flush();
    const UINT pct=mode==2?200:150;
    std::unique_ptr<SMAA> smaa;
    std::unique_ptr<Indexed> indexed;
    if(mode==1||mode==4){
        smaa=std::make_unique<SMAA>(gpu);
        smaa->allocate(gpu,W*pct/100,H*pct/100);
    }
    if(mode>=3)indexed=std::make_unique<Indexed>(gpu,false,mode==5);
    for(UINT t:{64u,69u}){
        Frame f(gpu,lab,pct,t);
        if(indexed)indexed->load(f);
        auto peak=flush();
        for(UINT i=0;i<12;++i){
            auto* view=smaa?smaa->apply(gpu,f.views,true,true):f.views[0].Get();
            need(view&&(!smaa||view!=f.views[0].Get()),"residency bypass");
            if(indexed)indexed->render(target,f,view,true);else target.draw(f,view);
            peak=std::max(peak,flush());
        }
        printf("%u,%u,%llu,%llu,%llu\n",mode,t,base,targets,peak);
    }
}
void exercise(D3D_FEATURE_LEVEL fl,const std::filesystem::path& lab,bool quick){
    Device gpu(fl);Target target(gpu);SMAA smaa(gpu);Indexed indexed(gpu),guarded(gpu,true,true);
    for(UINT pct:{100u,125u,150u,200u}){
        if(quick&&pct!=150)continue;
        const UINT w=W*pct/100,h=H*pct/100;
        for(UINT t=64;t<=79;t++){
            const bool pair=t==64||t==69;
            if(!pair&&(quick||fl==D3D_FEATURE_LEVEL_11_0||pct<150))continue;
            Frame f(gpu,lab,pct,t);
            auto* original=f.views[0].Get();
            need(!smaa.apply(gpu,f.views,true,false),"incoherent accepted");
            need(smaa.apply(gpu,f.views,false,true)==original,"Off identity");
            if(t==64){
                need(smaa.apply(gpu,f.views,true,true)==original,"missing filter or resize must bypass");
                smaa.allocate(gpu,w,h);
                Views bad=f.views;
                bad[1].Reset();
                need(!smaa.apply(gpu,bad,true,true),"missing depth accepted");
                auto wrong=gpu.texture(w-1,h,DXGI_FORMAT_R32_FLOAT,1,D3D11_BIND_SHADER_RESOURCE);
                check(gpu.d->CreateShaderResourceView(wrong.Get(),nullptr,&bad[1]));
                need(!smaa.apply(gpu,bad,true,true),"mismatched size accepted");
                need(!smaa.apply(gpu,bad,false,true),"Off accepted invalid input");
                bad[1]=bad[0];
                need(!smaa.apply(gpu,bad,true,true),"colour accepted as depth");
            }
            auto* filtered=smaa.apply(gpu,f.views,true,true);
            need(filtered && filtered!=original,"unexpected fallback");
            std::vector<UINT> output;
            const auto changed=verify_filter(gpu,f,filtered,output);
            printf("verified,%x,%u,%u,%u,%llu\n",fl,pct,t,changed,memory(gpu));fflush(stdout);
            for(bool on:{false,true}){
                if(on && pct==200 && !pair)continue;
                auto* input=on?filtered:original;
                auto& pixels=on?output:f.colours;
                target.draw(f,input);
                const auto file=fl==D3D_FEATURE_LEVEL_10_1&&pct>=150?
                    std::to_string(pct)+"-"+std::to_string(t)+(on?"-smaa.bin":"-off.bin"):"";
                target.verify(f,pixels,1,file);
                if(t==64){target.draw(f,input,.91f);target.verify(f,pixels,.91f,"");}
                if(pct==150 && fl==D3D_FEATURE_LEVEL_10_1){
                    indexed.load(f);indexed.render(target,f,input,false);
                    indexed.save(target,f,"150-"+std::to_string(t)+(on?"-combined.bin":"-mesh.bin"));
                    if(!on){
                        guarded.load(f);guarded.render(target,f,input,true);
                        auto base=read(gpu,target.resolved.Get(),W,H);
                        guarded.render(target,f,input,false);
                        need(base==read(gpu,target.resolved.Get(),W,H),"guard diagnostic parity");
                        guarded.save(target,f,"150-"+std::to_string(t)+"-depth.bin");
                    }
                }
            }
            if(t==69){
                Target layers(gpu,true);
                check_layers(layers,smaa,f);
            }
        }
    }
    if(!quick && fl==D3D_FEATURE_LEVEL_10_1){
        // Avoid measuring the downclock after CPU verification as a difference
        // between modes. The same common warmup precedes the rotating repeats.
        {
            Frame warm(gpu,lab,150,69);
            smaa.allocate(gpu,warm.w,warm.h);
            for(UINT i=0;i<360;++i)target.draw(warm,smaa.apply(gpu,warm.views,true,true));
            auto ready=gpu.query(D3D11_QUERY_EVENT);
            gpu.c->End(ready.Get());gpu.c->Flush();need(gpu.wait<BOOL>(ready.Get())!=0,"warmup");
        }
        for(UINT t:{64u,69u})for(UINT pass=0;pass<3;++pass)for(UINT j=0;j<3;++j){
            const auto mode=(j+pass)%3;
            Frame f(gpu,lab,mode==2?200:150,t);
            // Filter surfaces were allocated by the common warmup and never used at 200%.
            benchmark(gpu,target,smaa,f,mode==1,pass);
            if(mode!=2)benchmark(gpu,target,smaa,f,mode==1,pass,&indexed);
            if(mode==0)benchmark(gpu,target,smaa,f,false,pass,&guarded);
        }
    }
}
}
int wmain(int argc,wchar_t** argv){
    try{
        if(argc==4&&std::wstring(argv[2])==L"memory"){
            residency(argv[1],std::stoul(argv[3]));return 0;
        }
        need(argc==3,"arguments");
        for(auto level:{D3D_FEATURE_LEVEL_10_1,D3D_FEATURE_LEVEL_11_0})
            exercise(level,argv[1],std::wstring(argv[2])==L"quick");
    }catch(const std::exception& e){puts(e.what());return 1;}
}

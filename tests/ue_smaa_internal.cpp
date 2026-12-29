// x86 D3D11 lab. Run through check_internal_smaa.py in a disposable directory.
#include "ue_player_replay.h"
#include "ue_smaa_safety.h"
#include "ue_smaa_samples.h"
#ifdef SFC_CHECK_INTERIOR
#include "../tools/remix_runtime/ship_interior_aa.h"
#endif
namespace {
Lens camera(const PlayerReplay& player){
    float p[16];
    memcpy(p,player.receipt->f.rows[0].data()+66,sizeof p);
    const auto& f=player.f;
    Lens lens{.5f*std::min(p[0]*f.w,p[5]*f.h),-p[10]};
    need(lens.pitch>0 && lens.farDepth>=1,"bad projection");
    return lens;
}
// The layer fixture uses the same saved FCA projection at each tested scale.
UINT verify_filter(Device& g,Frame& f,ID3D11ShaderResourceView* result,std::vector<UINT>& out){
    return checkSource(g,f,{.5f*f.h*3.732050896f,1.000066638f},result,&out);
}
#include "ue_smaa_layers.h"
const char* const names[]={"base","high","ultra","colour","half","selective","adaptive","creases"};
const Detector detectors[]={Detector::High,Detector::Ultra,Detector::UltraColour,Detector::Half,
                            Detector::Selective,Detector::Adaptive,Detector::Creases};
constexpr UINT noTriangles=UINT(std::size(names));
static_assert(std::size(detectors)+1==noTriangles);

void verify(Device& g,Frame& f,bool stress,const std::filesystem::path& lab){
    Target target(g,true);
    PlayerReplay player(target,f,true);
    const auto lens=camera(player);
    CompareSamples compare(target);
    auto* original=f.views[0].Get();
    player.draw(original,true);
    compare.snapshot();
    compare.inspect("base",true,true);
    for(UINT i=1;i<noTriangles;++i){
        SMAA filter(g,detectors[i-1]);
        need(filter.apply(g,f.views,true,true)==original,"unallocated pass");
        filter.allocate(g,f.w,f.h,lens.pitch,lens.farDepth);
        need(!filter.apply(g,f.views,true,false),"stale input");
        auto bad=f.views;bad[1].Reset();
        need(!filter.apply(g,bad,true,true),"missing depth");
        bad=f.views;bad[2]=f.views[0];
        need(!filter.apply(g,bad,true,true),"bad owner format");
        auto* bypass=filter.apply(g,f.views,false,true);
        need(bypass==original,"Off changed SRV");
        player.draw(bypass,true);
        compare.inspect("off",true,false);
        auto* result=filter.apply(g,f.views,true,true);
#ifdef SFC_CHECK_INTERIOR
        ship_interior::Pass baked;
        if(i==6 || i==7){
            need(!baked.result()&&baked.init(g.d.Get(),0)&&!baked.result(),"off allocated");
            need(baked.init(g.d.Get(),i-5),"interior init");
            ship_interior::Lens l{lens.pitch,lens.farDepth,0};
            auto* depth=f.views[1].Get();auto* ids=f.views[2].Get();
            need(!baked.apply(g.c.Get(),original,depth,nullptr,l),"unguarded owner");
            need(!baked.apply(g.c.Get(),original,nullptr,ids,l),"unguarded depth");
            D3D11_VIEWPORT sentinel{1,2,36,37,.1f,.9f},after{};
            g.c->RSSetViewports(1,&sentinel);
            g.c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_LINESTRIP);
            auto* filtered=baked.apply(g.c.Get(),original,depth,ids,l);
            UINT count=1;g.c->RSGetViewports(&count,&after);
            D3D11_PRIMITIVE_TOPOLOGY topology;g.c->IAGetPrimitiveTopology(&topology);
            need(count==1 && !memcmp(&sentinel,&after,sizeof after) &&
                 topology==D3D11_PRIMITIVE_TOPOLOGY_LINESTRIP,"immediate state leak");
            std::vector<UINT> a,b;
            checkSource(g,f,lens,result,&a);checkSource(g,f,lens,filtered,&b);
            need(a==b,"embedded pass differs from offline proof");
            result=filtered;
        }
#endif
        checkSource(g,f,lens,result);
        player.draw(result,true,1.f,i==6);
        compare.inspect(names[i],false,true);
        if(stress){
            const float limit=f.ships==1?.92f:.967f;
            player.draw(original,true,limit);
            compare.snapshot();
            player.draw(result,true,limit,i==6);
            compare.inspect("foreground",false,false);
            player.draw(original,true);
            compare.snapshot();
            Frame synthetic(g,lab,f.scale,69);
            crossing(g,synthetic,lens,filter);
            check_layers(target,filter,synthetic);
        }
    }
}
// One clean device per timing case. Never include readback or the diagnostic
// colour and depth copies in the measured cost or sampled local memory.
void benchmark(Device& g,Frame& f,UINT mode){
    need(mode<=noTriangles && (f.scale==200 || (mode!=noTriangles && f.scale==150)),"timing case");
    Target target(g);
    PlayerReplay player(target,f,mode!=noTriangles);
    std::unique_ptr<SMAA> filter;
    if(mode>0 && mode<noTriangles){
        auto lens=camera(player);
        filter=std::make_unique<SMAA>(g,detectors[mode-1]);
        filter->allocate(g,f.w,f.h,lens.pitch,lens.farDepth);
    }
    auto draw=[&](ID3D11Query* middle){
        auto* colour=filter?filter->apply(g,f.views,true,true):f.views[0].Get();
        need(colour && (filter?colour!=f.views[0].Get():colour==f.views[0].Get()),"timing bypass");
        if(middle)g.c->End(middle);
        player.draw(colour,false,1.f,mode==6);
    };
    auto frequency=g.query(D3D11_QUERY_TIMESTAMP_DISJOINT);
    std::array<ComPtr<ID3D11Query>,97> stamps;
    for(auto& q:stamps)q=g.query(D3D11_QUERY_TIMESTAMP);
    auto peak=memory(g);
    auto fence=g.query(D3D11_QUERY_EVENT);
    for(UINT i=0;i<12;++i){
        draw(nullptr);g.c->End(fence.Get());g.c->Flush();
        need(g.wait<BOOL>(fence.Get())!=0,"no GPU completion");
        peak=std::max(peak,memory(g));
    }
    for(UINT i=0;i<96;++i)draw(nullptr);
    g.c->Begin(frequency.Get());
    g.c->End(stamps[0].Get());
    for(UINT i=0;i<48;++i){
        draw(stamps[2*i+1].Get());
        g.c->End(stamps[2*i+2].Get());
    }
    g.c->End(frequency.Get());g.c->Flush();
    auto data=g.wait<D3D11_QUERY_DATA_TIMESTAMP_DISJOINT>(frequency.Get());
    need(!data.Disjoint&&data.Frequency,"disjoint timing");
    auto prev=g.wait<UINT64>(stamps[0].Get());
    printf("bytes %llu\n",std::max(peak,memory(g)));
    for(UINT i=0;i<48;++i){
        auto mid=g.wait<UINT64>(stamps[2*i+1].Get());
        auto end=g.wait<UINT64>(stamps[2*i+2].Get());
        need(end>prev && mid>=prev && end>=mid,"bad timing");
        printf("%.7f %.7f\n",1000.*(mid-prev)/data.Frequency,1000.*(end-prev)/data.Frequency);
        prev=end;
    }
    if(filter)checkSource(g,f,camera(player),filter->apply(g,f.views,true,true));
    auto image=read(g,target.resolved.Get(),W,H);
    need(std::count_if(image.begin(),image.end(),[](UINT p){return p!=clearColour;})>50000,"empty render");
}
}
int wmain(int argc,wchar_t** argv){
    try{
        need(argc==6,"expected lab scale tick feature command");
        _setmode(_fileno(stdin),_O_BINARY);
        UINT scale=std::stoul(argv[2]),tick=std::stoul(argv[3]),level=std::stoul(argv[4]);
        need((scale==100||scale==125||scale==150||scale==200)&&tick>=64&&tick<80,"case");
        need(level==101||level==110,"feature level");
        Device g(level==101?D3D_FEATURE_LEVEL_10_1:D3D_FEATURE_LEVEL_11_0);
        Frame f(g,argv[1],scale,tick);
        std::wstring command=argv[5];
        if(command.size()==5 && command.substr(0,4)==L"time"){
            benchmark(g,f,std::stoul(command.substr(4)));
            return 0;
        }
        if(command==L"alone"||command==L"native"){
            Target t(g,true);
            PlayerReplay player(t,f,command==L"native");
            CompareSamples compare(t);
            player.draw(f.views[0].Get(),true);
            compare.snapshot();
            compare.inspect(command==L"native"?"native":"alone",true,true);
            return 0;
        }
        need(command==L"stress"||command==L"verify","bad command");
        verify(g,f,command==L"stress",argv[1]);
        return 0;
    }catch(const std::exception& e){puts(e.what());return 1;}
}

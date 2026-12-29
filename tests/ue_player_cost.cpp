// x86 standalone. Replay immutable UE triplets through the shipping draw sequence.
#include "ue_player_replay.h"
#include "ue_mesh_shader.h"
namespace {

// Inspect all eight samples *before* fixed-function resolve. Each colour
// sample must agree with depth. Use the resolved alpha only as a cross-check.
std::vector<UINT> countSamples(Target& t){
    auto* c=t.gpu.c.Get();
    auto* d=t.gpu.d.Get();
    auto vsCode=coverage_lab::compile("Full","vs_4_1");
    auto psCode=coverage_lab::compile("InspectCoverage","ps_4_1");
    ComPtr<ID3D11VertexShader> vs;
    ComPtr<ID3D11PixelShader> ps;
    check(d->CreateVertexShader(vsCode->GetBufferPointer(),vsCode->GetBufferSize(),nullptr,&vs));
    check(d->CreatePixelShader(psCode->GetBufferPointer(),psCode->GetBufferSize(),nullptr,&ps));
    D3D11_SHADER_RESOURCE_VIEW_DESC sd{};
    sd.Format=DXGI_FORMAT_R32_FLOAT;sd.ViewDimension=D3D11_SRV_DIMENSION_TEXTURE2DMS;
    ComPtr<ID3D11ShaderResourceView> colour,depth;
    check(d->CreateShaderResourceView(t.z.Get(),&sd,&depth));
    check(d->CreateShaderResourceView(t.target.Get(),nullptr,&colour));
    ComPtr<ID3D11RenderTargetView> dest;
    check(d->CreateRenderTargetView(t.resolved.Get(),nullptr,&dest));
    D3D11_VIEWPORT vp{0,0,W,H,0,1};
    c->ClearState();c->RSSetViewports(1,&vp);
    c->OMSetRenderTargets(1,dest.GetAddressOf(),nullptr);
    c->PSSetShaderResources(3,1,colour.GetAddressOf());
    c->PSSetShaderResources(5,1,depth.GetAddressOf());
    c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    c->VSSetShader(vs.Get(),nullptr,0);c->PSSetShader(ps.Get(),nullptr,0);
    c->Draw(3,0);c->ClearState();
    return read(t.gpu,t.resolved.Get(),W,H);
}

// Check the final, composited image without including readback in the timing.
void verify(Target& t,const Frame& f,const std::filesystem::path& lab,bool aa,bool coverage){
    auto pixels=read(t.gpu,t.resolved.Get(),W,H);
    std::vector<UINT> expected(W*H,clearColour);
    const bool compare=f.scale==150 || (f.scale==200&&!aa);
    if(compare){
        auto path=lab/"smaa-results"/(std::to_string(f.scale)+"-"+std::to_string(f.tick)+(aa?"-depth.bin":"-off.bin"));
        std::ifstream in(path,std::ios::binary);
        need(bool(in)&&std::filesystem::file_size(path)%8==0,"missing reference");
        UINT record[2];
        while(in.read(reinterpret_cast<char*>(record),8)){
            auto k=record[0]&0xffffff;
            need(k<W*H && record[0]>>24,"bad reference");
            expected[k]=record[1];
        }
    }
    UINT painted=0,large=0;
    std::vector<unsigned char> counts;
    std::vector<UINT> direct;
    UINT maxRounding=0;
    if(coverage){counts.resize(W*H);direct=countSamples(t);}
    for(UINT i=0;i<W*H;++i){
        if(coverage){
            UINT n=(direct[i]>>16)&255;
            need(n<=8 && (direct[i]&0xffff)==0,"depth and colour disagree");
            UINT alpha=pixels[i]>>24;
            need((alpha*8+127)/255==n,"resolve changed coverage");
            maxRounding=std::max(maxRounding,UINT(abs(int(alpha*8)-int(n*255))));
            counts[i]=static_cast<unsigned char>(n);
            painted+=n>0;
        }else painted+=pixels[i]!=clearColour;
        if(!compare)continue;
        for(UINT k=0;k<24;k+=8){
            int d=int((pixels[i]>>k)&255)-int((expected[i]>>k)&255);
            if(abs(d)>1){++large;break;}
        }
    }
    printf("pixels %u %d %u %u\n",painted,int(compare),large,maxRounding);
    need(painted>50000,"incomplete image");
    need(large<=painted/1000,"player disagrees with isolated resolve");
    if(coverage){
        fflush(stdout);_setmode(_fileno(stdout),_O_BINARY);
        need(fwrite(counts.data(),1,counts.size(),stdout)==counts.size(),"coverage export");
    }
}

void exercise(const std::filesystem::path& lab,UINT scale,UINT tick,bool aa,D3D_FEATURE_LEVEL level,bool coverage){
    Device g(level);
    Target t(g,coverage);
    Frame f(g,lab,scale,tick);
    PlayerReplay player(t,f,aa);
    auto draw=[&]{player.draw(f.views[0].Get(),coverage);};
    auto frequency=g.query(D3D11_QUERY_TIMESTAMP_DISJOINT);
    std::array<ComPtr<ID3D11Query>,49> timestamps;
    for(auto& q:timestamps)q=g.query(D3D11_QUERY_TIMESTAMP);
    auto peak=memory(g);
    auto fence=g.query(D3D11_QUERY_EVENT);
    for(UINT i=0;i<12;++i){
        draw();g.c->End(fence.Get());g.c->Flush();
        need(g.wait<BOOL>(fence.Get())!=0,"no GPU completion");
        peak=std::max(peak,memory(g));
    }
    for(UINT i=0;i<48;++i)draw();
    g.c->Begin(frequency.Get());
    for(auto& q:timestamps){
        g.c->End(q.Get());
        if(&q!=&timestamps.back())draw();
    }
    g.c->End(frequency.Get());g.c->Flush();
    auto data=g.wait<D3D11_QUERY_DATA_TIMESTAMP_DISJOINT>(frequency.Get());
    need(!data.Disjoint&&data.Frequency,"disjoint timing");
    UINT64 prev=g.wait<UINT64>(timestamps[0].Get());
    printf("bytes %llu\n",std::max(peak,memory(g)));
    for(size_t i=1;i<timestamps.size();++i){
        auto end=g.wait<UINT64>(timestamps[i].Get());
        need(end>prev,"bad GPU timestamp");
        printf("%.7f\n",1000.*(end-prev)/data.Frequency);
        prev=end;
    }
    verify(t,f,lab,aa,coverage);
}
}

int wmain(int argc,wchar_t** argv){
    try{
        need(argc==6 || (argc==7&&std::wstring(argv[6])==L"mask"),"arguments");
        _setmode(_fileno(stdin),_O_BINARY);
        UINT scale=std::stoul(argv[2]),tick=std::stoul(argv[3]);
        need((scale==100||scale==125||scale==150||scale==200)&&tick>=64&&tick<80,"case");
        exercise(argv[1],scale,tick,std::stoul(argv[4])!=0,std::stoul(argv[5])==101?
                 D3D_FEATURE_LEVEL_10_1:D3D_FEATURE_LEVEL_11_0,argc==7);
    }catch(const std::exception& e){puts(e.what());return 1;}
}

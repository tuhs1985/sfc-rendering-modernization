// Private D3D11 control. The inputs are already resident. No live timing path.
#pragma once
#include <chrono>
#include <cstdint>

namespace {
using Steady=std::chrono::steady_clock;
double micros(Steady::duration delta){return std::chrono::duration<double,std::micro>(delta).count();}

struct StageMeter{
    Device& g;
    ComPtr<ID3D11Query> frequency;
    std::array<ComPtr<ID3D11Query>,7> stamps;
    ComPtr<ID3D11Texture2D> readable;
    std::vector<UINT> first;
    std::vector<std::uint16_t> packed;
    explicit StageMeter(Device& device):g(device),frequency(g.query(D3D11_QUERY_TIMESTAMP_DISJOINT)),
        readable(g.texture(W,H,bgra,1,0)),first(W*H),packed(W*H){
        for(auto& q:stamps)q=g.query(D3D11_QUERY_TIMESTAMP);
    }
    void mark(UINT stage){g.c->End(stamps.at(stage).Get());}

    // Inspect the last draw after the timing and residency measurements.
    // Never change binding flags on the original colour or depth target.
    void samples(const Target& target){
        static const char shader[]=R"(
Texture2DMS<float4,8> col:register(t0);
Texture2DMS<float,8> z:register(t1);
RWTexture2D<uint2> results:register(u0);
[numthreads(8,8,1)]
void inspect(uint3 p:SV_DispatchThreadID){
    uint4 c=uint4(round(col.Load(p.xy,p.z)*255));
    uint2 tile=p.xy*uint2(2,4)+uint2(p.z&1,p.z>>1);
    results[tile]=uint2(c.x|(c.y<<8)|(c.z<<16)|(c.w<<24),asuint(z.Load(p.xy,p.z)));
})";
        static_assert(W%8==0 && H%8==0);
        auto* c=g.c.Get();
        c->ClearState();
        ComPtr<ID3DBlob> code;
        check(D3DCompile(shader,sizeof(shader)-1,nullptr,nullptr,nullptr,"inspect","cs_5_0",0,0,&code,nullptr));
        ComPtr<ID3D11ComputeShader> cs;
        check(g.d->CreateComputeShader(code->GetBufferPointer(),code->GetBufferSize(),nullptr,&cs));
        auto colour=g.texture(W,H,bgra,8,D3D11_BIND_SHADER_RESOURCE);
        auto depth=g.texture(W,H,DXGI_FORMAT_R32_TYPELESS,8,D3D11_BIND_SHADER_RESOURCE);
        c->CopyResource(colour.Get(),target.target.Get());
        c->CopyResource(depth.Get(),target.z.Get());
        ComPtr<ID3D11ShaderResourceView> rgb,d;
        check(g.d->CreateShaderResourceView(colour.Get(),nullptr,&rgb));
        D3D11_SHADER_RESOURCE_VIEW_DESC desc{};
        desc.ViewDimension=D3D11_SRV_DIMENSION_TEXTURE2DMS;desc.Format=DXGI_FORMAT_R32_FLOAT;
        check(g.d->CreateShaderResourceView(depth.Get(),&desc,&d));
        ID3D11ShaderResourceView* sources[]={rgb.Get(),d.Get()};
        auto data=g.texture(W*2,H*4,DXGI_FORMAT_R32G32_UINT,1,D3D11_BIND_UNORDERED_ACCESS);
        auto cpu=g.texture(W*2,H*4,DXGI_FORMAT_R32G32_UINT,1,0);
        ComPtr<ID3D11UnorderedAccessView> uav;
        check(g.d->CreateUnorderedAccessView(data.Get(),nullptr,&uav));
        c->CSSetShader(cs.Get(),nullptr,0);
        c->CSSetShaderResources(0,2,sources);
        c->CSSetUnorderedAccessViews(0,1,uav.GetAddressOf(),nullptr);
        c->Dispatch(W/8,H/8,8);
        c->ClearState();
        c->CopyResource(cpu.Get(),data.Get());
        D3D11_MAPPED_SUBRESOURCE map{};
        check(c->Map(cpu.Get(),0,D3D11_MAP_READ,0,&map));
        constexpr UINT bytes=W*2*8;
        need(map.pData&&map.RowPitch>=bytes,"sample rows");
        for(UINT y=0;y<H*4;++y){
            auto* row=static_cast<const BYTE*>(map.pData)+y*map.RowPitch;
            need(fwrite(row,1,bytes,stdout)==bytes,"sample output");
        }
        c->Unmap(cpu.Get(),0);
    }

    // CPU pack and Map are on the critical path only for this readback
    // variant. Compare all repeated pixels after the timer, even during warmup.
    template<class Draw>void exercise(Target& target,Draw draw){
        for(UINT trial=0;trial<32;++trial){
            auto* c=g.c.Get();
            auto start=Steady::now();
            c->Begin(frequency.Get());
            mark(0);
            draw([&](UINT stage){mark(stage);});
            c->CopyResource(readable.Get(),target.resolved.Get());
            mark(6);
            c->End(frequency.Get());
            auto submitted=Steady::now();
            D3D11_MAPPED_SUBRESOURCE mapped{};
            check(c->Map(readable.Get(),0,D3D11_MAP_READ,0,&mapped));
            auto ready=Steady::now();
            need(mapped.pData&&mapped.RowPitch>=W*4,"invalid readback pitch");
            auto row=[&](UINT y){return reinterpret_cast<const UINT*>(
                       static_cast<const BYTE*>(mapped.pData)+y*mapped.RowPitch);};
            for(UINT y=0;y<H;++y){
                auto* dst=packed.data()+y*W;
                const auto* src=row(y);
                for(UINT x=0;x<W;++x){
                    const UINT v=src[x];
                    dst[x]=std::uint16_t(((v>>8)&0xf800)|((v>>5)&0x7e0)|((v>>3)&31));
                }
            }
            auto complete=Steady::now();
            for(UINT y=0;y<H;++y){
                if(!trial)std::memcpy(first.data()+y*W,row(y),W*4);
                else need(!std::memcmp(first.data()+y*W,row(y),W*4),"nonrepeatable fixed pose");
            }
            c->Unmap(readable.Get(),0);
            const auto clock=g.wait<D3D11_QUERY_DATA_TIMESTAMP_DISJOINT>(frequency.Get());
            need(!clock.Disjoint&&clock.Frequency,"unavailable GPU intervals");
            std::array<UINT64,7> ticks{};
            for(size_t i=0;i<stamps.size();++i)ticks[i]=g.wait<UINT64>(stamps[i].Get());
            need(std::is_sorted(ticks.begin(),ticks.end()),"non-monotone GPU timeline");
            if(trial>=8){
                fprintf(stderr,"meter %u",trial);
                for(size_t i=1;i<ticks.size();++i)
                    fprintf(stderr," %.3f",double(ticks[i]-ticks[i-1])*1.e6/double(clock.Frequency));
                fprintf(stderr," %.3f %.3f %.3f %.3f\n",micros(submitted-start),micros(ready-submitted),
                        micros(complete-ready),micros(complete-start));
            }
        }
        fprintf(stderr,"local %llu\n",memory(g));
        need(fwrite(first.data(),4,first.size(),stdout)==first.size(),"colour output");
        need(fwrite(packed.data(),2,packed.size(),stdout)==packed.size(),"packed output");
        // A fixed-function MSAA resolve can leave a different representation
        // behind. Inspect a final untimed repeat *before* that operation.
        draw([&](UINT stage){if(stage==4)samples(target);});
    }
};
}

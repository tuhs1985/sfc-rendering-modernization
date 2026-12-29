// Test-only readback of a real inspector slot. Hold the reader lease while
// replaying the same depth, mesh, transform and colour through the PNG resolver.
#define NOMINMAX
#include "../tools/model_inspector/InspectorGpu.cpp"
#include "../tools/model_inspector/InspectorAA.h"
#include <cstdio>

namespace {
template<class T> HRESULT readPlane(Reader& reader,ID3D11Texture2D* input,std::vector<T>& pixels){
    D3D11_TEXTURE2D_DESC d{};input->GetDesc(&d);
    if(d.Width!=reader.width||d.Height!=reader.height||d.SampleDesc.Count!=1)return E_INVALIDARG;
    d.Usage=D3D11_USAGE_STAGING;d.BindFlags=d.MiscFlags=0;d.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    ComPtr<ID3D11Texture2D> stage;
    REQUIRE(reader.device->CreateTexture2D(&d,nullptr,&stage));
    pixels.resize(size_t(d.Width)*d.Height);
    auto* c=reader.context.Get();
    c->CopyResource(stage.Get(),input);
    D3D11_MAPPED_SUBRESOURCE view{};
    REQUIRE(c->Map(stage.Get(),0,D3D11_MAP_READ,0,&view));
    for(UINT y=0;y<d.Height;++y)memcpy(pixels.data()+size_t(y)*d.Width,static_cast<const BYTE*>(view.pData)+y*view.RowPitch,d.Width*sizeof(T));
    c->Unmap(stage.Get(),0);
    return S_OK;
}
}
// Return 0 after a new pair, 1 while waiting, or a failure HRESULT.
API HRESULT CheckPair(Reader* reader,char* memory,HWND hwnd,UINT pid,UINT gen,UINT seq,UINT* stats){
    auto& r=*reader;
    auto& link=*reinterpret_cast<Channel*>(memory+Offset);
    if(link.fallback)return E_FAIL;
    IDirect3DSurface9* surface{};int displayed{},sequence{},mode{};
    REQUIRE(r.step(link,hwnd,pid,&surface,&displayed,&sequence,&mode));
    if(!r.pending||r.pending->generation!=gen||r.pending->sequence!=seq)return S_FALSE;
    const auto slot=r.pending-link.slots;
    auto edge=link.coverage[slot];
    std::vector<uint32_t> input,out,expected;
    REQUIRE(readPlane(r,r.imports[slot].texture.Get(),input));
    REQUIRE(readPlane(r,r.surfaces[r.next].output.Get(),out));
    if(r.pendingAA){
        ComPtr<ID3D11Resource> z;
        r.coverage.views[slot].depth->GetResource(&z);
        ComPtr<ID3D11Texture2D> depth;REQUIRE(z.As(&depth));
        std::vector<float> d;
        REQUIRE(readPlane(r,depth.Get(),d));
        std::vector<uint32_t> filtered=input;
        if(r.pendingAA&12){
            ComPtr<ID3D11Resource> image;
            r.coverage.smoothing.result()->GetResource(&image);
            ComPtr<ID3D11Texture2D> tex;REQUIRE(image.As(&tex));
            REQUIRE(readPlane(r,tex.Get(),filtered));
        }
        for(float& value:d)value=value>0?edge.farDepth+edge.numerator/value:1;
        Handle h;
        if(!h.from(r.process.h,edge.mesh))return HRESULT_FROM_WIN32(GetLastError());
        InspectorCoveragePass::Mapping m{MapViewOfFile(h.h,FILE_MAP_READ,0,0,12ull*edge.vertices+4ull*edge.indices)};
        if(!m.ptr)return E_FAIL;
        auto* v=static_cast<const float*>(m.ptr);
        auto* ids=reinterpret_cast<const UINT*>(v+3*edge.vertices);
        std::vector<InspectorAA::Vertex> clip;
        for(UINT j=0;j<edge.vertices;j++){
            auto row=[&](UINT i){
                auto* p=edge.clip+4*i;
                return double(p[0])*v[3*j]+double(p[1])*v[3*j+1]+double(p[2])*v[3*j+2]+p[3];
            };
            clip.push_back({row(0),row(1),row(2),row(3)});
        }
        bool blend=(edge.flags&2)!=0;
        if(blend&&r.pendingAA!=5)return E_UNEXPECTED;
        if(!InspectorAA::Resolve(r.width,r.height,clip,std::vector<UINT>(ids,ids+edge.indices),d,filtered,edge.pitch,expected,
                                 blend?&input:nullptr,blend?edge.farDepth:1.f))
            return E_UNEXPECTED;
        if(blend){
            std::vector<uint32_t> control;
            if(!InspectorAA::Resolve(r.width,r.height,clip,std::vector<UINT>(ids,ids+edge.indices),d,filtered,edge.pitch,control)||
               control==expected)return E_UNEXPECTED;
        }
    }else expected=input;
    auto delta=[](UINT a,UINT b){int n=0;for(int i=0;i<3;i++){n=(std::max)(n,std::abs(int(a&255)-int(b&255)));a>>=8;b>>=8;}return unsigned(n);};
    memset(stats,0,8*sizeof(UINT));
    stats[0]=r.width;stats[1]=r.height;stats[2]=r.pendingAA|((edge.flags&2)?16u:0u);
    for(size_t i=0;i<input.size();++i){
        auto e=delta(expected[i],out[i]);
        stats[3]+=input[i]!=out[i];
        stats[4]+=delta(input[i],out[i])>3;
        if(e>1&&stats[5]<3)fprintf(stderr,"%u (%zu,%zu) input=%08x GPU=%08x CPU=%08x\n",r.width,i%r.width,i/r.width,input[i],out[i],expected[i]);
        stats[5]+=e>1;stats[6]=(std::max)(stats[6],e);stats[7]+=e;
    }
    return S_OK;
}

// Diagnostic only. Use the already leased, parity-checked frame. Measure just
// the D3D11 transfer at steady state, excluding the PNG comparison and UE.
API HRESULT TimePair(Reader* reader,char* memory,UINT gen,UINT seq,double* ms,UINT n){
    if(!reader||!memory||!ms||!n||n>128)return E_INVALIDARG;
    auto& r=*reader;
    auto& link=*reinterpret_cast<Channel*>(memory+Offset);
    if(!r.pending||r.pending->generation!=gen||r.pending->sequence!=seq)return E_UNEXPECTED;
    int slot=int(r.pending-link.slots);
    auto& src=r.imports[slot];
    auto* dest=r.surfaces[r.next].output.Get();
    auto* c=r.context.Get();
    D3D11_QUERY_DESC d{D3D11_QUERY_TIMESTAMP_DISJOINT,0};
    ComPtr<ID3D11Query> freq;
    REQUIRE(r.device->CreateQuery(&d,&freq));
    d.Query=D3D11_QUERY_TIMESTAMP;
    std::vector<ComPtr<ID3D11Query>> stamps(n+1);
    for(auto& stamp:stamps)REQUIRE(r.device->CreateQuery(&d,&stamp));
    c->Begin(freq.Get());
    for(int i=-5;i<int(n);++i){
        if(!i)c->End(stamps[0].Get());
        if(r.pendingAA){
            REQUIRE(r.coverage.draw(r.device.Get(),c,r.process.h,slot,*r.pending,link.coverage[slot],
                                    src.colour.Get(),dest,r.pendingAA));
        }else c->CopyResource(dest,src.texture.Get());
        if(i>=0)c->End(stamps[i+1].Get());
    }
    c->End(freq.Get());
    c->End(r.copied.Get());
    c->Flush();
    const auto until=GetTickCount64()+3000;
    auto wait=[&](ID3D11Query* q,void* result,UINT bytes){
        for(;;){
            HRESULT hr=c->GetData(q,result,bytes,D3D11_ASYNC_GETDATA_DONOTFLUSH);
            if(hr!=S_FALSE)return hr;
            if(GetTickCount64()>until)return HRESULT_FROM_WIN32(WAIT_TIMEOUT);
            Sleep(1);
        }
    };
    D3D11_QUERY_DATA_TIMESTAMP_DISJOINT f{};
    REQUIRE(wait(freq.Get(),&f,sizeof(f)));
    if(f.Disjoint||!f.Frequency)return E_FAIL;
    UINT64 prev=0;
    for(UINT i=0;i<=n;++i){
        UINT64 t{};
        REQUIRE(wait(stamps[i].Get(),&t,sizeof(t)));
        if(i){
            if(t<=prev)return E_FAIL;
            ms[i-1]=1000.0*(t-prev)/f.Frequency;
        }
        prev=t;
    }
    return S_OK;
}

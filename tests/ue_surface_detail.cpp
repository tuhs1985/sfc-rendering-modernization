// Standalone post-resolve filter probe. Only the isolated ship image and
// test eligibility IDs enter this pass. No game context, overlays or temporal history.
#include "ue_coverage_mesh_wire.h"
#include <dxgi1_4.h>
#include <algorithm>
#include <cstring>
using namespace coverage_lab;
namespace {
constexpr unsigned W=1920,H=1080;
constexpr char shader[]=R"(
Texture2D<float4> image:register(t0);
Texture2D<uint> owners:register(t1);
cbuffer Control:register(b0){float amount;};
float4 VS(uint i:SV_VertexID):SV_Position{
    return float4(i==1?3:-1,i==2?-3:1,0,1);
}
float4 PS(float4 at:SV_Position):SV_Target{
    int2 q=int2(at.xy);
    float4 centre=image[q];
    uint tag=owners[q];
    if(!tag)return centre;
    uint mixed=0;
    [unroll]for(int y=-1;y<=1;y++)[unroll]for(int x=-1;x<=1;x++)
        mixed|=owners.Load(int3(q+int2(x,y),0))^tag;
    if(mixed!=0)return centre;
    float3 n=image[q+int2(0,-1)].rgb,s=image[q+int2(0,1)].rgb;
    float3 e=image[q+int2(1,0)].rgb,w=image[q+int2(-1,0)].rgb;
    float3 low=min(centre.rgb,min(min(n,s),min(e,w)));
    float3 high=max(centre.rgb,max(max(n,s),max(e,w)));
    float3 span=high-low;
    float step=amount*saturate(1-1.5*max(span.r,max(span.g,span.b)));
    float3 sharpened=centre.rgb+step*(centre.rgb-.25*(n+s+e+w));
    // Quantize once here. Different fixed-function UNORM paths round
    // noninteger codes differently near a half-step.
    return float4(floor(clamp(sharpened,low,high)*255+.5)/255,centre.a);
}
)";
ComPtr<ID3DBlob> compileDetail(const char* entry,const char* model){
    ComPtr<ID3DBlob> code,diag;
    auto hr=D3DCompile(shader,sizeof(shader)-1,nullptr,nullptr,nullptr,entry,model,
        D3DCOMPILE_ENABLE_STRICTNESS,0,&code,&diag);
    if(FAILED(hr)&&diag)fprintf(stderr,"%s\n",static_cast<char*>(diag->GetBufferPointer()));
    check(hr);return code;
}
UINT64 memory(Device& g){
    ComPtr<IDXGIDevice> dx;check(g.d.As(&dx));
    ComPtr<IDXGIAdapter> adapter;check(dx->GetAdapter(&adapter));
    ComPtr<IDXGIAdapter3> local;check(adapter.As(&local));
    DXGI_QUERY_VIDEO_MEMORY_INFO m{};check(local->QueryVideoMemoryInfo(0,DXGI_MEMORY_SEGMENT_GROUP_LOCAL,&m));
    return m.CurrentUsage;
}
struct Detail {
    Device g;
    ComPtr<ID3D11Texture2D> source,ids,output;
    ComPtr<ID3D11Buffer> params;
    UINT64 base{};
    explicit Detail(D3D_FEATURE_LEVEL level):g(level){
        source=g.texture(W,H,bgra,1,D3D11_BIND_SHADER_RESOURCE);
        auto vs=compileDetail("VS","vs_4_1"), ps=compileDetail("PS","ps_4_1");
        ComPtr<ID3D11VertexShader> vertex;ComPtr<ID3D11PixelShader> pixel;
        check(g.d->CreateVertexShader(vs->GetBufferPointer(),vs->GetBufferSize(),nullptr,&vertex));
        check(g.d->CreatePixelShader(ps->GetBufferPointer(),ps->GetBufferSize(),nullptr,&pixel));
        base=memory(g);
        ids=g.texture(W,H,DXGI_FORMAT_R8_UINT,1,D3D11_BIND_SHADER_RESOURCE);
        output=g.texture(W,H,bgra,1,D3D11_BIND_RENDER_TARGET);
        ComPtr<ID3D11RenderTargetView> target;check(g.d->CreateRenderTargetView(output.Get(),nullptr,&target));
        ComPtr<ID3D11ShaderResourceView> rgb,labels;
        check(g.d->CreateShaderResourceView(source.Get(),nullptr,&rgb));
        check(g.d->CreateShaderResourceView(ids.Get(),nullptr,&labels));
        D3D11_BUFFER_DESC desc{};desc.ByteWidth=16;desc.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
        check(g.d->CreateBuffer(&desc,nullptr,&params));
        D3D11_VIEWPORT viewport{0,0,float(W),float(H),0,1};
        auto c=g.c.Get();
        c->RSSetViewports(1,&viewport);
        c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        c->VSSetShader(vertex.Get(),nullptr,0);c->PSSetShader(pixel.Get(),nullptr,0);
        ID3D11ShaderResourceView* inputs[]={rgb.Get(),labels.Get()};
        c->PSSetShaderResources(0,2,inputs);
        c->OMSetRenderTargets(1,target.GetAddressOf(),nullptr);
        c->PSSetConstantBuffers(0,1,params.GetAddressOf());
    }
    ID3D11Texture2D* apply(float amount){
        need(amount>=0&&amount<=1,"strength");
        if(!amount)return source.Get();
        const float values[]={amount,0,0,0};
        g.c->UpdateSubresource(params.Get(),0,nullptr,values,0,0);
        g.c->Draw(3,0);
        return output.Get();
    }
    void run(const std::string& name,bool timing){
        std::vector<UINT> pixels(W*H);std::vector<BYTE> mask(W*H);
        std::ifstream in(name+".input",std::ios::binary);
        need(bool(in.read(reinterpret_cast<char*>(pixels.data()),W*H*4))&&
             bool(in.read(reinterpret_cast<char*>(mask.data()),W*H))&&in.peek()==EOF,"input length");
        g.c->UpdateSubresource(source.Get(),0,nullptr,pixels.data(),4*W,0);
        g.c->UpdateSubresource(ids.Get(),0,nullptr,mask.data(),W,0);
        need(apply(0)==source.Get(),"zero must alias input");
        if(timing){
            auto freq=g.query(D3D11_QUERY_TIMESTAMP_DISJOINT);
            std::array<ComPtr<ID3D11Query>,25> stamps;
            for(auto& q:stamps)q=g.query(D3D11_QUERY_TIMESTAMP);
            for(int k=0;k<200;k++)apply(.5f);
            g.c->Begin(freq.Get());
            g.c->End(stamps[0].Get());
            for(unsigned k=1;k<stamps.size();k++){apply(.5f);g.c->End(stamps[k].Get());}
            g.c->End(freq.Get());g.c->Flush();
            auto data=g.wait<D3D11_QUERY_DATA_TIMESTAMP_DISJOINT>(freq.Get());
            need(!data.Disjoint&&data.Frequency,"timestamp disjoint");
            auto prev=g.wait<UINT64>(stamps[0].Get());
            auto used=memory(g);
            for(unsigned k=1;k<stamps.size();k++){
                auto end=g.wait<UINT64>(stamps[k].Get());
                printf("%s,%.7f,%llu,%llu\n",name.c_str(),1000.*(end-prev)/data.Frequency,base,used);prev=end;
            }
        }
        auto stage=g.texture(W,H,bgra,1,0);
        std::ofstream out(name+".output",std::ios::binary);
        for(float amount:{0.f,.25f,.5f,1.f}){
            g.c->CopyResource(stage.Get(),apply(amount));
            D3D11_MAPPED_SUBRESOURCE map{};
            check(g.c->Map(stage.Get(),0,D3D11_MAP_READ,0,&map));
            for(UINT y=0;y<H;y++)out.write(static_cast<const char*>(map.pData)+size_t(y)*map.RowPitch,W*4);
            g.c->Unmap(stage.Get(),0);
        }
        need(bool(out),"write");
    }
};
}
int main(int argc,char** argv){
    try{
        need(argc==4,"usage: detail.exe 101|110 case timing");
        Detail detail(std::string(argv[1])=="101"?D3D_FEATURE_LEVEL_10_1:D3D_FEATURE_LEVEL_11_0);
        detail.run(argv[2],std::string(argv[3])=="1");
    }catch(const std::exception& e){fprintf(stderr,"%s\n",e.what());return 1;}
    return 0;
}

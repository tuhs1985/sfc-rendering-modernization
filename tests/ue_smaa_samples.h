// Compare each native sample before the game would draw shields and HUD.
// This uses two full copies only in the offline correctness check, never for timing.
#pragma once
#include "ue_mesh_shader.h"
#include "ue_return_frame.h"
namespace {
class CompareSamples {
    Device& g;
    ComPtr<ID3D11Texture2D> z0,c0;
    ComPtr<ID3D11ShaderResourceView> views[4];
    ComPtr<ID3D11VertexShader> vs;
    ComPtr<ID3D11PixelShader> ps;
    ComPtr<ID3D11RenderTargetView> result;
    Target& t;
public:
    explicit CompareSamples(Target& target):g(target.gpu),t(target){
        static constexpr char probe[]=R"(
Texture2DMS<float,8> beforeZ:register(t0);
Texture2DMS<float,8> afterZ:register(t1);
Texture2DMS<float4,8> beforeC:register(t2);
Texture2DMS<float4,8> afterC:register(t3);
float4 Compare(float4 pos:SV_Position):SV_Target{
    uint2 q=uint2(pos.xy);
    uint total=0,changed=0,invalid=0;
    float lo=1,hi=0;
    [unroll]for(uint s=0;s<8;s++){
        float ref=beforeZ.Load(q,s),d=afterZ.Load(q,s);
        float4 x=beforeC.Load(q,s),y=afterC.Load(q,s);
        bool diff=any(x!=y);
        if(asuint(ref)!=asuint(d)||!(d>=0 && d<=1)||x.a!=y.a||
           (y.a!=0 && y.a!=1)||(y.a==0 && diff)||(d==1 && y.a!=0))invalid++;
        if(y.a==1){total++;lo=min(lo,d);hi=max(hi,d);}
        if(diff)changed++;
    }
    // Flag fully painted pixels spanning a large same-frame depth break.
    bool split=total==8 && (hi-lo)*2015.3>4*(1.000066638-hi);
    return float4(total/255.,changed/255.,invalid/255.,float(split));
})";
        ComPtr<ID3DBlob> b,err;
        auto blob=coverage_lab::compile("Full","vs_4_1");
        check(g.d->CreateVertexShader(blob->GetBufferPointer(),blob->GetBufferSize(),nullptr,&vs));
        auto status=D3DCompile(probe,sizeof(probe)-1,nullptr,nullptr,nullptr,"Compare","ps_4_1",
                               D3DCOMPILE_ENABLE_STRICTNESS,0,&b,&err);
        if(FAILED(status)&&err)puts(static_cast<const char*>(err->GetBufferPointer()));
        check(status);
        check(g.d->CreatePixelShader(b->GetBufferPointer(),b->GetBufferSize(),nullptr,&ps));
        z0=g.texture(W,H,DXGI_FORMAT_R32_TYPELESS,8,D3D11_BIND_SHADER_RESOURCE);
        c0=g.texture(W,H,bgra,8,D3D11_BIND_SHADER_RESOURCE);
        D3D11_SHADER_RESOURCE_VIEW_DESC sd{};
        sd.ViewDimension=D3D11_SRV_DIMENSION_TEXTURE2DMS;
        sd.Format=DXGI_FORMAT_R32_FLOAT;
        check(g.d->CreateShaderResourceView(z0.Get(),&sd,&views[0]));
        check(g.d->CreateShaderResourceView(t.z.Get(),&sd,&views[1]));
        check(g.d->CreateShaderResourceView(c0.Get(),nullptr,&views[2]));
        check(g.d->CreateShaderResourceView(t.target.Get(),nullptr,&views[3]));
        check(g.d->CreateRenderTargetView(t.resolved.Get(),nullptr,&result));
    }
    void snapshot(){
        g.c->ClearState();
        g.c->CopyResource(z0.Get(),t.z.Get());
        g.c->CopyResource(c0.Get(),t.target.Get());
    }
    void inspect(const std::string& tag,bool identical,bool save){
        std::vector<UINT> image;
        if(save)image=read(g,t.resolved.Get(),W,H);
        auto* c=g.c.Get();
        c->ClearState();
        D3D11_VIEWPORT vp{0,0,W,H,0,1};
        c->RSSetViewports(1,&vp);
        c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        c->OMSetRenderTargets(1,result.GetAddressOf(),nullptr);
        for(UINT i=0;i<4;++i)c->PSSetShaderResources(i,1,views[i].GetAddressOf());
        c->VSSetShader(vs.Get(),nullptr,0);c->PSSetShader(ps.Get(),nullptr,0);
        c->Draw(3,0);c->ClearState();
        auto numbers=read(g,t.resolved.Get(),W,H);
        UINT valid=0,changed=0,split=0;
        std::vector<UINT> sparse;
        for(UINT p=0;p<W*H;++p){
            UINT v=numbers[p],count=(v>>16)&255;
            need((v&255)==0 && count<=8,"per-sample visibility or depth disagreement");
            changed+=(v>>8)&255;
            if(!count)continue;
            valid+=count;
            split+=v>>31;
            if(save){
                need(((image[p]>>24)*8+127)/255==count,"unexpected native coverage");
                sparse.push_back(p|(count<<24)|(v&0x80000000));
                sparse.push_back(image[p]);
            }
        }
        if(save){
            std::ofstream file(tag+".bin",std::ios::binary);
            file.write(reinterpret_cast<const char*>(sparse.data()),sparse.size()*sizeof(UINT));
            need(bool(file),"failed to export native pixels");
        }
        printf("samples %s %u %u %u\n",tag.c_str(),valid,changed,split);
        need(valid>0 && (identical?changed==0:changed>0),"filter parity or effective mode");
    }
};
} // namespace

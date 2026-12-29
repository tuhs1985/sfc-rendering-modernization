// Standalone SMAA 1x test pass. External pinned shader and lookups supplied by the lab.
// D3D11 FL10.1+. Numeric targets stay read-only. No production launcher dependencies.
#pragma once
#include "ue_coverage_mesh_wire.h"
namespace coverage_lab {
inline std::string text(const char* path){
    std::ifstream f(path,std::ios::binary);
    need(f.good(),"missing local test resource");
    return {std::istreambuf_iterator<char>(f),std::istreambuf_iterator<char>()};
}

struct PassTarget {
    ComPtr<ID3D11Texture2D> texture;
    ComPtr<ID3D11ShaderResourceView> srv;
    ComPtr<ID3D11RenderTargetView> rtv;
    void create(Device& gpu,UINT w,UINT h,DXGI_FORMAT fmt){
        texture=gpu.texture(w,h,fmt,1,D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET);
        check(gpu.d->CreateShaderResourceView(texture.Get(),nullptr,&srv));
        check(gpu.d->CreateRenderTargetView(texture.Get(),nullptr,&rtv));
    }
};

enum class Detector { High,Ultra,UltraColour,Half,Selective,Adaptive,Creases };

class SMAA {
    ID3D11Device* device;
    ComPtr<ID3D11VertexShader> vertex;
    ComPtr<ID3D11PixelShader> shaders[3];
    ComPtr<ID3D11SamplerState> linear,point;
    ComPtr<ID3D11ShaderResourceView> area,search;
    ComPtr<ID3D11Buffer> buffer;
    PassTarget edges,weights,filtered;
    UINT width=0,height=0;
    static ComPtr<ID3DBlob> compile(const std::string& code,const char* entry,const char* target){
        ComPtr<ID3DBlob> b,e;
        HRESULT r=D3DCompile(code.data(),code.size(),nullptr,nullptr,nullptr,entry,target,
                             D3DCOMPILE_OPTIMIZATION_LEVEL3,0,&b,&e);
        if(FAILED(r)&&e)puts(static_cast<const char*>(e->GetBufferPointer()));
        check(r);return b;
    }
public:
    explicit SMAA(Device& gpu,Detector detector=Detector::High):device(gpu.d.Get()){
        const std::string vs=R"(
float4 main(uint i:SV_VertexID):SV_Position{
    float2 corners[3]={float2(-1,-1),float2(-1,3),float2(3,-1)};
    return float4(corners[i],0,1);
})";
        auto code=compile(vs,"main","vs_4_1");
        check(device->CreateVertexShader(code->GetBufferPointer(),code->GetBufferSize(),nullptr,&vertex));
        auto library=text("SMAA.fxh");
        for(auto binding:{"LinearSampler","PointSampler"}){
            const auto start=library.find(std::string("SamplerState ")+binding+" {");
            need(start!=std::string::npos,"unexpected sampler definition");
            const auto end=library.find("};",start);
            need(end!=std::string::npos,"unexpected sampler body");
            library.replace(start,end+2-start,std::string("SamplerState ")+binding+
                (binding[0]=='L'?" : register(s0);":" : register(s1);"));
        }
        std::string prefix="#define FIRST_LAB 1\n";
        if(detector==Detector::Selective){
            // Preserve the High search and corner behaviour. Change only sensitivity.
            prefix+="#define SMAA_THRESHOLD 0.15\n#define SMAA_MAX_SEARCH_STEPS 16\n"
                    "#define SMAA_MAX_SEARCH_STEPS_DIAG 8\n#define SMAA_CORNER_ROUNDING 25\n";
        }else if(detector==Detector::Ultra || detector==Detector::UltraColour){
            prefix+="#define SMAA_PRESET_ULTRA\n";
        }else{
            prefix+="#define SMAA_PRESET_HIGH\n";
        }
        if(detector==Detector::Half)prefix+="#define HALF_STRENGTH 1\n";
        if(detector==Detector::Adaptive)prefix+="#define SHAPE_WEIGHT 1\n";
        if(detector==Detector::Creases)prefix+="#define SHAPE_WEIGHT 2\n";
        prefix+=detector==Detector::UltraColour?"#define Detect SMAAColorEdgeDetectionPS\n":
                                               "#define Detect SMAALumaEdgeDetectionPS\n";
        auto source=prefix+text("ship_interior_aa.hlsl");
        const std::string marker="#include \"SMAA.fxh\"";
        source.replace(source.find(marker),marker.size(),library);
        const char* passes[]={"Edge","Weight","Blend"};
        for(int i=0;i<3;++i){
            auto ps=compile(source,passes[i],"ps_4_1");
            check(device->CreatePixelShader(ps->GetBufferPointer(),ps->GetBufferSize(),nullptr,&shaders[i]));
        }
        D3D11_SAMPLER_DESC sd{};
        sd.AddressU=sd.AddressV=sd.AddressW=D3D11_TEXTURE_ADDRESS_CLAMP;
        sd.Filter=D3D11_FILTER_MIN_MAG_LINEAR_MIP_POINT;sd.ComparisonFunc=D3D11_COMPARISON_NEVER;
        check(device->CreateSamplerState(&sd,&linear));sd.Filter=D3D11_FILTER_MIN_MAG_MIP_POINT;
        check(device->CreateSamplerState(&sd,&point));
        auto lookup=[&](const char* name,UINT w,UINT h,UINT channels){
            auto raw=text(name);need(raw.size()==w*h*channels,"lookup byte count");
            auto texture=gpu.texture(w,h,channels==1?DXGI_FORMAT_R8_UNORM:DXGI_FORMAT_R8G8_UNORM,1,D3D11_BIND_SHADER_RESOURCE);
            gpu.c->UpdateSubresource(texture.Get(),0,nullptr,raw.data(),w*channels,0);
            ComPtr<ID3D11ShaderResourceView> v;check(device->CreateShaderResourceView(texture.Get(),nullptr,&v));return v;
        };
        area=lookup("AreaTex.bin",160,560,2);search=lookup("SearchTex.bin",64,16,1);
        D3D11_BUFFER_DESC cb{};cb.BindFlags=D3D11_BIND_CONSTANT_BUFFER;cb.ByteWidth=32;
        check(device->CreateBuffer(&cb,nullptr,&buffer));
    }
    void allocate(Device& gpu,UINT w,UINT h,float pitch=0,float farDepth=0){
        need((pitch==0&&farDepth==0)||(pitch>0&&isfinite(pitch)&&farDepth>=1&&isfinite(farDepth)),
             "invalid SMAA projection");
        need(w&&h&&w<=3840&&h<=2160,"unqualified input size");
        // A partial resize must never publish a mixture of old and new resources.
        PassTarget e,b,c;
        e.create(gpu,w,h,DXGI_FORMAT_R8G8_UNORM);
        b.create(gpu,w,h,DXGI_FORMAT_R8G8B8A8_UNORM);
        c.create(gpu,w,h,bgra);
        edges=std::move(e);weights=std::move(b);filtered=std::move(c);
        width=w;height=h;
        float params[]={1.f/w,1.f/h,float(w),float(h),pitch,farDepth,0,0};
        gpu.c->UpdateSubresource(buffer.Get(),0,nullptr,params,0,0);
    }
    // Lab owns a dedicated D3D context. Never call this on an SFC immediate context.
    ID3D11ShaderResourceView* apply(Device& gpu,const Views& v,bool enabled,bool coherent){
        if(!coherent||!v[0]||!v[1]||!v[2]||gpu.d.Get()!=device)return nullptr;
        UINT w=0,h=0;
        for(size_t i=0;i<v.size();++i){
            D3D11_SHADER_RESOURCE_VIEW_DESC desc{};
            v[i]->GetDesc(&desc);
            if(desc.ViewDimension!=D3D11_SRV_DIMENSION_TEXTURE2D||
               desc.Texture2D.MostDetailedMip||desc.Texture2D.MipLevels!=1||
               desc.Format!=(i?DXGI_FORMAT_R32_FLOAT:bgra))return nullptr;
            ComPtr<ID3D11Device> owner;
            v[i]->GetDevice(&owner);
            if(owner.Get()!=device)return nullptr;
            ComPtr<ID3D11Resource> input;
            ComPtr<ID3D11Texture2D> tex;
            v[i]->GetResource(&input);
            if(FAILED(input.As(&tex)))return nullptr;
            D3D11_TEXTURE2D_DESC d{};tex->GetDesc(&d);
            if(i && (w!=d.Width||h!=d.Height))return nullptr;
            w=d.Width;h=d.Height;
        }
        if(!enabled||width!=w||height!=h)return v[0].Get();
        auto* c=gpu.c.Get();
        c->ClearState();
        D3D11_VIEWPORT vp{0,0,float(width),float(height),0,1};c->RSSetViewports(1,&vp);
        c->VSSetShader(vertex.Get(),nullptr,0);c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        ID3D11SamplerState* samplers[]={linear.Get(),point.Get()};c->PSSetSamplers(0,2,samplers);
        c->PSSetConstantBuffers(0,1,buffer.GetAddressOf());
        ID3D11ShaderResourceView* inputs[]={v[0].Get(),v[1].Get(),v[2].Get(),nullptr,area.Get(),search.Get(),nullptr};
        c->PSSetShaderResources(0,7,inputs);
        float black[4]{};c->ClearRenderTargetView(edges.rtv.Get(),black);
        auto pass=[&](unsigned index,PassTarget& out){
            c->PSSetShader(shaders[index].Get(),nullptr,0);
            c->OMSetRenderTargets(1,out.rtv.GetAddressOf(),nullptr);c->Draw(3,0);
            c->OMSetRenderTargets(0,nullptr,nullptr);
        };
        pass(0,edges);c->PSSetShaderResources(3,1,edges.srv.GetAddressOf());
        pass(1,weights);c->PSSetShaderResources(6,1,weights.srv.GetAddressOf());
        pass(2,filtered);c->ClearState();
        return filtered.srv.Get();
    }
};
} // namespace coverage_lab

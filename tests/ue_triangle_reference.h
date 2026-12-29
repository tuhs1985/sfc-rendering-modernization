#pragma once
#include "../tools/remix_runtime/ship_crease_cpu.h"
// Standalone only. Read the actual visibility attachments and independently
// predict the donor and depth fallback on CPU for each hardware sample.
namespace triangle_reference {
constexpr char sampleShader[]=R"(
Texture2DMS<float4,8> pixels:register(t0);
Texture2DMS<uint,8> visibility:register(t1);
Texture2DMS<float,8> depths:register(t2);
uint2 main(float4 p:SV_Position):SV_Target{
    uint2 q=uint2(p.xy);
    uint n=(q.x%4)+4*(q.y%2);
    q/=uint2(4,2);
    uint3 c=uint3(round(pixels.Load(q,n).rgb*255));
    return uint2(c.r|(c.g<<8)|(c.b<<16)|(visibility.Load(q,n)<<24),asuint(depths.Load(q,n)));
})";
struct Oracle {
    const ship_triangle::Pass* pass=nullptr;
    int left=0,top=0,right=0,bottom=0;
    float pitch=0,farZ=0;
    unsigned changed=0,probed=0,added=0,removed=0;
    void begin(const multi_scene::Frame& frame,const float* viewport){
        changed=probed=added=removed=0;
        left=int(sfc_spatial::origin(unsigned(viewport[0])));
        top=int(sfc_spatial::origin(unsigned(viewport[1])));
        right=left+int(sfc_spatial::extent(unsigned(viewport[2])));
        bottom=top+int(sfc_spatial::extent(unsigned(viewport[3])));
        float p[16];memcpy(p,frame.rows[0].data()+66,sizeof(p));
        pitch=.5f*(std::min)((right-left)*p[0],(bottom-top)*p[5]);farZ=-p[10];
    }
    DWORD crease(const D3D11_MAPPED_SUBRESOURCE (&ref)[3],const D3D11_MAPPED_SUBRESOURCE& raw,
                 const D3D11_MAPPED_SUBRESOURCE& samples,int sx,int sy,unsigned slot,float z,
                 unsigned x,unsigned y,DWORD original)const{
        if(!raw.pData||!slot||sx<left+3||sy<top+3||sx>=right-3||sy>=bottom-3)return original;
        const auto id=pass->probeOwner(slot);
        auto read=[](const D3D11_MAPPED_SUBRESOURCE& plane,int i,int j){
            DWORD word;memcpy(&word,static_cast<const BYTE*>(plane.pData)+j*plane.RowPitch+4*i,4);
            return word;
        };
        auto depth=[&](int i,int j){
            if(read(ref[2],i,j)!=id)return 1.f;
            auto word=read(ref[1],i,j);float d;memcpy(&d,&word,4);return d;
        };
        const float d=depth(sx,sy);
        if(!(d>=0&&d<1&&std::abs(z-d)*pitch<=4*(farZ-d)))return original;
        float lo=1,hi=0;
        for(unsigned n=0;n<8;++n){
            const auto* p=static_cast<const BYTE*>(samples.pData)+(y*2+n/4)*samples.RowPitch+(4*x+n%4)*8;
            DWORD word;memcpy(&word,p,4);if((word>>24)!=slot)return original;
            float v;memcpy(&v,p+4,4);if(!(v>=0&&v<1))return original;
            lo=(std::min)(v,lo);hi=(std::max)(v,hi);
        }
        return ship_crease::blend(sx,sy,pitch,farZ,2.f,lo,hi,original,depth,[&](int i,int j){
            DWORD b=read(raw,i,j);return (b&0xff00ff00u)|((b&255)<<16)|((b>>16)&255);
        });
    }
    DWORD lookup(const D3D11_MAPPED_SUBRESOURCE (&ref)[3],int sx,int sy,unsigned slot,float z,
                 unsigned x,unsigned y,int px,int py,const float* vp,DWORD original){
        ++probed;
        constexpr DWORD clear=0xff00ff00;
        if(!slot){if(original!=clear){++changed;++removed;}return clear;}
        const DWORD owner=pass->probeOwner(slot);
        if(!owner||sx<left||sy<top||sx>=right||sy>=bottom||!(z>=0&&z<1))
            throw std::runtime_error("Invalid private AA sample");
        auto load=[&](int plane,int i,int j,void* dest){
            memcpy(dest,static_cast<BYTE*>(ref[plane].pData)+j*ref[plane].RowPitch+i*4,4);
        };
        auto acceptable=[&](int i,int j){
            DWORD id;float d;load(2,i,j,&id);load(1,i,j,&d);
            return id==owner&&d>=0&&d<1&&std::abs(z-d)*pitch<=4*(farZ-d);
        };
        if(acceptable(sx,sy))return original;
        const auto offset=[](int position,int origin,int size,int sample,int extent){
            const int num=((position-origin)*16+sample)*extent;
            return float(num%(size*16))/float(size*16)-.5f;
        };
        const float u=offset(int(x),int(vp[0]),int(vp[2]),px,right-left);
        const float v=offset(int(y),int(vp[1]),int(vp[3]),py,bottom-top);
        int ax=-1,ay=-1;
        float best=100;
        for(int j=(std::max)(sy-4,top);j<(std::min)(sy+5,bottom);++j)
            for(int i=(std::max)(sx-4,left);i<(std::min)(sx+5,right);++i){
                if(!acceptable(i,j))continue;
                const float dx=float(i-sx)-u,dy=float(j-sy)-v;
                float distance=dx*dx+dy*dy;
                if(distance<best){best=distance;ax=i;ay=j;}
            }
        if(ax<0)return original;
        DWORD b;load(0,ax,ay,&b);
        DWORD value=(b&0xff00ff00u)|((b&255)<<16)|((b>>16)&255);
        if(value!=original){++changed;if(original==clear)++added;}
        return value;
    }
};
}

namespace triangle_reference {
// A UNORM resolve can round in steps rather than once at the end. Require
// an exact independent hardware replay before accepting such a byte.
inline bool replay(ID3D11Device* d,ID3D11DeviceContext* c,ID3D11VertexShader* vs,
                   const DWORD (&values)[8],DWORD expected,UINT w,UINT h,UINT x,UINT y){
    using Microsoft::WRL::ComPtr;
    auto ok=[](HRESULT hr){if(FAILED(hr))throw std::runtime_error("UNORM control replay failed");};
    constexpr char shader[]=R"(
        cbuffer Samples:register(b0){uint4 table[2];};
        float4 main(uint s:SV_SampleIndex):SV_Target{
            uint v=table[s/4][s%4];
            return float4(v&255,(v>>8)&255,(v>>16)&255,v>>24)/255.;
        })";
    ComPtr<ID3DBlob> code;
    ok(D3DCompile(shader,strlen(shader),nullptr,nullptr,nullptr,"main","ps_4_1",0,0,&code,nullptr));
    ComPtr<ID3D11PixelShader> ps;
    ok(d->CreatePixelShader(code->GetBufferPointer(),code->GetBufferSize(),nullptr,&ps));
    D3D11_BUFFER_DESC desc{};desc.ByteWidth=32;desc.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
    D3D11_SUBRESOURCE_DATA src{values,0,0};
    ComPtr<ID3D11Buffer> buffer;ok(d->CreateBuffer(&desc,&src,&buffer));
    ComPtr<ID3D11Texture2D> ms,resolved,read;
    D3D11_TEXTURE2D_DESC t{};t.Width=w;t.Height=h;t.MipLevels=t.ArraySize=1;
    t.Format=DXGI_FORMAT_R8G8B8A8_TYPELESS;t.SampleDesc.Count=8;t.BindFlags=D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE;
    ok(d->CreateTexture2D(&t,nullptr,&ms));
    D3D11_RENDER_TARGET_VIEW_DESC rv{};rv.Format=DXGI_FORMAT_R8G8B8A8_UNORM;rv.ViewDimension=D3D11_RTV_DIMENSION_TEXTURE2DMS;
    ComPtr<ID3D11RenderTargetView> target;ok(d->CreateRenderTargetView(ms.Get(),&rv,&target));
    t.Format=rv.Format;t.SampleDesc.Count=1;t.BindFlags=D3D11_BIND_SHADER_RESOURCE;ok(d->CreateTexture2D(&t,nullptr,&resolved));
    t.Width=t.Height=1;t.BindFlags=0;
    t.Usage=D3D11_USAGE_STAGING;t.CPUAccessFlags=D3D11_CPU_ACCESS_READ;ok(d->CreateTexture2D(&t,nullptr,&read));
    ComPtr<ID3D11DeviceContext> r;ok(d->CreateDeferredContext(0,&r));
    D3D11_VIEWPORT vp{0,0,float(w),float(h),0,1};r->RSSetViewports(1,&vp);
    D3D11_RASTERIZER_DESC raster{};raster.FillMode=D3D11_FILL_SOLID;raster.CullMode=D3D11_CULL_NONE;
    raster.MultisampleEnable=TRUE;raster.DepthClipEnable=TRUE;
    ComPtr<ID3D11RasterizerState> state;ok(d->CreateRasterizerState(&raster,&state));r->RSSetState(state.Get());
    r->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    r->VSSetShader(vs,nullptr,0);r->PSSetShader(ps.Get(),nullptr,0);
    r->PSSetConstantBuffers(0,1,buffer.GetAddressOf());r->OMSetRenderTargets(1,target.GetAddressOf(),nullptr);
    r->Draw(3,0);r->OMSetRenderTargets(0,nullptr,nullptr);
    r->ResolveSubresource(resolved.Get(),0,ms.Get(),0,t.Format);
    const D3D11_BOX box{x,y,0,x+1,y+1,1};r->CopySubresourceRegion(read.Get(),0,0,0,0,resolved.Get(),0,&box);
    ComPtr<ID3D11CommandList> list;ok(r->FinishCommandList(FALSE,&list));c->ExecuteCommandList(list.Get(),TRUE);
    D3D11_MAPPED_SUBRESOURCE raw{};ok(c->Map(read.Get(),0,D3D11_MAP_READ,0,&raw));
    DWORD got;memcpy(&got,raw.pData,4);c->Unmap(read.Get(),0);
    std::cout<<"UNORM replay "<<std::hex<<expected<<" replayed "<<got<<" inputs";
    for(auto v:values)std::cout<<" "<<v;
    std::cout<<std::dec<<"\n";
    return expected==got;
}
}

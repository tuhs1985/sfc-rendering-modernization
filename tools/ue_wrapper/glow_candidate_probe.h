#pragma once
// Diagnostic candidate only: demonstrates why copying outside-hull RGB with an
// additive draw is not a complete visibility/compositing contract. Not shipped.
#include <d3d11.h>
#include <d3dcompiler.h>
#include <wrl/client.h>
#include <stdexcept>
#include <cstring>
namespace sfc_glow_candidate {
using Microsoft::WRL::ComPtr;
inline void checked(HRESULT h){if(FAILED(h))throw std::runtime_error("Glow candidate fixture GPU failure");}
class AdditiveDraw {
    ComPtr<ID3D11VertexShader> vertex;
    ComPtr<ID3D11PixelShader> pixel;
    ComPtr<ID3D11Buffer> parameters;
    ComPtr<ID3D11BlendState> blend;
    ComPtr<ID3D11DepthStencilState> depth;
    ComPtr<ID3D11RasterizerState> raster;
public:
    explicit AdditiveDraw(ID3D11Device* device){
        const char* vs="float4 main(uint i:SV_VertexID):SV_Position{float2 p[3]={float2(-1,-1),float2(-1,3),float2(3,-1)};return float4(p[i],0,1);}";
        const char* ps=R"(
Texture2D<float4> colour:register(t0);
Texture2D<float> owners:register(t1);
cbuffer P:register(b0){uint2 origin;uint2 extent;};
float4 main(float4 p:SV_Position):SV_Target{
 int2 q=int2(p.xy);if(any(q<int2(origin))||any(q>=int2(origin+extent)))discard;
 if(asuint(owners.Load(int3(q,0)))!=0)discard;
 float3 c=colour.Load(int3(q,0)).rgb;
 if(max(c.r,max(c.g,c.b))<=2.0/255.0)discard;
 return float4(c,0);
})";
        ComPtr<ID3DBlob> v,p;
        checked(D3DCompile(vs,strlen(vs),nullptr,nullptr,nullptr,"main","vs_4_1",D3DCOMPILE_ENABLE_STRICTNESS,0,&v,nullptr));
        checked(D3DCompile(ps,strlen(ps),nullptr,nullptr,nullptr,"main","ps_4_1",D3DCOMPILE_ENABLE_STRICTNESS,0,&p,nullptr));
        checked(device->CreateVertexShader(v->GetBufferPointer(),v->GetBufferSize(),nullptr,&vertex));
        checked(device->CreatePixelShader(p->GetBufferPointer(),p->GetBufferSize(),nullptr,&pixel));
        D3D11_BUFFER_DESC cb{};cb.ByteWidth=16;cb.BindFlags=D3D11_BIND_CONSTANT_BUFFER;checked(device->CreateBuffer(&cb,nullptr,&parameters));
        D3D11_BLEND_DESC b{};auto& t=b.RenderTarget[0];t.BlendEnable=TRUE;t.SrcBlend=t.DestBlend=D3D11_BLEND_ONE;t.BlendOp=D3D11_BLEND_OP_ADD;
        t.SrcBlendAlpha=D3D11_BLEND_ZERO;t.DestBlendAlpha=D3D11_BLEND_ONE;t.BlendOpAlpha=D3D11_BLEND_OP_ADD;t.RenderTargetWriteMask=D3D11_COLOR_WRITE_ENABLE_ALL;
        checked(device->CreateBlendState(&b,&blend));
        D3D11_DEPTH_STENCIL_DESC z{};z.DepthEnable=FALSE;z.DepthWriteMask=D3D11_DEPTH_WRITE_MASK_ZERO;checked(device->CreateDepthStencilState(&z,&depth));
        D3D11_RASTERIZER_DESC r{};r.FillMode=D3D11_FILL_SOLID;r.CullMode=D3D11_CULL_NONE;r.DepthClipEnable=TRUE;r.MultisampleEnable=TRUE;
        checked(device->CreateRasterizerState(&r,&raster));
    }
    void draw(ID3D11DeviceContext* context,ID3D11RenderTargetView* target,
              ID3D11ShaderResourceView* colour,ID3D11ShaderResourceView* owners,
              UINT width,UINT height,UINT x,UINT y,UINT w,UINT h){
        context->ClearState();const UINT p[]{x,y,w,h};context->UpdateSubresource(parameters.Get(),0,nullptr,p,0,0);
        auto* cb=parameters.Get();context->PSSetConstantBuffers(0,1,&cb);ID3D11ShaderResourceView* inputs[]{colour,owners};context->PSSetShaderResources(0,2,inputs);
        context->VSSetShader(vertex.Get(),nullptr,0);context->PSSetShader(pixel.Get(),nullptr,0);context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        const D3D11_VIEWPORT viewport{0,0,float(width),float(height),0,1};context->RSSetViewports(1,&viewport);context->RSSetState(raster.Get());
        context->OMSetDepthStencilState(depth.Get(),0);context->OMSetBlendState(blend.Get(),nullptr,0xffffffff);context->OMSetRenderTargets(1,&target,nullptr);context->Draw(3,0);
    }
};
}

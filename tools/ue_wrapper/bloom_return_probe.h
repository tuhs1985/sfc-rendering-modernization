#pragma once
// Explicit standalone receiver build only. Never included in the shipped worker.
// Uses actual normalized GPU textures and the unchanged native compositor.
#include "../remix_runtime/ship_replacement_compositor.h"
#include <vector>
#if defined(SFC_BLOOM_CANDIDATE_PROBE)
#include "glow_candidate_probe.h"
#endif

namespace sfc_bloom_probe {
using Microsoft::WRL::ComPtr;
inline void checked(HRESULT h){if(FAILED(h))throw std::runtime_error("Bloom native fixture GPU operation");}
inline void run(ID3D11Device* device,ID3D11DeviceContext* context,
                ID3D11Texture2D* const (&images)[3],const sfc_ue_export::Packet& packet,
                const std::filesystem::path& prefix){
    const UINT width=packet.target_width,height=packet.target_height;
    if(!width||!height||width>960||height>540)throw std::runtime_error("Bloom fixture extent bound");
    ComPtr<ID3D11ShaderResourceView> views[3];
    for(unsigned i=0;i<3;++i)checked(device->CreateShaderResourceView(images[i],nullptr,&views[i]));
    D3D11_TEXTURE2D_DESC desc{};desc.Width=width;desc.Height=height;desc.MipLevels=desc.ArraySize=1;
    desc.SampleDesc.Count=8;desc.Format=DXGI_FORMAT_R8G8B8A8_TYPELESS;desc.BindFlags=D3D11_BIND_RENDER_TARGET;
    ComPtr<ID3D11Texture2D> colour,depth,resolved,staging;
    ComPtr<ID3D11RenderTargetView> target;ComPtr<ID3D11DepthStencilView> zview;
    checked(device->CreateTexture2D(&desc,nullptr,&colour));
    D3D11_RENDER_TARGET_VIEW_DESC rtv{};rtv.Format=DXGI_FORMAT_R8G8B8A8_UNORM;rtv.ViewDimension=D3D11_RTV_DIMENSION_TEXTURE2DMS;
    checked(device->CreateRenderTargetView(colour.Get(),&rtv,&target));
    desc.Format=DXGI_FORMAT_R32_TYPELESS;desc.BindFlags=D3D11_BIND_DEPTH_STENCIL;
    checked(device->CreateTexture2D(&desc,nullptr,&depth));
    D3D11_DEPTH_STENCIL_VIEW_DESC dsv{};dsv.Format=DXGI_FORMAT_D32_FLOAT;dsv.ViewDimension=D3D11_DSV_DIMENSION_TEXTURE2DMS;
    checked(device->CreateDepthStencilView(depth.Get(),&dsv,&zview));
    desc.SampleDesc.Count=1;desc.Format=DXGI_FORMAT_R8G8B8A8_UNORM;desc.BindFlags=0;
    checked(device->CreateTexture2D(&desc,nullptr,&resolved));
    desc.Usage=D3D11_USAGE_STAGING;desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    checked(device->CreateTexture2D(&desc,nullptr,&staging));

    ship_triplet::Key key{};
    std::memcpy(key.session,packet.identity.session.data(),16);
    std::memcpy(key.sourceSession,packet.identity.session.data(),16);
    std::memcpy(key.asset,packet.identity.asset.data(),32);
    key.sourcePid=packet.producer;key.owner=key.objectId=uint32_t(packet.identity.owner_epoch);
    key.revision=uint32_t(packet.identity.revision);key.frame=uint32_t(packet.identity.output);
    key.pose=key.camera=packet.identity.camera_pose;key.resourceEpoch=uint32_t(packet.resource_epoch);key.depthConvention=1;
    key.width=width;key.height=height;key.viewport[0]=packet.viewport_x;key.viewport[1]=packet.viewport_y;
    key.viewport[2]=packet.width;key.viewport[3]=packet.height;
    // This exercises composition, not a forged Acquire/Commit authorization.
    ship_replacement::DepthCompositor compositor(device);
    ID3D11ShaderResourceView* inputs[]{views[0].Get(),views[1].Get(),views[2].Get()};
    auto compose=[&](){
        context->ClearState();const float black[]{0,0,0,1};context->ClearRenderTargetView(target.Get(),black);
        context->ClearDepthStencilView(zview.Get(),D3D11_CLEAR_DEPTH,1,0);
        if(!compositor.draw(target.Get(),zview.Get(),inputs,key,ship_replacement::ImageLayout::NativeTarget))
            throw std::runtime_error("Actual native compositor rejected bloom fixture");
    };
    auto write=[&](const wchar_t* name){
        context->OMSetRenderTargets(0,nullptr,nullptr);
        context->ResolveSubresource(resolved.Get(),0,colour.Get(),0,DXGI_FORMAT_R8G8B8A8_UNORM);
        context->CopyResource(staging.Get(),resolved.Get());
        D3D11_MAPPED_SUBRESOURCE map{};checked(context->Map(staging.Get(),0,D3D11_MAP_READ,0,&map));
        std::ofstream file(prefix.wstring()+name,std::ios::binary);std::vector<uint8_t> row(size_t(width)*4);
        for(UINT y=0;y<height&&file;++y){
            const auto* src=static_cast<const uint8_t*>(map.pData)+size_t(y)*map.RowPitch;
            for(UINT x=0;x<width;++x){row[4*x]=src[4*x+2];row[4*x+1]=src[4*x+1];row[4*x+2]=src[4*x];row[4*x+3]=src[4*x+3];}
            file.write(reinterpret_cast<const char*>(row.data()),row.size());
        }
        context->Unmap(staging.Get(),0);if(!file)throw std::runtime_error("Bloom fixture readback write");
    };
    compose();write(L"-native.bgra");

    const char* vs="float4 main(uint i:SV_VertexID):SV_Position{float2 p[3]={float2(-1,-1),float2(-1,3),float2(3,-1)};return float4(p[i],0,1);}";
    const char* ps="cbuffer P:register(b0){float4 rgba;float z;float3 pad;};struct O{float4 c:SV_Target;float z:SV_Depth;};O main(){O o;o.c=rgba;o.z=z;return o;}";
    ComPtr<ID3DBlob> v,p;ComPtr<ID3D11VertexShader> vertex;ComPtr<ID3D11PixelShader> pixel;
    checked(D3DCompile(vs,strlen(vs),nullptr,nullptr,nullptr,"main","vs_4_1",D3DCOMPILE_ENABLE_STRICTNESS,0,&v,nullptr));
    checked(D3DCompile(ps,strlen(ps),nullptr,nullptr,nullptr,"main","ps_4_1",D3DCOMPILE_ENABLE_STRICTNESS,0,&p,nullptr));
    checked(device->CreateVertexShader(v->GetBufferPointer(),v->GetBufferSize(),nullptr,&vertex));
    checked(device->CreatePixelShader(p->GetBufferPointer(),p->GetBufferSize(),nullptr,&pixel));
    ComPtr<ID3D11Buffer> constants;D3D11_BUFFER_DESC cb{};cb.ByteWidth=32;cb.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
    checked(device->CreateBuffer(&cb,nullptr,&constants));
    auto nativeDraw=[&](float z,float r,float g,float b,float alpha,bool depthEnabled){
        const float values[]{r,g,b,alpha,z,0,0,0};context->ClearState();context->UpdateSubresource(constants.Get(),0,nullptr,values,0,0);
        auto* c=constants.Get();context->PSSetConstantBuffers(0,1,&c);context->VSSetShader(vertex.Get(),nullptr,0);context->PSSetShader(pixel.Get(),nullptr,0);
        context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        const D3D11_VIEWPORT viewport{0,0,float(width),float(height),0,1};context->RSSetViewports(1,&viewport);
        D3D11_RASTERIZER_DESC rd{};rd.FillMode=D3D11_FILL_SOLID;rd.CullMode=D3D11_CULL_NONE;rd.DepthClipEnable=TRUE;rd.MultisampleEnable=TRUE;
        ComPtr<ID3D11RasterizerState> raster;checked(device->CreateRasterizerState(&rd,&raster));context->RSSetState(raster.Get());
        D3D11_DEPTH_STENCIL_DESC zd{};zd.DepthEnable=depthEnabled;zd.DepthFunc=D3D11_COMPARISON_LESS_EQUAL;zd.DepthWriteMask=D3D11_DEPTH_WRITE_MASK_ZERO;
        ComPtr<ID3D11DepthStencilState> zs;checked(device->CreateDepthStencilState(&zd,&zs));context->OMSetDepthStencilState(zs.Get(),0);
        D3D11_BLEND_DESC bd{};auto& blend=bd.RenderTarget[0];blend.BlendEnable=TRUE;blend.SrcBlend=D3D11_BLEND_SRC_ALPHA;
        blend.DestBlend=D3D11_BLEND_INV_SRC_ALPHA;blend.BlendOp=D3D11_BLEND_OP_ADD;blend.SrcBlendAlpha=D3D11_BLEND_ONE;
        blend.DestBlendAlpha=D3D11_BLEND_ZERO;blend.BlendOpAlpha=D3D11_BLEND_OP_ADD;blend.RenderTargetWriteMask=D3D11_COLOR_WRITE_ENABLE_ALL;
        ComPtr<ID3D11BlendState> bs;checked(device->CreateBlendState(&bd,&bs));context->OMSetBlendState(bs.Get(),nullptr,0xffffffff);
        auto* rt=target.Get();context->OMSetRenderTargets(1,&rt,zview.Get());context->Draw(3,0);
    };
    // Synthetic native effects/text drawn normally AFTER insertion, never replayed.
    nativeDraw(1,0,1,0,.5f,true);write(L"-far.bgra");
    compose();nativeDraw(0,0,0,1,.5f,true);write(L"-near.bgra");
    compose();nativeDraw(1,1,1,0,1,false);write(L"-text.bgra");
#if defined(SFC_BLOOM_CANDIDATE_PROBE)
    sfc_glow_candidate::AdditiveDraw glow(device);
    auto add=[&](){glow.draw(context,target.Get(),views[0].Get(),views[2].Get(),width,height,packet.viewport_x,packet.viewport_y,packet.width,packet.height);};
    compose();add();write(L"-candidate-once.bgra");
    add();write(L"-candidate-twice.bgra");
    // A completely nearer native opaque scene already exists before insertion.
    // The original surface draw correctly rejects all ship pixels via depth.
    context->ClearState();const float green[]{0,.25f,0,1};context->ClearRenderTargetView(target.Get(),green);
    context->ClearDepthStencilView(zview.Get(),D3D11_CLEAR_DEPTH,0,0);
    if(!compositor.draw(target.Get(),zview.Get(),inputs,key,ship_replacement::ImageLayout::NativeTarget))throw std::runtime_error("Occluded candidate surface rejected at API boundary");
    write(L"-candidate-occluder-before.bgra");add();write(L"-candidate-occluder-after.bgra");
#endif
    context->ClearState();
}
}

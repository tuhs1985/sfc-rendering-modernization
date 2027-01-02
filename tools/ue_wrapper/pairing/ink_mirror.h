#pragma once
// B-ink diagnostic only. Duplicate a narrow, depth-free indexed draw on our
// own targets. The game always executes its original command unchanged.
#include "pause_observer.h"
#include <d3d11_1.h>
#include "ink_vs.inc"
#include "ink_compare.inc"
#include "ink_sum.inc"
#include "ink_finish.inc"

namespace sfc_ink {
using namespace sfc_pause;
using Microsoft::WRL::ComPtr;
constexpr u32 Signature=0x53110b;
constexpr auto Format=DXGI_FORMAT_R8G8B8A8_UNORM;
constexpr auto Totals=DXGI_FORMAT_R32G32B32A32_UINT;
struct Record {
    u32 ordinal,attempt,draw,flags,errors;
    u32 counts[20];
};
static_assert(sizeof(Record)==100);

struct Surface {
    ComPtr<ID3D11Texture2D> texture;
    ComPtr<ID3D11ShaderResourceView> view;
    ComPtr<ID3D11RenderTargetView> target;
    bool init(ID3D11Device* d,UINT w,UINT h,DXGI_FORMAT fmt,UINT samples=1,UINT quality=0){
        D3D11_TEXTURE2D_DESC desc{};
        desc.Width=w;desc.Height=h;desc.Format=fmt;
        desc.MipLevels=desc.ArraySize=1;desc.SampleDesc={samples,quality};
        desc.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET;
        return SUCCEEDED(d->CreateTexture2D(&desc,nullptr,&texture))&&
            SUCCEEDED(d->CreateShaderResourceView(texture.Get(),nullptr,&view))&&
            SUCCEEDED(d->CreateRenderTargetView(texture.Get(),nullptr,&target));
    }
};

template<class T,UINT N> struct Held {
    T* p[N]{};
    ~Held(){for(auto* v:p)if(v)v->Release();}
};

// Between this draw and Present the translator reuses its streams, constants
// and texture slots. Keep only private GPU copies and immutable pipeline state.
// Unsupported inputs or an excessive copy budget invalidate just this sample.
struct Snapshot {
    ID3D11Device* device;
    ID3D11DeviceContext* source;
    UINT64 left=64ull*1024*1024;

    bool buffer(ID3D11Buffer*& original,UINT bind){
        if(!original)return true;
        D3D11_BUFFER_DESC desc{};original->GetDesc(&desc);
        if(desc.ByteWidth>left||!(desc.BindFlags&bind)||desc.MiscFlags)return false;
        left-=desc.ByteWidth;
        desc.Usage=D3D11_USAGE_DEFAULT;desc.CPUAccessFlags=0;desc.BindFlags=bind;
        ComPtr<ID3D11Buffer> copy;
        if(FAILED(device->CreateBuffer(&desc,nullptr,&copy)))return false;
        source->CopyResource(copy.Get(),original);
        original->Release();original=copy.Detach();
        return true;
    }

    bool reserve(UINT w,UINT h,UINT depth,UINT slices,UINT levels){
        for(UINT level=0;level<levels;++level){
            const UINT64 limit=UINT64(w)*h*depth*slices*16;
            if(limit>left)return false;
            left-=limit;
            w=w>1?w/2:1;h=h>1?h/2:1;depth=depth>1?depth/2:1;
        }
        return true;
    }

    bool image(ID3D11ShaderResourceView*& original){
        if(!original)return true;
        D3D11_SHADER_RESOURCE_VIEW_DESC view{};original->GetDesc(&view);
        ComPtr<ID3D11Resource> read;original->GetResource(&read);
        // The translator binds its 2D sheet via an array view, plus cube
        // and volume placeholders. Preserve even the secondary bindings.
        ComPtr<ID3D11Resource> snapshot;
        if(view.ViewDimension==D3D11_SRV_DIMENSION_TEXTURE3D){
            ComPtr<ID3D11Texture3D> texture,copy;
            if(FAILED(read.As(&texture)))return false;
            D3D11_TEXTURE3D_DESC desc{};texture->GetDesc(&desc);
            if((desc.MiscFlags&~UINT(D3D11_RESOURCE_MISC_GENERATE_MIPS))||
               !reserve(desc.Width,desc.Height,desc.Depth,1,desc.MipLevels))return false;
            desc.Usage=D3D11_USAGE_DEFAULT;desc.BindFlags=D3D11_BIND_SHADER_RESOURCE;
            desc.CPUAccessFlags=desc.MiscFlags=0;
            if(FAILED(device->CreateTexture3D(&desc,nullptr,&copy)))return false;
            snapshot=copy;
        }else{
            ComPtr<ID3D11Texture2D> texture,copy;
            if((view.ViewDimension!=D3D11_SRV_DIMENSION_TEXTURE2D&&
                view.ViewDimension!=D3D11_SRV_DIMENSION_TEXTURE2DARRAY&&
                view.ViewDimension!=D3D11_SRV_DIMENSION_TEXTURECUBE)||FAILED(read.As(&texture)))return false;
            D3D11_TEXTURE2D_DESC desc{};texture->GetDesc(&desc);
            if(!desc.ArraySize||desc.SampleDesc.Count!=1||
               (desc.MiscFlags&~UINT(D3D11_RESOURCE_MISC_GENERATE_MIPS|D3D11_RESOURCE_MISC_TEXTURECUBE))||
               !reserve(desc.Width,desc.Height,1,desc.ArraySize,desc.MipLevels))return false;
            desc.Usage=D3D11_USAGE_DEFAULT;desc.BindFlags=D3D11_BIND_SHADER_RESOURCE;
            desc.CPUAccessFlags=0;desc.MiscFlags&=D3D11_RESOURCE_MISC_TEXTURECUBE;
            if(FAILED(device->CreateTexture2D(&desc,nullptr,&copy)))return false;
            snapshot=copy;
        }
        ComPtr<ID3D11ShaderResourceView> srv;
        if(FAILED(device->CreateShaderResourceView(snapshot.Get(),&view,&srv)))return false;
        source->CopyResource(snapshot.Get(),read.Get());
        original->Release();original=srv.Detach();
        return true;
    }
};

inline bool record(ID3D11DeviceContext* c,ID3D11DeviceContext* w,UINT start,INT bias,
                   ID3D11CommandList** out,ID3D11RenderTargetView* dst){
    ComPtr<ID3D11Predicate> pred;BOOL expected{};
    c->GetPredication(&pred,&expected);
    ComPtr<ID3D11GeometryShader> gs;
    c->GSGetShader(&gs,nullptr,nullptr);
    Held<ID3D11Buffer,D3D11_SO_BUFFER_SLOT_COUNT> streams;
    c->SOGetTargets(D3D11_SO_BUFFER_SLOT_COUNT,streams.p);
    for(auto* s:streams.p)if(s)return false;
    if(pred||gs)return false;
    ComPtr<ID3D11VertexShader> vs;
    ComPtr<ID3D11PixelShader> ps;
    c->VSGetShader(&vs,nullptr,nullptr);c->PSGetShader(&ps,nullptr,nullptr);
    ComPtr<ID3D11InputLayout> layout;
    c->IAGetInputLayout(&layout);
    ComPtr<ID3D11Buffer> indices;
    DXGI_FORMAT fmt{};UINT offset{};
    c->IAGetIndexBuffer(&indices,&fmt,&offset);
    D3D11_PRIMITIVE_TOPOLOGY prim{};
    c->IAGetPrimitiveTopology(&prim);
    if(!vs||!ps||!indices||prim!=D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST||
       (fmt!=DXGI_FORMAT_R16_UINT&&fmt!=DXGI_FORMAT_R32_UINT))return false;
    D3D11_BUFFER_DESC ib{};indices->GetDesc(&ib);
    if(UINT64(offset)+(UINT64(start)+6)*(fmt==DXGI_FORMAT_R16_UINT?2u:4u)>ib.ByteWidth)return false;
    ComPtr<ID3D11DepthStencilState> depth;
    UINT ref{};
    c->OMGetDepthStencilState(&depth,&ref);
    D3D11_DEPTH_STENCIL_DESC z{};
    if(!depth)return false;
    depth->GetDesc(&z);
    if(z.DepthEnable||z.StencilEnable)return false;
    ComPtr<ID3D11BlendState> blend;
    float factors[4]{};UINT mask{};
    c->OMGetBlendState(&blend,factors,&mask);
    if(!blend)return false;
    D3D11_BLEND_DESC equation{};blend->GetDesc(&equation);
    const auto& rgba=equation.RenderTarget[0];
    if(!rgba.BlendEnable||rgba.SrcBlend!=D3D11_BLEND_ONE||rgba.DestBlend!=D3D11_BLEND_ONE||
       rgba.BlendOp!=D3D11_BLEND_OP_ADD||equation.AlphaToCoverageEnable||
       (rgba.RenderTargetWriteMask&7u)!=7u)return false;
    ComPtr<ID3D11RasterizerState> raster;
    c->RSGetState(&raster);
    D3D11_VIEWPORT vp{};D3D11_RECT clip{};
    UINT views=1,rects=1;
    c->RSGetViewports(&views,&vp);c->RSGetScissorRects(&rects,&clip);
    if(views!=1||rects>1)return false;
    // Feature level 10.1 uses VS/PS only after
    // excluding a geometry shader. It has no output-merger UAVs.
    Held<ID3D11Buffer,32> vb;
    UINT strides[32]{},offsets[32]{};
    c->IAGetVertexBuffers(0,32,vb.p,strides,offsets);
    ComPtr<ID3D11Device> device;c->GetDevice(&device);
    Snapshot frozen{device.Get(),c};
    if(!frozen.buffer(*indices.GetAddressOf(),D3D11_BIND_INDEX_BUFFER))return false;
    for(auto& v:vb.p)if(!frozen.buffer(v,D3D11_BIND_VERTEX_BUFFER))return false;
    w->ClearState();
    w->IASetVertexBuffers(0,32,vb.p,strides,offsets);
    w->IASetIndexBuffer(indices.Get(),fmt,offset);
    w->IASetInputLayout(layout.Get());
    w->IASetPrimitiveTopology(prim);
    w->VSSetShader(vs.Get(),nullptr,0);w->PSSetShader(ps.Get(),nullptr,0);
    constexpr UINT S=D3D11_COMMONSHADER_SAMPLER_SLOT_COUNT;
    constexpr UINT R=D3D11_COMMONSHADER_INPUT_RESOURCE_SLOT_COUNT;
    constexpr UINT B=D3D11_COMMONSHADER_CONSTANT_BUFFER_API_SLOT_COUNT;
    ComPtr<ID3D11DeviceContext1> old1,new1;
    c->QueryInterface(IID_PPV_ARGS(&old1));w->QueryInterface(IID_PPV_ARGS(&new1));
    if(bool(old1)!=bool(new1))return false;
    for(UINT i=0;i<2;++i){
        Held<ID3D11SamplerState,S> samplers;
        Held<ID3D11ShaderResourceView,R> reads;
        Held<ID3D11Buffer,B> constants;
        UINT first[B]{},size[B]{};
        if(!i){
            c->VSGetSamplers(0,S,samplers.p);w->VSSetSamplers(0,S,samplers.p);
            c->VSGetShaderResources(0,R,reads.p);
            for(auto& image:reads.p)if(!frozen.image(image))return false;
            w->VSSetShaderResources(0,R,reads.p);
            if(old1){
                old1->VSGetConstantBuffers1(0,B,constants.p,first,size);
                for(auto& b:constants.p)if(!frozen.buffer(b,D3D11_BIND_CONSTANT_BUFFER))return false;
                new1->VSSetConstantBuffers1(0,B,constants.p,first,size);
            }else{
                c->VSGetConstantBuffers(0,B,constants.p);
                for(auto& b:constants.p)if(!frozen.buffer(b,D3D11_BIND_CONSTANT_BUFFER))return false;
                w->VSSetConstantBuffers(0,B,constants.p);
            }
        }else{
            c->PSGetSamplers(0,S,samplers.p);w->PSSetSamplers(0,S,samplers.p);
            c->PSGetShaderResources(0,R,reads.p);
            for(auto& image:reads.p)if(!frozen.image(image))return false;
            w->PSSetShaderResources(0,R,reads.p);
            if(old1){
                old1->PSGetConstantBuffers1(0,B,constants.p,first,size);
                for(auto& b:constants.p)if(!frozen.buffer(b,D3D11_BIND_CONSTANT_BUFFER))return false;
                new1->PSSetConstantBuffers1(0,B,constants.p,first,size);
            }else{
                c->PSGetConstantBuffers(0,B,constants.p);
                for(auto& b:constants.p)if(!frozen.buffer(b,D3D11_BIND_CONSTANT_BUFFER))return false;
                w->PSSetConstantBuffers(0,B,constants.p);
            }
        }
    }
    w->RSSetState(raster.Get());
    w->RSSetViewports(1,&vp);if(rects)w->RSSetScissorRects(1,&clip);
    w->OMSetBlendState(blend.Get(),factors,mask);
    w->OMSetDepthStencilState(depth.Get(),ref);
    w->OMSetRenderTargets(1,&dst,nullptr);
    w->DrawIndexed(6,start,bias);
    return SUCCEEDED(w->FinishCommandList(FALSE,out));
}
struct Mirror {
    Surface side,native,prefix,pre,after,black,tiles,partial,output;
    ComPtr<ID3D11CommandList> reduce,replay;
    Record* pending{};
    bool captured{};
    struct Slot {ComPtr<ID3D11Texture2D> read;Record* row{};} ring[SlotCount];
    u32 next{},quality{};
    uintptr_t current{},immediate{};
    bool disabled{};

    bool init(ID3D11Device* d,UINT q){
        if(d->GetFeatureLevel()!=D3D_FEATURE_LEVEL_10_1)return false;
        quality=q;
        if(!side.init(d,1920,1080,Format,8,q)||!native.init(d,1920,1080,Format,8,q)||
           !prefix.init(d,1920,1080,Format,8,q)||
           !pre.init(d,1920,1080,Format)||!after.init(d,1920,1080,Format)||
           !black.init(d,1920,1080,Format)||!tiles.init(d,240,135,Totals)||
           !partial.init(d,15,9,Totals)||!output.init(d,5,1,Totals))return false;
        D3D11_TEXTURE2D_DESC copy{};
        output.texture->GetDesc(&copy);
        copy.BindFlags=0;copy.Usage=D3D11_USAGE_STAGING;copy.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        for(auto& slot:ring)if(FAILED(d->CreateTexture2D(&copy,nullptr,&slot.read)))return false;
        ComPtr<ID3D11DeviceContext> work;
        ComPtr<ID3D11VertexShader> vs;
        if(FAILED(d->CreateDeferredContext(0,&work))||
           FAILED(d->CreateVertexShader(INK_VS,sizeof(INK_VS),nullptr,&vs)))return false;
        work->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        work->VSSetShader(vs.Get(),nullptr,0);
        ID3D11ShaderResourceView* inputs[]{side.view.Get(),native.view.Get(),pre.view.Get(),
                                           after.view.Get(),black.view.Get()};
        work->PSSetShaderResources(0,5,inputs);
        auto pass=[&](Surface& dst,Surface* src,float x,float y,const void* code,SIZE_T bytes){
            ComPtr<ID3D11PixelShader> ps;
            if(FAILED(d->CreatePixelShader(code,bytes,nullptr,&ps)))return false;
            D3D11_VIEWPORT vp{0,0,x,y,0,1};
            work->RSSetViewports(1,&vp);
            work->OMSetRenderTargets(1,dst.target.GetAddressOf(),nullptr);
            if(src)work->PSSetShaderResources(5,1,src->view.GetAddressOf());
            work->PSSetShader(ps.Get(),nullptr,0);
            work->Draw(3,0);
            return true;
        };
        return pass(tiles,nullptr,240,135,INK_COMPARE,sizeof(INK_COMPARE))&&
               pass(partial,&tiles,15,9,INK_SUM,sizeof(INK_SUM))&&
               pass(output,&partial,5,1,INK_FINISH,sizeof(INK_FINISH))&&
               SUCCEEDED(work->FinishCommandList(FALSE,&reduce));
    }

    void begin(Record& r,ID3D11DeviceContext* c,UINT start,INT bias){
        if(!c||pending||disabled||c->GetType()!=D3D11_DEVICE_CONTEXT_IMMEDIATE){r.errors=1;return;}
        Held<ID3D11RenderTargetView,8> rt;
        c->OMGetRenderTargets(8,rt.p,nullptr);
        for(UINT i=1;i<8;++i)if(rt.p[i]){r.errors=2;return;}
        if(!rt.p[0]){r.errors=3;return;}
        D3D11_RENDER_TARGET_VIEW_DESC view{};
        rt.p[0]->GetDesc(&view);
        ComPtr<ID3D11Resource> res;rt.p[0]->GetResource(&res);
        ComPtr<ID3D11Texture2D> tex;
        if(!res||FAILED(res.As(&tex))||view.Format!=Format||
           view.ViewDimension!=D3D11_RTV_DIMENSION_TEXTURE2DMS){r.errors=4;return;}
        D3D11_TEXTURE2D_DESC d{};tex->GetDesc(&d);
        if(d.Width!=1920||d.Height!=1080||d.SampleDesc.Count!=8||
           d.MipLevels!=1||d.ArraySize!=1||d.Format!=DXGI_FORMAT_R8G8B8A8_TYPELESS){r.errors=5;return;}
        ComPtr<ID3D11Device> device;c->GetDevice(&device);
        if(!reduce&&!init(device.Get(),d.SampleDesc.Quality)){disabled=true;r.errors=6;return;}
        if(quality!=d.SampleDesc.Quality){r.errors=7;return;}
        if(ring[next].row){r.errors=8;return;}
        // A new deferred context ensures rejection cannot retain even a partial
        // capture of native bindings. Only our own RTV is ever bound on it.
        ComPtr<ID3D11DeviceContext> work;
        ComPtr<ID3D11CommandList> list;
        if(FAILED(device->CreateDeferredContext(0,&work))||
           !record(c,work.Get(),start,bias,&list,side.target.Get())){r.errors=9;return;}
        c->CopyResource(prefix.texture.Get(),res.Get());
        pending=&r;captured=false;replay.Swap(list);
        current=uintptr_t(res.Get());immediate=uintptr_t(c);
        r.flags=1;
    }

    // Snapshot every sample of the unmodified application target just before
    // its own resolve. The draw must be last and both sources must match.
    void original(Record& r,ID3D11DeviceContext* c,ID3D11Resource* src){
        if(r.errors||r.flags!=1)return;
        if(!c||!src||uintptr_t(c)!=immediate||uintptr_t(src)!=current){r.errors=10;return;}
        c->CopyResource(native.texture.Get(),src);
    }

    void resolvedScene(Record& r,ID3D11DeviceContext* c,ID3D11Resource* resolved){
        if(r.errors||r.flags!=1)return;
        if(!c||uintptr_t(c)!=immediate||!resolved){r.errors=11;return;}
        ComPtr<ID3D11Texture2D> tex;
        if(FAILED(resolved->QueryInterface(IID_PPV_ARGS(&tex)))){r.errors=12;return;}
        D3D11_TEXTURE2D_DESC desc{};tex->GetDesc(&desc);
        if(desc.Width!=1920||desc.Height!=1080||desc.SampleDesc.Count!=1||
           desc.ArraySize!=1||desc.MipLevels!=1||(desc.Format!=Format&&
           desc.Format!=DXGI_FORMAT_R8G8B8A8_TYPELESS)){r.errors=13;return;}
        c->CopyResource(after.texture.Get(),resolved);
        captured=true;
    }

    // No added draw on the native scene or inside its per-frame occlusion
    // queries. Consume one snapshot at its own Present boundary or discard.
    void finish(Record* completed,ID3D11DeviceContext* c){
        if(!pending)return;
        auto& r=*pending;
        pending=nullptr;
        ComPtr<ID3D11CommandList> list;list.Swap(replay);
        if(r.errors)return;
        if(!c||uintptr_t(c)!=immediate||!captured||!list||completed!=&r||r.flags!=1){
            r.errors=17;return;
        }
        const float empty[4]{};
        c->ClearRenderTargetView(side.target.Get(),empty);
        c->ExecuteCommandList(list.Get(),TRUE);
        c->ResolveSubresource(black.texture.Get(),0,side.texture.Get(),0,Format);
        c->ResolveSubresource(pre.texture.Get(),0,prefix.texture.Get(),0,Format);
        c->CopyResource(side.texture.Get(),prefix.texture.Get());
        c->ExecuteCommandList(list.Get(),TRUE);
        c->ExecuteCommandList(reduce.Get(),TRUE);
        auto& slot=ring[next];
        c->CopySubresourceRegion(slot.read.Get(),0,0,0,0,output.texture.Get(),0,nullptr);
        slot.row=&r;next=(next+1)%SlotCount;r.flags=3;
    }

    bool poll(ID3D11DeviceContext* c){
        for(auto& slot:ring)if(slot.row){
            if(!c||uintptr_t(c)!=immediate)return false;
            D3D11_MAPPED_SUBRESOURCE map{};
            HRESULT hr=c->Map(slot.read.Get(),0,D3D11_MAP_READ,D3D11_MAP_FLAG_DO_NOT_WAIT,&map);
            if(hr==DXGI_ERROR_WAS_STILL_DRAWING)continue;
            if(FAILED(hr))return false;
            std::memcpy(slot.row->counts,map.pData,sizeof(Record::counts));
            c->Unmap(slot.read.Get(),0);slot.row->flags=7;slot.row=nullptr;
        }
        return true;
    }
};
}

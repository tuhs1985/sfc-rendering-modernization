#pragma once
// Device3 lab only. Keep the real pair of RGB565 surfaces unmodified. Replay
// explicitly described edits against the side's own old destination.
#include "paired_sample_readback.h"
#include "paired_translated.h"

namespace split_test {
struct Packed {
    ComPtr<ID3D11Texture2D> image;
    ComPtr<ID3D11ShaderResourceView> srv,array;
    ComPtr<ID3D11RenderTargetView> rt;

    void init(ID3D11Device* d,bool colour=false){
        D3D11_TEXTURE2D_DESC t{};
        t.Width=64;t.Height=48;t.ArraySize=t.MipLevels=t.SampleDesc.Count=1;
        t.Format=colour?DXGI_FORMAT_R8G8B8A8_TYPELESS:DXGI_FORMAT_R16_TYPELESS;
        t.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET;
        ok(d->CreateTexture2D(&t,nullptr,&image));
        D3D11_SHADER_RESOURCE_VIEW_DESC s{};
        s.ViewDimension=D3D11_SRV_DIMENSION_TEXTURE2D;s.Texture2D.MipLevels=1;
        s.Format=colour?DXGI_FORMAT_R8G8B8A8_UNORM:DXGI_FORMAT_R16_UINT;
        ok(d->CreateShaderResourceView(image.Get(),&s,&srv));
        s.ViewDimension=D3D11_SRV_DIMENSION_TEXTURE2DARRAY;
        s.Texture2DArray.MipLevels=1;s.Texture2DArray.ArraySize=1;
        ok(d->CreateShaderResourceView(image.Get(),&s,&array));
        D3D11_RENDER_TARGET_VIEW_DESC r{};
        r.ViewDimension=D3D11_RTV_DIMENSION_TEXTURE2D;r.Format=s.Format;
        ok(d->CreateRenderTargetView(image.Get(),&r,&rt));
    }
};

struct Hud {
    Packed resolved,first,second,before;
    ComPtr<ID3D11PixelShader> ps;
    ComPtr<ID3D11Buffer> params;
    ComPtr<ID3D11DeviceContext> work;
    ComPtr<ID3D11Resource> packed[2];
    unsigned fault=0;

    void init(ID3D11Device* d){
        resolved.init(d,true);first.init(d);second.init(d);before.init(d);
        const char shader[]=R"(
        Texture2D<uint> old:register(t0);
        cbuffer Command:register(b0) {
            uint4 box; uint op,word; uint2 origin; uint4 rows[2];
        };
        uint glyph(uint2 p,uint dst,bool shadow) {
            uint2 q=p-origin-(shadow?1u:0u);
            if(q.x>=6||q.y>=7)return dst;
            uint row=rows[q.y/4][q.y%4];
            uint a=(row>>(20-4*q.x))&15;
            if(shadow)a=a/2;
            uint ink=shadow?0x0842:word;
            uint3 shifts=uint3(11,5,0),masks=uint3(31,63,31);
            uint3 src=(ink.xxx>>shifts)&masks;
            uint3 previous=(dst.xxx>>shifts)&masks;
            uint3 c=(src*a+previous*(15-a)+7)/15;
            return (c.x<<11)|(c.y<<5)|c.z;
        }
        uint ps(float4 pos:SV_POSITION):SV_TARGET {
            uint2 p=uint2(pos.xy); uint last=old.Load(int3(p,0));
            if(any(p<box.xy)||any(p>=box.zw))return last;
            if(op==1)return word;
            if(op==2)return last^word;
            if(op==4)last=glyph(p,last,true);
            last=glyph(p,last,false);
            if(op==5)last=glyph(p,last,true);
            return last;
        }
        )";
        ComPtr<ID3DBlob> code;
        ok(D3DCompile(shader,sizeof(shader)-1,nullptr,nullptr,nullptr,"ps","ps_4_1",0,0,&code,nullptr));
        ok(d->CreatePixelShader(code->GetBufferPointer(),code->GetBufferSize(),nullptr,&ps));
        D3D11_BUFFER_DESC c{};
        c.ByteWidth=sizeof(TranslatedCheck::Edit);c.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
        ok(d->CreateBuffer(&c,nullptr,&params));
        ok(d->CreateDeferredContext(0,&work));
    }

    bool apply(ID3D11DeviceContext* ctx,ID3D11VertexShader* vs,const TranslatedCheck::Edit& e){
        if(e.op==0)return true;
        if(e.op>=3&&(e.glyphX>=64||e.glyphY>=48))return false;
        if(e.op>5||e.left>=e.right||e.top>=e.bottom||e.right>64||e.bottom>48||e.word>65535)return false;
        work->CopyResource(before.image.Get(),first.image.Get());
        work->UpdateSubresource(params.Get(),0,nullptr,&e,0,0);
        D3D11_VIEWPORT vp{0,0,64,48,0,1};
        work->OMSetRenderTargets(1,first.rt.GetAddressOf(),nullptr);
        work->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        work->VSSetShader(vs,nullptr,0);
        work->PSSetShader(ps.Get(),nullptr,0);
        work->PSSetShaderResources(0,1,before.srv.GetAddressOf());
        work->PSSetConstantBuffers(0,1,params.GetAddressOf());
        work->RSSetViewports(1,&vp);
        work->Draw(3,0);
        ComPtr<ID3D11CommandList> list;
        ok(work->FinishCommandList(FALSE,&list));
        ctx->ExecuteCommandList(list.Get(),TRUE);
        return true;
    }

    // Draw immediately with the translator's bound shaders, resources and
    // blend state. Only swap the source(s) and target(s) which differ.
    bool quad(ID3D11DeviceContext* ctx,Frame& side,UINT start,bool pack){
        ComPtr<ID3D11ShaderResourceView> inputs[2];
        ComPtr<ID3D11RenderTargetView> targets[2];
        ID3D11RenderTargetView* out[]={pack?first.rt.Get():side.rt.Get(),second.rt.Get()};
        ID3D11ShaderResourceView* in[]={pack?resolved.srv.Get():first.srv.Get(),second.srv.Get()};
        ID3D11RenderTargetView* previousOut[2]{};
        ID3D11ShaderResourceView* previousIn[2]{};
        const UINT countIn=pack?1:2,countOut=pack?2:1;
        ctx->OMGetRenderTargets(countOut,previousOut,nullptr);
        for(UINT i=0;i<countOut;i++)targets[i].Attach(previousOut[i]);
        ctx->PSGetShaderResources(0,countIn,previousIn);
        for(UINT i=0;i<countIn;i++)inputs[i].Attach(previousIn[i]);
        fault=100;
        if(!targets[0]||(pack&&!targets[1]))return false;
        for(UINT i=0;i<countIn;i++){
            fault=200+i;
            if(!inputs[i])return false;
            D3D11_SHADER_RESOURCE_VIEW_DESC v{};
            inputs[i]->GetDesc(&v);
            fault=1000*unsigned(v.ViewDimension)+unsigned(v.Format);
            if(v.Format!=(pack?DXGI_FORMAT_R8G8B8A8_UNORM:DXGI_FORMAT_R16_UINT))return false;
            if(v.ViewDimension==D3D11_SRV_DIMENSION_TEXTURE2DARRAY){
                if(v.Texture2DArray.FirstArraySlice||v.Texture2DArray.ArraySize!=1)return false;
                in[i]=(pack?resolved:i?second:first).array.Get();
            }else if(v.ViewDimension!=D3D11_SRV_DIMENSION_TEXTURE2D)return false;
            if(!pack){
                ComPtr<ID3D11Resource> src;
                inputs[i]->GetResource(&src);
                if(src!=packed[i]){fault=300+i;return false;}
            }
        }
        if(pack){
            for(UINT i=0;i<2;i++)targets[i]->GetResource(packed[i].ReleaseAndGetAddressOf());
            ctx->ResolveSubresource(resolved.image.Get(),0,side.colour.Get(),0,DXGI_FORMAT_R8G8B8A8_UNORM);
        }
        ctx->OMSetRenderTargets(countOut,out,nullptr);
        ctx->PSSetShaderResources(0,countIn,in);
        ctx->Draw(4,start);
        ctx->PSSetShaderResources(0,countIn,previousIn);
        ctx->OMSetRenderTargets(countOut,previousOut,nullptr);
        ID3D11RenderTargetView* checkOut[2]{};
        ID3D11ShaderResourceView* checkIn[2]{};
        ctx->OMGetRenderTargets(countOut,checkOut,nullptr);
        ctx->PSGetShaderResources(0,countIn,checkIn);
        bool same=true;
        for(UINT i=0;i<countOut;i++){
            same&=checkOut[i]==previousOut[i];
            if(checkOut[i])checkOut[i]->Release();
        }
        for(UINT i=0;i<countIn;i++){
            same&=checkIn[i]==previousIn[i];
            if(checkIn[i])checkIn[i]->Release();
        }
        fault=same?0:400;
        return same;
    }
};
}

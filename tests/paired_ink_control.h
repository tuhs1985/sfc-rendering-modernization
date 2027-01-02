#pragma once
// Real indexed, depth-free, ONE+ONE controls on four viewport centres.
// The original 1080p frame is also verified by a full CPU readback.
namespace pause_control {
constexpr char code[]=R"(
    cbuffer Case : register(b0){uint kind,x0,y0,operation;};
    float4 vertex(uint i:SV_VertexID):SV_POSITION {
        return float4((i&2)?1:-1,(i&1)?1:-1,0,1);
    }
    bool bar(uint2 p) {
        if(p.y<y0 || p.y>=y0+48 || p.x<x0 || p.x>=x0+128)return false;
        uint x=p.x-x0;
        return x==6||x==15||x==26||x==37||x==48||x==60||x==71||x==81||x==92||x==103||x==114||x==124;
    }
    float4 base(float4 pos:SV_POSITION):SV_TARGET {
        uint2 p=(uint2)pos.xy;
        return float4(0,((p.x==0&&p.y==0)||(kind==2&&bar(p)))?1:0,0,1);
    }
    Texture2D<float4> input:register(t0);
    float4 stamp(float4 pos:SV_POSITION):SV_TARGET {
        float4 v=input.Load(int3(0,0,0));
        return (operation && kind!=4 && bar((uint2)pos.xy))?v:0;
    }
    void pack(float4 pos:SV_POSITION,out uint a:SV_TARGET0,out uint b:SV_TARGET1){
        a=input.Load(int3(pos.xy,0)).g>.5?0x7e0:0;b=a;
    }
    Texture2D<uint> left:register(t0);
    Texture2D<uint> right:register(t1);
    float4 final(float4 pos:SV_POSITION):SV_TARGET {
        int3 p=int3(pos.xy,0);uint word=left.Load(p);
        return float4(word==0xf800?1:0,word==0x7e0?1:0,right.Load(p)!=word?1:0,1);
    }
)";
struct Frames {
    static constexpr UINT length=7*32;
    static constexpr UINT marks[]={6,15,26,37,48,60,71,81,92,103,114,124};
    UINT checked=0,queries=0;
    ComPtr<ID3D11Texture2D> texture;
    ComPtr<ID3D11Buffer> cb,indices;
    ComPtr<ID3D11Query> visibility,clock;
    ComPtr<ID3D11BlendState> add;
    ComPtr<ID3D11DepthStencilState> disabled;
    ComPtr<ID3D11ShaderResourceView> stamp;
    ComPtr<ID3D11PixelShader> shader;
    explicit Frames(ID3D11Device* d){
        D3D11_QUERY_DESC query{D3D11_QUERY_OCCLUSION,0};
        check(d->CreateQuery(&query,&visibility));
        query.Query=D3D11_QUERY_TIMESTAMP;
        check(d->CreateQuery(&query,&clock));
        D3D11_BUFFER_DESC b{};b.BindFlags=D3D11_BIND_CONSTANT_BUFFER;b.ByteWidth=16;
        check(d->CreateBuffer(&b,nullptr,&cb));
        WORD verts[]{0,0,0,0,1,2,2,1,3};
        b.BindFlags=D3D11_BIND_INDEX_BUFFER;b.ByteWidth=sizeof(verts);
        D3D11_SUBRESOURCE_DATA init{verts,0,0};
        check(d->CreateBuffer(&b,&init,&indices));
        D3D11_BLEND_DESC blend{};
        blend.RenderTarget[0]={TRUE,D3D11_BLEND_ONE,D3D11_BLEND_ONE,D3D11_BLEND_OP_ADD,
                                   D3D11_BLEND_ONE,D3D11_BLEND_ONE,D3D11_BLEND_OP_ADD,15};
        check(d->CreateBlendState(&blend,&add));
        D3D11_DEPTH_STENCIL_DESC z{};z.DepthWriteMask=D3D11_DEPTH_WRITE_MASK_ALL;
        z.DepthFunc=D3D11_COMPARISON_ALWAYS;
        check(d->CreateDepthStencilState(&z,&disabled));
        D3D11_TEXTURE2D_DESC image{};
        image.Width=image.Height=256;image.ArraySize=image.SampleDesc.Count=image.MipLevels=1;
        image.Format=DXGI_FORMAT_R8G8B8A8_UNORM;image.BindFlags=D3D11_BIND_SHADER_RESOURCE;

        static UINT pixels[256*256]={0x0000ff00};
        init={pixels,1024,0};
        check(d->CreateTexture2D(&image,&init,&texture));
        check(d->CreateShaderResourceView(texture.Get(),nullptr,&stamp));
        ComPtr<ID3DBlob> bcode;
        check(D3DCompile(code,sizeof(code)-1,nullptr,nullptr,nullptr,"stamp","ps_4_1",0,0,&bcode,nullptr));
        check(d->CreatePixelShader(bcode->GetBufferPointer(),bcode->GetBufferSize(),nullptr,&shader));
    }
    static UINT kind(UINT i){return i/28;}
    static UINT x(UINT i){return ((i/7)%2?996u:896u)-((i/14)%2)*20u;}
    static UINT y(UINT i){return 516u-((i/14)%2)*20u;}
    static bool wrong(UINT i){return kind(i)==5;}
    void setBar(ID3D11DeviceContext* c,bool on){
        const UINT color=on?0x0000ff00:0;
        const D3D11_BOX first{0,0,0,1,1,1};
        c->UpdateSubresource(texture.Get(),0,&first,&color,sizeof(color),0);
    }
    void begin(ID3D11DeviceContext* c,UINT i,UINT active=0){
        if(kind(i)==7&&!active)setBar(c,true);
        UINT args[]{kind(i),x(i),y(i),active};
        c->UpdateSubresource(cb.Get(),0,nullptr,args,0,0);
        c->PSSetConstantBuffers(0,1,cb.GetAddressOf());
    }
    void foreground(ID3D11DeviceContext* c,ID3D11RenderTargetView* target,UINT i){
        c->OMSetDepthStencilState(disabled.Get(),0);
        c->OMSetBlendState(add.Get(),nullptr,~0u);
        c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        c->IASetIndexBuffer(indices.Get(),DXGI_FORMAT_R16_UINT,0);
        c->PSSetShaderResources(0,1,stamp.GetAddressOf());
        c->PSSetShader(shader.Get(),nullptr,0);
        c->DrawIndexed(6,3,0); // earlier, indistinguishable draw description
        if(kind(i)){
            begin(c,i,1);
            if(kind(i)==7){
                // An end-only timestamp must not close an unrelated query.
                c->Begin(visibility.Get());
                c->End(clock.Get());
            }
            c->DrawIndexed(6,3,0);

        }else c->DrawIndexed(3,0,0);
        if(kind(i)==3)c->DrawIndexed(3,0,0); // extra command after candidate
        if(kind(i)==6){
            // Fault control. Intentionally change the original target after
            // the mirror and before resolve. Mismatch must not be accepted.
            float green[]={0,1,0,1};c->ClearRenderTargetView(target,green);
        }
        c->OMSetDepthStencilState(nullptr,0);
        c->OMSetBlendState(nullptr,nullptr,~0u);
        c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLESTRIP);
    }
    void edit(const D3D11_MAPPED_SUBRESOURCE& v,UINT){*static_cast<WORD*>(v.pData)=0xf800;}
    void capture(ID3D11DeviceContext* c,ID3D11Texture2D* back,ID3D11Texture2D* audit,UINT i){
        if(kind(i)==7){
            c->End(visibility.Get());
            // Reuse mutable bindings before Present, after the application's draw.
            setBar(c,false);
            const UINT blank[4]{};
            c->UpdateSubresource(cb.Get(),0,nullptr,blank,0,0);
        }
        if(i%7==0)c->CopySubresourceRegion(audit,0,0,0,0,back,0,nullptr);
    }
    void verify(ID3D11DeviceContext* c,ID3D11Texture2D* audit,UINT i){
        if(i%7)return;
        D3D11_MAPPED_SUBRESOURCE v{};
        check(c->Map(audit,0,D3D11_MAP_READ,0,&v));
        UINT errors=0;
        for(UINT dy=0;dy<1080;++dy){
            auto row=reinterpret_cast<const UINT*>(static_cast<const BYTE*>(v.pData)+v.RowPitch*dy);
            for(UINT dx=0;dx<1920;++dx){
                UINT expect=kind(i)==6?0xff00ff00u:0xff000000u;
                if(dy>=y(i)&&dy<y(i)+48&&kind(i)!=0&&kind(i)!=4)
                    for(UINT mark:marks)if(dx==x(i)+mark)expect=0xff00ff00u;
                if(dx==0&&dy==0)expect=0xffff00ffu;
                errors+=row[dx]!=expect;
            }
        }
        c->Unmap(audit,0);
        if(kind(i)==7){
            UINT64 samples=0;
            if(c->GetData(visibility.Get(),&samples,sizeof(samples),0)!=S_OK ||
               samples!=UINT64(1920)*1080*(8+1+8)){
                std::fprintf(stderr,"Query samples: %llu, expected 35251200\n",samples);
                throw std::runtime_error("Visibility query changed");
            }
            ++queries;
        }
        if(errors)throw std::runtime_error("Native image changed");
        ++checked;
    }
    void verify(){
        if(checked!=32||queries!=4)throw std::runtime_error("Incomplete mirror fixture");
        std::puts("SFC_INK_CONTROL_PASS frames=32 pixels=66355200 queries=4");
    }
};
}

#pragma once
// Independent 1080p controls. These are plain bars, with no game assets.
namespace pause_control {
constexpr char code[]=R"(
    cbuffer Case : register(b0){uint stage,origin;uint2 pad;};
    float4 vertex(uint i:SV_VertexID):SV_POSITION {
        return float4((i&2)?1:-1,(i&1)?1:-1,0,1);
    }
    bool bar(uint2 p) {
        if(p.y<516 || p.y>=564 || p.x<origin || p.x>=origin+128)return false;
        uint x=p.x-origin;
        return (x<20 ? (x==6||x==15) : x<32 ? x==26 : x<44 ? x==37 :
                x<54 ? x==48 : x<66 ? x==60 : x<77 ? x==71 : x<87 ? x==81 :
                x<98 ? x==92 : x<109 ? x==103 : x==114||x==124);
    }
    float4 base(float4 pos:SV_POSITION):SV_TARGET {
        uint2 p=(uint2)pos.xy;
        return float4(0,((p.x==0&&p.y==0)||((stage==1||stage==4)&&bar(p)))?1:0,0,1);
    }
    Texture2D<float4> input:register(t0);
    void pack(float4 pos:SV_POSITION,out uint a:SV_TARGET0,out uint b:SV_TARGET1){
        a=input.Load(int3(pos.xy,0)).g>.5?0x7e0:0;b=a;
    }
    Texture2D<uint> left:register(t0);
    Texture2D<uint> right:register(t1);
    float4 final(float4 pos:SV_POSITION):SV_TARGET {
        int3 p=int3(pos.xy,0);
        uint word=left.Load(p);
        if(stage==3&&bar((uint2)pos.xy))word=0x7e0;
        return float4(word==0xf800?1:0,word==0x7e0?1:0,right.Load(p)!=left.Load(p)?1:0,1);
    }
)";

struct Frames {
    static constexpr UINT length=7*12;
    static constexpr UINT marks[]={6,15,26,37,48,60,71,81,92,103,114,124};
    ComPtr<ID3D11Buffer> values;
    UINT checked=0;
    explicit Frames(ID3D11Device* device){
        D3D11_BUFFER_DESC d{};
        d.ByteWidth=16;
        d.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
        check(device->CreateBuffer(&d,nullptr,&values));
    }
    static UINT kind(UINT i){return i/14;}
    static UINT origin(UINT i){return (i/7)%2 ? 996 : 896;}
    static bool wrong(UINT i){return kind(i)==5;}
    void begin(ID3D11DeviceContext* c,UINT i){
        UINT args[]={kind(i),origin(i),0,0};
        c->UpdateSubresource(values.Get(),0,nullptr,args,0,0);
        c->PSSetConstantBuffers(0,1,values.GetAddressOf());
    }
    void edit(const D3D11_MAPPED_SUBRESOURCE& v,UINT i){
        *static_cast<WORD*>(v.pData)=0xf800;
        if(kind(i)!=2&&kind(i)!=4)return;
        for(UINT y=516;y<564;++y){
            auto row=reinterpret_cast<WORD*>(static_cast<BYTE*>(v.pData)+v.RowPitch*y);
            // Kind four writes the existing value. No change detector should
            // claim this proves a write or that the application did nothing.
            for(UINT x:marks)row[origin(i)+x]=0x7e0;
        }
    }
    void capture(ID3D11DeviceContext* c,ID3D11Texture2D* back,ID3D11Texture2D* audit,UINT i){
        if(i%7==0)c->CopySubresourceRegion(audit,0,0,0,0,back,0,nullptr);
    }
    void verify(ID3D11DeviceContext* c,ID3D11Texture2D* audit,UINT i){
        if(i%7!=0)return;
        D3D11_MAPPED_SUBRESOURCE v{};
        check(c->Map(audit,0,D3D11_MAP_READ,0,&v));
        UINT errors=0;
        const auto k=kind(i);
        for(UINT y=0;y<1080;++y){
            auto row=reinterpret_cast<const UINT*>(static_cast<const BYTE*>(v.pData)+v.RowPitch*y);
            for(UINT x=0;x<1920;++x){
                UINT expected=x==0&&y==0 ? 0xffff00ffu : 0xff000000u;
                if(y>=516&&y<564&&k&&k<5)
                    for(auto a:marks)if(x==origin(i)+a)expected=k==2?0xffffff00u:0xff00ff00u;
                errors+=row[x]!=expected;
            }
        }
        c->Unmap(audit,0);
        if(errors)throw std::runtime_error("Unexpected output pixel");
        ++checked;
    }
    void verify(){
        if(checked!=12)throw std::runtime_error("Missing independent control");
        std::puts("SFC_PAUSE_CONTROL_PASS frames=12 pixels=24883200");
    }
};
}

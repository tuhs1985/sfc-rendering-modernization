#pragma once
// Fixed memory, indexed TL lists only. Every staged byte is consumed inside
// the test. No per-draw map, flush, waiting, writing to game buffers or retry.
#include <cstdint>
#include <cstdio>
#include <cstring>
#include "source_match.h"
namespace order_test {
using U=unsigned;
struct Receipt {sfc_match::Summary summary;U passed;};
static_assert(sizeof(Receipt)==24);
class Async {
    using Buffer=Microsoft::WRL::ComPtr<ID3D11Buffer>;
    static constexpr U Capacity=3*sfc_match::MaxTriangles,Bytes=36*Capacity,Frames=336;
    struct Block {U width,offset,count,available;};
    Block blocks[2048]{};
    Receipt rows[Frames]{};
    Buffer staging,local;
    ID3D11DeviceContext* dx=nullptr;
    U thread=0,frame=0,length=0,groups=0;
    bool active=false,test=false,enabled=false;
    sfc_match::Ledger proof{};
    static U available(ID3D11Buffer* b,UINT64 offset,U stride){
        D3D11_BUFFER_DESC d{};b->GetDesc(&d);
        if(offset>=d.ByteWidth)throw 1;
        return (d.ByteWidth-U(offset))/stride;
    }
    void copy(ID3D11Buffer* b,U offset,U bytes,U destination){
        if(!bytes||destination>Bytes||bytes>Bytes-destination)throw 1;
        const D3D11_BOX box{offset,0,0,offset+bytes,1,1};
        dx->CopySubresourceRegion(local?local.Get():staging.Get(),0,destination,0,0,b,0,&box);
    }
    bool consume(const unsigned char* input){
        for(U i=0;i<groups;++i){
            const auto& g=blocks[i];
            if(!proof.beginRange(g.count))return false;
            const auto* ix=input+g.offset;
            const auto* vertices=ix+g.count*g.width;
            for(U j=0;j<g.count;++j){
                U index=0;
                std::memcpy(&index,ix+j*g.width,g.width);
                if(index>=g.available)return false;
                sfc_match::Corner v;
                std::memcpy(&v,vertices+index*sizeof(v),sizeof(v));
                if(!proof.corner(v))return false;
            }
        }
        return true;
    }
public:
    void init(ID3D11DeviceContext* c,ID3D11Device* d){
        if(!c||!d||dx||staging||c->GetType()!=D3D11_DEVICE_CONTEXT_IMMEDIATE)throw 1;
        D3D11_BUFFER_DESC desc{};
        desc.ByteWidth=Bytes;desc.Usage=D3D11_USAGE_STAGING;desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        if(FAILED(d->CreateBuffer(&desc,nullptr,&staging)))throw 1;
#ifdef SFC_LOCAL_COPY
        desc.Usage=D3D11_USAGE_DEFAULT;desc.CPUAccessFlags=0;
        if(FAILED(d->CreateBuffer(&desc,nullptr,&local)))throw 1;
#endif
        dx=c;thread=GetCurrentThreadId();
    }
    void begin(bool benchmark,bool on){
        if(!dx||active||thread!=GetCurrentThreadId())throw 1;
        enabled=on;test=benchmark;
        if(!enabled)return;
        if(++frame>Frames||!proof.begin(frame))throw 1;
        active=true;groups=length=0;
    }
    BOOL source(U scene,U slot,U offset,const void* v,U count,const WORD* ix,U n){
        if(!active||thread!=GetCurrentThreadId()||scene!=frame)return FALSE;
        if(test){
            if(slot!=proof.result.calls||offset||count!=6||n!=6)return FALSE;
            return proof.accept(slot+1,slot+1,v,count,ix,n);
        }
        if(slot>5||(offset&&offset!=6)||count!=(slot?4u:8u)||(n!=6&&n!=12)||
           n+offset>(slot?6u:12u))return FALSE;
        constexpr U mixed[]={1,1,2,2};
        return proof.accept(proof.result.calls+1,slot+2,v,count,ix,n,slot?nullptr:mixed+offset/3);
    }
    BOOL result(U scene,HRESULT hr){
        if(!active||thread!=GetCurrentThreadId()||scene!=frame)return FALSE;
        return proof.returned(proof.result.calls+1,SUCCEEDED(hr));
    }
    void capture(ID3D11DeviceContext* ctx,U count,U first,INT base){
        if(!enabled)return;
        if(!active||thread!=GetCurrentThreadId()||ctx!=dx||!count||count%3||
           count>Capacity-length||groups>=_countof(blocks)||base<0)throw 1;
        D3D11_PRIMITIVE_TOPOLOGY topology{};
        dx->IAGetPrimitiveTopology(&topology);
        Buffer vb,ib;
        DXGI_FORMAT fmt{};
        U stride=0,vo=0,io=0;
        dx->IAGetVertexBuffers(0,1,&vb,&stride,&vo);
        dx->IAGetIndexBuffer(&ib,&fmt,&io);
        const U width=fmt==DXGI_FORMAT_R16_UINT?2u:fmt==DXGI_FORMAT_R32_UINT?4u:0u;
        if(!ib||!vb||!width||stride!=32||topology!=D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST)throw 1;
        const UINT64 start=io+UINT64(first)*width;
        const UINT64 head=vo+UINT64(base)*stride;
        if(available(ib.Get(),start,width)<count)throw 1;
        // Dense zero-based lists are the only admitted layout. Check actual
        // indices before consuming a byte. Partial tails cannot wrap.
        U vertices=available(vb.Get(),head,stride);
        if(vertices>count)vertices=count;
        const U target=36*length;
        copy(ib.Get(),U(start),width*count,target);
        copy(vb.Get(),U(head),stride*vertices,target+count*width);
        blocks[groups++]={width,target,count,vertices};
        length+=count;
    }
    void resolve(){
        if(!enabled||!local)return;
        if(!active||!groups||!length||thread!=GetCurrentThreadId())throw 1;
        const D3D11_BOX box{0,0,0,length*36,1,1};
        dx->CopySubresourceRegion(staging.Get(),0,0,0,0,local.Get(),0,&box);
    }
    void finish(){
        if(!enabled)return;
        if(!active||!groups||thread!=GetCurrentThreadId())throw 1;
        // The original 565 CPU lock has already happened. Map once without
        // waiting. A busy or missing result is a failed witness, never a stall.
        D3D11_MAPPED_SUBRESOURCE m{};
        const HRESULT hr=dx->Map(staging.Get(),0,D3D11_MAP_READ,D3D11_MAP_FLAG_DO_NOT_WAIT,&m);
        bool ok=false;
        if(hr==S_OK){
            ok=m.pData&&consume(static_cast<const unsigned char*>(m.pData));
            dx->Unmap(staging.Get(),0);
        }
        const bool exact=proof.end();
        rows[frame-1]={proof.result,hr!=S_OK?2u:U(ok&&exact)};
        active=enabled=false;
    }
    void close(){
        if(active||frame!=(test?Frames:90u)||thread!=GetCurrentThreadId())throw 1;
        staging.Reset();local.Reset();dx=nullptr;
        std::FILE* f=nullptr;
        if(fopen_s(&f,"joined.bin","wbx"))throw 1;
        const bool ok=std::fwrite(rows,sizeof(Receipt),frame,f)==frame;
        if(std::fclose(f)||!ok)throw 1;
    }
};
}

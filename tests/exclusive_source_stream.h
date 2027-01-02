#pragma once
// Only the hidden HAL test supplies these typed submissions. The copies
// deliberately synchronize for a byte-level reference. No game attachment.
#include "exclusive_source_order.h"
#include "source_match.h"
namespace order_test {
struct Receipt {sfc_match::Summary summary;U passed;};
static_assert(sizeof(Receipt)==24);
struct Stream {
    sfc_match::Ledger proof{};
    Receipt rows[90]{};
    DWORD thread=0;
    U frame=0,groups=0;
    bool active=false;
    void begin(){
        if(!thread)thread=GetCurrentThreadId();
        if(active||thread!=GetCurrentThreadId()||++frame>90||!proof.begin(frame))throw 1;
        active=true;
    }
    BOOL source(U sequence,U slot,U offset,const void* v,U count,const WORD* ix,U n){
        if(!active||thread!=GetCurrentThreadId()||frame!=sequence||slot>5||
           (offset&&offset!=6)||count!=(slot?4u:8u)||(n!=6&&n!=12)||
           n+offset>(slot?6u:12u))return FALSE;
        // Two independent source ranges can share the first Device3 call.
        constexpr U mixed[]={1,1,2,2};
        return proof.accept(proof.result.calls+1,slot+2,v,count,ix,n,slot?nullptr:mixed+offset/3);
    }
    BOOL result(U sequence,HRESULT hr){
        if(!active||thread!=GetCurrentThreadId()||frame!=sequence)return FALSE;
        return proof.returned(proof.result.calls+1,SUCCEEDED(hr));
    }
    void capture(ID3D11DeviceContext* ctx,U count,U first,INT base){
        if(!active||thread!=GetCurrentThreadId()||++groups>540)throw 1;
        visit(ctx,frame,count,first,base,[&](const Batch& h,const auto& indices,U lo,const auto& vertices){
            sfc_match::Corner copy;
            if(h.stride!=sizeof(copy))throw 1;
            if(!proof.beginRange(count))return;
            for(U i=0;i<count;++i){
                std::memcpy(&copy,vertices.data()+(indices[i]-lo)*h.stride,sizeof(copy));
                if(!proof.corner(copy))break; // Keep the independent hardware witness running.
            }
        });
    }
    void finish(){
        if(!active||thread!=GetCurrentThreadId())throw 1;
        rows[frame-1]={proof.result,U(proof.end())};
        active=false;
    }
    void close(){
        if(active||frame!=90||thread!=GetCurrentThreadId())throw 1;
        std::FILE* f=nullptr;
        if(fopen_s(&f,"joined.bin","wbx"))throw 1;
        const bool ok=std::fwrite(rows,sizeof(rows),1,f)==1;
        if(std::fclose(f)||!ok)throw 1;
    }
};
}

#pragma once
#include "../tools/ue_wrapper/exclusive/native_observation.h"
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
namespace ob=sfc_observe;

static void require(bool ok,const char* err) {
    if (!ok) throw std::runtime_error(err);
}
struct Fake {
    static constexpr DWORD Manager=0x1000, Input=0xa000;
    sfc_passive::Camera words{};
    DWORD depth=0;
    int torn=0;
    void view(float x,float width) {
        for (const auto i:{0,17}) {
            words[i]=words[i+5]=words[i+10]=words[i+15]=0x3f800000;
            words[i+16]=0x100;
        }
        std::memcpy(&words[3],&x,4);
        const float v[]={1920-width,30,width,1020,width/2,510};
        std::memcpy(&words[34],v,sizeof(v));
    }
    bool operator()(DWORD at,void* dst,DWORD n) {
        const DWORD vt=0x007b8d4c;
        if (at==Manager && n==4) std::memcpy(dst,&vt,n);
        else if ((at==Manager+0x7f64 || at==Manager+0x3c54) && n==4) std::memcpy(dst,&at,n);
        else if (at==Manager+0x3c30 && n==4) std::memcpy(dst,&depth,n);
        else if ((at==Manager+0x628 || at==Manager+0x6f4 || at==Input) && n==68) {
            std::memcpy(dst,words.data(),n);
            if (torn && ++torn==3) static_cast<BYTE*>(dst)[1]^=1;
        } else if (at==Manager+0x55c && n==68) std::memcpy(dst,words.data()+17,n);
        else if (at==Manager+0x75c && n==24) std::memcpy(dst,words.data()+34,n);
        else return false;
        return true;
    }
};

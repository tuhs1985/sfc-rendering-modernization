#pragma once
// Full-resolution proof uses the existing 5.1 GPU sample comparison. Only
// small difference counts return to the CPU. No 1080p world images are saved.
namespace split_test {
using U=unsigned;
using Microsoft::WRL::ComPtr;
constexpr U W=1920,H=1080;
inline void ok(HRESULT hr){if(FAILED(hr))throw std::runtime_error("D3D11 hardware check");}
inline void check(HRESULT hr){ok(hr);}
#include "hal_diff.inc"
struct Frame : Pair {
    // Non-owning aliases. The inherited pair owns these textures.
    ComPtr<ID3D11Texture2D>& colour=c;
    ComPtr<ID3D11Texture2D>& depth=z;
    Frame()=default;
    Frame& operator=(Frame&& other)noexcept{
        Pair::operator=(static_cast<Pair&&>(other));return *this;
    }
};
struct Readback : Work {
    trial::Mode mode=trial::Full;
    bool second=false;
    void read(ID3D11DeviceContext* context,const Frame& input,void* result){
        Pair& all=second?full:side;
        Pair& only=second?absent:scratch;
        second=!second;
        auto* counts=static_cast<U*>(result);
        std::memset(counts,0,4*sizeof(U));
        if(mode==trial::Full){
            all.copy(context,input);
            return;
        }
        if(mode==trial::Plain)only.copy(context,input);
        diff(all,input,counts);
        diff(only,input,counts+2);
    }
};
} // namespace split_test

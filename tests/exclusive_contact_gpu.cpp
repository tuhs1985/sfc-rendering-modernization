// Offscreen exercise for the combined OP probe. No copied game is started.
// The test uses the hardware control's Device3 setup but no display or UI.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <ddraw.h>
#include <d3d.h>
#include <wrl/client.h>
#include <algorithm>
#include <array>
#include <bit>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#pragma comment(lib,"dxguid.lib")

using Microsoft::WRL::ComPtr;
int contact_main(int,char**);
namespace contact_fixture {
unsigned halDevice=0;
static IDirect3DDevice3* gpu=nullptr;
static IDirectDrawSurface4* target=nullptr;
static IDirect3DViewport3* viewport=nullptr;
static unsigned submissions=0,lit=0;
using Pixels=std::array<WORD,64*48>;
static Pixels reference{};
static void check(HRESULT hr,const char* op){
    if(FAILED(hr)){
        std::fprintf(stderr,"HAL %s %08lx\n",op,static_cast<unsigned long>(hr));
        throw std::runtime_error(op);
    }
}
static void startImage(){
    D3DRECT rect{0,0,64,48};
    check(viewport->Clear2(1,&rect,D3DCLEAR_TARGET|D3DCLEAR_ZBUFFER,0xff000000u,1,0),"clear");
    check(gpu->BeginScene(),"begin");
}
static Pixels readImage(){
    check(gpu->EndScene(),"end");
    DDSURFACEDESC2 info{};info.dwSize=sizeof(info);
    check(target->Lock(nullptr,&info,DDLOCK_WAIT|DDLOCK_READONLY,nullptr),"read");
    Pixels out{};
    const bool supported=info.dwWidth==64&&info.dwHeight==48&&info.lPitch>=128&&
                         info.ddpfPixelFormat.dwRGBBitCount==16&&info.lpSurface;
    if(supported)for(unsigned row=0;row<48;++row)
        std::memcpy(out.data()+row*64,static_cast<const BYTE*>(info.lpSurface)+row*info.lPitch,128);
    check(target->Unlock(nullptr),"close");
    if(!supported)throw std::runtime_error("Wrong 565 target");
    return out;
}
void baseline(unsigned address,unsigned n,unsigned length){
    static_assert(sizeof(D3DTLVERTEX)==32&&D3DFVF_TLVERTEX==0x1c4);
    auto* data=reinterpret_cast<D3DTLVERTEX*>(address);
    auto* ix=reinterpret_cast<WORD*>(address+6912);
    if(n%4||n>216||length!=6*(n/4))throw std::runtime_error("Unexpected contact mesh");
    for(unsigned i=0;i<n;++i){
        const unsigned fan=i/4;
        auto& v=data[i];
        v={};v.rhw=1;v.sz=.25f;
        v.sx=1.f+float(fan%8)*8.f+((i%4==1||i%4==2)?6.f:0.f);
        v.sy=2.f+float(fan/8)*7.f+((i%4>=2)?5.f:0.f);
        v.color=0xff224488u+0x00040000u*fan;
    }
    startImage();
    check(gpu->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,data,n,ix,length,28),"control");
    reference=readImage();
    startImage();
}
void compareImage(){
    const auto observed=readImage();
    const auto count=std::count_if(observed.begin(),observed.end(),[](WORD v){return v!=0;});
    if(observed!=reference||!count||count==64*48)throw std::runtime_error("Unmatched pixels");
    lit+=static_cast<unsigned>(count);
    ++submissions;
}
static int hardware(int argc,char** argv){
#include "contact_setup.inc"
    if(IsWindowVisible(window))throw std::runtime_error("Visible surface");
    check(dev->SetRenderState(D3DRENDERSTATE_CULLMODE,D3DCULL_NONE),"cull");
    check(dev->SetRenderState(D3DRENDERSTATE_ZENABLE,TRUE),"depth");
    check(dev->SetRenderState(D3DRENDERSTATE_ZFUNC,D3DCMP_LESSEQUAL),"compare");
    gpu=dev.Get();viewport=view.Get();target=image.Get();
    halDevice=reinterpret_cast<unsigned>(gpu);
    const int code=contact_main(argc,argv);
    if(code||submissions!=6||IsWindowVisible(window))throw std::runtime_error("Missing GPU comparison");
    std::printf("CONTACT_GPU %u %u %u\n",submissions,submissions*64*48,lit);
    return 0;
}
}
int main(int argc,char** argv) try {
    if(GetEnvironmentVariableW(L"SFC_CONTACT_FIXTURE_HAL",nullptr,0))
        return contact_fixture::hardware(argc,argv);
    return contact_main(argc,argv);
}catch(const std::exception& exc){
    std::fprintf(stderr,"Contact GPU check failed: %s\n",exc.what());
    return 7;
}

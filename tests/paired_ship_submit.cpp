// Offscreen Device3 HAL. No game, visible window, desktop blit or input.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <ddraw.h>
#include <d3d.h>
#include <wrl/client.h>
#include <bit>
#include <iostream>
#include <algorithm>
#include <fstream>
#include <vector>
#include <stdexcept>
#include <io.h>
#include <fcntl.h>

using Microsoft::WRL::ComPtr;
void check(HRESULT hr,const char* op){
    if(FAILED(hr)){std::cerr<<op<<" hr="<<std::hex<<hr<<"\n";throw std::runtime_error(op);}
}

int main() try {
    auto dxgi=LoadLibraryW(L".\\dxgi.dll");
    auto direct=LoadLibraryW(L".\\DDraw.dll");
    if(!direct||!dxgi)throw std::runtime_error("Missing test dependencies");
    auto create=std::bit_cast<decltype(&DirectDrawCreate)>(GetProcAddress(direct,"DirectDrawCreate"));
    if(!create)throw std::runtime_error("No DirectDraw");
    HWND window=CreateWindowExW(0,L"STATIC",L"Layer test",WS_POPUP,0,0,1920,1080,nullptr,nullptr,nullptr,nullptr);
    if(!window)throw std::runtime_error("Hidden client");
    ComPtr<IDirectDraw> first;
    check(create(nullptr,&first,nullptr),"DDraw");
    ComPtr<IDirectDraw4> dd;
    check(first->QueryInterface(IID_IDirectDraw4,reinterpret_cast<void**>(dd.GetAddressOf())),"DDraw4");
    check(dd->SetCooperativeLevel(window,DDSCL_NORMAL),"cooperative");
    ComPtr<IDirect3D3> d3;
    check(dd->QueryInterface(IID_IDirect3D3,reinterpret_cast<void**>(d3.GetAddressOf())),"D3D3");
    DDSURFACEDESC2 desc{};
    desc.dwSize=sizeof(desc);
    desc.dwFlags=DDSD_CAPS|DDSD_WIDTH|DDSD_HEIGHT|DDSD_PIXELFORMAT;
    desc.dwWidth=1920;desc.dwHeight=1080;
    desc.ddsCaps.dwCaps=DDSCAPS_OFFSCREENPLAIN|DDSCAPS_3DDEVICE|DDSCAPS_VIDEOMEMORY;
    auto& fmt=desc.ddpfPixelFormat;
    fmt.dwSize=sizeof(fmt);fmt.dwFlags=DDPF_RGB;fmt.dwRGBBitCount=16;
    fmt.dwRBitMask=0xf800;fmt.dwGBitMask=0x7e0;fmt.dwBBitMask=0x1f;
    ComPtr<IDirectDrawSurface4> image,z;
    check(dd->CreateSurface(&desc,&image,nullptr),"RGB565 target");
    desc.ddsCaps.dwCaps=DDSCAPS_ZBUFFER|DDSCAPS_VIDEOMEMORY;
    fmt={};fmt.dwSize=sizeof(fmt);fmt.dwFlags=DDPF_ZBUFFER;fmt.dwZBufferBitDepth=16;fmt.dwZBitMask=0xffff;
    check(dd->CreateSurface(&desc,&z,nullptr),"Z");
    check(image->AddAttachedSurface(z.Get()),"attach Z");
    ComPtr<IDirect3DDevice3> dev;
    check(d3->CreateDevice(IID_IDirect3DHALDevice,image.Get(),&dev,nullptr),"HAL");
    ComPtr<IDirect3DViewport3> view;
    check(d3->CreateViewport(&view,nullptr),"viewport");
    check(dev->AddViewport(view.Get()),"add");
    D3DVIEWPORT2 vp{};
    vp.dwSize=sizeof(vp);vp.dwWidth=1920;vp.dwHeight=1080;vp.dvClipX=-1;vp.dvClipY=1;
    vp.dvClipWidth=vp.dvClipHeight=2;vp.dvMaxZ=1;
    check(view->SetViewport2(&vp),"set");
    check(dev->SetCurrentViewport(view.Get()),"current");
    auto module=GetModuleHandleW(L"Vertices.addon32");
    auto observed=module?std::bit_cast<UINT(*)()>(GetProcAddress(module,"VertexCount")):nullptr;
    if(!observed)throw std::runtime_error("No observer");
    static_assert(sizeof(D3DTLVERTEX)==32);
    if(_setmode(_fileno(stdin),_O_BINARY)==-1)throw std::runtime_error("Binary input");
    auto read=[](void* p,size_t n){if(std::fread(p,1,n,stdin)!=n)throw std::runtime_error("Bad input");};
    UINT count=0;read(&count,sizeof(count));
    if(!count||count>1024)throw std::runtime_error("Count");
    check(dev->SetRenderState(D3DRENDERSTATE_CULLMODE,D3DCULL_NONE),"cull");
    check(dev->SetRenderState(D3DRENDERSTATE_ZENABLE,TRUE),"depth");
    check(dev->SetRenderState(D3DRENDERSTATE_ZFUNC,D3DCMP_LESSEQUAL),"comparison");
    check(dev->SetRenderState(D3DRENDERSTATE_ZWRITEENABLE,TRUE),"write");
    D3DRECT box{0,0,1920,1080};
    std::ofstream tape("submitted.bin",std::ios::binary);
    tape.exceptions(std::ios::failbit|std::ios::badbit);
    UINT current=0,next=0;
    auto complete=[&](){
        check(dev->EndScene(),"finish");
        DDSURFACEDESC2 lock{};lock.dwSize=sizeof(lock);
        check(image->Lock(nullptr,&lock,DDLOCK_WAIT,nullptr),"complete");
        check(image->Unlock(nullptr),"unlock");
        const UINT end=observed();
        if(!end||end==UINT_MAX)throw std::runtime_error("No translated boundary");
        tape.write(reinterpret_cast<const char*>(&end),sizeof(end));
    };
    WORD indices[216];
    for(WORD i=0;i<216;++i)indices[i]=WORD(215-i);
    for(UINT i=0;i<count;++i){
        UINT tag[5]{};read(tag,sizeof(tag));
        const UINT frame=tag[0],n=tag[4];
        if(i&&frame==current){
            const UINT none=0;
            tape.write(reinterpret_cast<const char*>(&none),sizeof(none));
        }else{
            if(frame<=current)throw std::runtime_error("Frame order");
            if(i)complete();
            current=frame;next=0;
            check(view->Clear2(1,&box,D3DCLEAR_TARGET|D3DCLEAR_ZBUFFER,0xff182838,1,0),"clear");
            check(dev->BeginScene(),"scene");
        }
        if(!tag[1]||!tag[2]||tag[3]!=next)throw std::runtime_error("Span identity");
        if(!n||n>216||n%3)throw std::runtime_error("Invalid triangle chunk");
        // Send a deliberately nonidentity index stream. The observer must
        // follow indices, vertex strides and base offsets after batching.
        D3DTLVERTEX v[216]{};
        read(v,n*sizeof(v[0]));
        std::reverse(v,v+n);
        check(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,v,n,indices+216-n,n,0),"mesh");
        // Log only accepted submissions. The endpoint following the final
        // span in each scene is supplied by the independent D3D11 observer.
        tape.write(reinterpret_cast<const char*>(tag),sizeof(tag));
        next+=n;
    }
    complete();
    tape.close();
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}

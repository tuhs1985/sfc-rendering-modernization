// Isolated x86 control only. No game handle, display, observer or live transport.
#include "ue_exclusive_pens.h"
#include <ddraw.h>
#include <d3d.h>
#include <wrl/client.h>
#include <cstring>
#include <chrono>
#include <string>

namespace {
using Microsoft::WRL::ComPtr;
using sfc_cpu::Image;
using sfc_cpu::Rect;
using sfc_cpu::Word;
using Clock=std::chrono::steady_clock;
using Surface=IDirectDrawSurface4;
using Buffer=std::vector<Word>;
constexpr int Side=32;
constexpr DWORD Key=0xf81f;

void check(HRESULT hr,const char* what){
    if(FAILED(hr))throw std::runtime_error(std::string(what)+" "+std::to_string(hr));
}

struct Frame {
    unsigned scene,epoch;
    Rect vp;
};

bool place(const Frame& current,const Frame& ready,Image dst,const Buffer& data){
    const auto& box=current.vp;
    if(!current.scene||!current.epoch||current.scene!=ready.scene||current.epoch!=ready.epoch||
       box.x!=ready.vp.x||box.y!=ready.vp.y||box.r!=ready.vp.r||box.b!=ready.vp.b||
       !sfc_cpu::valid(box,W,H)||box.x>=box.r||box.y>=box.b||
       !dst.valid()||dst.width!=W||dst.height!=H||!dst.six||data.size()!=W*H)return false;
    for(int y=box.y;y<box.b;++y)
        std::memcpy(&dst.at(box.x,y),&data[size_t(y)*W+box.x],(box.r-box.x)*sizeof(Word));
    return true;
}

// Test data are completely available before entering the first guarded lock.
void rejects(){
    const Frame f{15,11,{3,5,W-1,H-1}};
    Buffer fresh(W*H,0xabcd),guard((W+5)*H,0x3535);
    const auto before=guard;
    Image dst{guard.data(),W,H,(W+5)*2,true};
    auto bad=f;bad.scene--;
    check(!place(f,bad,dst,fresh));
    bad=f;bad.epoch++;
    check(!place(f,bad,dst,fresh));
    bad=f;bad.vp.x++;
    check(!place(f,bad,dst,fresh));
    bad=f;bad.vp.b=H+1;
    check(!place(bad,bad,dst,fresh));
    auto wrong=dst;wrong.six=false;
    check(!place(f,f,wrong,fresh));
    wrong=dst;wrong.pitch=2*W-2;
    check(!place(f,f,wrong,fresh));
    fresh.pop_back();
    check(!place(f,f,dst,fresh)&&before==guard);
    fresh.push_back(0xabcd);
    check(place(f,f,dst,fresh));
    for(int y=0;y<H;++y)for(int x=0;x<W+5;++x)
        check(dst.at(x,y)==(x>=3&&x<W-1&&y>=5&&y<H-1?0xabcd:0x3535));
}

template<typename Body>
void locked(Surface* s,int w,int h,Body fn){
    DDSURFACEDESC2 m{};m.dwSize=sizeof(m);
    check(s->Lock(nullptr,&m,DDLOCK_WAIT,nullptr),"Lock");
    try{
        const auto& fmt=m.ddpfPixelFormat;
        Image img{static_cast<Word*>(m.lpSurface),w,h,m.lPitch,true};
        check(img.valid()&&m.dwWidth==DWORD(w)&&m.dwHeight==DWORD(h)&&
              fmt.dwRGBBitCount==16&&fmt.dwRBitMask==0xf800&&
              fmt.dwGBitMask==0x07e0&&fmt.dwBBitMask==0x001f);
        fn(img);
    }catch(...){s->Unlock(nullptr);throw;}
    check(s->Unlock(nullptr),"Unlock");
}

void snapshot(Surface* s){
    Buffer words(W*H);
    locked(s,W,H,[&](Image img){
        for(int y=0;y<H;++y)std::memcpy(&words[size_t(y)*W],&img.at(0,y),W*2);
    });
    check(fwrite(words.data(),2,words.size(),stdout)==words.size());
}

void trial(){
    rejects();
#include "hal_setup.inc"
    check(!IsWindowVisible(window));
    auto cursorSurface=[&](){
        DDSURFACEDESC2 d{};d.dwSize=sizeof(d);
        check(image->GetSurfaceDesc(&d),"Description");
        d.dwWidth=d.dwHeight=Side;
        d.dwFlags=DDSD_CAPS|DDSD_WIDTH|DDSD_HEIGHT|DDSD_PIXELFORMAT;
        d.ddsCaps={};d.ddsCaps.dwCaps=DDSCAPS_OFFSCREENPLAIN|DDSCAPS_SYSTEMMEMORY;
        ComPtr<Surface> next;
        check(dd->CreateSurface(&d,&next,nullptr),"Cursor surface");
        return next;
    };
    auto pointer=cursorSurface(),saved=cursorSurface();
    std::array<unsigned,2> hdr{};
    readBytes(hdr.data(),sizeof(hdr));
    check(hdr[0]==0x504e5431&&hdr[1]>0&&hdr[1]<=64);
    std::array<Word,Side*Side> cursor{};
    readBytes(cursor.data(),sizeof(cursor));
    locked(pointer.Get(),Side,Side,[&](Image img){
        for(int y=0;y<Side;++y)std::memcpy(&img.at(0,y),&cursor[y*Side],Side*2);
    });
    DDCOLORKEY key{Key,Key};
    check(pointer->SetColorKey(DDCKEY_SRCBLT,&key),"Cursor key");
    Buffer pixels(W*H);
    for(unsigned iter=0;iter<hdr[1];++iter){
        std::array<int,10> a{};
        readBytes(a.data(),sizeof(a));
        const Frame ready{unsigned(a[0]),unsigned(a[1]),{a[2],a[3],a[4],a[5]}};
        check(a[6]>=0&&a[6]<W&&a[7]>=0&&a[7]<H&&a[8]>=0&&a[8]<=512&&(a[9]==0||a[9]==1));
        std::vector<Pen> pens(a[8]);
        for(auto& pen:pens)pen.read();
        readBytes(pixels.data(),pixels.size()*2);
        D3DRECT area{0,0,W,H};
        check(dev->BeginScene(),"Begin");
        check(view->Clear2(1,&area,D3DCLEAR_TARGET|D3DCLEAR_ZBUFFER,
                           a[9]?0xffffffff:0xff000000,1,0),"Clear");
        check(dev->EndScene(),"End");
        const auto start=Clock::now();
        Clock::time_point available,done;
        locked(image.Get(),W,H,[&](Image img){
            available=Clock::now();
            check(place(ready,ready,img,pixels));
            done=Clock::now();
            for(const auto& p:pens){
                int clip[]={p.clip.x,p.clip.y,p.clip.r,p.clip.b};
                recovered_ink::fn_00538897(clip,p.color,p.x,p.y,img.pitch,
                    reinterpret_cast<BYTE*>(&img.at(p.x,p.y)),p.w,p.h,p.mask.data());
            }
        });
        const auto released=Clock::now();
        // Save just the visible cursor portion, colour-key it, then restore.
        const int x=a[6],y=a[7];
        RECT region{x,y,std::min(x+Side,W),std::min(y+Side,H)};
        RECT tile{0,0,region.right-x,region.bottom-y};
        check(saved->Blt(&tile,image.Get(),&region,DDBLT_WAIT,nullptr),"Cursor save");
        DDBLTFX fx{};fx.dwSize=sizeof(fx);fx.ddckSrcColorkey=key;
        check(image->Blt(&region,pointer.Get(),&tile,DDBLT_WAIT|DDBLT_KEYSRC,&fx),"Cursor paint");
        snapshot(image.Get());
        check(image->Blt(&region,saved.Get(),&tile,DDBLT_WAIT,nullptr),"Cursor restore");
        snapshot(image.Get());
        auto us=[](auto span){return std::chrono::duration<double,std::micro>(span).count();};
        fprintf(stderr,"paint %u %.3f %.3f %.3f\n",ready.scene,us(available-start),
                us(done-available),us(released-done));
    }
    check(fgetc(stdin)==EOF&&!IsWindowVisible(window));
    check(fflush(stdout)==0);
}
}

int main() try {
    check(_setmode(_fileno(stdin),_O_BINARY)!=-1&&_setmode(_fileno(stdout),_O_BINARY)!=-1);
    trial();
    return 0;
} catch(const std::exception& e){
    fprintf(stderr,"paint error %s\n",e.what());
    return 1;
}

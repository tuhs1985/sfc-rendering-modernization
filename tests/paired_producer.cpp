// x86 D3D11 native reference. Synthetic input is created once, outside the exchange.
#include "../tools/ue_wrapper/pairing/paired_producer.h"
#include <vector>
#include <cstdio>
#include <string>

using namespace sfc_pair;
#include "paired_marker.h"

static HRESULT create(ComPtr<ID3D11Device>& d){
    return D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,D3D11_CREATE_DEVICE_BGRA_SUPPORT,
                             nullptr,0,D3D11_SDK_VERSION,&d,nullptr,nullptr);
}

int wmain(int argc,wchar_t**argv){
    if(argc!=4)return 1;
    const std::wstring mode=argv[1];
    UINT w=DWORD(_wtoi(argv[2])),h=DWORD(_wtoi(argv[3]));
    if(w<160||h<144||w>4096||h>4096)return 1;
    Producer src;
    src.link.open(true);
    if(!src.link.page)return 2;
    auto& c=src.link.page->control;
    const uint64_t end=ticks()+frequency()*75;
    while(!src.link.bind(true)&&ticks()<end&&!src.link.stopping())Sleep(5);
    if(!src.link.other||!(src.link.flags&Proof))return 3;
    ComPtr<ID3D11Device> device;
    HRESULT hr=create(device);
    if(FAILED(hr)){src.link.fail(BadDevice,hr);return 4;}
    ComPtr<ID3D11Texture2D> images[]{marked(device.Get(),w,h,0,mode==L"msaa",mode==L"bgra"),
                                     marked(device.Get(),w,h,1,mode==L"msaa",mode==L"bgra")};
    if(!images[0]||!images[1]){src.link.fail(BadSource);return 5;}
    auto send=[&](uint32_t i){
        const auto vp=i%2?Rect{0,0,w,h}:Rect{40,10,w-40,h-20};
        return src.submit(images[(i-1)%2].Get(),i,ticks(),vp,i);
    };
    if(!send(1)||!send(2)||send(3)||word(c.busy).load()!=1){src.link.fail(BadSource);return 6;}
    // Host is held by the parent until producerAlive announces fixture setup.
    Frame& test=src.link.page->slots[0].packet;
    if(mode==L"adapter")test.peer.luid^=1;
    if(mode==L"handle")test.image=0x7fffff0c;
    if(mode==L"device")test.generation.device=2;
    if(mode==L"session")test.peer.session[0]^=1;
    if(mode==L"stale")test.epoch=0;
    seal(test);
    word(c.generation).store(1);
    unsigned next=3;
    while(!src.link.stopping()&&src.link.alive()&&ticks()<end){
        if(word(c.ack).load()>=2&&next<=4){
            if(mode==L"resize"){
                images[0]=marked(device.Get(),w+32,h,0,false,false);
            }else if(mode==L"recreate"){
                ComPtr<ID3D11Device> other;
                if(FAILED(create(other))){src.link.fail(BadDevice);break;}
                images[0]=marked(other.Get(),w,h,0,false,false);
            }
            if(send(next))++next;
        }
        Sleep(1);
    }
    printf("source published=%d busy=%d shown=%d error=%d hr=%08x\n",
        word(c.published).load(),word(c.busy).load(),word(c.shown).load(),word(c.error).load(),
        uint32_t(word(c.lastHr).load()));
    return src.link.stopping()?0:7;
}

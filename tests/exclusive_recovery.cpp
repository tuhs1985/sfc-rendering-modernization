// Lab only. Two software devices owned by this process. No selected adapter,
// swap chain, game, active graphics resources or system-wide driver reset.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <d3d12.h>
#include <dxgi1_6.h>
#include <wrl/client.h>
#include <cstdio>
#include <fstream>
#include <stdexcept>
#include "../tools/scene_bridge/passive_scene_source.h"
#include "../src/transport/passive_scene_view.h"

using Microsoft::WRL::ComPtr;
namespace sx=sfc_passive;
using sx::Tick;
using sx::Word;
using sx::Status;

static void expect(bool ok,const char* msg) {
    if(!ok)throw std::runtime_error(msg);
}
static void checked(HRESULT hr) {
    if(FAILED(hr)) {
        std::fprintf(stderr,"D3D12 fixture HRESULT %08lX\n",static_cast<DWORD>(hr));
        throw std::runtime_error("software graphics fixture unavailable");
    }
}
static ComPtr<ID3D12Device5> make_device(){
    ComPtr<IDXGIFactory4> factory;
    checked(CreateDXGIFactory1(IID_PPV_ARGS(&factory)));
    ComPtr<IDXGIAdapter1> adapter;
    checked(factory->EnumWarpAdapter(IID_PPV_ARGS(&adapter)));
    DXGI_ADAPTER_DESC1 info{};
    checked(adapter->GetDesc1(&info));
    expect((info.Flags&DXGI_ADAPTER_FLAG_SOFTWARE)!=0,"refusing non-software device");
    ComPtr<ID3D12Device5> device;
    checked(D3D12CreateDevice(adapter.Get(),D3D_FEATURE_LEVEL_11_0,IID_PPV_ARGS(&device)));
    ComPtr<ID3D12CommandQueue> q;
    D3D12_COMMAND_QUEUE_DESC desc{};
    checked(device->CreateCommandQueue(&desc,IID_PPV_ARGS(&q)));
    ComPtr<ID3D12Fence> fence;
    checked(device->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&fence)));
    checked(q->Signal(fence.Get(),1));
    const ULONGLONG until=GetTickCount64()+3000;
    while(!fence->GetCompletedValue() && GetTickCount64()<until)Sleep(1);
    checked(device->GetDeviceRemovedReason());
    expect(fence->GetCompletedValue()==1,"no private queue progress");
    return device;
}

static sx::Key key(Word n,Word mission,Word generation) {
    const Tick start=30000000ull+1000000ull*n;
    const Tick first=mission==1?10000000ull:39000020ull;
    return {{1,2,3,4},42,mission,generation,n,n,10000000,start,first,start+20};
}
static auto pose(Word n){
    std::array<Word,17> m{};
    m[0]=m[5]=m[10]=m[15]=0x3f800000;
    m[16]=0x100;
    const float value=static_cast<float>(n);
    std::memcpy(&m[3],&value,4);
    return m;
}
static void start(sx::Source& source,const sx::Key& k){
    source.begin(k,sx::Synthetic,1920,1080);
    sx::Camera camera{};
    const auto view=pose(k.frame);
    const auto projection=pose(0);
    std::copy(view.begin(),view.end(),camera.begin());
    std::copy(projection.begin(),projection.end(),camera.begin()+17);
    const float left=k.frame==6?0.f:200.f;
    const float viewport[]{left,30,1920-left,1020,(1920-left)/2,510};
    std::memcpy(camera.data()+34,viewport,sizeof(viewport));
    source.camera(camera);
    source.pause(k.frame==6);
    sx::Owner ship{};
    ship.id=k.mission;
    ship.generation=k.mission;
    ship.asset=1;
    ship.revision=k.mission+2*k.device;
    ship.kind=sx::Intact;
    ship.matrix=pose(10+k.frame);
    source.owner(ship,k.frame==6?sx::Visibility::Outside:sx::Visibility::Visible);
}

int main(int argc,char** argv) try{
    expect(argc==2,"one output required");
    std::ofstream output(argv[1],std::ios::binary);
    sx::Reader receiver;
    sx::Source source;
    auto send=[&](const sx::Key& expected,const sx::Frame* frame,Word revision,Status target) {
        const Word bytes=frame?sizeof(*frame):0;
        const auto status=receiver.read(expected,frame,bytes,[=](Word slot){return slot==1?revision:0u;});
        expect(status==target,"unexpected recovery state");
        const bool valid=target==Status::Visible||target==Status::EmptyView;
        expect(bool(receiver.current())==valid,"reader held old content");
        output.write(reinterpret_cast<const char*>(&expected),sizeof(expected));
        output.write(reinterpret_cast<const char*>(&revision),4);
        output.write(reinterpret_cast<const char*>(&bytes),4);
        if(bytes)output.write(reinterpret_cast<const char*>(frame),bytes);
        expect(bool(output),"capture write failed");
    };
    auto device=make_device();
    std::puts("software=1 signal=1");
    auto k=key(1,1,1);
    start(source,k);
    const auto prior=source.close(k,k.offered+10,true);
    send(k,&prior,3,Status::Visible);
    k=key(2,1,1);
    start(source,k);
    device->RemoveDevice();
    const HRESULT reason=device->GetDeviceRemovedReason();
    expect(FAILED(reason),"missing device removal");
    std::printf("removed=%08lX\n",static_cast<DWORD>(reason));
    send(k,nullptr,0,Status::Missing);
    device.Reset();
    device=make_device();
    std::puts("recreated=1 signal=1");
    send(key(3,1,2),&prior,5,Status::Identity);
    // An unfinished publication cannot cross the device boundary.
    k=key(4,1,2);
    start(source,k);
    send(k,&source.close(k,k.offered+10,true),5,Status::Identity);
    send(key(5,1,1),&prior,3,Status::Stale);
    for(Word n=6;n<=12;++n) {
        k=key(n,n<9||n==10?1u:2u,2);
        start(source,k);
        const Tick close=n==8||n==9?k.start+400000:k.offered+10;
        const auto& frame=source.close(k,close,true);
        const Word revision=n==11?5u:k.mission+4;
        const auto target=n==6?Status::EmptyView:n==8?Status::Late:n==10?Status::Stale:
                          n==11?Status::Asset:Status::Visible;
        send(k,&frame,revision,target);
    }
    output.close();
    expect(bool(output),"capture not sealed");
    return 0;
}catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 1;}

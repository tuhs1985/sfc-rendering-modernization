// Development-only colour plane of the SFCOutputProducer protocol.
#include "ID3D12DynamicRHI.h"
#include "RenderingThread.h"
#include "RHICommandList.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include <wrl/client.h>
#include "Windows/HideWindowsPlatformTypes.h"
#include "InspectorChannel.h"

namespace InspectorExport {
using namespace InspectorLink;
struct Plane {
    FTextureRHIRef Image;
    HANDLE Handle=nullptr;
    int W=0,H=0;
    uint64 Epoch=0;
    ~Plane(){if(Handle)CloseHandle(Handle);}
    bool Prepare(ID3D12Device* Device,int X,int Y) {
        if(Image.IsValid()&&W==X&&H==Y)return true;
        if(Handle){CloseHandle(Handle); Handle=nullptr;}
        Image.SafeRelease();
        D3D12_HEAP_PROPERTIES Heap{};
        Heap.Type=D3D12_HEAP_TYPE_DEFAULT;
        Heap.CreationNodeMask=Heap.VisibleNodeMask=1;
        D3D12_RESOURCE_DESC Desc{};
        Desc.Dimension=D3D12_RESOURCE_DIMENSION_TEXTURE2D;
        Desc.Width=X;Desc.Height=Y;
        Desc.DepthOrArraySize=Desc.MipLevels=Desc.SampleDesc.Count=1;
        Desc.Format=DXGI_FORMAT_B8G8R8A8_UNORM;
        Desc.Flags=D3D12_RESOURCE_FLAG_ALLOW_RENDER_TARGET|D3D12_RESOURCE_FLAG_ALLOW_SIMULTANEOUS_ACCESS;
        Microsoft::WRL::ComPtr<ID3D12Resource> Resource;
        if(FAILED(Device->CreateCommittedResource(&Heap,D3D12_HEAP_FLAG_SHARED,&Desc,
            D3D12_RESOURCE_STATE_COMMON,nullptr,IID_PPV_ARGS(&Resource))))return false;
        Image=GetID3D12DynamicRHI()->RHICreateTexture2DFromResource(PF_B8G8R8A8,
            ETextureCreateFlags::Shared|ETextureCreateFlags::ShaderResource|ETextureCreateFlags::RenderTargetable,
            FClearValueBinding::None,Resource.Get());
        if(!Image.IsValid()||FAILED(Device->CreateSharedHandle(Resource.Get(),nullptr,GENERIC_ALL,nullptr,&Handle)))return false;
        W=X;H=Y;++Epoch;
        return true;
    }
};

struct Writer {
    Plane Planes[3];
    Microsoft::WRL::ComPtr<ID3D12Fence> Ready;
    HANDLE FenceHandle=nullptr;
    uint64 Counter=0;
    ~Writer(){if(FenceHandle)CloseHandle(FenceHandle);}
    bool Prepare(ID3D12Device* Device){
        if(Ready)return FenceHandle!=nullptr;
        return SUCCEEDED(Device->CreateFence(0,D3D12_FENCE_FLAG_SHARED,IID_PPV_ARGS(&Ready))) &&
            SUCCEEDED(Device->CreateSharedHandle(Ready.Get(),nullptr,GENERIC_ALL,nullptr,&FenceHandle));
    }
};
static TSharedPtr<Writer,ESPMode::ThreadSafe> Active;
static void Submit(Channel* Link,UTextureRenderTarget2D* RT,uint32 Gen,uint32 Seq){
    if(!IsRHID3D12()){FPlatformAtomics::InterlockedExchange(&Link->fallback,1);return;}
    if(!Active)Active=MakeShared<Writer,ESPMode::ThreadSafe>();
    const auto State=Active;
    FTextureRHIRef Source=RT->GameThread_GetRenderTargetResource()->GetRenderTargetTexture();
    if(!Source.IsValid())return;
    for(int Index=0;Index<3;Index++){
        auto* Packet=&Link->slots[Index];
        if(FPlatformAtomics::InterlockedCompareExchange(&Packet->phase,1,0)!=0)continue;
        ENQUEUE_RENDER_COMMAND(InspectorShare)([State,Source,Link,Index,Packet,Gen,Seq](FRHICommandListImmediate& Cmd){
            auto* Device=GetID3D12DynamicRHI()->RHIGetDevice(0);
            auto& Out=State->Planes[Index];
            const auto Size=Source->GetSizeXYZ();
            if(!State->Prepare(Device)||!Out.Prepare(Device,Size.X,Size.Y)){
                FPlatformAtomics::InterlockedExchange(&Link->fallback,2);return;
            }
            Cmd.Transition(FRHITransitionInfo(Source,ERHIAccess::Unknown,ERHIAccess::CopySrc));
            Cmd.Transition(FRHITransitionInfo(Out.Image,ERHIAccess::Unknown,ERHIAccess::CopyDest));
            Cmd.CopyTexture(Source,Out.Image,FRHICopyTextureInfo{});
            Cmd.Transition(FRHITransitionInfo(Source,ERHIAccess::CopySrc,ERHIAccess::SRVMask));
            Cmd.Transition(FRHITransitionInfo(Out.Image,ERHIAccess::CopyDest,ERHIAccess::SRVMask));
            Packet->process=FPlatformProcess::GetCurrentProcessId();
            Packet->width=Size.X;Packet->height=Size.Y;
            Packet->sequence=Seq;Packet->generation=Gen;
            auto Id=Device->GetAdapterLuid();
            FMemory::Memcpy(&Packet->luid,&Id,8);
            Packet->texture=reinterpret_cast<uint64>(Out.Handle);
            Packet->epoch=Out.Epoch;
            Packet->fence=reinterpret_cast<uint64>(State->FenceHandle);
            Packet->value=++State->Counter;
            Cmd.EnqueueLambda([State,Packet](FRHICommandListImmediate& Executing){
                GetID3D12DynamicRHI()->RHISignalManualFence(Executing,State->Ready.Get(),Packet->value);
                FPlatformAtomics::InterlockedExchange(&Packet->phase,2);
            });
        });
        return;
    }
}
}

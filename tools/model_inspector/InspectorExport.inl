// Inspector-only, paired colour and optional depth in one GPU fence.
#include "ID3D12DynamicRHI.h"
#include "RenderingThread.h"
#include "RHICommandList.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include <wrl/client.h>
#include "Windows/HideWindowsPlatformTypes.h"
#include "InspectorChannel.h"

namespace InspectorExport {
// The inspector alone has an infinite far plane. Using the camera's tiny
// near plane here would waste most of D32 on empty space in front of the
// model. Scale both terms of the depth test equally, without changing the
// real camera, clipping any geometry, or moving a projected sample.
static double CoverageProjection(const FBox3f& Bounds,SFCSource::Matrix& Clip,double Original){
    double Closest=Clip[3][3];
    for(int I=0;I<3;I++)
        Closest+=FMath::Min(Clip[3][I]*Bounds.Min[I],Clip[3][I]*Bounds.Max[I]);
    const double Numerator=FMath::Min(Original,-.5*Closest);
    Clip[2][3]=Clip[3][3]+Numerator;
    return Numerator;
}
using namespace InspectorLink;
struct Plane {
    FTextureRHIRef Image;
    HANDLE Handle=nullptr;
    int W=0,H=0;
    uint64 Epoch=0;
    ~Plane(){if(Handle)CloseHandle(Handle);}
    bool Prepare(ID3D12Device* Device,int X,int Y,bool Numeric=false) {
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
        Desc.Format=Numeric?DXGI_FORMAT_R32_FLOAT:DXGI_FORMAT_B8G8R8A8_UNORM;
        Desc.Flags=D3D12_RESOURCE_FLAG_ALLOW_RENDER_TARGET|D3D12_RESOURCE_FLAG_ALLOW_SIMULTANEOUS_ACCESS;
        Microsoft::WRL::ComPtr<ID3D12Resource> Resource;
        if(FAILED(Device->CreateCommittedResource(&Heap,D3D12_HEAP_FLAG_SHARED,&Desc,
            D3D12_RESOURCE_STATE_COMMON,nullptr,IID_PPV_ARGS(&Resource))))return false;
        Image=GetID3D12DynamicRHI()->RHICreateTexture2DFromResource(Numeric?PF_R32_FLOAT:PF_B8G8R8A8,
            ETextureCreateFlags::Shared|ETextureCreateFlags::ShaderResource|ETextureCreateFlags::RenderTargetable,
            FClearValueBinding::None,Resource.Get());
        if(!Image.IsValid()||FAILED(Device->CreateSharedHandle(Resource.Get(),nullptr,GENERIC_ALL,nullptr,&Handle)))return false;
        W=X;H=Y;++Epoch;
        return true;
    }
};

struct Mesh {
    FBox3f Bounds{ForceInit};
    HANDLE Map=nullptr;
    uint32 Generation=0;
    ~Mesh(){if(Map)CloseHandle(Map);}
    bool Load(const FSFCSceneData& Data,uint32 Gen){
        const int64 V=Data.Positions.Num(), I=Data.Indices.Num();
        if(!V||!I||I%3||12*V+4*I>MAX_int32)return false;
        Map=CreateFileMappingW(INVALID_HANDLE_VALUE,nullptr,PAGE_READWRITE,0,uint32(12*V+4*I),nullptr);
        if(!Map)return false;
        void* Memory=MapViewOfFile(Map,FILE_MAP_WRITE,0,0,0);
        if(!Memory)return false;
        static_assert(sizeof(FVector3f)==12);
        FMemory::Memcpy(Memory,Data.Positions.GetData(),12*V);
        for(const auto& Position:Data.Positions)Bounds+=Position;
        auto* Indices=reinterpret_cast<uint32*>(Memory)+3*V;
        for(int32 J=0;J<I;++J)Indices[J]=Data.Corners[Data.Indices[J]].Position;
        UnmapViewOfFile(Memory);
        Generation=Gen;
        return true;
    }
};
struct Writer {
    Plane Planes[3], Depths[3];
    TSharedPtr<Mesh,ESPMode::ThreadSafe> Current, Pins[3];
    Microsoft::WRL::ComPtr<ID3D12Fence> Ready;
    HANDLE FenceHandle=nullptr;
    uint64 Counter=0;
    uint32 DepthWarmup=0;
    ~Writer(){if(FenceHandle)CloseHandle(FenceHandle);}
    bool Prepare(ID3D12Device* Device){
        if(Ready)return FenceHandle!=nullptr;
        return SUCCEEDED(Device->CreateFence(0,D3D12_FENCE_FLAG_SHARED,IID_PPV_ARGS(&Ready))) &&
            SUCCEEDED(Device->CreateSharedHandle(Ready.Get(),nullptr,GENERIC_ALL,nullptr,&FenceHandle));
    }
};
static TSharedPtr<Writer,ESPMode::ThreadSafe> Active;
static void CopyPlane(FRHICommandListImmediate& Cmd,const FTextureRHIRef& Source,const FTextureRHIRef& Output){
    Cmd.Transition(FRHITransitionInfo(Source,ERHIAccess::Unknown,ERHIAccess::CopySrc));
    Cmd.Transition(FRHITransitionInfo(Output,ERHIAccess::Unknown,ERHIAccess::CopyDest));
    Cmd.CopyTexture(Source,Output,FRHICopyTextureInfo{});
    Cmd.Transition(FRHITransitionInfo(Source,ERHIAccess::CopySrc,ERHIAccess::SRVMask));
    Cmd.Transition(FRHITransitionInfo(Output,ERHIAccess::CopyDest,ERHIAccess::SRVMask));
}
static void Submit(Channel* Link,UTextureRenderTarget2D* RT,uint32 Gen,uint32 Seq,
                   USFCWorldSubsystem* World,const FSFCSceneData& Data,const FSFCFrame& Frame){
    if(!IsRHID3D12()){FPlatformAtomics::InterlockedExchange(&Link->fallback,1);return;}
    if(!Active)Active=MakeShared<Writer,ESPMode::ThreadSafe>();
    const auto State=Active;
    FTextureRHIRef Source=RT->GameThread_GetRenderTargetResource()->GetRenderTargetTexture();
    if(!Source.IsValid())return;
    for(int Index=0;Index<3;Index++){
        auto* Packet=&Link->slots[Index];
        if(FPlatformAtomics::InterlockedCompareExchange(&Packet->phase,1,0)!=0)continue;
        auto& Edge=Link->coverage[Index];
        Edge={};
        State->Pins[Index].Reset();
        FTextureRHIRef Numeric;
        if(Data.InspectorAA||Data.InspectorInterior){
            Edge.flags=(Data.InspectorAA?1u:0u)|(uint32(Data.InspectorInterior)<<2)|
                (Data.InspectorBlend&&Data.InspectorAA&&Data.InspectorInterior==1?2u:0u);
            if(!State->Current||State->Current->Generation!=Gen){
                State->DepthWarmup=0;
                State->Current=MakeShared<Mesh,ESPMode::ThreadSafe>();
                if(!State->Current->Load(Data,Gen)){FPlatformAtomics::InterlockedExchange(&Link->fallback,4);return;}
            }
            auto* Depth=World->CapturePersistentDepth();
            // A generation change can create a new depth attachment on this very tick.
            // Keep displaying the last complete frame until the renderer has allocated it.
            if(!Depth&&State->DepthWarmup++<3){FPlatformAtomics::InterlockedExchange(&Packet->phase,0);return;}
            if(Depth)Numeric=Depth->GameThread_GetRenderTargetResource()->GetRenderTargetTexture();
            if(!Numeric.IsValid()||Numeric->GetFormat()!=PF_R32_FLOAT||Numeric->GetSizeXYZ()!=Source->GetSizeXYZ()){
                FPlatformAtomics::InterlockedExchange(&Link->fallback,5);return;
            }
            State->Pins[Index]=State->Current;
            Edge.mesh=reinterpret_cast<uint64>(State->Current->Map);
            Edge.vertices=Data.Positions.Num(); Edge.indices=Data.Indices.Num();
            Edge.generation=Gen; Edge.sequence=Seq;
            const auto& P=Frame.Projection;
            auto Clip=SFCSource::Multiply(P,SFCSource::Multiply(Frame.View,Frame.Model));
            const double Numerator=CoverageProjection(State->Current->Bounds,Clip,P[2][3]);
            for(int R=0;R<4;R++)for(int C=0;C<4;C++)Edge.clip[R*4+C]=float(Clip[R][C]);
            Edge.pitch=float(.5*FMath::Min(P[0][0]*RT->SizeX,P[1][1]*RT->SizeY));
            Edge.farDepth=float(-P[2][2]);
            Edge.numerator=float(sfc_ue_units::DepthNumerator(Numerator));
        }else State->Current.Reset();
        ENQUEUE_RENDER_COMMAND(InspectorShare)([State,Source,Numeric,Link,Index,Packet,Gen,Seq](FRHICommandListImmediate& Cmd){
            auto* Device=GetID3D12DynamicRHI()->RHIGetDevice(0);
            auto& Out=State->Planes[Index];
            const auto Size=Source->GetSizeXYZ();
            if(!State->Prepare(Device)||!Out.Prepare(Device,Size.X,Size.Y)){
                FPlatformAtomics::InterlockedExchange(&Link->fallback,2);return;
            }
            if(Numeric.IsValid()){
                auto& Z=State->Depths[Index];
                if(!Z.Prepare(Device,Size.X,Size.Y,true)){
                    FPlatformAtomics::InterlockedExchange(&Link->fallback,6);return;
                }
                CopyPlane(Cmd,Numeric,Z.Image);
                Link->coverage[Index].depth=reinterpret_cast<uint64>(Z.Handle);
                Link->coverage[Index].epoch=Z.Epoch;
            }
            CopyPlane(Cmd,Source,Out.Image);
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

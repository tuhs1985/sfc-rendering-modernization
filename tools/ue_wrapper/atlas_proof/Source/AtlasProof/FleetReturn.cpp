#include "ID3D12DynamicRHI.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include <d3d11_4.h>
#include <dxgi1_4.h>
#include "ue_output_normalizer.h"
#include "Windows/HideWindowsPlatformTypes.h"
#include "Misc/FileHelper.h"

namespace {
using Microsoft::WRL::ComPtr;
void Verify(HRESULT Hr)
{
    if(FAILED(Hr)) throw std::runtime_error("Fleet D3D interop failed");
}
}

FTextureRHIRef FleetTarget(uint32 W,uint32 H,bool Colour)
{
    auto* RHI=GetID3D12DynamicRHI();
    D3D12_HEAP_PROPERTIES Heap{};
    Heap.Type=D3D12_HEAP_TYPE_DEFAULT;
    Heap.CreationNodeMask=Heap.VisibleNodeMask=1;
    D3D12_RESOURCE_DESC Desc{};
    Desc.Dimension=D3D12_RESOURCE_DIMENSION_TEXTURE2D;
    Desc.Width=W; Desc.Height=H;
    Desc.DepthOrArraySize=Desc.MipLevels=Desc.SampleDesc.Count=1;
    Desc.Format=Colour?DXGI_FORMAT_B8G8R8A8_UNORM:DXGI_FORMAT_R32_FLOAT;
    Desc.Flags=D3D12_RESOURCE_FLAG_ALLOW_RENDER_TARGET|D3D12_RESOURCE_FLAG_ALLOW_SIMULTANEOUS_ACCESS;
    ComPtr<ID3D12Resource> Resource;
    Verify(RHI->RHIGetDevice(0)->CreateCommittedResource(&Heap,D3D12_HEAP_FLAG_SHARED,&Desc,
        D3D12_RESOURCE_STATE_COMMON,nullptr,IID_PPV_ARGS(&Resource)));
    return RHI->RHICreateTexture2DFromResource(Colour?PF_B8G8R8A8:PF_R32_FLOAT,
        ETextureCreateFlags::Shared|ETextureCreateFlags::ShaderResource|ETextureCreateFlags::RenderTargetable,
        FClearValueBinding::None,Resource.Get());
}

// Called only after isolated UE completion. Run the unmodified receiver shader on
// an independent D3D11 device. Keep diagnostic CPU copies outside render timings.
void FleetReturn(FTextureRHIRef* Planes,uint32 Ships,TArray<uint8>& Receipt)
{
    auto* RHI=GetID3D12DynamicRHI();
    auto* GPU=RHI->RHIGetDevice(0);
    ComPtr<IDXGIFactory4> Factory;
    ComPtr<IDXGIAdapter> Adapter;
    Verify(CreateDXGIFactory1(IID_PPV_ARGS(&Factory)));
    Verify(Factory->EnumAdapterByLuid(GPU->GetAdapterLuid(),IID_PPV_ARGS(&Adapter)));
    ComPtr<ID3D11Device> Base;
    ComPtr<ID3D11Device1> Device;
    ComPtr<ID3D11DeviceContext> Ctx;
    Verify(D3D11CreateDevice(Adapter.Get(),D3D_DRIVER_TYPE_UNKNOWN,nullptr,0,nullptr,0,D3D11_SDK_VERSION,&Base,nullptr,&Ctx));
    Verify(Base.As(&Device));
    ComPtr<ID3D11Texture2D> Src[3],Dst[3],Stage[3];
    ID3D11Texture2D* Raw[3]{};
    uint32 W=0,H=0;
    for(int P=0;P<3;++P)
    {
        HANDLE Shared=nullptr;
        Verify(GPU->CreateSharedHandle(RHI->RHIGetResource(Planes[P]),nullptr,GENERIC_ALL,nullptr,&Shared));
        HRESULT Open=Device->OpenSharedResource1(Shared,IID_PPV_ARGS(&Src[P]));
        CloseHandle(Shared);
        Verify(Open);
        D3D11_TEXTURE2D_DESC D{};
        Src[P]->GetDesc(&D);
        W=D.Width; H=D.Height;
        D.MiscFlags=0; D.BindFlags=D3D11_BIND_RENDER_TARGET;
        Verify(Device->CreateTexture2D(&D,nullptr,&Dst[P]));
        Raw[P]=Dst[P].Get();
        D.Usage=D3D11_USAGE_STAGING; D.BindFlags=0; D.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        Verify(Device->CreateTexture2D(&D,nullptr,&Stage[P]));
    }
    sfc_ue_output::Normalizer Normalize(Device.Get());
    auto Inputs=Normalize.bind_inputs(Src[0].Get(),Src[1].Get(),Src[2].Get());
    auto Targets=Normalize.bind_targets(Raw);
    sfc_ue_export::OwnerTable Owners{};
    Owners.count=Ships;
    for(uint32 I=0;I<Ships;++I) Owners.ids[I]=1001+I*17;
    // Time a separate steady stream of the production normalization pass.
    constexpr int N=69;
    D3D11_QUERY_DESC Q{D3D11_QUERY_TIMESTAMP_DISJOINT,0};
    ComPtr<ID3D11Query> Clock,Times[N*2];
    Verify(Device->CreateQuery(&Q,&Clock));
    Q.Query=D3D11_QUERY_TIMESTAMP;
    for(auto& T:Times) Verify(Device->CreateQuery(&Q,&T));
    Ctx->Begin(Clock.Get());
    for(int I=0;I<N;++I)
    {
        Ctx->End(Times[2*I].Get());
        Normalize.draw(Ctx.Get(),Inputs,Targets,0,0,-1.f,-1.f,1,&Owners);
        Ctx->End(Times[2*I+1].Get());
    }
    Ctx->End(Clock.Get());
    Receipt.SetNumUninitialized(W*H*4*6);
    for(int I=0;I<6;++I)
    {
        int P=I%3;
        Ctx->CopyResource(Stage[P].Get(),I<3?Src[P].Get():Dst[P].Get());
        D3D11_MAPPED_SUBRESOURCE M{};
        Verify(Ctx->Map(Stage[P].Get(),0,D3D11_MAP_READ,0,&M));
        for(uint32 Y=0;Y<H;++Y)
            FMemory::Memcpy(Receipt.GetData()+(I*H+Y)*W*4,static_cast<uint8*>(M.pData)+Y*M.RowPitch,W*4);
        Ctx->Unmap(Stage[P].Get(),0);
    }
    D3D11_QUERY_DATA_TIMESTAMP_DISJOINT Info{};
    if(Ctx->GetData(Clock.Get(),&Info,sizeof(Info),0)!=S_OK || Info.Disjoint || !Info.Frequency)
        throw std::runtime_error("Invalid D3D11 query frequency");
    uint64 Ticks[N*2]{};
    for(int I=0;I<N*2;++I)
        if(Ctx->GetData(Times[I].Get(),Ticks+I,sizeof(uint64),0)!=S_OK)
            throw std::runtime_error("Missing D3D11 timestamp");
    Receipt.Append(reinterpret_cast<uint8*>(&Info.Frequency),8);
    Receipt.Append(reinterpret_cast<uint8*>(Ticks),sizeof(Ticks));
}

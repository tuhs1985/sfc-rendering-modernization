// The CPU preview and PNG exporter already own colour and numeric depth readbacks.
// Use the same compiled pass as the GPU preview, with an independent D3D device.
#include "Windows/AllowWindowsPlatformTypes.h"
#include "ship_interior_aa.h"
namespace InspectorInterior {
using Microsoft::WRL::ComPtr;
struct Preview {
    ComPtr<ID3D11Device> D;
    ComPtr<ID3D11DeviceContext> C;
    ship_interior::Pass Filter;
    struct Targets {
        int W=0,H=0;
        ComPtr<ID3D11Texture2D> Colour,Depth,Read;
        ComPtr<ID3D11ShaderResourceView> Image,Numeric;
    } T;

    bool Prepare(int W,int H,int Mode){
        if(!D){
            constexpr D3D_FEATURE_LEVEL Levels[]={D3D_FEATURE_LEVEL_11_0,D3D_FEATURE_LEVEL_10_1};
            if(FAILED(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,Levels,2,
                D3D11_SDK_VERSION,&D,nullptr,&C)))return false;
        }
        if(!Filter.init(D.Get(),Mode))return false;
        if(W==T.W&&H==T.H)return true;
        Targets Next;Next.W=W;Next.H=H;
        D3D11_TEXTURE2D_DESC Desc{};
        Desc.Width=W;Desc.Height=H;Desc.ArraySize=Desc.MipLevels=Desc.SampleDesc.Count=1;
        Desc.BindFlags=D3D11_BIND_SHADER_RESOURCE;
        Desc.Format=DXGI_FORMAT_R32_FLOAT;
        if(FAILED(D->CreateTexture2D(&Desc,nullptr,&Next.Depth))||
           FAILED(D->CreateShaderResourceView(Next.Depth.Get(),nullptr,&Next.Numeric)))return false;
        Desc.Format=DXGI_FORMAT_B8G8R8A8_UNORM;
        if(FAILED(D->CreateTexture2D(&Desc,nullptr,&Next.Colour))||
           FAILED(D->CreateShaderResourceView(Next.Colour.Get(),nullptr,&Next.Image)))return false;
        Desc.BindFlags=0;Desc.Usage=D3D11_USAGE_STAGING;Desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        if(FAILED(D->CreateTexture2D(&Desc,nullptr,&Next.Read)))return false;
        T=MoveTemp(Next);return true;
    }
    bool Apply(int Mode,int W,int H,ship_interior::Lens Lens,const TArray<FLinearColor>& Depth,TArray<FColor>& Pixels){
        if(!Prepare(W,H,Mode))return false;
        TArray<float> Values;
        Values.Reserve(Depth.Num());
        for(auto& V:Depth)Values.Add(V.R);
        C->UpdateSubresource(T.Colour.Get(),0,nullptr,Pixels.GetData(),W*4,0);
        C->UpdateSubresource(T.Depth.Get(),0,nullptr,Values.GetData(),W*4,0);
        auto* Filtered=Filter.apply(C.Get(),T.Image.Get(),T.Numeric.Get(),nullptr,Lens);
        if(!Filtered)return false;
        ComPtr<ID3D11Resource> Output;Filtered->GetResource(&Output);
        C->CopyResource(T.Read.Get(),Output.Get());
        D3D11_MAPPED_SUBRESOURCE Map{};
        if(FAILED(C->Map(T.Read.Get(),0,D3D11_MAP_READ,0,&Map)))return false;
        for(int Y=0;Y<H;++Y)FMemory::Memcpy(Pixels.GetData()+Y*W,
            static_cast<const uint8*>(Map.pData)+Y*Map.RowPitch,W*4);
        C->Unmap(T.Read.Get(),0);return true;
    }
};
} // namespace InspectorInterior
#include "Windows/HideWindowsPlatformTypes.h"

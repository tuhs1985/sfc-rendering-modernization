#include "DamageAtlasCommandlet.h"
#include "CanvasItem.h"
#include "CanvasTypes.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Misc/FileHelper.h"
#include "RenderingThread.h"
#include "Serialization/MemoryReader.h"
#include "TextureResource.h"

UDamageAtlasCommandlet::UDamageAtlasCommandlet()
{
    IsClient = true;
    IsServer = false;
    IsEditor = true;
    LogToConsole = true;
}

int32 UDamageAtlasCommandlet::Main(const FString& Params)
{
    if (!IsAllowCommandletRendering()) return 1;
    const FString Root = FPaths::ProjectDir() / TEXT("Saved/Atlas");
    if (Params.Contains(TEXT("FleetBench")))
    {
        extern int32 RunFleet(const FString&);
        return RunFleet(Root);
    }
    if (Params.Contains(TEXT("ScarMesh")))
    {
        extern int32 RunScarMesh(const FString&);
        return RunScarMesh(Root);
    }
    if (Params.Contains(TEXT("LookupOnly")))
    {
        extern int32 RunDamageLookup(const FString&);
        return RunDamageLookup(Params.Contains(TEXT("CardLookupOnly")) ? Root / TEXT("Cards") : Root);
    }
    TArray<uint8> Bytes;
    if (!FFileHelper::LoadFileToArray(Bytes, *(Root / TEXT("input.bin")))) return 2;
    FMemoryReader In(Bytes);
    uint32 Magic = 0, Count = 0;
    In << Magic << Count;
    if (Magic != 0x32434653 || !Count || Count > 128) return 3;
    constexpr int32 Size = 512;
    auto* Target = NewObject<UTextureRenderTarget2D>();
    Target->ClearColor = FLinearColor::Black;
    Target->InitCustomFormat(Size, Size, PF_B8G8R8A8, true);
    Target->UpdateResourceImmediate(true);
    auto* Surface = Target->GameThread_GetRenderTargetResource();
    for (uint32 Job = 0; Job < Count; ++Job)
    {
        int32 W = 0, H = 0, N = 0;
        In << W << H << N;
        if (W < 1 || H < 1 || W > 4096 || H > 4096 || N < 1 || N > 100000 ||
            In.TotalSize()-In.Tell() < int64(W)*H*4 + int64(N)*60) return 4;
        UTexture2D* Tex = UTexture2D::CreateTransient(W,H,PF_B8G8R8A8,NAME_None,
            TConstArrayView64<uint8>(Bytes.GetData()+In.Tell(), int64(W)*H*4));
        if (!Tex) return 5;
        In.Seek(In.Tell()+int64(W)*H*4);
        Tex->SRGB = false;
        Tex->Filter = TF_Bilinear;
        Tex->AddressX = Tex->AddressY = TA_Clamp;
        Tex->UpdateResource();
        FlushRenderingCommands();
        TArray<FCanvasUVTri> Tris;
        Tris.SetNum(N);
        for (auto& T : Tris)
        {
            auto Read = [&](FVector2D& P, FVector2D& UV, FLinearColor& Color) {
                float X=0,Y=0,U=0,V=0;
                float Fade=0;
                In << X << Y << U << V << Fade;
                Color = FLinearColor(Fade,Fade,Fade,1);
                P = FVector2D(X,Y);
                UV = FVector2D(U,V);
            };
            Read(T.V0_Pos,T.V0_UV,T.V0_Color);
            Read(T.V1_Pos,T.V1_UV,T.V1_Color);
            Read(T.V2_Pos,T.V2_UV,T.V2_Color);
        }
        for (int32 Pass=0; Pass<2; ++Pass)
        {
            const float Gain = Pass ? 0.5f : 1.f;
            for (auto& T : Tris)
            {
                const FLinearColor Scale(Gain,Gain,Gain,1);
                T.V0_Color *= Scale;
                T.V1_Color *= Scale;
                T.V2_Color *= Scale;
            }
            FCanvas Canvas(Surface,nullptr,static_cast<UWorld*>(nullptr),GMaxRHIFeatureLevel);
            Canvas.Clear(FLinearColor::Black);
            FCanvasTriangleItem Item(Tris,Tex->GetResource());
            Item.BlendMode = SE_BLEND_Opaque;
            Canvas.DrawItem(Item);
            Canvas.Flush_GameThread();
            FReadSurfaceDataFlags Flags(RCM_UNorm);
            Flags.SetLinearToGamma(false);
            TArray<FColor> Pixels;
            if (!Surface->ReadPixels(Pixels,Flags) || Pixels.Num()!=Size*Size) return 6;
            const FString File=Root/FString::Printf(TEXT("%u-%d.bgra"),Job,Pass);
            if (!FFileHelper::SaveArrayToFile(MakeArrayView(reinterpret_cast<const uint8*>(Pixels.GetData()),Pixels.Num()*4),*File)) return 7;
        }
        Tex->ReleaseResource();
    }
    return In.AtEnd() && !In.IsError() ? 0 : 8;
}

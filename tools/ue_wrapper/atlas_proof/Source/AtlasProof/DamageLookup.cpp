#include "GlobalShader.h"
#include "ShaderParameterStruct.h"
#include "RenderGraphBuilder.h"
#include "RenderGraphUtils.h"
#include "RHIGPUReadback.h"
#include "Misc/FileHelper.h"
#include "Serialization/MemoryReader.h"

class FDamageLookupCS : public FGlobalShader
{
    DECLARE_GLOBAL_SHADER(FDamageLookupCS);
    SHADER_USE_PARAMETER_STRUCT(FDamageLookupCS, FGlobalShader);
    BEGIN_SHADER_PARAMETER_STRUCT(FParameters,)
        SHADER_PARAMETER(uint32, Pitch)
        SHADER_PARAMETER(uint32, Height)
        SHADER_PARAMETER(uint32, Stage)
        SHADER_PARAMETER(uint32, CardMode)
        SHADER_PARAMETER(float, EmissionGain)
        SHADER_PARAMETER(float, RoughnessGain)
        SHADER_PARAMETER_RDG_BUFFER_SRV(StructuredBuffer<float2>, Addresses)
        SHADER_PARAMETER_RDG_BUFFER_SRV(StructuredBuffer<uint2>, Atlas)
        SHADER_PARAMETER_RDG_BUFFER_SRV(StructuredBuffer<float4>, Artwork)
        SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<float4>, Output)
    END_SHADER_PARAMETER_STRUCT()
};
IMPLEMENT_GLOBAL_SHADER(FDamageLookupCS, "/AtlasProof/DamageLookup.usf", "MainCS", SF_Compute);

int32 RunDamageLookup(const FString& Root)
{
    TArray<uint8> Data;
    if (!FFileHelper::LoadFileToArray(Data, *(Root / TEXT("lookup.bin")))) return 9;
    FMemoryReader Reader(Data);
    uint32 Magic=0,Count=0;
    Reader << Magic << Count;
    const bool Cards=Magic==0x324b4c44;
    if ((!Cards && Magic!=0x314b4c44) || !Count || Count>32) return 10;
    constexpr uint32 Pixels=512*512;
    uint32 ArtBytes=256*256*3*16;
    const uint8* Art=nullptr;
    for (uint32 Job=0;Job<Count;++Job)
    {
        if (Cards || !Job)
        {
            if (Cards) Reader << ArtBytes;
            if (Reader.IsError() || ArtBytes<48 || ArtBytes%16 ||
                Reader.TotalSize()-Reader.Tell()<ArtBytes) return 11;
            Art=Data.GetData()+Reader.Tell();
            if (Cards)
            {
                uint64 Offset=3;
                for (int Tier=0;Tier<3;++Tier)
                {
                    uint32 Meta[4];
                    FMemory::Memcpy(Meta,Art+Tier*16,16);
                    if (Meta[0]!=Offset || !Meta[1] || !Meta[2] ||
                        Meta[1]>16384 || Meta[2]>16384) return 11;
                    Offset+=uint64(Meta[1])*Meta[2];
                }
                if (Offset!=ArtBytes/16) return 11;
            }
            Reader.Seek(Reader.Tell()+ArtBytes);
        }
        uint32 W=0,H=0;
        Reader << W << H;
        if (!W || !H || W>4096 || H>4096 || Reader.TotalSize()-Reader.Tell()<int64(W*H+Pixels)*8) return 12;
        const uint8* UV=Data.GetData()+Reader.Tell();
        Reader.Seek(Reader.Tell()+(W*H+Pixels)*8);
        TArray<uint8> Result;
        Result.SetNumUninitialized(Pixels*16*6);
        bool Ok=false;
        ENQUEUE_RENDER_COMMAND(DamageProbe)([=,&Result,&Ok](FRHICommandListImmediate& Cmd)
        {
            FRHIGPUBufferReadback Copy(TEXT("DamageProbe"));
            {
                FRDGBuilder Graph(Cmd);
                auto Upload=[&](const TCHAR* Name,uint32 Step,uint32 N,const void* Ptr) {
                    return Graph.CreateSRV(CreateStructuredBuffer(Graph,Name,Step,N,Ptr,Step*N));
                };
                auto Addresses=Upload(TEXT("Address"),8,Pixels,UV);
                auto Atlas=Upload(TEXT("Chart"),8,W*H,UV+Pixels*8);
                auto Artwork=Upload(TEXT("Art"),16,ArtBytes/16,Art);
                auto Buffer=Graph.CreateBuffer(FRDGBufferDesc::CreateStructuredDesc(16,Pixels*6),TEXT("Shaded"));
                TShaderMapRef<FDamageLookupCS> Shader(GetGlobalShaderMap(GMaxRHIFeatureLevel));
                for (uint32 I=0;I<6;++I)
                {
                    auto* P=Graph.AllocParameters<FDamageLookupCS::FParameters>();
                    P->Pitch=W;
                    P->Height=H;
                    P->Stage=I;
                    P->CardMode=Cards ? 1 : 0;
                    P->EmissionGain=I==5 ? 2.f : 1.f;
                    P->RoughnessGain=I==5 ? 0.5f : 1.f;
                    P->Addresses=Addresses;
                    P->Atlas=Atlas;
                    P->Artwork=Artwork;
                    P->Output=Graph.CreateUAV(Buffer);
                    FComputeShaderUtils::AddPass(Graph,RDG_EVENT_NAME("DamageLookup"),Shader,P,FIntVector(64,64,1));
                }
                AddEnqueueCopyPass(Graph,&Copy,Buffer,Result.Num());
                Graph.Execute();
            }
            // Standalone measurement only. Never block the game for a readback.
            Cmd.SubmitAndBlockUntilGPUIdle();
            if (Copy.IsReady())
            {
                void* Ptr=Copy.Lock(Result.Num());
                if (Ptr) { FMemory::Memcpy(Result.GetData(),Ptr,Result.Num()); Ok=true; }
                Copy.Unlock();
            }
        });
        FlushRenderingCommands();
        if (!Ok || !FFileHelper::SaveArrayToFile(Result,*(Root/FString::Printf(TEXT("lookup-%u.bin"),Job)))) return 13;
    }
    return Reader.AtEnd() && !Reader.IsError() ? 0 : 14;
}

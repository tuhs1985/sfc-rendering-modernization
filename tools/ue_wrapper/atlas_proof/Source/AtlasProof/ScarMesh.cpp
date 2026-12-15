#include "GlobalShader.h"
#include "ShaderParameterStruct.h"
#include "RenderGraphBuilder.h"
#include "RenderGraphUtils.h"
#include "RHIGPUReadback.h"
#include "Misc/FileHelper.h"
#include "Serialization/MemoryReader.h"
#include "CommonRenderResources.h"
#include "PipelineStateCache.h"

class FScarVS : public FGlobalShader
{
    DECLARE_GLOBAL_SHADER(FScarVS);
    SHADER_USE_PARAMETER_STRUCT(FScarVS,FGlobalShader);
    BEGIN_SHADER_PARAMETER_STRUCT(FParameters,)
        SHADER_PARAMETER(uint32, Columns)
        SHADER_PARAMETER(uint32, Rows)
        SHADER_PARAMETER(uint32, StartVertex)
        SHADER_PARAMETER_RDG_BUFFER_SRV(StructuredBuffer<float4>, Vertices)
    END_SHADER_PARAMETER_STRUCT()
};
class FScarPS : public FGlobalShader
{
    DECLARE_GLOBAL_SHADER(FScarPS);
    SHADER_USE_PARAMETER_STRUCT(FScarPS,FGlobalShader);
    BEGIN_SHADER_PARAMETER_STRUCT(FParameters,)
        SHADER_PARAMETER(uint32, Pitch)
        SHADER_PARAMETER(uint32, Height)
        SHADER_PARAMETER(uint32, Mode)
        SHADER_PARAMETER_RDG_TEXTURE(Texture2D, Surface)
        SHADER_PARAMETER(uint32, Tier)
        SHADER_PARAMETER_RDG_BUFFER_SRV(StructuredBuffer<uint2>, Atlas)
        SHADER_PARAMETER_RDG_BUFFER_SRV(StructuredBuffer<float4>, Artwork)
    END_SHADER_PARAMETER_STRUCT()
};
IMPLEMENT_GLOBAL_SHADER(FScarVS,"/AtlasProof/ScarMesh.usf","MainVS",SF_Vertex);
IMPLEMENT_GLOBAL_SHADER(FScarPS,"/AtlasProof/ScarMesh.usf","MainPS",SF_Pixel);

BEGIN_SHADER_PARAMETER_STRUCT(FScarDraw,)
    SHADER_PARAMETER_STRUCT_INCLUDE(FScarVS::FParameters,VS)
    SHADER_PARAMETER_STRUCT_INCLUDE(FScarPS::FParameters,PS)
    RENDER_TARGET_BINDING_SLOTS()
END_SHADER_PARAMETER_STRUCT()

static constexpr uint32 Side=384;
static constexpr uint32 ArtSize=256*256*3*16;
static constexpr uint32 ImageSize=Side*Side*16;

class FPlanesVS : public FGlobalShader
{
    DECLARE_GLOBAL_SHADER(FPlanesVS);
    SHADER_USE_PARAMETER_STRUCT(FPlanesVS,FGlobalShader);
    BEGIN_SHADER_PARAMETER_STRUCT(FParameters,)
    END_SHADER_PARAMETER_STRUCT()
};
class FPlanesPS : public FGlobalShader
{
    DECLARE_GLOBAL_SHADER(FPlanesPS);
    SHADER_USE_PARAMETER_STRUCT(FPlanesPS,FGlobalShader);
    BEGIN_SHADER_PARAMETER_STRUCT(FParameters,)
        SHADER_PARAMETER_RDG_TEXTURE(Texture2D, Surface)
        RENDER_TARGET_BINDING_SLOTS()
    END_SHADER_PARAMETER_STRUCT()
};
IMPLEMENT_GLOBAL_SHADER(FPlanesVS,"/AtlasProof/ScarMesh.usf","ExportVS",SF_Vertex);
IMPLEMENT_GLOBAL_SHADER(FPlanesPS,"/AtlasProof/ScarMesh.usf","ExportPS",SF_Pixel);

extern FTextureRHIRef FleetTarget(uint32,uint32,bool);
extern void FleetReturn(FTextureRHIRef*,uint32,TArray<uint8>&);
struct FFleetTest
{
    uint32 Ships,Cols,Rows;
    TArray<uint64> Times;
    TArray<uint8> Receipt;
};
static bool DrawScar(FRHICommandListImmediate& Cmd,const uint8* Art,const uint8* Charts,
    const uint8* Points,uint32 W,uint32 H,uint32 Hull,uint32 Count,uint32 Mode,uint32 Tier,uint8* Result,FFleetTest* Test=nullptr)
{
    const uint32 X=Test?1920:Side,YSize=Test?1080:Side;
    const uint32 Frames=Test?159:1;
    TArray<FRenderQueryRHIRef> Queries;
    FTextureRHIRef Targets[3];
    if (Test)
    {
        for(uint32 I=0;I<Frames*2;++I) Queries.Add(RHICreateRenderQuery(RQT_AbsoluteTime));
        for(int I=0;I<3;++I) Targets[I]=FleetTarget(X,YSize,I==0);
    }
    FRHIGPUTextureReadback Copy(TEXT("ScarResult"));
    {
        FRDGBuilder Graph(Cmd);
        auto Upload=[&](const TCHAR* Name,uint32 Step,uint32 N,const void* Ptr) {
            return Graph.CreateSRV(CreateStructuredBuffer(Graph,Name,Step,N,Ptr,Step*N));
        };
        auto V=Upload(TEXT("Mesh"),16,Count*6,Points);
        auto A=Upload(TEXT("Charts"),8,W*H,Charts);
        auto B=Upload(TEXT("Materials"),16,ArtSize/16,Art);
        auto Color=Graph.CreateTexture(FRDGTextureDesc::Create2D(FIntPoint(X,YSize),PF_A32B32G32R32F,
            FClearValueBinding::Transparent,TexCreate_RenderTargetable|TexCreate_ShaderResource),TEXT("ScarColor"));
        auto Surface=Graph.CreateTexture(Mode==4?Color->Desc:FRDGTextureDesc::Create2D(FIntPoint(1,1),PF_A32B32G32R32F,FClearValueBinding::Transparent,TexCreate_RenderTargetable|TexCreate_ShaderResource),TEXT("VisibleFace"));
        AddClearRenderTargetPass(Graph,Surface,FLinearColor::Transparent);
        auto Depth=Graph.CreateTexture(FRDGTextureDesc::Create2D(FIntPoint(X,YSize),PF_DepthStencil,
            FClearValueBinding::DepthFar,TexCreate_DepthStencilTargetable),TEXT("ScarDepth"));
        FRDGTextureRef Outputs[3]{};
        if(Test) for(int I=0;I<3;++I) Outputs[I]=Graph.RegisterExternalTexture(CreateRenderTarget(Targets[I],TEXT("Return")));
        for(uint32 Frame=0;Frame<Frames;++Frame)
        {
        const uint32 Ships=Test?Test->Ships:1;
        FRHIRenderQuery* Begin=Test?Queries[2*Frame].GetReference():nullptr;
        for (uint32 Pass=0;Pass<2;++Pass)
        {
            const uint32 N=Pass ? Count-Hull : Hull;
            if (!N) continue;
            if (Pass && Mode==4) AddCopyTexturePass(Graph,Color,Surface);
            auto* P=Graph.AllocParameters<FScarDraw>();
            P->VS.Columns=Test?Test->Cols:0;
            P->VS.Rows=Test?Test->Rows:0;
            P->VS.Vertices=V;
            P->VS.StartVertex=Pass ? Hull*3 : 0;
            P->PS.Atlas=A;
            P->PS.Artwork=B;
            P->PS.Pitch=W;
            P->PS.Height=H;
            P->PS.Surface=Surface;
            P->PS.Mode=Pass ? Mode : 0;
            P->PS.Tier=Test?Frame%3:Tier;
            auto Load=Pass ? ERenderTargetLoadAction::ELoad : ERenderTargetLoadAction::EClear;
            P->RenderTargets[0]=FRenderTargetBinding(Color,Load);
            P->RenderTargets.DepthStencil=FDepthStencilBinding(Depth,Load,ERenderTargetLoadAction::ENoAction,
                Pass ? FExclusiveDepthStencil::DepthRead_StencilNop : FExclusiveDepthStencil::DepthWrite_StencilNop);
            Graph.AddPass(RDG_EVENT_NAME("ScarMesh"),P,ERDGPassFlags::Raster | ERDGPassFlags::NeverCull,[=](FRHICommandList& R)
            {
                if (!Pass && Begin) R.EndRenderQuery(Begin);
                TShaderMapRef<FScarVS> VS(GetGlobalShaderMap(GMaxRHIFeatureLevel));
                TShaderMapRef<FScarPS> PS(GetGlobalShaderMap(GMaxRHIFeatureLevel));
                FGraphicsPipelineStateInitializer State;
                R.ApplyCachedRenderTargets(State);
                State.BlendState=TStaticBlendState<>::GetRHI();
                State.RasterizerState=TStaticRasterizerState<FM_Solid,CM_None>::GetRHI();
                State.DepthStencilState=Pass && Mode==4 ? TStaticDepthStencilState<false,CF_Always>::GetRHI()
                    : Pass ? TStaticDepthStencilState<false,CF_DepthNearOrEqual>::GetRHI()
                    : TStaticDepthStencilState<true,CF_DepthNearOrEqual>::GetRHI();
                State.BoundShaderState.VertexDeclarationRHI=GEmptyVertexDeclaration.VertexDeclarationRHI;
                State.BoundShaderState.VertexShaderRHI=VS.GetVertexShader();
                State.BoundShaderState.PixelShaderRHI=PS.GetPixelShader();
                State.PrimitiveType=PT_TriangleList;
                SetGraphicsPipelineState(R,State,0);
                SetShaderParameters(R,VS,VS.GetVertexShader(),P->VS);
                SetShaderParameters(R,PS,PS.GetPixelShader(),P->PS);
                R.SetViewport(0,0,0,X,YSize,1);
                R.DrawPrimitive(0,N,Ships);
            });
        }
        if(Test)
        {
            FRHIRenderQuery* End=Queries[2*Frame+1].GetReference();
            auto* P=Graph.AllocParameters<FPlanesPS::FParameters>();
            P->Surface=Color;
            for(int I=0;I<3;++I) P->RenderTargets[I]=FRenderTargetBinding(Outputs[I],ERenderTargetLoadAction::ENoAction);
            Graph.AddPass(RDG_EVENT_NAME("Planes"),P,ERDGPassFlags::Raster|ERDGPassFlags::NeverCull,[=](FRHICommandList& R)
            {
                TShaderMapRef<FPlanesVS> VS(GetGlobalShaderMap(GMaxRHIFeatureLevel));
                TShaderMapRef<FPlanesPS> PS(GetGlobalShaderMap(GMaxRHIFeatureLevel));
                FGraphicsPipelineStateInitializer State;
                R.ApplyCachedRenderTargets(State);
                State.BlendState=TStaticBlendState<>::GetRHI();
                State.RasterizerState=TStaticRasterizerState<FM_Solid,CM_None>::GetRHI();
                State.DepthStencilState=TStaticDepthStencilState<false,CF_Always>::GetRHI();
                State.BoundShaderState.VertexDeclarationRHI=GEmptyVertexDeclaration.VertexDeclarationRHI;
                State.BoundShaderState.VertexShaderRHI=VS.GetVertexShader();
                State.BoundShaderState.PixelShaderRHI=PS.GetPixelShader();
                State.PrimitiveType=PT_TriangleList;
                SetGraphicsPipelineState(R,State,0);
                SetShaderParameters(R,PS,PS.GetPixelShader(),*P);
                R.SetViewport(0,0,0,X,YSize,1);
                R.DrawPrimitive(0,1,1);
                R.EndRenderQuery(End);
            });
        }
        }
        AddEnqueueCopyPass(Graph,&Copy,Color);
        Graph.Execute();
    }
    Cmd.SubmitAndBlockUntilGPUIdle();
    if(Test)
    {
        for(auto& Query:Queries)
        {
            uint64 T=0;
            if (!RHIGetRenderQueryResult(Query,T,true)) return false;
            Test->Times.Add(T);
        }
        FleetReturn(Targets,Test->Ships,Test->Receipt);
    }
    if (!Copy.IsReady()) return false;
    int32 Row=0;
    auto* Ptr=static_cast<uint8*>(Copy.Lock(Row));
    if (!Ptr || Row<int32(X)) return false;
    for (uint32 Y=0;Y<YSize;++Y) FMemory::Memcpy(Result+Y*X*16,Ptr+Y*Row*16,X*16);
    Copy.Unlock();
    return true;
}

int32 RunScarMesh(const FString& Root)
{
    TArray<uint8> Data;
    if (!FFileHelper::LoadFileToArray(Data,*(Root/TEXT("mesh.bin")))) return 21;
    FMemoryReader Reader(Data);
    uint32 Magic=0,Jobs=0;
    Reader << Magic << Jobs;
    if (Magic!=0x3148534d || Jobs<1 || Jobs>256 || Data.Num()<int32(ArtSize+8)) return 22;
    const uint8* Art=Data.GetData()+8;
    Reader.Seek(ArtSize+8);
    for (uint32 I=0;I<Jobs;++I)
    {
        uint32 W=0,H=0,Hull=0,Count=0,Mode=0,Tier=0;
        Reader << W << H << Hull << Count << Mode << Tier;
        if (!W || !H || W>4096 || H>4096 || Hull<1 || Hull>Count || Count>200000 || Mode>4 || Tier>2 ||
            Reader.TotalSize()-Reader.Tell()<int64(W*H*8+Count*96)) return 23;
        const uint8* Charts=Data.GetData()+Reader.Tell();
        const uint8* Points=Charts+W*H*8;
        Reader.Seek(Reader.Tell()+W*H*8+Count*96);
        TArray<uint8> Image;
        Image.SetNumUninitialized(ImageSize);
        bool Ok=false;
        ENQUEUE_RENDER_COMMAND(ScarProof)([=,&Image,&Ok](FRHICommandListImmediate& Cmd) {
            Ok=DrawScar(Cmd,Art,Charts,Points,W,H,Hull,Count,Mode,Tier,Image.GetData());
        });
        FlushRenderingCommands();
        if (!Ok || !FFileHelper::SaveArrayToFile(Image,*(Root/FString::Printf(TEXT("mesh-%u.bin"),I)))) return 24;
    }
    return Reader.AtEnd() && !Reader.IsError() ? 0 : 25;
}

int32 RunFleet(const FString& Root)
{
    TArray<uint8> Data;
    if (!FFileHelper::LoadFileToArray(Data,*(Root/TEXT("fleet.bin")))) return 31;
    FMemoryReader Reader(Data);
    uint32 Magic=0,Jobs=0;
    Reader << Magic << Jobs;
    if (Magic!=0x3148534d || Jobs<1 || Jobs>16 || Data.Num()<int32(ArtSize+8)) return 32;
    const uint8* Art=Data.GetData()+8;
    Reader.Seek(ArtSize+8);
    for (uint32 I=0;I<Jobs;++I)
    {
        uint32 W=0,H=0,Hull=0,Count=0,Mode=0,Ships=0,Cols=0,Rows=0;
        Reader << W << H << Hull << Count << Mode << Ships << Cols << Rows;
        if (!W || !H || W>4096 || H>4096 || Hull<1 || Hull>Count || Count>200000 || (Mode!=1 && Mode!=4) ||
            !Ships || Ships>256 || !Cols || !Rows || Cols>256 || Rows>256 || Ships>Cols*Rows ||
            Reader.TotalSize()-Reader.Tell()<int64(W*H*8+Count*96)) return 33;
        const uint8* Charts=Data.GetData()+Reader.Tell();
        const uint8* Points=Charts+W*H*8;
        Reader.Seek(Reader.Tell()+W*H*8+Count*96);
        TArray<uint8> Image;
        Image.SetNumUninitialized(1920*1080*16);
        FFleetTest Test{Ships,Cols,Rows,{},{}};
        bool Ok=false;
        ENQUEUE_RENDER_COMMAND(FleetProof)([=,&Image,&Ok,&Test](FRHICommandListImmediate& Cmd) {
            try { Ok=DrawScar(Cmd,Art,Charts,Points,W,H,Hull,Count,Mode,2,Image.GetData(),&Test); }
            catch(const std::exception& E) { UE_LOG(LogTemp,Error,TEXT("Fleet: %s"),UTF8_TO_TCHAR(E.what())); }
        });
        FlushRenderingCommands();
        if(!Ok) return 34;
        const FString File=Root/FString::Printf(TEXT("fleet-%u.bin"),I);
        TArray<uint8> Combined;
        Combined.Append(reinterpret_cast<const uint8*>(Test.Times.GetData()),Test.Times.Num()*8);
        Combined.Append(Image);
        Combined.Append(Test.Receipt);
        if(!FFileHelper::SaveArrayToFile(Combined,*File)) return 35;
    }
    return Reader.AtEnd() && !Reader.IsError() ? 0 : 36;
}

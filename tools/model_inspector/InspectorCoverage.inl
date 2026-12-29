// Included in the private staged inspector only. Both live CPU and PNG use this boundary.
#include "InspectorAA.h"
#include "InspectorInterior.inl"
namespace InspectorCoverage {
static const TCHAR* Disposition=TEXT("Off");
static int32 AppliedInterior=0;
static TUniquePtr<InspectorInterior::Preview> Filter;

static bool Apply(USFCWorldSubsystem* World,const FSFCSceneData& Data,const FSFCFrame& Frame,TArray<FColor>& Pixels){
    Disposition=TEXT("Off");
    AppliedInterior=0;
    if(!Data.InspectorInterior)Filter.Reset();
    if(!Data.InspectorAA&&!Data.InspectorInterior)return false;
    Disposition=TEXT("Invalid preview extent");
    auto* Target=World->Target();if(!Target)return false;
    const int W=Target->SizeX,H=Target->SizeY;
    if(Pixels.Num()!=W*H||Data.Frames.Num()!=1)return false;
    Disposition=TEXT("Depth target unavailable");
    auto* Numeric=World->CapturePersistentDepth();
    if(!Numeric)return false;
    Disposition=TEXT("Depth read failed");
    TArray<FLinearColor> Linear;
    FReadSurfaceDataFlags Flags(RCM_MinMax);Flags.SetLinearToGamma(false);
    if(!Numeric->GameThread_GetRenderTargetResource()->ReadLinearColorPixels(Linear,Flags)||Linear.Num()!=Pixels.Num())return false;
    if(Data.Positions.IsEmpty())return false;
    FBox3f Bounds(ForceInit);
    for(const auto& Position:Data.Positions)Bounds+=Position;
    auto Transform=SFCSource::Multiply(Frame.Projection,SFCSource::Multiply(Frame.View,Frame.Model));
    const double Numerator=InspectorExport::CoverageProjection(Bounds,Transform,Frame.Projection[2][3]);
    const auto& Projection=Frame.Projection;
    const float Pitch=float(FMath::Min(W*Projection[0][0],H*Projection[1][1])*.5);
    std::vector<uint32_t> Raw;
    if(Data.InspectorBlend&&Data.InspectorAA&&Data.InspectorInterior==1){
        Raw.resize(Pixels.Num());
        FMemory::Memcpy(Raw.data(),Pixels.GetData(),Raw.size()*4);
    }
    if(Data.InspectorInterior){
        if(!Filter)Filter=MakeUnique<InspectorInterior::Preview>();
        ship_interior::Lens Lens{Pitch,float(-Projection[2][2]),float(sfc_ue_units::DepthNumerator(Numerator))};
        if(Filter->Apply(Data.InspectorInterior,W,H,Lens,Linear,Pixels))AppliedInterior=Data.InspectorInterior;
        if(!Data.InspectorAA){Disposition=TEXT("Off");return false;}
    }
    std::vector<float> Depth(Linear.Num(),1.f);
    std::vector<uint32_t> Colour(Pixels.Num());
    for(int I=0;I<Pixels.Num();I++){
        const double D=sfc_ue_units::SourceLength(Linear[I].R);
        if(D>0&&FMath::IsFinite(D))Depth[I]=float(-Frame.Projection[2][2]+Numerator/D);
        FMemory::Memcpy(&Colour[I],&Pixels[I],4);
    }
    Disposition=TEXT("Empty depth");
    if(std::none_of(Depth.begin(),Depth.end(),[](float Z){return Z>=0&&Z<1;}))return false;
    Disposition=TEXT("Incompatible geometry or pose");
    std::vector<InspectorAA::Vertex> Vertices;Vertices.reserve(Data.Corners.Num());
    for(const auto& Corner:Data.Corners){
        const auto& P=Data.Positions[Corner.Position];
        const auto V=SFCSource::Apply(Transform,{P.X,P.Y,P.Z,1});Vertices.push_back({V[0],V[1],V[2],V[3]});
    }
    std::vector<unsigned> Indices;Indices.reserve(Data.Indices.Num());for(int I:Data.Indices)Indices.push_back(unsigned(I));
    std::vector<uint32_t> Result;
    if(!InspectorAA::Resolve(W,H,Vertices,Indices,Depth,Colour,FMath::Min(W*Frame.Projection[0][0],H*Frame.Projection[1][1])*.5,Result,
        AppliedInterior==1&&!Raw.empty()?&Raw:nullptr,AppliedInterior==1&&!Raw.empty()?float(-Projection[2][2]):1.f))return false;
    Disposition=TEXT("Triangle coverage");
    FMemory::Memcpy(Pixels.GetData(),Result.data(),Result.size()*4);
    return true;
}
}

#include "WrapSkinCommandlet.h"
#include "WrapSolidify.h"

#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Modules/ModuleManager.h"
#include "Operations/MeshSelfUnion.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonSerializer.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, WrapProof, "WrapProof");

namespace
{
using namespace UE::Geometry;
using FRows = TArray<TSharedPtr<FJsonValue>>;

TSharedPtr<FJsonValue> Row(std::initializer_list<double> Values)
{
    FRows Items;
    for (double Value : Values) Items.Add(MakeShared<FJsonValueNumber>(Value));
    return MakeShared<FJsonValueArray>(Items);
}

bool Triple(const TSharedPtr<FJsonValue>& Value, double (&Numbers)[3])
{
    const FRows* Array = nullptr;
    if (!Value->TryGetArray(Array) || !Array || Array->Num() != 3) return false;
    for (int32 I = 0; I < 3; ++I)
    {
        if (!(*Array)[I]->TryGetNumber(Numbers[I]) || !FMath::IsFinite(Numbers[I])) return false;
    }
    return true;
}

// Inputs are bounded, generated local fixtures. Never discard a rejected triangle.
FString RunFixture(const FString& Path, FJsonObject& Out, int32 SolidifyCells)
{
    FString Text;
    TSharedPtr<FJsonObject> Input;
    const FRows* Positions = nullptr;
    const FRows* Faces = nullptr;
    if (!FFileHelper::LoadFileToString(Text, *Path) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Input) ||
        !Input->TryGetArrayField(TEXT("positions"), Positions) ||
        !Input->TryGetArrayField(TEXT("triangles"), Faces) ||
        !Positions || !Faces || Positions->IsEmpty() || Positions->Num() > 65536 || Faces->IsEmpty() || Faces->Num() > 20000)
    {
        return TEXT("invalid geometry input");
    }
    for (const TCHAR* Key : {TEXT("units"), TEXT("metres_per_unit"), TEXT("packet_sha256"),
                              TEXT("geometry_sha256"), TEXT("input_sha256")})
    {
        if (!Input->HasField(Key)) return TEXT("missing identity");
        Out.SetField(Key, Input->TryGetField(Key));
    }

    FDynamicMesh3 Mesh;
    Mesh.EnableTriangleGroups();
    double V[3];
    for (const auto& Position : *Positions)
    {
        if (!Triple(Position, V)) return TEXT("bad vertex");
        Mesh.AppendVertex(FVector3d(V[0], V[1], V[2]));
    }
    for (int32 ID = 0; ID < Faces->Num(); ++ID)
    {
        if (!Triple((*Faces)[ID], V)) return TEXT("bad triangle");
        for (double X : V)
        {
            if (X < 0 || X >= Positions->Num() || X != double(int32(X))) return TEXT("index out of range");
        }
        const int32 Added = Mesh.AppendTriangle(int32(V[0]), int32(V[1]), int32(V[2]), ID);
        if (Added != ID) return FString::Printf(TEXT("AppendTriangle face %d returned %d"), ID, Added);
    }
    if (!Mesh.CheckValidity({}, EValidityCheckFailMode::ReturnOnly))
        return SolidifyCells ? TEXT("invalid mesh before solidify") : TEXT("invalid mesh before union");
    if (SolidifyCells) return WrapSolidify::Compute(Mesh, SolidifyCells, Out);

    FMeshSelfUnion Op(&Mesh);
    Op.bWeldSharedEdges = true;
    Op.bTrackAllNewEdges = true;
    Op.bTrimFlaps = false;
    Op.bSimplifyAlongNewEdges = false;
    Op.bCollapseDegenerateEdgesOnCut = false;
    // GeometryCore normalizes by the largest extent before cutting. Record both scales.
    const double Scale = FMath::Clamp(Mesh.GetBounds(true).MaxDim(), 0.01, 1000000.0);
    double FullScale = Scale;
    if (Input->HasField(TEXT("full_extent")))
    {
        if (!Input->TryGetNumberField(TEXT("full_extent"), FullScale) ||
            !FMath::IsFinite(FullScale) || FullScale < Scale || FullScale > 1000000.0)
            return TEXT("invalid reference extent");
        // Keep the full-ship cut and winding offsets in native units for a subset.
        Op.SnapTolerance *= FullScale / Scale;
        Op.NormalOffset *= FullScale / Scale;
    }
    Out.SetNumberField(TEXT("operation_extent"), Scale);
    Out.SetNumberField(TEXT("reference_extent"), FullScale);
    Out.SetNumberField(TEXT("snap_tolerance"), Op.SnapTolerance * Scale);
    Out.SetNumberField(TEXT("normal_offset"), Op.NormalOffset * Scale);
    Out.SetNumberField(TEXT("winding_threshold"), Op.WindingThreshold);
    {
        // Independent pre-cut overlap census, in native coordinates.
        FDynamicMeshAABBTree3 Tree(&Mesh);
        const auto Hits = Tree.FindAllSelfIntersections(true, IMeshSpatial::FQueryOptions(),
            [](FIntrTriangle3Triangle3d& Intr)
            {
                Intr.SetReportCoplanarIntersection(true);
                return Intr.Find();
            });
        Out.SetBoolField(TEXT("coplanar_query"), true);
        Out.SetNumberField(TEXT("point_hits"), Hits.Points.Num());
        Out.SetNumberField(TEXT("coplanar_polygons"), Hits.Polygons.Num());
        FRows Segments;
        for (const auto& Hit : Hits.Segments)
        {
            const auto& A = Hit.Point[0];
            const auto& B = Hit.Point[1];
            Segments.Add(Row({double(Hit.TriangleID[0]), double(Hit.TriangleID[1]), A.X, A.Y, A.Z, B.X, B.Y, B.Z}));
        }
        Out.SetArrayField(TEXT("input_segments"), Segments);
    }
    const double Start = FPlatformTime::Seconds();
    const bool bComputed = Op.Compute();
    Out.SetNumberField(TEXT("elapsed_seconds"), FPlatformTime::Seconds() - Start);
    Out.SetBoolField(TEXT("compute_ok"), bComputed);
    if (!Mesh.TriangleCount() || !Mesh.CheckValidity({true, false}, EValidityCheckFailMode::ReturnOnly))
        return TEXT("invalid mesh after union");

    FRows Vertices, Triangles, Groups, Cuts, Boundaries;
    TArray<int32> Remap;
    Remap.Init(INDEX_NONE, Mesh.MaxVertexID());
    for (int32 ID : Mesh.VertexIndicesItr())
    {
        const FVector3d P = Mesh.GetVertex(ID);
        Remap[ID] = Vertices.Add(Row({P.X, P.Y, P.Z}));
    }
    for (int32 ID : Mesh.TriangleIndicesItr())
    {
        const FIndex3i T = Mesh.GetTriangle(ID);
        Triangles.Add(Row({double(Remap[T.A]), double(Remap[T.B]), double(Remap[T.C])}));
        Groups.Add(MakeShared<FJsonValueNumber>(Mesh.GetTriangleGroup(ID)));
    }
    for (int32 ID : Mesh.EdgeIndicesItr())
    {
        const auto E = Mesh.GetEdgeV(ID);
        if (Op.AllNewEdges.Contains(ID)) Cuts.Add(Row({double(Remap[E.A]), double(Remap[E.B])}));
        if (Op.CreatedBoundaryEdges.Contains(ID)) Boundaries.Add(Row({double(Remap[E.A]), double(Remap[E.B])}));
    }
    Out.SetArrayField(TEXT("positions"), Vertices);
    Out.SetArrayField(TEXT("triangles"), Triangles);
    Out.SetArrayField(TEXT("source_face_ids"), Groups);
    Out.SetArrayField(TEXT("new_edges"), Cuts);
    Out.SetArrayField(TEXT("created_boundary_edges"), Boundaries);
    Out.SetNumberField(TEXT("created_boundary_count"), Op.CreatedBoundaryEdges.Num());
    if (!bComputed || !Op.CreatedBoundaryEdges.IsEmpty()) return TEXT("unclean cut");
    if (!Mesh.CheckValidity({}, EValidityCheckFailMode::ReturnOnly)) return TEXT("nonmanifold vertices");
    return FString();
}
}

UWrapSkinCommandlet::UWrapSkinCommandlet()
{
    IsClient = IsServer = false;
    IsEditor = true;
    LogToConsole = true;
}

int32 UWrapSkinCommandlet::Main(const FString& Params)
{
    FString Directory, Cases;
    if (!FParse::Value(*Params, TEXT("Fixtures="), Directory) ||
        !FParse::Value(*Params, TEXT("Cases="), Cases)) return 2;
    TArray<FString> Names;
    Cases.ParseIntoArray(Names, TEXT("+"), true);
    if (Names.IsEmpty()) return 2;
    const TCHAR* Cursor = *Params;
    FString Token;
    bool bSolidify = false;
    int32 SolidifyCells = 0;
    while (FParse::Token(Cursor, Token, false))
    {
        if (Token.StartsWith(TEXT("-Operation")))
        {
            if (bSolidify || Token != TEXT("-Operation=Solidify")) return 2;
            bSolidify = true;
        }
        else if (Token.StartsWith(TEXT("-Cells")))
        {
            if (SolidifyCells) return 2;
            if (Token == TEXT("-Cells=128")) SolidifyCells = 128;
            else if (Token == TEXT("-Cells=256")) SolidifyCells = 256;
            else return 2;
        }
    }
    if (bSolidify != (SolidifyCells != 0) || (bSolidify && Names.Num() != 1)) return 2;
    int32 Status = 0;
    for (const FString& Name : Names)
    {
        if (Name.Contains(TEXT("/")) || Name.Contains(TEXT("\\")) || Name.Contains(TEXT(".."))) return 2;
        const FString Base = Directory / Name;
        auto Result = MakeShared<FJsonObject>();
        FString OutputPath = Base + TEXT(".proxy.json");
        if (SolidifyCells)
        {
            OutputPath = Base + FString::Printf(TEXT(".solidify-%d.proxy.json"), SolidifyCells);
            if (!WrapSolidify::RecordBaseline(SolidifyCells, *Result)) return 2;
        }
        const FString Error = RunFixture(Base + TEXT(".input.json"), *Result, SolidifyCells);
        Result->SetBoolField(TEXT("valid"), Error.IsEmpty());
        Result->SetStringField(TEXT("error"), Error);
        if (!Error.IsEmpty()) Status = 1;
        FString Serialized;
        auto Writer = TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Serialized);
        if (!FJsonSerializer::Serialize(Result, Writer) ||
            !FFileHelper::SaveStringToFile(Serialized, *OutputPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
            return 2;
    }
    return Status;
}

#include "WrapSolidify.h"

#include "DynamicMesh/DynamicMeshAABBTree3.h"
#include "Implicit/Solidify.h"
#include "Windows/WindowsHWrapper.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include <Psapi.h>
#include "Windows/HideWindowsPlatformTypes.h"

#pragma comment(lib, "psapi.lib")

namespace WrapSolidify
{
using namespace UE::Geometry;

bool RecordBaseline(int32 Cells, FJsonObject& Out)
{
    PROCESS_MEMORY_COUNTERS_EX Counters{};
    if (!::GetProcessMemoryInfo(::GetCurrentProcess(),
        reinterpret_cast<PROCESS_MEMORY_COUNTERS*>(&Counters), sizeof(Counters))) return false;

    UE_LOG(LogTemp, Display, TEXT("WRAP_BASELINE_READY %llu %llu"),
        uint64(Counters.PrivateUsage), uint64(Counters.WorkingSetSize));
    Out.SetNumberField(TEXT("baseline_private_bytes"), double(Counters.PrivateUsage));
    Out.SetNumberField(TEXT("baseline_working_set_bytes"), double(Counters.WorkingSetSize));
    Out.SetStringField(TEXT("operation"), TEXT("solidify"));
    Out.SetNumberField(TEXT("cells"), Cells);
    Out.SetBoolField(TEXT("compute_ok"), false);
    Out.SetBoolField(TEXT("exact_source_face_provenance"), false);
    return true;
}

static TSharedPtr<FJsonValue> TripleRow(double A, double B, double C)
{
    TArray<TSharedPtr<FJsonValue>> Values{
        MakeShared<FJsonValueNumber>(A), MakeShared<FJsonValueNumber>(B), MakeShared<FJsonValueNumber>(C)};
    return MakeShared<FJsonValueArray>(MoveTemp(Values));
}

// Conventional right-handed signed volume. Negative for UE outward closed shells.
// On open or overlapping inputs this sum is diagnostic only.
static double SixVolume(const FVector3d& A, const FVector3d& B, const FVector3d& C)
{
    return FVector3d::DotProduct(A, FVector3d::CrossProduct(B, C));
}

FString Compute(const FDynamicMesh3& Mesh, int32 Cells, FJsonObject& Out)
{
    Out.SetNumberField(TEXT("input_triangle_count"), Mesh.TriangleCount());
    Out.SetNumberField(TEXT("input_vertex_count"), Mesh.VertexCount());
    double InputSum = 0;
    for (int32 ID : Mesh.TriangleIndicesItr())
    {
        FVector3d A, B, C;
        Mesh.GetTriVertices(ID, A, B, C);
        const double AreaSquared = FVector3d::CrossProduct(B - A, C - A).SizeSquared();
        if (!FMath::IsFinite(AreaSquared) || AreaSquared <= 0) return TEXT("degenerate input triangle");
        InputSum += SixVolume(A, B, C);
    }
    if (!FMath::IsFinite(InputSum)) return TEXT("invalid input volume");
    Out.SetNumberField(TEXT("input_signed_volume"), InputSum / 6.0);

    const double Start = FPlatformTime::Seconds();
    FDynamicMeshAABBTree3 Spatial(&Mesh);
    TFastWindingTree<FDynamicMesh3> Winding(&Spatial);
    TImplicitSolidify<FDynamicMesh3> Op(&Mesh, &Spatial, &Winding);
    // Resolution describes the original span. Leave one extra cell on each
    // side for outside samples without forcing surfaces at the domain wall.
    Op.MeshCellSize = Spatial.GetBoundingBox().MaxDim() / Cells;
    Op.ExtendBounds = Op.MeshCellSize;
    Op.bSolidAtBoundaries = false;
    if (!Op.Validate()) return TEXT("invalid solidify parameters");
    const FMeshShapeGenerator& Generated = Op.Generate();
    Out.SetNumberField(TEXT("elapsed_seconds"), FPlatformTime::Seconds() - Start);
    Out.SetNumberField(TEXT("cell_size"), Op.MeshCellSize);
    Out.SetNumberField(TEXT("extend_bounds"), Op.ExtendBounds);
    Out.SetBoolField(TEXT("solid_at_boundaries"), Op.bSolidAtBoundaries);
    Out.SetNumberField(TEXT("winding_threshold"), Op.WindingThreshold);
    Out.SetNumberField(TEXT("surface_search_steps"), Op.SurfaceSearchSteps);
    Out.SetNumberField(TEXT("output_vertex_count"), Generated.Vertices.Num());
    Out.SetNumberField(TEXT("output_triangle_count"), Generated.Triangles.Num());
    if (Generated.Triangles.IsEmpty()) return TEXT("empty solidify output");

    // Export the raw marching-cubes topology. Conversion to FDynamicMesh3 can
    // reject faces and would hide defects from the external topology checks.
    TArray<TSharedPtr<FJsonValue>> Vertices, Faces;
    Vertices.Reserve(Generated.Vertices.Num());
    Faces.Reserve(Generated.Triangles.Num());
    for (const FVector3d& V : Generated.Vertices)
    {
        if (V.ContainsNaN()) return TEXT("invalid output vertex");
        Vertices.Add(TripleRow(V.X, V.Y, V.Z));
    }
    double OutputSum = 0;
    for (const FIndex3i& T : Generated.Triangles)
    {
        const auto& V = Generated.Vertices;
        if (!V.IsValidIndex(T.A) || !V.IsValidIndex(T.B) || !V.IsValidIndex(T.C))
            return TEXT("invalid output index");
        OutputSum += SixVolume(V[T.A], V[T.B], V[T.C]);
        Faces.Add(TripleRow(T.A, T.B, T.C));
    }
    if (!FMath::IsFinite(OutputSum)) return TEXT("invalid output volume");
    Out.SetNumberField(TEXT("output_signed_volume"), OutputSum / 6.0);
    Out.SetArrayField(TEXT("positions"), MoveTemp(Vertices));
    Out.SetArrayField(TEXT("triangles"), MoveTemp(Faces));
    Out.SetBoolField(TEXT("compute_ok"), true);
    return FString();
}
}

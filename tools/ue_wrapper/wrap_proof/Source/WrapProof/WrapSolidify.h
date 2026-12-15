#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"

namespace UE::Geometry { class FDynamicMesh3; }

namespace WrapSolidify
{
bool RecordBaseline(int32 Cells, FJsonObject& Out);
FString Compute(const UE::Geometry::FDynamicMesh3& Mesh, int32 Cells, FJsonObject& Out);
}

#pragma once
#include "CoreMinimal.h"
#include "ToolsetRegistry/ToolsetDefinition.h"
#include "SFCDamagePreviewToolset.generated.h"

/** Inspect the production damage material on one captured ship in disposable PIE. */
UCLASS(BlueprintType, Hidden)
class USFCDamagePreviewToolset : public UToolsetDefinition {
    GENERATED_BODY()
public:
    /** Apply original damage through the existing adapter. No assets or settings are saved.
     * @param Tier Use -1 for undamaged, 0 light, 1 medium, 2 heavy. Lower values also demonstrate repair.
     * @param Manifest Absolute existing sfc.damage-originals.v1 manifest for original game maps.
     * @return JSON with success/error and applied damage state. Requires one captured ship in PIE.
     */
    UFUNCTION(meta=(AICallable), Category="SFC Development")
    static FString SetDamageLevel(int32 Tier, const FString& Manifest);

    /** Enable mouse-drag orbit and wheel zoom for the one-ship PIE preview only.
     * @param Enabled Enable or remove the temporary preview input handler.
     * @return Status text. Never changes the saved profile or original source camera matrices.
     */
    UFUNCTION(meta=(AICallable), Category="SFC Development")
    static FString EnableCameraOrbit(bool Enabled);
};

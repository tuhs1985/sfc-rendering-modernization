#pragma once
#include "CoreMinimal.h"
#include "ToolsetRegistry/ToolsetDefinition.h"
#include "SFCDamagePreviewToolset.generated.h"

/** Inspect the prepared ship layout or original SFC fallback in disposable PIE. */
UCLASS(BlueprintType, Hidden)
class USFCDamagePreviewToolset : public UToolsetDefinition {
    GENERATED_BODY()
public:
    /** Apply or repair damage using the layout staged at editor startup. Read damage_source after each call.
     * @param Tier Use -1 for undamaged, 0 light, 1 medium, 2 heavy. Lower values also demonstrate repair.
     * @param Manifest Use auto for the staged originals fallback, or an absolute sfc.damage-originals.v1 manifest.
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

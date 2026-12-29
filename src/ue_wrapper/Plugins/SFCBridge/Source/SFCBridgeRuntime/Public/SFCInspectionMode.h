#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "HAL/PlatformProcess.h"
#include "SFCInspectionMode.generated.h"
UCLASS()
class SFCBRIDGERUNTIME_API ASFCInspectionMode : public AGameModeBase {
    GENERATED_BODY()
public:
    ASFCInspectionMode();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
    void Fail(const FString& Why);
    void ActivateScene(const FString& Input);
    bool TickSource();
    bool TickRegistry();
    void TickLightingStability();
    UPROPERTY() TObjectPtr<class USFCWorldSubsystem> SceneWorld;
    TSharedPtr<class FSFCDamagePreparation> DamagePreparation;
    bool DamagePreparationStarted=false;
    TSharedPtr<class SWidget> Overlay;
    TSharedPtr<struct FSlateBrush> Brush;
    TSharedPtr<class FSFCStreamCheck> StreamCheck;
    TSharedPtr<class FSFCGameOutput> GameOutput;
    TWeakObjectPtr<class UGameViewportClient> DisabledWorldViewport;
    bool PreviousWorldRenderingDisabled=false;
    TOptional<float> PreviousOffscreenMaxFPS;
    TSharedPtr<class FSFCLiveSource> LiveSource;
    TSharedPtr<class FSFCAssetPreparation> AssetPreparation;
    double RegistryAdmissionSeconds=0,RegistryAdmissionMaxSeconds=0;
    FString SourceInput,SourceMap;
    FProcHandle SourceParent;
    uint32 SourceOwner=0,SourceRevision=0;
    int32 SourceReplayUpdates=0;
    FString DefinitionDirectory;
    TSharedPtr<class FSFCRegistryCheck> RegistryCheck;
    uint32 RegistryDiagnosticCounter=MAX_uint32;
    uint32 RegistryReadinessRecords=0;
    TSharedPtr<class FSFCSceneTiming> RegistryTiming;
    bool RegistryDirty=true,RegistryReadyCapture=false;
    FString OutputDirectory;
    int32 Frame=0, Ticks=0;
    bool Diagnostics=false, Finished=false;
    bool LiveAppearanceCheck=false;
    bool StillLightingCheck=false;
    int32 StillLightingSamples=16;
    FString StillLightingPasses;
    uint32 LiveProbeRevision=0,LiveProbeFrames=0,LiveProbeImages=0;
    bool ShadowCheck=false, ShadowSecondPass=false;
    TArray<FColor> ShadowPixels;
    double Started=0, ReadySeconds=0;
};

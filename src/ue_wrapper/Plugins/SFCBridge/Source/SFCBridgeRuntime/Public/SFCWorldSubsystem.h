#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "SFCSceneData.h"
#include "ue_output_membership.h"
#include "source_effect_light_view.h"
#include "source_damage_view.h"
#include "damage_transition.h"
#include "break_illumination.h"
#include "SFCWorldSubsystem.generated.h"
UCLASS()
class SFCBRIDGERUNTIME_API USFCWorldSubsystem : public UWorldSubsystem {
    GENERATED_BODY()
public:
    bool Start(class USFCSessionSubsystem* Session,int32 Frame,bool Procedural,bool SharedOwner,FString& Error);
    bool Apply(int32 Frame);
    bool ApplySourceFrame(const FSFCFrame& Frame);
    bool StartRegistry(class USFCSessionSubsystem* Session,const FSFCFrame& Camera,FString& Error);
    bool Synchronize(const struct FSFCSourceSnapshot& Snapshot,FString& Error);
    bool PrepareDiagnosticOwner(const struct FSFCSourceInstance& Instance,const SFCSource::Point& Offset,FString& Error);
    bool PrepareDiagnosticCohort(const struct FSFCSourceSnapshot& Snapshot,const SFCSource::Point& Offset,sfc_ue_export::Membership& Members,FString& Error);
    class UTextureRenderTarget2D* CaptureOwnerIndices(FString& Error);
    int32 EligibleCount()const;
    int32 ActualMeshCount()const;
    int32 RetiredOwners=0;
    int32 CaptureCalls=0;
    void Capture();
    void ApplyLiveAppearance(uint32 Changes);
    void UpdateWeaponLights(const struct FSFCSourceSnapshot& Snapshot,const SFCSource::Point& Offset);
    TSharedPtr<class FJsonObject> WeaponLightReceipt()const;
    bool SetDamageFixture(int32 Tier,const FString& Manifest,FString& Error);
    TSharedPtr<class FJsonObject> DamageReceipt()const;
    bool AppearanceSession(const class USFCSessionSubsystem* Session)const{return Source.Get()==Session;}
    class UTextureRenderTarget2D* CaptureDiagnosticDepth();
    class UTextureRenderTarget2D* CapturePersistentDepth();
    bool EnsureCaptureExtent(int32 Frame,FString& Error);
    bool EnsureSourceExtent(const FSFCFrame& Frame,FString& Error,uint32 SpatialPercent=100,FIntPoint Allocation=FIntPoint::ZeroValue);
    bool RenderReady() const;
    void Stop();
    bool PrepareShadowFixture();
    bool PrepareIndirectFixture(FString& Error);
    TSharedPtr<class FJsonObject> IndirectProbeReceipt()const;
    void SetIndirectViewAway(bool Away);
    bool PrepareLightingStabilityProbe();
    bool ReadDiagnosticLightingHistory(const FString& Folder,int32 Tick,FString& Error);
    void SetFixtureShadows(bool Enabled);
    virtual void Deinitialize() override;
    class UTextureRenderTarget2D* Target() const { return Output; }
    int32 TransformUpdates=0, BuiltVertices=0;
    double TransformSeconds=0;
    bool SharedGeometry=false;
    int32 IdentityCount() const { return OwnerSlots.Num(); }
private:
    bool InitializeCapture(class USFCSessionSubsystem* Session,const FSFCFrame& Camera,FString& Error);
    bool ApplyCamera(const FSFCFrame& Frame);
    class USceneCaptureComponent2D* NumericCapture(class UTextureRenderTarget2D* Target,bool Ownership);
    struct FInstance {uint32 Requested=0,Applied=0;FString Content,SurfaceLayoutKey;bool Eligible=false,OwnMaterials=false,SurfaceBound=false;
        int32 DamageTier=INT32_MIN,DamageFamily=INDEX_NONE,FixedBreakDamageFamily=INDEX_NONE;uint32 DamageGeneration=0;
        uint32 BreakParent=0;
        SFCSource::Matrix LastBreakPose{};
        bool HasBreakPose=false,PowerApplied=false;
        FSFCDamageProjection DamageProjection;
        sfc_source_damage::State DamageSource{};
        sfc_ue_damage::Transition DamageBlend;int32 DamageBlendFamily=INDEX_NONE;};
    void BindOwnerMaterials(class UStaticMeshComponent* Component,const struct FSFCRetainedAsset& Asset,FInstance& State);
    void ApplyOwnerDamage(class UStaticMeshComponent* Component,const struct FSFCSourceInstance& Input,FInstance& State);
    void ApplyDamageWeights(class UStaticMeshComponent* Component,const FInstance& State);
    void AdvanceDamageTransitions();
    void RecordDamage(const struct FSFCSourceInstance& Input,const FInstance& State,bool Qualified,int32 MaterialsUpdated);
    void FinishDamageTelemetry();
    uint32 DamageSourceFrame=0;
    uint64 DamageSourceSequence=0,DamageTelemetryBytes=0,DamageTelemetryEvents=0,DamageTelemetryDropped=0;
    struct FPowerGroup {
        sfc_break_light::Clock Clock;
        uint32 Expected=0,Retired=0;
        TMap<uint32,float> Gains;
    };
    TMap<uint32,FPowerGroup> BreakPower;
    void ApplyBreakPower(int32 Slot);
    TArray<FInstance> Instances;
    TArray<int32> FreeSlots;
    TMap<FSFCOwnerKey,int32> OwnerSlots;
    mutable int32 LastReadinessDiagnostic=INDEX_NONE;
    UPROPERTY() TObjectPtr<class USFCSessionSubsystem> Source;
    UPROPERTY() TArray<TObjectPtr<AActor>> Owners;
    UPROPERTY() TObjectPtr<AActor> CameraOwner;
    UPROPERTY() TObjectPtr<class USceneCaptureComponent2D> Camera;
    UPROPERTY() TObjectPtr<class USceneCaptureComponent2D> NumericCamera;
    UPROPERTY() TObjectPtr<class UTextureRenderTarget2D> Output;
    UPROPERTY() TObjectPtr<class UTextureRenderTarget2D> DiagnosticDepth;
    UPROPERTY() TObjectPtr<class UTextureRenderTarget2D> OwnerIndices;
    UPROPERTY() TObjectPtr<class UMaterialInterface> OwnerIndexMaterial;
    UPROPERTY() TArray<TObjectPtr<AActor>> AppearanceLights;
    UPROPERTY() TObjectPtr<AActor> WeaponLightOwner;
    UPROPERTY() TArray<TObjectPtr<class UPointLightComponent>> WeaponLights;
    sfc_source_lights::Frame WeaponLightFrame{};
    SFCSource::Point WeaponLightOffset{0,0,0,0};
    bool WeaponLightFrameReady=false;
    void ApplyWeaponLights();
    UPROPERTY() TArray<TObjectPtr<AActor>> FixtureActors;
    UPROPERTY() TObjectPtr<class UDirectionalLightComponent> FixtureLight;
    FTransform IndirectView;
    bool IndirectProbeTiming=false;
    TArray<double> IndirectGpuMilliseconds;
};

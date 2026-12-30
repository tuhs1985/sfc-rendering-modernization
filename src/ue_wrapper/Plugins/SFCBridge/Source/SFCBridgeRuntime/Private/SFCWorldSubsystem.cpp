#include "SFCWorldSubsystem.h"
#include "ue_capture_layout.h"
#include "Dom/JsonObject.h"
#include "SFCAppearance.h"
#include "SFCSessionSubsystem.h"
#include "SFCLiveSource.h"
#include "Engine/World.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Materials/Material.h"
#include "RenderUtils.h"
#include "RenderingThread.h"
#include "Dom/JsonObject.h"
#include "Misc/CommandLine.h"
#include "HAL/IConsoleManager.h"
#include "RHICommandList.h"
#include "Modules/ModuleManager.h"
namespace {
FMatrix Matrix(const SFCSource::Matrix& M) {
    FMatrix R; for(int i=0;i<4;++i) for(int j=0;j<4;++j) R.M[i][j]=M[i][j]; return R;
}
}
bool USFCWorldSubsystem::InitializeCapture(USFCSessionSubsystem* Session,const FSFCFrame& F,FString& Error){
    if(Camera||!Session){Error=TEXT("Invalid capture activation");return false;}Source=Session;
    Output=NewObject<UTextureRenderTarget2D>(this);
    Output->ClearColor=FLinearColor::Black;
    // Reference preserves source bytes; lit final colour is display-encoded SDR.
    // The target stays UNORM so hardware does not apply a second conversion.
    Output->TargetGamma=SFCAppearance().Lit()?2.2f:1.0f;
    Output->InitCustomFormat(F.Viewport[2],F.Viewport[3],PF_B8G8R8A8,true); Output->UpdateResourceImmediate(true);
    CameraOwner=GetWorld()->SpawnActor<AActor>();
    Camera=NewObject<USceneCaptureComponent2D>(CameraOwner); CameraOwner->SetRootComponent(Camera); Camera->RegisterComponent();
    Camera->TextureTarget=Output; Camera->CaptureSource=SCS_SceneColorHDR;
    Camera->bCaptureEveryFrame=false; Camera->bCaptureOnMovement=false;
    Camera->bAlwaysPersistRenderingState=true;
    Camera->PrimitiveRenderMode=ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
    Camera->ShowFlags.SetAntiAliasing(false); Camera->ShowFlags.SetAtmosphere(false);
    Camera->ShowFlags.SetFog(false); Camera->ShowFlags.SetPostProcessing(false);
    SFCApplyAppearance(Camera);
    SFCCreateAppearanceLights(GetWorld(),AppearanceLights);
    Camera->MaxViewDistanceOverride=sfc_ue_units::Length(10000000); Camera->bUseCustomProjectionMatrix=true;
    if(!ApplyCamera(F)){Error=TEXT("Source camera cannot be represented");Stop();return false;}return true;
}
bool USFCWorldSubsystem::StartRegistry(USFCSessionSubsystem* Session,const FSFCFrame& Frame,FString& Error){
    if(!InitializeCapture(Session,Frame,Error))return false;++Session->WorldActivations;return true;
}
bool USFCWorldSubsystem::ApplyCamera(const FSFCFrame& Frame){
    if(!Camera||!CameraOwner||!SFCSource::ValidAffine(Frame.View))return false;
    const FMatrix M=Matrix(SFCSource::ToUERow(SFCSource::InverseAffine(Frame.View)));const FTransform Pose(M);
    if(!Pose.ToMatrixWithScale().Equals(M,1e-4))return false;
    CameraOwner->SetActorTransform(Pose,false,nullptr,ETeleportType::TeleportPhysics);
    Camera->CustomProjectionMatrix=Matrix(SFCSource::ProjectionToUERow(Frame.Projection));return true;
}
bool USFCWorldSubsystem::Start(USFCSessionSubsystem* Session,int32 Frame,bool Procedural,bool SharedOwner,FString& Error) {
    if(!Owners.IsEmpty()||!Session||!Session->Mesh()||!Session->Data().Frames.IsValidIndex(Frame)) { Error=TEXT("Invalid world activation"); return false; }
    const auto& Data=Session->Data();const auto& F=Data.Frames[Frame];
    if(!InitializeCapture(Session,F,Error))return false;
    for(int n=0;n<(SharedOwner?2:1);++n) {
        FSFCOwnerKey Key; Key.Session=Data.Session; Key.Epoch=Data.OwnerEpoch+n;
        if(Data.FragmentRelationship.IsValid()) {
            Key.FragmentIndex=Data.FragmentRelationship->GetIntegerField(TEXT("index"));
            // Production child epochs already identify each lifetime. Older
            // probe replay may additionally supply a qualified visual epoch.
            Data.FragmentRelationship->TryGetNumberField(TEXT("visual_epoch"),Key.VisualEpoch);
        }
        // n==1 is an explicitly synthetic diagnostic owner, never a captured ship claim.
        if(OwnerSlots.Contains(Key)) { Error=TEXT("Duplicate owner admission"); Stop(); return false; }
        OwnerSlots.Add(Key,Owners.Num());
        AActor* Actor=GetWorld()->SpawnActor<AActor>(); Owners.Add(Actor);
        UMeshComponent* Component=nullptr;
        if(!Procedural) {
            auto* Mesh=NewObject<UStaticMeshComponent>(Actor); Component=Mesh;
            Mesh->SetStaticMesh(Source->Mesh()); BuiltVertices=Data.Corners.Num();
        } else {
            auto* Mesh=NewObject<UProceduralMeshComponent>(Actor); Component=Mesh;
            for(int g=0;g<Data.Groups.Num();++g) {
                const auto& G=Data.Groups[g]; TMap<int32,int32> Remap;
                TArray<FVector> Positions,Normals; TArray<FVector2D> UV; TArray<int32> Indices;
                for(int i=G.First;i<G.First+G.Count;++i) {
                    const int32 SourceCorner=Data.Indices[G.First+SFCSource::TriangleIndexOffset(i-G.First)]; int32* Found=Remap.Find(SourceCorner);
                    int32 V;
                    if(Found) V=*Found;
                    else {
                        V=Positions.Num(); Remap.Add(SourceCorner,V);
                        const auto& C=Data.Corners[SourceCorner]; const auto& P=Data.Positions[C.Position];
                        Positions.Add(FVector(sfc_ue_units::Length(-P.Z),sfc_ue_units::Length(P.X),sfc_ue_units::Length(P.Y))); Normals.Add(FVector(-C.Normal.Z,C.Normal.X,C.Normal.Y)); UV.Add(FVector2D(C.UV));
                    }
                    Indices.Add(V);
                }
                BuiltVertices+=Positions.Num();
                Mesh->CreateMeshSection_LinearColor(g,Positions,Indices,Normals,UV,TArray<FLinearColor>(),TArray<FProcMeshTangent>(),false);
            }
        }
        Actor->SetRootComponent(Component); Component->SetMobility(EComponentMobility::Movable);
        Component->SetCollisionEnabled(ECollisionEnabled::NoCollision); Component->SetCastShadow(true);
        for(int g=0;g<Data.Groups.Num();++g) Component->SetMaterial(g,Source->Materials()[g]);
        Component->RegisterComponent(); Camera->ShowOnlyComponent(Component);
    }
    SharedGeometry=!Procedural&&Owners.Num()==2&&
        Cast<UStaticMeshComponent>(Owners[0]->GetRootComponent())->GetStaticMesh()==Cast<UStaticMeshComponent>(Owners[1]->GetRootComponent())->GetStaticMesh();
    ++Source->WorldActivations;
    return Apply(Frame);
}
bool USFCWorldSubsystem::Apply(int32 Frame) {
    if(!Source||!Source->Data().Frames.IsValidIndex(Frame)||!Camera) return false;
    return ApplySourceFrame(Source->Data().Frames[Frame]);
}
bool USFCWorldSubsystem::ApplySourceFrame(const FSFCFrame& F) {
    const double Start=FPlatformTime::Seconds();
    if(!Source||!Camera)return false;
    // Matrices are transposed only at the UE boundary; no camera-baked vertices.
    const FMatrix Model=Matrix(SFCSource::ToUERow(F.Model));
    const FMatrix CameraWorld=Matrix(SFCSource::ToUERow(SFCSource::InverseAffine(F.View)));
    const FTransform Pose(Model), CameraPose(CameraWorld);
    if(!Pose.ToMatrixWithScale().Equals(Model,1e-4)||!CameraPose.ToMatrixWithScale().Equals(CameraWorld,1e-4)) return false;
    for(int n=0;n<Owners.Num();++n) {
        FTransform P=Pose;
        if(n) P.AddToTranslation(FVector(0,sfc_ue_units::Length(40),0)); // Explicit diagnostic owner, not another captured ship.
        Owners[n]->SetActorTransform(P,false,nullptr,ETeleportType::TeleportPhysics);
    }
    CameraOwner->SetActorTransform(CameraPose,false,nullptr,ETeleportType::TeleportPhysics);
    Camera->CustomProjectionMatrix=Matrix(SFCSource::ProjectionToUERow(F.Projection));
    ++TransformUpdates; TransformSeconds+=FPlatformTime::Seconds()-Start; return true;
}
void USFCWorldSubsystem::ApplyLiveAppearance(uint32 Changes){
    if(!Camera)return;
    if(Changes&(1|4|32))SFCApplyAppearance(Camera);
    if(Changes&1)SFCCreateAppearanceLights(GetWorld(),AppearanceLights);
    if(Changes&4)ApplyWeaponLights();
    if(Changes&(2|8))for(const auto& Pair:OwnerSlots){
        // The standalone viewer can receive its first edit before the damage
        // fixture has created instance state. Base materials are already live.
        if(!Instances.IsValidIndex(Pair.Value)||!Owners.IsValidIndex(Pair.Value))continue;
        auto& State=Instances[Pair.Value];auto* Actor=Owners[Pair.Value].Get();
        auto* Component=Actor?Cast<UStaticMeshComponent>(Actor->GetRootComponent()):nullptr;
        const auto* Asset=Source?Source->Asset(State.Content):nullptr;
        if(Component&&Asset&&State.OwnMaterials){
            const auto Damage=State.DamageSource;BindOwnerMaterials(Component,*Asset,State);
            FSFCSourceInstance Input;Input.Owner=Pair.Key.Epoch;Input.Revision=State.Applied;Input.Damage=Damage;
            ApplyOwnerDamage(Component,Input,State);
            if(auto* Group=BreakPower.Find(State.BreakParent)){
                Group->Gains.Reset();
                ApplyBreakPower(Pair.Value);
            }
        }
    }
}
void USFCWorldSubsystem::Capture() {
    if(!Camera)return;
    AdvanceDamageTransitions();
    ++CaptureCalls;
    if(!IndirectProbeTiming||IndirectGpuMilliseconds.Num()>=150){Camera->CaptureScene();return;}
    // Isolated diagnostic only: GPU timestamps bracket the native capture.
    // Blocking collection is deliberately excluded from normal gameplay.
    struct FQueries{FRenderQueryRHIRef Begin,End;};
    const auto Q=MakeShared<FQueries,ESPMode::ThreadSafe>();
    ENQUEUE_RENDER_COMMAND(SFCIndirectStart)([Q](FRHICommandListImmediate& Cmd){
        Q->Begin=RHICreateRenderQuery(RQT_AbsoluteTime);Q->End=RHICreateRenderQuery(RQT_AbsoluteTime);
        Cmd.EndRenderQuery(Q->Begin);
    });
    Camera->CaptureScene();
    ENQUEUE_RENDER_COMMAND(SFCIndirectEnd)([Q](FRHICommandListImmediate& Cmd){Cmd.EndRenderQuery(Q->End);});
    FlushRenderingCommands();uint64 A=0,B=0;
    if(RHIGetRenderQueryResult(Q->Begin,A,true)&&RHIGetRenderQueryResult(Q->End,B,true)&&B>=A)
        IndirectGpuMilliseconds.Add(double(B-A)/1000.0); // AbsoluteTime is microseconds.
}
bool USFCWorldSubsystem::EnsureCaptureExtent(int32 Frame,FString& Error){
    if(!Source||!Source->Data().Frames.IsValidIndex(Frame)||!Output){Error=TEXT("Missing capture extent source");return false;}
    return EnsureSourceExtent(Source->Data().Frames[Frame],Error);
}
bool USFCWorldSubsystem::EnsureSourceExtent(const FSFCFrame& Frame,FString& Error,uint32 SpatialPercent,FIntPoint Allocation){
    if(!Output){Error=TEXT("Missing capture target");return false;}
    const auto& View=Frame.Viewport;
    if(View[2]!=FMath::FloorToDouble(View[2])||View[3]!=FMath::FloorToDouble(View[3])){Error=TEXT("Fractional capture extent unsupported");return false;}
    if(View[2]<1||View[3]<1||View[2]>4096||View[3]>4096||SpatialPercent<100||SpatialPercent>200){Error=TEXT("Invalid spatial capture dimensions");return false;}
    const auto Scale=[SpatialPercent](int32 N){return (N*int32(SpatialPercent)+99)/100;};
    const int32 ActiveW=Scale(int32(View[2])),ActiveH=Scale(int32(View[3]));
    int32 W=ActiveW,H=ActiveH;
    if(Allocation!=FIntPoint::ZeroValue){
        if(!Camera||Allocation.X<1||Allocation.Y<1||Allocation.X>4096||Allocation.Y>4096||
            View[0]<0||View[1]<0||View[0]+View[2]>Allocation.X||View[1]+View[3]>Allocation.Y){
            Error=TEXT("Invalid cohort capture rectangle");return false;
        }
        W=Scale(Allocation.X);H=Scale(Allocation.Y);
        // Rebuild from the source on every retry. Numeric captures copy this exact matrix.
        Camera->CustomProjectionMatrix=Matrix(SFCSource::ProjectionToUERow(Frame.Projection));
        sfc_ue_capture::fit_projection(Camera->CustomProjectionMatrix.M,double(ActiveW)/W,double(ActiveH)/H);
    }
    bool Changed=false;
    if(Output->SizeX!=W||Output->SizeY!=H){Output->ResizeTarget(W,H);Changed=true;}
    if(DiagnosticDepth&&(DiagnosticDepth->SizeX!=W||DiagnosticDepth->SizeY!=H)){DiagnosticDepth->ResizeTarget(W,H);Changed=true;}
    if(Changed)return false;
    for(auto* Target:{Output.Get(),DiagnosticDepth.Get()})if(Target){
        auto* Resource=Target->GameThread_GetRenderTargetResource();
        if(!Resource)return false;
        const auto Image=Resource->GetRenderTargetTexture();
        if(!Image.IsValid()||Image->GetSizeXYZ().X!=W||Image->GetSizeXYZ().Y!=H)return false;
    }
    return true;
}
UTextureRenderTarget2D* USFCWorldSubsystem::CapturePersistentDepth() {
    if(!Camera||!Output)return nullptr;
    if(!DiagnosticDepth){
        DiagnosticDepth=NewObject<UTextureRenderTarget2D>(this);
        DiagnosticDepth->ClearColor=FLinearColor::Black;
        DiagnosticDepth->InitCustomFormat(Output->SizeX,Output->SizeY,PF_R32_FLOAT,true);
        DiagnosticDepth->UpdateResourceImmediate(true);
        return nullptr;
    }
    if(!DiagnosticDepth->GameThread_GetRenderTargetResource()->GetRenderTargetTexture().IsValid())return nullptr;
    auto* Numeric=NumericCapture(DiagnosticDepth,false);if(!Numeric)return nullptr;
    Numeric->CaptureScene();
    return DiagnosticDepth;
}
USceneCaptureComponent2D* USFCWorldSubsystem::NumericCapture(UTextureRenderTarget2D* Target,bool Ownership){
    if(!Camera||!CameraOwner||!Target)return nullptr;
    if(!NumericCamera){
        NumericCamera=NewObject<USceneCaptureComponent2D>(CameraOwner);
        NumericCamera->SetupAttachment(Camera);NumericCamera->SetRelativeTransform(FTransform::Identity);
        NumericCamera->bCaptureEveryFrame=false;NumericCamera->bCaptureOnMovement=false;
        // Numeric captures must never update the colour camera's Lumen history.
        // Owner postprocess materials require their own view state (Material.cpp).
        // Keep it separate from the colour camera, with Lumen/lighting disabled.
        NumericCamera->bAlwaysPersistRenderingState=true;NumericCamera->bUseRayTracingIfEnabled=false;
        NumericCamera->RegisterComponent();
    }
    auto* N=NumericCamera.Get();N->TextureTarget=Target;
    N->CaptureSource=Ownership?SCS_FinalColorHDR:SCS_SceneDepth;
    N->PrimitiveRenderMode=Camera->PrimitiveRenderMode;
    N->ShowOnlyComponents=Camera->ShowOnlyComponents;N->ShowOnlyActors=Camera->ShowOnlyActors;
    N->ProjectionType=Camera->ProjectionType;N->FOVAngle=Camera->FOVAngle;N->OrthoWidth=Camera->OrthoWidth;
    N->bUseCustomProjectionMatrix=Camera->bUseCustomProjectionMatrix;N->CustomProjectionMatrix=Camera->CustomProjectionMatrix;
    N->MaxViewDistanceOverride=Camera->MaxViewDistanceOverride;
    N->ShowFlags=Camera->ShowFlags;N->ShowFlags.SetLighting(false);N->ShowFlags.SetSkyLighting(false);
    N->ShowFlags.SetLumenGlobalIllumination(false);N->ShowFlags.SetLumenReflections(false);
    N->ShowFlags.SetScreenSpaceReflections(false);N->ShowFlags.SetPostProcessing(Ownership);
    auto& P=N->PostProcessSettings;P.bOverride_DynamicGlobalIlluminationMethod=true;
    P.DynamicGlobalIlluminationMethod=EDynamicGlobalIlluminationMethod::None;
    P.bOverride_ReflectionMethod=true;P.ReflectionMethod=EReflectionMethod::None;
    P.WeightedBlendables.Array.Reset();if(Ownership)P.AddBlendable(OwnerIndexMaterial,1);
    return N;
}
UTextureRenderTarget2D* USFCWorldSubsystem::CaptureDiagnosticDepth() {
    if(!Camera||!Output) return nullptr;
    DiagnosticDepth=NewObject<UTextureRenderTarget2D>(this);
    DiagnosticDepth->ClearColor=FLinearColor::Black;
    DiagnosticDepth->InitCustomFormat(Output->SizeX,Output->SizeY,PF_R32_FLOAT,true);
    DiagnosticDepth->UpdateResourceImmediate(true);
    FlushRenderingCommands();
    auto* Numeric=NumericCapture(DiagnosticDepth,false);if(!Numeric)return nullptr;
    Numeric->CaptureScene();
    return DiagnosticDepth;
}
bool USFCWorldSubsystem::RenderReady() const {
    auto Ready=[](AActor* Actor) {
        const auto* Mesh=Actor?Cast<UMeshComponent>(Actor->GetRootComponent()):nullptr;
        return !Mesh||(!Mesh->IsPSOPrecaching()&&Mesh->IsRenderStateCreated()&&Mesh->SceneProxy!=nullptr);
    };
    for(int32 i=0;i<Owners.Num();++i) {
        // Pending revisions are intentionally hidden. Their absent scene proxy
        // must not gate unrelated eligible owners or the completed capture.
        if(Instances.IsValidIndex(i)&&!Instances[i].Eligible)continue;
        if(!Ready(Owners[i].Get())) {
        const auto* Mesh=Cast<UMeshComponent>(Owners[i]->GetRootComponent());
        const int32 Code=(i<<3)|(Mesh->IsPSOPrecaching()?1:0)|(Mesh->IsRenderStateCreated()?2:0)|(Mesh->SceneProxy?4:0);
        if(Source&&Source->ArraysChecked&&Code!=LastReadinessDiagnostic) {
            LastReadinessDiagnostic=Code;
            UE_LOG(LogTemp,Display,TEXT("SFC_READY_WAIT owner=%d pso=%d state=%d proxy=%d"),i,Mesh->IsPSOPrecaching(),Mesh->IsRenderStateCreated(),Mesh->SceneProxy!=nullptr);
        }
        return false;
        }
    }
    for(auto Actor:FixtureActors) if(!Ready(Actor.Get())) return false;
    return Instances.IsEmpty()?!Owners.IsEmpty():EligibleCount()>0;
}
bool USFCWorldSubsystem::PrepareShadowFixture() {
    if(!Camera||!IsRayTracingEnabled()||Owners.Num()!=1) return false;
    // Explicit synthetic capability scene, never used as an SFC camera/pose sample.
    Owners[0]->SetActorTransform(FTransform(FRotator::ZeroRotator,FVector(0,0,sfc_ue_units::Length(4))));
    CameraOwner->SetActorLocationAndRotation(FVector(0,0,sfc_ue_units::Length(20)),FRotator(-90,0,0));
    Camera->bUseCustomProjectionMatrix=false; Camera->FOVAngle=70;
    Camera->bUseRayTracingIfEnabled=true;
    Output->ResizeTarget(512,512);
    AActor* Floor=GetWorld()->SpawnActor<AActor>(); FixtureActors.Add(Floor);
    auto* Receiver=NewObject<UProceduralMeshComponent>(Floor); Floor->SetRootComponent(Receiver);
    TArray<FVector> V={FVector(-15,-15,0),FVector(15,-15,0),FVector(15,15,0),FVector(-15,15,0)};
    for(auto& Position:V)Position*=sfc_ue_units::CentimetersPerSource;
    TArray<int32> I={0,1,2,0,2,3,2,1,0,3,2,0};
    TArray<FVector> N; N.Init(FVector(0,0,1),4);
    Receiver->CreateMeshSection_LinearColor(0,V,I,N,TArray<FVector2D>(),TArray<FLinearColor>(),TArray<FProcMeshTangent>(),false);
    auto* Lit=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Bridge/FixtureLit.FixtureLit"));
    if(!Lit) return false;
    Receiver->SetMaterial(0,Lit);
    Receiver->SetCastShadow(false); Receiver->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Receiver->RegisterComponent(); Camera->ShowOnlyComponent(Receiver);
    AActor* Light=GetWorld()->SpawnActor<AActor>(); FixtureActors.Add(Light);
    FixtureLight=NewObject<UDirectionalLightComponent>(Light); Light->SetRootComponent(FixtureLight);
    FixtureLight->SetMobility(EComponentMobility::Movable); FixtureLight->SetIntensity(1);
    FixtureLight->SetCastShadows(true); FixtureLight->SetCastRaytracedShadows(ECastRayTracedShadow::Enabled);
    FixtureLight->RegisterComponent(); Light->SetActorRotation(FRotator(-45,0,0));
    return true;
}
void USFCWorldSubsystem::SetFixtureShadows(bool Enabled) { if(FixtureLight) FixtureLight->SetCastShadows(Enabled); }
bool USFCWorldSubsystem::PrepareIndirectFixture(FString& Error){
    if(!FParse::Param(FCommandLine::Get(),TEXT("SFCDiagnostics"))||!PrepareShadowFixture()){
        Error=TEXT("Indirect fixture requires isolated hardware RT diagnostics");return false;
    }
    int32 GI=0,Reflection=0,Hit=0,Screen=1;
    FParse::Value(FCommandLine::Get(),TEXT("SFCGI="),GI);
    FParse::Value(FCommandLine::Get(),TEXT("SFCReflection="),Reflection);
    FParse::Value(FCommandLine::Get(),TEXT("SFCHitLighting="),Hit);
    FParse::Value(FCommandLine::Get(),TEXT("SFCScreenTraces="),Screen);
    if(GI<0||GI>2||Reflection<0||Reflection>2||Hit<0||Hit>2||Screen<0||Screen>1){Error=TEXT("Invalid indirect probe mode");return false;}
    FixtureLight->SetIntensity(0); // Emission is the only illumination source.
    auto Set=[&](const TCHAR* Name,int32 Value){
        auto* V=IConsoleManager::Get().FindConsoleVariable(Name);
        if(!V){Error=FString(TEXT("Missing indirect CVar: "))+Name;return false;}
        V->Set(Value,ECVF_SetByCode);return V->GetInt()==Value;
    };
    if(!Set(TEXT("r.Lumen.HardwareRayTracing"),1)||!Set(TEXT("r.Lumen.HardwareRayTracing.LightingMode"),Hit)||
       !Set(TEXT("r.Lumen.ScreenProbeGather.ScreenTraces"),Screen)||!Set(TEXT("r.Lumen.Reflections.ScreenTraces"),Screen))return false;
    Camera->ShowFlags.SetGlobalIllumination(true);
    Camera->ShowFlags.SetLumenGlobalIllumination(true);
    Camera->ShowFlags.SetLumenReflections(true);
    Camera->ShowFlags.SetScreenSpaceReflections(true);
    auto& P=Camera->PostProcessSettings;
    P.bOverride_DynamicGlobalIlluminationMethod=true;P.DynamicGlobalIlluminationMethod=static_cast<EDynamicGlobalIlluminationMethod::Type>(GI);
    P.bOverride_ReflectionMethod=true;P.ReflectionMethod=static_cast<EReflectionMethod::Type>(Reflection);
    P.bOverride_LumenRayLightingMode=true;
    P.LumenRayLightingMode=Hit==1?ELumenRayLightingModeOverride::HitLighting:Hit==2?ELumenRayLightingModeOverride::HitLightingForReflections:ELumenRayLightingModeOverride::SurfaceCache;
    // Deliberately synthetic receiver; ship geometry and original maps unchanged.
    auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Bridge/SourceLit.SourceLit"));
    auto* Material=Base?UMaterialInstanceDynamic::Create(Base,this):nullptr;
    if(!Material){Error=TEXT("Missing indirect receiver material");return false;}
    Material->SetScalarParameterValue(TEXT("metallic"),Reflection?1:0);
    Material->SetScalarParameterValue(TEXT("roughness"),Reflection?.02f:.6f);
    Material->SetScalarParameterValue(TEXT("UseEmissionMap"),0);
    Material->SetScalarParameterValue(TEXT("base_multiplier"),.5f);
    auto* Receiver=Cast<UMeshComponent>(FixtureActors[0]->GetRootComponent());
    Receiver->SetMaterial(0,Material);
    auto* Ship=Cast<UMeshComponent>(Owners[0]->GetRootComponent());
    Ship->SetRenderCustomDepth(true);Ship->SetCustomDepthStencilValue(1);
    OwnerIndexMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Bridge/OwnerIndex.OwnerIndex"));
    if(!OwnerIndexMaterial){Error=TEXT("Missing indirect coverage material");return false;}
    IndirectView=CameraOwner->GetActorTransform();IndirectProbeTiming=true;
    return true;
}
bool USFCWorldSubsystem::PrepareLightingStabilityProbe(){
    if(!FParse::Param(FCommandLine::Get(),TEXT("SFCDiagnostics"))||Owners.Num()!=1)return false;
    auto* Mesh=Cast<UMeshComponent>(Owners[0]->GetRootComponent());if(!Mesh)return false;
    Mesh->SetRenderCustomDepth(true);Mesh->SetCustomDepthStencilValue(1);
    OwnerIndexMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Bridge/OwnerIndex.OwnerIndex"));
    for(const auto& Pair:{TPair<const TCHAR*,const TCHAR*>(TEXT("SFCProbeMaxRay="),TEXT("r.Lumen.ScreenProbeGather.MaxRayIntensity")),
                         TPair<const TCHAR*,const TCHAR*>(TEXT("SFCProbeHistory="),TEXT("r.Lumen.ScreenProbeGather.Temporal.MaxFramesAccumulated")),
                         TPair<const TCHAR*,const TCHAR*>(TEXT("SFCProbeTemporal="),TEXT("r.Lumen.ScreenProbeGather.Temporal")),
                         TPair<const TCHAR*,const TCHAR*>(TEXT("SFCProbeReflectionTonemap="),TEXT("r.Lumen.Reflections.DenoiserTonemapRange"))}){
        float Value=0;
        if(FParse::Value(FCommandLine::Get(),Pair.Key,Value)){
            if(!FMath::IsFinite(Value)||Value<0||Value>40)return false;
            const FString Arg=Pair.Key;
            if(Arg==TEXT("SFCProbeHistory=")&&(Value<1||Value>32))return false;
            if(Arg==TEXT("SFCProbeTemporal=")&&Value!=0&&Value!=1)return false;
            if(Arg==TEXT("SFCProbeMaxRay=")&&Value<.1f)return false;
            auto* CVar=IConsoleManager::Get().FindConsoleVariable(Pair.Value);if(!CVar)return false;
            CVar->Set(*FString::Printf(TEXT("%.9g"),Value),ECVF_SetByCode);
        }
    }
    IndirectView=CameraOwner->GetActorTransform(); // Bounded camera-away/return diagnostic.
    IndirectProbeTiming=FParse::Param(FCommandLine::Get(),TEXT("SFCStillLightingTiming"));
    return OwnerIndexMaterial!=nullptr;
}
void USFCWorldSubsystem::SetIndirectViewAway(bool Away){
    if(!IndirectProbeTiming||!CameraOwner)return;
    if(Away)CameraOwner->SetActorRotation(FRotator(90,0,0));
    else CameraOwner->SetActorTransform(IndirectView);
}
TSharedPtr<FJsonObject> USFCWorldSubsystem::IndirectProbeReceipt()const{
    auto R=MakeShared<FJsonObject>();if(!Camera)return R;
    R->SetNumberField(TEXT("gi"),int32(Camera->PostProcessSettings.DynamicGlobalIlluminationMethod));
    R->SetNumberField(TEXT("reflection"),int32(Camera->PostProcessSettings.ReflectionMethod));
    R->SetNumberField(TEXT("ray_lighting_mode"),int32(Camera->PostProcessSettings.LumenRayLightingMode));
    R->SetNumberField(TEXT("final_gather_quality"),Camera->PostProcessSettings.LumenFinalGatherQuality);
    R->SetBoolField(TEXT("persistent_view_state"),Camera->bAlwaysPersistRenderingState);
    R->SetBoolField(TEXT("ray_tracing_capture"),Camera->bUseRayTracingIfEnabled);
    R->SetBoolField(TEXT("temporal_aa"),Camera->ShowFlags.AntiAliasing);
    for(const auto& Pair:{TPair<const TCHAR*,const TCHAR*>(TEXT("hit_lighting"),TEXT("r.Lumen.HardwareRayTracing.LightingMode")),
                         TPair<const TCHAR*,const TCHAR*>(TEXT("screen_traces"),TEXT("r.Lumen.ScreenProbeGather.ScreenTraces")),
                         TPair<const TCHAR*,const TCHAR*>(TEXT("hardware_lumen"),TEXT("r.Lumen.HardwareRayTracing"))})
        if(const auto* V=IConsoleManager::Get().FindConsoleVariable(Pair.Value))R->SetNumberField(Pair.Key,V->GetInt());
    R->SetBoolField(TEXT("history_module_loaded"),FModuleManager::Get().IsModuleLoaded(TEXT("SFCBridgeDiagnostics")));
    for(const auto* Key:{TEXT("r.Lumen.ScreenProbeGather.Temporal"),TEXT("r.Lumen.ScreenProbeGather.Temporal.MaxFramesAccumulated"),TEXT("r.Lumen.ScreenProbeGather.Temporal.ClearHistoryEveryFrame"),TEXT("r.Lumen.ScreenProbeGather.MaxRayIntensity"),TEXT("r.Lumen.Reflections.DenoiserTonemapRange")})
        if(const auto* CVar=IConsoleManager::Get().FindConsoleVariable(Key))R->SetNumberField(Key,CVar->GetFloat());
    R->SetNumberField(TEXT("synthetic_direct_light_intensity"),FixtureLight?FixtureLight->Intensity:-1);
    TArray<TSharedPtr<FJsonValue>> Times;
    for(double T:IndirectGpuMilliseconds)Times.Add(MakeShared<FJsonValueNumber>(T));
    R->SetArrayField(TEXT("capture_gpu_ms"),Times);
    return R;
}
void USFCWorldSubsystem::Stop() {
    FinishDamageTelemetry();
    if(IsValid(WeaponLightOwner))WeaponLightOwner->Destroy();
    WeaponLightOwner=nullptr;WeaponLights.Empty();WeaponLightFrame={};WeaponLightFrameReady=false;
    IndirectProbeTiming=false;IndirectGpuMilliseconds.Empty();
    if(NumericCamera){NumericCamera->TextureTarget=nullptr;NumericCamera->ClearShowOnlyComponents();NumericCamera=nullptr;}
    if(Camera) { Camera->TextureTarget=nullptr; Camera->ClearShowOnlyComponents(); }
    for(auto Owner:Owners) if(IsValid(Owner.Get())) Owner->Destroy(); Owners.Empty();
    BreakPower.Empty();OwnerSlots.Empty();Instances.Empty();FreeSlots.Empty();
    for(auto Actor:AppearanceLights) if(IsValid(Actor.Get())) Actor->Destroy(); AppearanceLights.Empty();
    for(auto Actor:FixtureActors) if(IsValid(Actor.Get())) Actor->Destroy(); FixtureActors.Empty(); FixtureLight=nullptr;
    if(IsValid(CameraOwner)) CameraOwner->Destroy(); CameraOwner=nullptr; Camera=nullptr; Output=nullptr; DiagnosticDepth=nullptr; OwnerIndices=nullptr;OwnerIndexMaterial=nullptr;Source=nullptr;
}
void USFCWorldSubsystem::Deinitialize() { Stop(); Super::Deinitialize(); }

bool USFCWorldSubsystem::Synchronize(const FSFCSourceSnapshot& Snapshot,FString& Error){
    DamageSourceFrame=Snapshot.Frame;DamageSourceSequence=Snapshot.Sequence;
    if(!Source||!Camera){Error=TEXT("Registry world not active");return false;}
    for(uint32 Epoch:Snapshot.Retirements){
        Source->Retire(Epoch);
        for(auto It=OwnerSlots.CreateIterator();It;++It)if(It.Key().Epoch==Epoch){
            const int32 Slot=It.Value();auto* Actor=Owners[Slot].Get();
            if(IsValid(Actor)){
                Camera->RemoveShowOnlyComponent(Cast<UPrimitiveComponent>(Actor->GetRootComponent()));Actor->Destroy();
            }
            const uint32 Parent=Instances[Slot].BreakParent;
            if(auto* Group=BreakPower.Find(Parent)){
                if(++Group->Retired==Group->Expected)BreakPower.Remove(Parent);
            }
            Owners[Slot]=nullptr;Instances[Slot]=FInstance();FreeSlots.Add(Slot);It.RemoveCurrent();++RetiredOwners;
        }
    }
    TArray<int32,TInlineAllocator<16>> PowerSlots;
    TSet<uint32> ActiveParents;
    if(!ApplyCamera(Snapshot.Camera)){Error=TEXT("Invalid coherent registry camera");return false;}
    for(const auto& Input:Snapshot.Instances){
        if(Source->IsRetired(Input.Owner))continue;
        FSFCOwnerKey Key;Key.Session=Source->SessionName();Key.Epoch=Input.Owner;
        int32* Existing=OwnerSlots.Find(Key);int32 Slot=INDEX_NONE;
        if(Existing)Slot=*Existing;
        else{
            if(!FreeSlots.IsEmpty())Slot=FreeSlots.Pop(EAllowShrinking::No);
            else{Slot=Owners.Add(nullptr);Instances.AddDefaulted();}
            OwnerSlots.Add(Key,Slot);
        }
        auto& State=Instances[Slot];State.Requested=Input.Revision;
        if(!Input.PoseQualified){State.Eligible=false;if(Owners[Slot])Owners[Slot]->SetActorHiddenInGame(true);continue;}
        const auto* Binding=Source->Binding(Input.Owner,Input.Revision,Input.Model,Input.Source);
        const auto* Asset=Binding?Source->Asset(Binding->Content):nullptr;
        const FMatrix Model=Matrix(SFCSource::ToUERow(Input.Pose));const FTransform Pose(Model);
        if(!Asset||!Pose.ToMatrixWithScale().Equals(Model,1e-4)){
            State.Eligible=false;if(Owners[Slot])Owners[Slot]->SetActorHiddenInGame(true);continue;
        }
        if(Binding->Fragment.IsValid()&&(Input.Owner&0x80000000u)){
            const auto& Part=Binding->Fragment;
            uint32 Parent=0,Child=0,Index=0,Count=0;
            FString Schema;
            if(Part->TryGetStringField(TEXT("schema"),Schema)&&Schema==TEXT("sfc.break.piece.v1")&&
               Part->TryGetNumberField(TEXT("owner_epoch"),Child)&&Child==Input.Owner&&
               Part->TryGetNumberField(TEXT("parent_owner_epoch"),Parent)&&Parent&&!(Parent&0x80000000u)&&
               Part->TryGetNumberField(TEXT("piece_count"),Count)&&
               Part->TryGetNumberField(TEXT("index"),Index)&&Index<Count){
                auto& Group=BreakPower.FindOrAdd(Parent);
                if(!Group.Expected)Group.Expected=Count;
                if(Group.Expected==Count&&(!State.BreakParent||State.BreakParent==Parent)){
                    Group.Clock.moving|=State.HasBreakPose&&State.LastBreakPose!=Input.Pose;
                    State.LastBreakPose=Input.Pose;State.HasBreakPose=true;State.BreakParent=Parent;
                    PowerSlots.Add(Slot);ActiveParents.Add(Parent);
                }
            }
        }
        const bool SurfaceChanged=State.SurfaceLayoutKey!=Binding->SurfaceLayoutKey;
        if(SurfaceChanged)State.SurfaceLayoutKey=Binding->SurfaceLayoutKey;
        State.FixedBreakDamageFamily=Binding->FixedBreakDamageFamily;State.DamageProjection=Binding->DamageProjection;
        auto* Actor=Owners[Slot].Get();UStaticMeshComponent* Component=nullptr;
        if(!Actor){
            Actor=GetWorld()->SpawnActor<AActor>();Owners[Slot]=Actor;
            Component=NewObject<UStaticMeshComponent>(Actor);Actor->SetRootComponent(Component);
            Component->SetMobility(EComponentMobility::Movable);Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);Component->SetCastShadow(true);
            Component->SetStaticMesh(Asset->Mesh);BindOwnerMaterials(Component,*Asset,State);
            Component->RegisterComponent();Camera->ShowOnlyComponent(Component);
        }else{
            Component=Cast<UStaticMeshComponent>(Actor->GetRootComponent());
            if(Component->GetStaticMesh()!=Asset->Mesh)Component->SetStaticMesh(Asset->Mesh);
            if(SurfaceChanged||State.Content!=Binding->Content||(SFCAppearance().Lit()&&SFCAppearance().Choice(TEXT("damage_projection_mode"))!=TEXT("SFC-derived")&&State.Applied!=Input.Revision))BindOwnerMaterials(Component,*Asset,State);
        }
        Actor->SetActorTransform(Pose,false,nullptr,ETeleportType::TeleportPhysics);Actor->SetActorHiddenInGame(false);
        State.Applied=Input.Revision;State.Content=Binding->Content;State.Eligible=true;
        ApplyOwnerDamage(Component,Input,State);
    }
    // Advance once for the whole event, regardless of child order or count.
    const double Now=FPlatformTime::Seconds();
    for(uint32 Parent:ActiveParents){
        auto& Group=BreakPower.FindChecked(Parent);
        Group.Clock.advance(Now,Group.Clock.moving);
        Group.Clock.moving=false;
        Group.Gains.Reset();
    }
    for(int32 Slot:PowerSlots)ApplyBreakPower(Slot);
    ++TransformUpdates;return true;
}
int32 USFCWorldSubsystem::EligibleCount()const{int32 Count=0;for(const auto& Pair:OwnerSlots)if(Instances.IsValidIndex(Pair.Value)&&Instances[Pair.Value].Eligible)++Count;return Count;}
int32 USFCWorldSubsystem::ActualMeshCount()const{
    TSet<const UStaticMesh*> Meshes;
    for(const auto& Pair:OwnerSlots){const auto* Actor=Owners[Pair.Value].Get();const auto* Component=Actor?Cast<UStaticMeshComponent>(Actor->GetRootComponent()):nullptr;if(Component)Meshes.Add(Component->GetStaticMesh());}
    return Meshes.Num();
}

bool USFCWorldSubsystem::PrepareDiagnosticOwner(const FSFCSourceInstance& Input,const SFCSource::Point& Offset,FString& Error){
    if(!Camera||!Source||!Input.PoseQualified)return false;
    // CaptureScene performs this before rendering. Readiness must see those
    // deferred proxy recreations even when the primary viewport is disabled.
    GetWorld()->SendAllEndOfFrameUpdates();
    const FSFCOwnerKey Key{Source->SessionName(),int64(Input.Owner)};
    const int32* Slot=OwnerSlots.Find(Key);
    if(!Slot||!Instances.IsValidIndex(*Slot)||!Instances[*Slot].Eligible||Instances[*Slot].Applied!=Input.Revision)return false;
    auto* Actor=Owners[*Slot].Get();auto* Component=Actor?Cast<UStaticMeshComponent>(Actor->GetRootComponent()):nullptr;
    if(!Component||!Component->IsRenderStateCreated()||!Component->SceneProxy||Component->IsPSOPrecaching())return false;
    SFCSource::Matrix Shifted;
    if(!SFCSource::DiagnosticWorldOffset(Input.Pose,Offset,Shifted)){Error=TEXT("Invalid diagnostic world offset");return false;}
    const FMatrix Model=Matrix(SFCSource::ToUERow(Shifted));const FTransform Pose(Model);
    if(!Pose.ToMatrixWithScale().Equals(Model,1e-4)){Error=TEXT("Diagnostic transform is not representable");return false;}
    Camera->ClearShowOnlyComponents();Camera->ShowOnlyComponent(Component);
    Actor->SetActorTransform(Pose,false,nullptr,ETeleportType::TeleportPhysics);
    return true;
}


bool USFCWorldSubsystem::PrepareDiagnosticCohort(const FSFCSourceSnapshot& Snapshot,const SFCSource::Point& Offset,sfc_ue_export::Membership& Members,FString& Error){
    Members={};
    if(!Camera||!Source||!Snapshot.SourceCount||Snapshot.SourceCount>sfc_source_view::Owners)return false;
    // CaptureScene performs this before rendering. Readiness must see those
    // deferred proxy recreations even when the primary viewport is disabled.
    GetWorld()->SendAllEndOfFrameUpdates();
    if(!OwnerIndexMaterial)OwnerIndexMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Bridge/OwnerIndex.OwnerIndex"));
    if(!OwnerIndexMaterial){Error=TEXT("Missing cooked owner-index capture material");return false;}
    if(!OwnerIndexMaterial->IsComplete())return false;
    Camera->ClearShowOnlyComponents();
    for(const auto& Input:Snapshot.Instances){
        const FSFCOwnerKey Key{Source->SessionName(),int64(Input.Owner)};const int32* Slot=OwnerSlots.Find(Key);
        if(!Input.PoseQualified||Input.SourceRow>=Snapshot.SourceCount||!Slot||!Instances.IsValidIndex(*Slot)||
           !Instances[*Slot].Eligible||Instances[*Slot].Applied!=Input.Revision)continue;
        auto* Actor=Owners[*Slot].Get();auto* Component=Actor?Cast<UStaticMeshComponent>(Actor->GetRootComponent()):nullptr;
        if(!Component||!Component->IsRenderStateCreated()||!Component->SceneProxy||Component->IsPSOPrecaching())continue;
        SFCSource::Matrix Shifted;
        if(!SFCSource::DiagnosticWorldOffset(Input.Pose,Offset,Shifted)){Error=TEXT("Invalid cohort diagnostic offset");return false;}
        const FMatrix Model=Matrix(SFCSource::ToUERow(Shifted));const FTransform Pose(Model);
        if(!Pose.ToMatrixWithScale().Equals(Model,1e-4))continue;
        if(!sfc_ue_export::include(Members,Input.SourceRow)){Error=TEXT("Duplicate source cohort row");return false;}
        Component->SetRenderCustomDepth(true);Component->SetCustomDepthStencilValue(int32(Input.SourceRow));
        Actor->SetActorTransform(Pose,false,nullptr,ETeleportType::TeleportPhysics);Camera->ShowOnlyComponent(Component);
    }
    return sfc_ue_export::membership_valid(Members,Snapshot.SourceCount);
}
UTextureRenderTarget2D* USFCWorldSubsystem::CaptureOwnerIndices(FString& Error){
    if(!Camera||!Output||!OwnerIndexMaterial)return nullptr;
    if(!OwnerIndices||OwnerIndices->SizeX!=Output->SizeX||OwnerIndices->SizeY!=Output->SizeY){
        OwnerIndices=NewObject<UTextureRenderTarget2D>(this);OwnerIndices->ClearColor=FLinearColor::Black;
        OwnerIndices->InitCustomFormat(Output->SizeX,Output->SizeY,PF_R32_FLOAT,true);OwnerIndices->UpdateResourceImmediate(true);
        return nullptr; // Same asynchronous first-allocation contract as physical depth.
    }
    if(!OwnerIndices->GameThread_GetRenderTargetResource()->GetRenderTargetTexture().IsValid())return nullptr;
    auto* Numeric=NumericCapture(OwnerIndices,true);if(!Numeric)return nullptr;
    Numeric->CaptureScene(); // Same source geometry/pose; separately owned numeric view state.
    return OwnerIndices;
}

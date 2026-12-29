#include "SFCAppearance.h"
#include "ue_scene_units.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Serialization/JsonSerializer.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Engine/TextureCube.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
namespace {
struct Field {const TCHAR* Name;char Type;double Min,Max;const TCHAR* Options;bool Optional;double Default;const TCHAR* DefaultChoice;};
const Field Fields[]={
#include "SFCAppearanceFields.inl"
};
}
bool FSFCAppearance::Lit()const{return Present&&Valid&&Choice(TEXT("shading"))==TEXT("Lit");}
bool FSFCAppearance::RayTracedShadows()const{
    if(!Lit())return false;
    for(int32 I=0;I<2;++I){const FString K=FString::Printf(TEXT("light%d_"),I);
        if(Bool(K+TEXT("enabled"))&&Bool(K+TEXT("shadows"))&&Bool(K+TEXT("raytraced_shadows")))return true;}
    return Bool(TEXT("weapon_lights_enabled"))&&Bool(TEXT("weapon_shadows"));
}
double FSFCAppearance::Number(const FString& K)const{return Values->GetNumberField(K);}
bool FSFCAppearance::Bool(const FString& K)const{return Values->GetBoolField(K);}
FString FSFCAppearance::Choice(const FString& K)const{return Values->GetStringField(K);}
FSFCAppearance SFCParseAppearance(const FString& Text){
    FSFCAppearance P;P.Present=true;P.Valid=false;P.Error=TEXT("Invalid appearance profile");
    TSharedPtr<FJsonObject> Root;
    if(!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Root)||!Root.IsValid()||Root->Values.Num()!=2)return P;
    double Version=0;const TSharedPtr<FJsonObject>* Values=nullptr;
    if(!Root->TryGetNumberField(TEXT("schema_version"),Version)||Version!=1||!Root->TryGetObjectField(TEXT("values"),Values))return P;
    // Only newly optional settings may be absent in existing saved profiles.
    for(const auto& F:Fields)if(F.Optional&&!(*Values)->HasField(F.Name)){
        if(F.Type=='b')(*Values)->SetBoolField(F.Name,F.Default!=0);
        else if(F.Type=='c')(*Values)->SetStringField(F.Name,F.DefaultChoice);
        else (*Values)->SetNumberField(F.Name,F.Default);
    }
    if((*Values)->Values.Num()!=UE_ARRAY_COUNT(Fields))return P;
    for(const auto& F:Fields){
        const auto* Value=(*Values)->Values.Find(F.Name);if(!Value)return P;
        bool OK=false;
        if(F.Type=='n') {double N=0;OK=(*Value)->Type==EJson::Number&&(*Value)->TryGetNumber(N)&&FMath::IsFinite(N)&&N>=F.Min&&N<=F.Max;}
        else if(F.Type=='b')OK=(*Value)->Type==EJson::Boolean;
        else {FString S;TArray<FString> Options;FString(F.Options).ParseIntoArray(Options,TEXT("|"));OK=(*Value)->Type==EJson::String&&(*Value)->TryGetString(S)&&Options.Contains(S);}
        if(!OK){P.Error=FString(TEXT("Invalid appearance field: "))+F.Name;return P;}
    }
    P.Values=*Values;
    if(P.Number(TEXT("damage_feather_start_percent"))>P.Number(TEXT("damage_feather_percent"))){P.Error=TEXT("Damage feather start exceeds stop");return P;}
    if(P.Choice(TEXT("gi_method"))==TEXT("Lumen")&&P.Choice(TEXT("lumen_ray_lighting_mode"))!=TEXT("Hit Lighting")){P.Error=TEXT("Lumen GI requires Hit Lighting for runtime ships");return P;}
    if(P.Bool(TEXT("emissive_enabled"))&&P.Number(TEXT("emissive_black"))>=P.Number(TEXT("emissive_white"))){P.Error=TEXT("Invalid emissive levels");return P;}
    if(P.Bool(TEXT("roughness_map_enabled"))&&P.Number(TEXT("roughness_map_black"))>=P.Number(TEXT("roughness_map_white"))){P.Error=TEXT("Invalid roughness map levels");return P;}
    for(int32 I=0;I<2;++I){const FString K=FString::Printf(TEXT("light%d_"),I);
        if(P.Choice(K+TEXT("type"))==TEXT("Spot")&&P.Number(K+TEXT("inner_cone"))>P.Number(K+TEXT("outer_cone"))){P.Error=TEXT("Invalid spot cone angles");return P;}}
    P.Valid=true;P.Error.Empty();return P;
}
static FSFCAppearance& MutableAppearance(){
    static FSFCAppearance Profile=[](){
        FSFCAppearance P;FString Path,Text;
        if(!FParse::Value(FCommandLine::Get(),TEXT("SFCAppearance="),Path))return P;
        P.Present=true;P.Valid=false;P.Error=TEXT("Unreadable or oversized appearance profile");
        const int64 Size=IFileManager::Get().FileSize(*Path);
        if(Size<=0||Size>65536||!FFileHelper::LoadFileToString(Text,*Path))return P;
        return SFCParseAppearance(Text);
    }();return Profile;
}
const FSFCAppearance& SFCAppearance(){return MutableAppearance();}
static uint32 LastChanges=0;
uint32 SFCAppearanceChanges(){return LastChanges;}
bool SFCAcceptLiveAppearance(const FString& Text){
    const auto Candidate=SFCParseAppearance(Text);if(!Candidate.Valid||!SFCAppearance().Present)return false;
    static const FSFCAppearance Initial=SFCAppearance();
    LastChanges=0;
    for(const auto& F:Fields){
        const FString Key=F.Name;
        auto Equal=[&](const FSFCAppearance& A,const FSFCAppearance& B){
            if(F.Type=='n')return A.Number(Key)==B.Number(Key);
            if(F.Type=='b')return A.Bool(Key)==B.Bool(Key);
            return A.Choice(Key)==B.Choice(Key);
        };
        const bool Locked=Key.StartsWith(TEXT("quality_"))||Key.StartsWith(TEXT("damage_surface_"))||(Initial.Choice(TEXT("damage_projection_mode"))==TEXT("Surface stamps")&&Key.StartsWith(TEXT("damage_projection_")))||Key==TEXT("shading")||Key==TEXT("damage_projection_mode")||Key.StartsWith(TEXT("damage_feather_"))||Key.StartsWith(TEXT("damage_roughness_"))||Key.StartsWith(TEXT("roughness_map_"))||
            (Key==TEXT("roughness")&&Initial.Bool(TEXT("roughness_map_enabled")));
        if(Locked&&!Equal(Candidate,Initial))return false;
        if(Equal(Candidate,SFCAppearance()))continue;
        if(Key.StartsWith(TEXT("light"))||Key.StartsWith(TEXT("sky_")))LastChanges|=1;
        else if(Key==TEXT("filter"))LastChanges|=8;
        else if(Key.StartsWith(TEXT("damage_projection_")))LastChanges|=2;
        else if(Key.StartsWith(TEXT("emissive_"))||Key.StartsWith(TEXT("tint_"))||Key==TEXT("roughness")||Key==TEXT("specular")||Key==TEXT("metallic")||Key==TEXT("base_multiplier")||Key==TEXT("damage_emissive_strength"))LastChanges|=2;
        else if(Key==TEXT("damage_transition_seconds"))LastChanges|=64;
        else if(Key.StartsWith(TEXT("comparison_")))LastChanges|=16;
        else if(Key.StartsWith(TEXT("raytracing_"))||Key==TEXT("unbuilt_shadow_radius"))LastChanges|=32;
        else LastChanges|=4;
    }
    MutableAppearance()=Candidate;return true;
}
void SFCApplyAppearance(USceneCaptureComponent2D* C){
    const auto& A=SFCAppearance();if(!A.Lit())return;
    C->CaptureSource=SCS_FinalColorLDR;C->ShowFlags.SetPostProcessing(true);
    C->ShowFlags.SetAntiAliasing(false);C->ShowFlags.SetMotionBlur(false);C->ShowFlags.SetBloom(false);
    C->ShowFlags.SetDepthOfField(false);
    C->ShowFlags.SetSkyLighting(A.Bool(TEXT("sky_enabled")));
    const bool GI=A.Choice(TEXT("gi_method"))==TEXT("Lumen"),Reflections=A.Choice(TEXT("reflection_method"))==TEXT("Lumen");
    C->ShowFlags.SetGlobalIllumination(true);C->ShowFlags.SetLumenGlobalIllumination(GI);C->ShowFlags.SetLumenReflections(Reflections);
    C->bUseRayTracingIfEnabled=A.RayTracedShadows()||GI||Reflections;
    static const bool DiagnosticShadowProbe=FParse::Param(FCommandLine::Get(),TEXT("SFCDiagnostics"))&&FParse::Param(FCommandLine::Get(),TEXT("SFCShadowBiasProbe"));
    if(!DiagnosticShadowProbe){
        // Only startup/accepted appearance changes, never capture-loop polling.
        if(auto* Mode=IConsoleManager::Get().FindConsoleVariable(TEXT("r.RayTracing.Culling"))){
            const int32 Value=FCString::Atoi(*A.Choice(TEXT("raytracing_culling")));
            if(Mode->GetInt()!=Value)Mode->Set(Value,ECVF_SetByCode);
        }
        for(const auto& Pair:{TPair<const TCHAR*,const TCHAR*>(TEXT("r.RayTracing.Culling.Radius"),TEXT("raytracing_culling_radius")),
                             TPair<const TCHAR*,const TCHAR*>(TEXT("r.RayTracing.Culling.Angle"),TEXT("raytracing_culling_angle")),
                             TPair<const TCHAR*,const TCHAR*>(TEXT("r.Shadow.UnbuiltWholeSceneDynamicShadowRadius"),TEXT("unbuilt_shadow_radius"))}){
            if(auto* Variable=IConsoleManager::Get().FindConsoleVariable(Pair.Key)){
                const float Value=float(A.Number(Pair.Value));
                if(Variable->GetFloat()!=Value)Variable->Set(*FString::Printf(TEXT("%.9g"),Value),ECVF_SetByCode);
            }
        }
    }
    if(!DiagnosticShadowProbe)if(auto* Bias=IConsoleManager::Get().FindConsoleVariable(TEXT("r.RayTracing.NormalBias"))){
        const float Value=float(A.Number(TEXT("raytracing_normal_bias")));
        if(!FMath::IsNearlyEqual(Bias->GetFloat(),Value,1e-6f))Bias->Set(Value,ECVF_SetByCode);
    }
    auto& P=C->PostProcessSettings;
    P.bOverride_DynamicGlobalIlluminationMethod=true;P.DynamicGlobalIlluminationMethod=GI?EDynamicGlobalIlluminationMethod::Lumen:EDynamicGlobalIlluminationMethod::None;
    P.bOverride_ReflectionMethod=true;P.ReflectionMethod=Reflections?EReflectionMethod::Lumen:EReflectionMethod::None;
    P.bOverride_LumenFinalGatherQuality=true;P.LumenFinalGatherQuality=A.Number(TEXT("lumen_final_gather_quality"));
    P.bOverride_LumenRayLightingMode=true;
    P.LumenRayLightingMode=A.Choice(TEXT("lumen_ray_lighting_mode"))==TEXT("Hit Lighting")?ELumenRayLightingModeOverride::HitLighting:ELumenRayLightingModeOverride::HitLightingForReflections;
    if(GI||Reflections){
        if(auto* V=IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.HardwareRayTracing")))V->Set(1,ECVF_SetByCode);
        // Qualified hardware path; never infer lighting from missing SFC pixels.
        for(const auto* Key:{TEXT("r.Lumen.ScreenProbeGather.ScreenTraces"),TEXT("r.Lumen.Reflections.ScreenTraces")})
            if(auto* V=IConsoleManager::Get().FindConsoleVariable(Key))V->Set(0,ECVF_SetByCode);
    }
    P.bOverride_AutoExposureMethod=true;P.AutoExposureMethod=AEM_Manual;
    P.bOverride_AutoExposureApplyPhysicalCameraExposure=true;P.AutoExposureApplyPhysicalCameraExposure=false;
    P.bOverride_AutoExposureBias=true;P.AutoExposureBias=A.Number(TEXT("exposure"));
    // Calibration must not inherit hidden image effects from engine defaults.
    P.bOverride_AmbientOcclusionIntensity=true;P.AmbientOcclusionIntensity=0;
    P.bOverride_LensFlareIntensity=true;P.LensFlareIntensity=0;
    P.bOverride_SceneFringeIntensity=true;P.SceneFringeIntensity=0;
    P.bOverride_FilmGrainIntensity=true;P.FilmGrainIntensity=0;
    P.bOverride_BloomIntensity=true;P.BloomIntensity=0;
    // Explicit bounded standalone diagnosis only. No profile/default/UI change.
    // Probe receipts compare the same original maps and native coverage on/off.
    if(FParse::Param(FCommandLine::Get(),TEXT("SFCDiagnostics"))&&FParse::Param(FCommandLine::Get(),TEXT("SFCBloomProbe"))){
        C->ShowFlags.SetBloom(true);
        P.bOverride_BloomMethod=true;P.BloomMethod=BM_SOG;
        P.BloomIntensity=3;P.bOverride_BloomThreshold=true;P.BloomThreshold=1;
    }
    P.bOverride_VignetteIntensity=true;P.VignetteIntensity=0;
    P.bOverride_MotionBlurAmount=true;P.MotionBlurAmount=0;
    auto Grade=[&](const TCHAR* Key){double N=A.Number(Key);return FVector4(N,N,N,1);};
    P.bOverride_ColorSaturation=true;P.ColorSaturation=Grade(TEXT("saturation"));
    P.bOverride_ColorContrast=true;P.ColorContrast=Grade(TEXT("contrast"));
    P.bOverride_ColorGamma=true;P.ColorGamma=Grade(TEXT("gamma"));
    P.bOverride_ColorGain=true;P.ColorGain=Grade(TEXT("gain"));
    P.bOverride_ColorOffset=true;double Offset=A.Number(TEXT("offset"));P.ColorOffset=FVector4(Offset,Offset,Offset,0);
}
FVector SFCAppearanceDirection(double Azimuth,double Elevation){
    const double Az=FMath::DegreesToRadians(Azimuth),El=FMath::DegreesToRadians(Elevation);
    // SFC world-Z is up. Convert rays away from the source by the same basis
    // as source world geometry/camera: UE=(-SFC.Z,SFC.X,SFC.Y).
    return FVector(FMath::Sin(El),-FMath::Cos(El)*FMath::Cos(Az),-FMath::Cos(El)*FMath::Sin(Az));
}
void SFCCreateAppearanceLights(UWorld* W,TArray<TObjectPtr<AActor>>& Actors){
    const auto& A=SFCAppearance();if(!A.Lit())return;
    Actors.SetNum(3);
    auto* Sky=IsValid(Actors[2])?Cast<USkyLightComponent>(Actors[2]->GetRootComponent()):nullptr;
    if(!Sky&&A.Bool(TEXT("sky_enabled"))){
        auto* Owner=W->SpawnActor<AActor>();
        if(Owner){
            Actors[2]=Owner;Sky=NewObject<USkyLightComponent>(Owner);Owner->SetRootComponent(Sky);
            Sky->SetMobility(EComponentMobility::Movable);Sky->SourceType=SLS_SpecifiedCubemap;Sky->CubemapResolution=16;
            Sky->bRealTimeCapture=false;Sky->bLowerHemisphereIsBlack=false;Sky->CastShadows=false;
            auto* Cube=UTextureCube::CreateTransient(16,16,PF_B8G8R8A8);
            if(Cube){
                Cube->SRGB=false;Cube->NeverStream=true;auto& Data=Cube->GetPlatformData()->Mips[0].BulkData;
                auto* Pixels=Data.Lock(LOCK_READ_WRITE);FMemory::Memset(Pixels,255,Data.GetBulkDataSize());Data.Unlock();
                Cube->UpdateResource();Sky->Cubemap=Cube;Sky->RegisterComponent();
            }else {Owner->Destroy();Sky=nullptr;Actors[2]=nullptr;}
        }
    }
    if(Sky){Sky->SetVisibility(A.Bool(TEXT("sky_enabled")));Sky->SetIntensity(A.Number(TEXT("sky_intensity")));
        Sky->SetLightColor(FLinearColor(A.Number(TEXT("sky_r")),A.Number(TEXT("sky_g")),A.Number(TEXT("sky_b"))));}
    for(int32 I=0;I<2;++I){
        const FString K=FString::Printf(TEXT("light%d_"),I);
        auto* Owner=IsValid(Actors[I])?Actors[I].Get():nullptr;
        auto* L=Owner?Cast<ULightComponent>(Owner->GetRootComponent()):nullptr;
        if(!A.Bool(K+TEXT("enabled"))){if(L)L->SetVisibility(false);continue;}
        const auto Type=A.Choice(K+TEXT("type"));
        UClass* Desired=Type==TEXT("Directional")?UDirectionalLightComponent::StaticClass():
            Type==TEXT("Spot")?USpotLightComponent::StaticClass():Type==TEXT("Rect")?URectLightComponent::StaticClass():UPointLightComponent::StaticClass();
        if(!L||L->GetClass()!=Desired){
            if(Owner)Owner->Destroy();Owner=W->SpawnActor<AActor>();Actors[I]=Owner;if(!Owner)continue;
            L=NewObject<ULightComponent>(Owner,Desired);Owner->SetRootComponent(L);L->SetMobility(EComponentMobility::Movable);
            L->RegisterComponent();
        }
        L->SetVisibility(true);
        if(auto* D=Cast<UDirectionalLightComponent>(L)){
            D->SetLightSourceAngle(A.Number(K+TEXT("source_angle")));
            D->SetDynamicShadowDistanceMovableLight(A.Number(K+TEXT("shadow_distance")));
        }
        if(auto* S=Cast<USpotLightComponent>(L)){S->SetInnerConeAngle(A.Number(K+TEXT("inner_cone")));S->SetOuterConeAngle(A.Number(K+TEXT("outer_cone")));}
        if(auto* R=Cast<URectLightComponent>(L)){R->SetSourceWidth(sfc_ue_units::Length(A.Number(K+TEXT("width"))));R->SetSourceHeight(sfc_ue_units::Length(A.Number(K+TEXT("height"))));}
        const bool LocalLight=Cast<ULocalLightComponent>(L)!=nullptr;
        if(auto* Local=Cast<ULocalLightComponent>(L)){Local->SetIntensityUnits(ELightUnits::Lumens);Local->SetAttenuationRadius(sfc_ue_units::Length(A.Number(K+TEXT("attenuation"))));}
        if(auto* Point=Cast<UPointLightComponent>(L))Point->SetSourceRadius(sfc_ue_units::Length(A.Number(K+TEXT("source_radius"))));
        L->SetIntensity(LocalLight?sfc_ue_units::LocalLightFlux(A.Number(K+TEXT("intensity"))):A.Number(K+TEXT("intensity")));L->SetLightColor(FLinearColor(A.Number(K+TEXT("r")),A.Number(K+TEXT("g")),A.Number(K+TEXT("b"))));
        L->SetCastShadows(A.Bool(K+TEXT("shadows")));L->SetCastRaytracedShadows(A.Bool(K+TEXT("raytraced_shadows"))?ECastRayTracedShadow::Enabled:ECastRayTracedShadow::Disabled);
        L->SetSpecularScale(A.Number(K+TEXT("specular")));L->SetDiffuseScale(A.Number(K+TEXT("diffuse")));
        Owner->SetActorLocationAndRotation(FVector(sfc_ue_units::Length(-A.Number(K+TEXT("z"))),sfc_ue_units::Length(A.Number(K+TEXT("x"))),sfc_ue_units::Length(A.Number(K+TEXT("y")))),
            SFCAppearanceDirection(A.Number(K+TEXT("azimuth")),A.Number(K+TEXT("elevation"))).Rotation());
    }
}

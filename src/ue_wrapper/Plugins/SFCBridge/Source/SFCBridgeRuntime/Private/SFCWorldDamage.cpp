#include "SFCWorldSubsystem.h"
#include "SFCSessionSubsystem.h"
#include "SFCLiveSource.h"
#include "SFCAppearance.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/Material.h"
#include "Engine/Texture2D.h"
#include "SFCDamagePreparation.h"
#include "SFCDamageUpdate.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Dom/JsonObject.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "Serialization/JsonSerializer.h"

namespace {
double DamageTransitionSeconds(){
    return SFCAppearance().Present?SFCAppearance().Number(TEXT("damage_transition_seconds")):sfc_ue_damage::Transition::Seconds;
}

struct FDamageParameters {
    FName Image,Emission,Roughness,UseEmission,UseRoughness;
    explicit FDamageParameters(int32 Level)
        :Image(*FString::Printf(TEXT("DamageTexture%d"),Level)),
         Emission(*FString::Printf(TEXT("DamageEmissionTexture%d"),Level)),
         Roughness(*FString::Printf(TEXT("DamageRoughnessTexture%d"),Level)),
         UseEmission(*FString::Printf(TEXT("UseDamageEmission%d"),Level)),
         UseRoughness(*FString::Printf(TEXT("UseDamageRoughness%d"),Level)){}
};

const FDamageParameters& DamageParameters(int32 Level){
    static const FDamageParameters Parameters[]={FDamageParameters(0),FDamageParameters(1),FDamageParameters(2)};
    return Parameters[Level];
}
}

void USFCWorldSubsystem::ApplyBreakPower(int32 Slot){
    const auto& A=SFCAppearance();
    auto& State=Instances[Slot];
    if(!State.OwnMaterials||!A.Lit()||!A.Bool(TEXT("emissive_enabled")))return;
    const bool Enabled=A.Bool(TEXT("emissive_break_enabled"));
    if(!Enabled&&!State.PowerApplied)return;
    State.PowerApplied=Enabled;
    auto* Group=BreakPower.Find(State.BreakParent);
    const auto* Asset=Source->Asset(State.Content);
    auto* Component=Cast<UStaticMeshComponent>(Owners[Slot]->GetRootComponent());
    if(!Group||!Asset||!Component)return;
    const FLinearColor Tint(A.Number(TEXT("emissive_tint_r")),A.Number(TEXT("emissive_tint_g")),A.Number(TEXT("emissive_tint_b")));
    const uint32 Seed=HashCombine(GetTypeHash(Source->SessionName()),State.BreakParent);
    for(int32 G=0;G<Asset->IlluminationKeys.Num();++G){
        const uint32 Key=Asset->IlluminationKeys[G];
        if(!Key)continue;
        auto* MID=Cast<UMaterialInstanceDynamic>(Component->GetMaterial(G));
        if(!MID||MID->GetOuter()!=Component)continue;
        const float* Gain=Group->Gains.Find(Key);
        if(!Gain)Gain=&Group->Gains.Add(Key,sfc_break_light::gain(Group->Clock.age,HashCombine(Seed,Key),
            A.Number(TEXT("emissive_break_peak")),A.Number(TEXT("emissive_break_rate")),A.Number(TEXT("emissive_break_duration"))));
        // EmissiveTint affects only the hull, before the independent damage sum.
        MID->SetVectorParameterValue(TEXT("EmissiveTint"),Tint*(Enabled?*Gain:1.f));
    }
}

void USFCWorldSubsystem::BindOwnerMaterials(UStaticMeshComponent* Component,const FSFCRetainedAsset& Asset,FInstance& State){
    const bool Own=SFCAppearance().Lit()&&(State.BreakParent||!Asset.Data.DamageUV.IsEmpty());State.OwnMaterials=Own;
    Component->SetCustomPrimitiveDataVector4f(sfc_ue_damage::Transition::PrimitiveDataIndex,FVector4f(0,0,0,0));
    UTexture2D* Surface=Source?Source->SurfaceMap(State.SurfaceLayoutKey):nullptr;
    UMaterialInterface* ProjectionMaterial=nullptr;
    if(Own&&State.DamageProjection.Qualified){
        const auto Mode=SFCAppearance().Choice(TEXT("damage_projection_mode"));
        if(Mode==TEXT("Surface stamps")&&Surface)ProjectionMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Bridge/SourceLitSurface.SourceLitSurface"));
        else if(Mode==TEXT("Hard-axis"))ProjectionMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Bridge/SourceLitHard.SourceLitHard"));
        else if(Mode==TEXT("Volumetric"))ProjectionMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Bridge/SourceLitVolume.SourceLitVolume"));
        else if(Mode==TEXT("Triplanar"))ProjectionMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Bridge/SourceLitTriplanar.SourceLitTriplanar"));
    }
    State.SurfaceBound=Surface&&ProjectionMaterial&&!Asset.Materials.IsEmpty();
    auto* Lookup=State.SurfaceBound?Source->DamageLookup(State.SurfaceLayoutKey):nullptr;
    const float LookupMode=Lookup?(Source->DamageLookup(State.SurfaceLayoutKey,0)?2.f:1.f):0.f;
    for(int32 G=0;G<Asset.Materials.Num();++G){
        auto* Original=Asset.Materials[G].Get();
        if(!Own||!Original){State.SurfaceBound=false;Component->SetMaterial(G,Original);continue;}
        auto* Parent=ProjectionMaterial?ProjectionMaterial:Original->GetMaterial();
        auto* Instance=Cast<UMaterialInstanceDynamic>(Component->GetMaterial(G));
        if(!Instance||Instance==Original||Instance->GetOuter()!=Component||Instance->GetMaterial()!=Parent->GetMaterial())
            Instance=UMaterialInstanceDynamic::Create(Parent,Component);
        if(!Instance){State.SurfaceBound=false;Component->SetMaterial(G,Original);State.OwnMaterials=false;continue;}
        // UE rejects a dynamic instance as a parent. Copy the small set of
        // overrides from the shared asset MID; keep a static material parent.
        Instance->CopyInterpParameters(Original);Instance->SetScalarParameterValue(TEXT("UseDamage"),0);
        for(int32 Tier=0;Tier<3;++Tier){
            Instance->SetScalarParameterValue(DamageParameters(Tier).UseEmission,0);
        }
        if(ProjectionMaterial&&Surface){
            if(Lookup)Instance->SetTextureParameterValue(TEXT("DamageLookup"),Lookup);
            Instance->SetScalarParameterValue(TEXT("DamageLookupEnabled"),LookupMode);
            Instance->SetTextureParameterValue(TEXT("DamageSurfaceMap"),Surface);
            Instance->SetScalarParameterValue(TEXT("DamageSurfaceMapWidth"),Surface->GetSizeX());
            Instance->SetScalarParameterValue(TEXT("DamageSurfaceMapHeight"),Surface->GetSizeY());
            State.SurfaceBound&=Instance->K2_GetTextureParameterValue(TEXT("DamageSurfaceMap"))==Surface&&
                Instance->K2_GetScalarParameterValue(TEXT("DamageSurfaceMapWidth"))==Surface->GetSizeX()&&
                Instance->K2_GetScalarParameterValue(TEXT("DamageSurfaceMapHeight"))==Surface->GetSizeY();
        }else if(ProjectionMaterial){
            const auto& A=SFCAppearance();const auto& P=State.DamageProjection;
            if(A.Choice(TEXT("damage_projection_mode"))==TEXT("Volumetric")){
                Instance->SetScalarParameterValue(TEXT("DamageEdgeStart"),A.Number(TEXT("damage_feather_start_percent"))*.01);
                Instance->SetScalarParameterValue(TEXT("DamageEdgeStop"),A.Number(TEXT("damage_feather_percent"))*.01);
                Instance->SetScalarParameterValue(TEXT("DamageScorchRoughness"),A.Number(TEXT("damage_roughness_dark")));
            }
            Instance->SetScalarParameterValue(TEXT("DamageFrameScale"),P.Scale);
            Instance->SetVectorParameterValue(TEXT("DamageFrameOffset"),FLinearColor(P.Offset.X,P.Offset.Y,P.Offset.Z));
            Instance->SetScalarParameterValue(TEXT("DamageProjectionTile"),A.Number(TEXT("damage_projection_tile")));
            Instance->SetScalarParameterValue(TEXT("DamageProjectionSharpness"),A.Number(TEXT("damage_projection_sharpness")));
            auto Vector=[&](const TCHAR* Stem){const FString S=Stem;return FLinearColor(A.Number(S+TEXT("x")),A.Number(S+TEXT("y")),A.Number(S+TEXT("z")));};
            Instance->SetVectorParameterValue(TEXT("DamageProjectionRotation"),Vector(TEXT("damage_projection_rotation_")));
            Instance->SetVectorParameterValue(TEXT("DamageProjectionOffset"),Vector(TEXT("damage_projection_offset_")));
            FRandomStream Random(P.Seed);const float Amount=A.Number(TEXT("damage_projection_variation"));
            // Explicit evaluation order keeps XYZ deterministic on all compilers.
            const float X=Random.FRandRange(-Amount,Amount),Y=Random.FRandRange(-Amount,Amount),Z=Random.FRandRange(-Amount,Amount);
            Instance->SetVectorParameterValue(TEXT("DamageProjectionVariation"),FLinearColor(X,Y,Z));
        }
        Component->SetMaterial(G,Instance);
    }
    State.DamageTier=INT32_MIN;State.DamageFamily=INDEX_NONE;State.DamageGeneration=0;
}
void USFCWorldSubsystem::ApplyOwnerDamage(UStaticMeshComponent* Component,const FSFCSourceInstance& Input,FInstance& State){
    State.DamageSource=Input.Damage;if(!State.OwnMaterials||!Source)return;
    int Tier=-1;const bool Fixed=State.FixedBreakDamageFamily>=0&&State.FixedBreakDamageFamily<3;
    const bool Qualified=Fixed||sfc_source_damage::interpret(Input.Damage,Input.Owner,Input.Revision,Tier);
    if(Fixed)Tier=2; // Native indexed draw chooses the heavy pair, not a health scalar.
    const int Family=Fixed?State.FixedBreakDamageFamily:Qualified?int(Input.Damage.family):INDEX_NONE;
    UTexture2D* Primary=Qualified&&Tier>=0?Source->DamageTexture(Family*3+Tier):nullptr;
    const int Applied=Primary?Tier:-1;
    const auto Update=sfc_ue_damage::material_update(State.DamageFamily,State.DamageGeneration,State.DamageTier,
                                                     Family,Source->DamageGeneration,Applied);
    if(Update==sfc_ue_damage::MaterialUpdate::Unchanged)return;
    int32 MaterialsUpdated=0;
    if(Update==sfc_ue_damage::MaterialUpdate::Bind){
        if(State.DamageBlendFamily!=Family){State.DamageBlend={};State.DamageBlendFamily=Family;}
        sfc_ue_damage::LevelTextures<UTexture2D> Textures[3];
        sfc_ue_damage::resolve_levels(Textures,*Source,State.SurfaceLayoutKey,State.SurfaceBound,Family);
        for(int32 G=0;G<Component->GetNumMaterials();++G)if(auto* Material=Cast<UMaterialInstanceDynamic>(Component->GetMaterial(G))){
            if(Material->GetOuter()!=Component)continue;
            for(int32 Level=0;Level<3;++Level){
                const auto& T=Textures[Level];
                const auto& Names=DamageParameters(Level);
                if(T.roughness)Material->SetTextureParameterValue(Names.Roughness,T.roughness);
                Material->SetScalarParameterValue(Names.UseRoughness,T.roughness?1:0);
                if(T.image)Material->SetTextureParameterValue(Names.Image,T.image);
                if(T.emission)Material->SetTextureParameterValue(Names.Emission,T.emission);
                Material->SetScalarParameterValue(Names.UseEmission,T.emission?1:0);
            }
            Material->SetScalarParameterValue(TEXT("UseDamage"),1);
            ++MaterialsUpdated;
        }
    }
    if(Fixed){
        // A newly born fragment starts at its native fixed damage, not clean.
        State.DamageBlend={};if(Applied==2)State.DamageBlend.weights[2]=1;
    }else State.DamageBlend.target(Applied,GetWorld()->GetTimeSeconds(),DamageTransitionSeconds());
    State.DamageBlend.advance(GetWorld()->GetTimeSeconds());ApplyDamageWeights(Component,State);
    State.DamageTier=Applied;State.DamageFamily=Family;State.DamageGeneration=Source->DamageGeneration;
    RecordDamage(Input,State,Qualified,MaterialsUpdated);
}

void USFCWorldSubsystem::ApplyDamageWeights(UStaticMeshComponent* Component,const FInstance& State){
    const auto& W=State.DamageBlend.weights;
    Component->SetCustomPrimitiveDataVector4f(sfc_ue_damage::Transition::PrimitiveDataIndex,FVector4f(W[0],W[1],W[2],0));
}
void USFCWorldSubsystem::AdvanceDamageTransitions(){
    const double Now=GetWorld()->GetTimeSeconds();
    const double Duration=DamageTransitionSeconds();
    for(int32 Slot=0;Slot<Instances.Num();++Slot){
        auto& State=Instances[Slot];
        if(!State.DamageBlend.active||!State.OwnMaterials||!State.Eligible||!Owners.IsValidIndex(Slot)||!Owners[Slot])continue;
        const auto Before=State.DamageBlend.weights;
        State.DamageBlend.set_seconds(Duration,Now);State.DamageBlend.advance(Now);
        if(Before!=State.DamageBlend.weights)if(auto* Component=Cast<UStaticMeshComponent>(Owners[Slot]->GetRootComponent()))ApplyDamageWeights(Component,State);
    }
}

namespace {
FString DamageLogRoot(){
    static const bool Enabled=FParse::Param(FCommandLine::Get(),TEXT("SFCDiagnostics"))&&FParse::Param(FCommandLine::Get(),TEXT("SFCDamageTelemetry"));
    static FString Root;if(Enabled&&Root.IsEmpty())FParse::Value(FCommandLine::Get(),TEXT("SFCOutput="),Root);return Enabled?Root:FString();
}
}
void USFCWorldSubsystem::RecordDamage(const FSFCSourceInstance& Input,const FInstance& State,bool Qualified,int32 MaterialsUpdated){
    const FString Root=DamageLogRoot();if(Root.IsEmpty())return;
    ++DamageTelemetryEvents;
    const FString Text=FString::Printf(TEXT("{\"frame\":%u,\"sequence\":%llu,\"owner\":%u,\"revision\":%u,\"scalar_bits\":%u,\"family\":%u,\"qualified\":%s,\"applied_tier\":%d,\"native_fixed_heavy\":%s,\"applied_family\":%d,\"library_generation\":%u,\"surface_bound\":%s,\"surface_layout_key\":\"%s\",\"materials_updated\":%d,\"observed_seconds\":%.9f}\n"),
        DamageSourceFrame,DamageSourceSequence,Input.Owner,Input.Revision,Input.Damage.scalar,Input.Damage.family,Qualified?TEXT("true"):TEXT("false"),State.DamageTier,State.FixedBreakDamageFamily>=0?TEXT("true"):TEXT("false"),State.DamageFamily,State.DamageGeneration,
        State.SurfaceBound?TEXT("true"):TEXT("false"),*State.SurfaceLayoutKey,MaterialsUpdated,FPlatformTime::Seconds());
    const uint64 Bytes=FTCHARToUTF8(*Text).Length();if(DamageTelemetryBytes+Bytes>2*1024*1024){++DamageTelemetryDropped;return;}
    IFileManager::Get().MakeDirectory(*Root,true);
    if(FFileHelper::SaveStringToFile(Text,*(Root/TEXT("applied-damage.jsonl")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM,&IFileManager::Get(),FILEWRITE_Append))DamageTelemetryBytes+=Bytes;
    else ++DamageTelemetryDropped;
}
void USFCWorldSubsystem::FinishDamageTelemetry(){
    if(!Source)return; // Do not overwrite the final receipt on a second Stop.
    const FString Root=DamageLogRoot();if(Root.IsEmpty())return;
    auto R=DamageReceipt();R->SetNumberField(TEXT("events"),DamageTelemetryEvents);R->SetNumberField(TEXT("bytes"),DamageTelemetryBytes);
    R->SetNumberField(TEXT("dropped"),DamageTelemetryDropped);R->SetNumberField(TEXT("limit_bytes"),2*1024*1024);
    FString Text;FJsonSerializer::Serialize(R.ToSharedRef(),TJsonWriterFactory<>::Create(&Text));
    IFileManager::Get().MakeDirectory(*Root,true);FFileHelper::SaveStringToFile(Text,*(Root/TEXT("damage-summary.json")));
}
TSharedPtr<FJsonObject> USFCWorldSubsystem::DamageReceipt()const{
    auto R=MakeShared<FJsonObject>();TArray<TSharedPtr<FJsonValue>> Rows;
    for(int32 I=0;I<Instances.Num();++I){const auto& S=Instances[I];auto V=MakeShared<FJsonObject>();
        V->SetNumberField(TEXT("slot"),I);V->SetBoolField(TEXT("owner_materials"),S.OwnMaterials);V->SetNumberField(TEXT("tier"),S.DamageTier);
        V->SetNumberField(TEXT("family"),S.DamageFamily);V->SetBoolField(TEXT("transition_active"),S.DamageBlend.active);
        V->SetBoolField(TEXT("native_fixed_heavy"),S.FixedBreakDamageFamily>=0);
        V->SetBoolField(TEXT("damage_rest_qualified"),S.DamageProjection.Qualified);
        V->SetNumberField(TEXT("damage_rest_root"),S.DamageProjection.RootOwner);
        V->SetBoolField(TEXT("surface_bound"),S.SurfaceBound);
        V->SetStringField(TEXT("surface_layout_key"),S.SurfaceLayoutKey);
        TArray<TSharedPtr<FJsonValue>> Weights;for(float Weight:S.DamageBlend.weights)Weights.Add(MakeShared<FJsonValueNumber>(Weight));
        V->SetArrayField(TEXT("weights"),Weights);Rows.Add(MakeShared<FJsonValueObject>(V));}
    R->SetArrayField(TEXT("instances"),Rows);R->SetNumberField(TEXT("geometry_builds"),Source?Source->AssetBuilds:0);
    R->SetNumberField(TEXT("library_generation"),Source?Source->DamageGeneration:0);R->SetNumberField(TEXT("library_seconds"),Source?Source->DamagePreparationSeconds:0);
    R->SetNumberField(TEXT("prepared_channels"),Source?Source->PreparedDamageChannels:0);
    R->SetNumberField(TEXT("generated_channels"),Source?Source->GeneratedDamageChannels:0);
    TArray<TSharedPtr<FJsonValue>> Hashes;
    if(Source)for(const FString& Hash:Source->DamageHashes)Hashes.Add(MakeShared<FJsonValueString>(Hash));
    R->SetArrayField(TEXT("damage_hashes"),Hashes);
    R->SetNumberField(TEXT("transition_seconds"),DamageTransitionSeconds());
    R->SetStringField(TEXT("projection_mode"),SFCAppearance().Lit()?SFCAppearance().Choice(TEXT("damage_projection_mode")):TEXT("SFC-derived"));
    R->SetNumberField(TEXT("mask_feather_percent"),SFCAppearance().Present?SFCAppearance().Number(TEXT("damage_feather_percent")):5);
    R->SetNumberField(TEXT("mask_feather_start_percent"),SFCAppearance().Present?SFCAppearance().Number(TEXT("damage_feather_start_percent")):0);
    R->SetNumberField(TEXT("damage_emissive_strength"),SFCAppearance().Present?SFCAppearance().Number(TEXT("damage_emissive_strength")):1);
    TArray<TSharedPtr<FJsonValue>> RoughRows;
    if(Source)for(int32 I=0;I<9;++I)if(auto* T=Source->DamageRoughnessTexture(I)){
        auto V=MakeShared<FJsonObject>();V->SetNumberField(TEXT("index"),I);V->SetBoolField(TEXT("linear"),!T->SRGB);
        V->SetNumberField(TEXT("width"),T->GetSizeX());V->SetNumberField(TEXT("height"),T->GetSizeY());RoughRows.Add(MakeShared<FJsonValueObject>(V));
    }
    R->SetArrayField(TEXT("roughness_maps"),RoughRows);
    for(const TCHAR* Key:{TEXT("damage_roughness_dark"),TEXT("damage_roughness_bright"),TEXT("damage_roughness_red"),TEXT("damage_roughness_green"),TEXT("damage_roughness_blue")})
        if(SFCAppearance().Present)R->SetNumberField(Key,SFCAppearance().Number(Key));
    return R;
}
bool USFCWorldSubsystem::SetDamageFixture(int32 Tier,const FString& Manifest,FString& Error){
    if(!Source||Owners.IsEmpty()||Tier< -1||Tier>2)return false;
    if(!Source->DamageGeneration){
        FSFCDamagePreparation Load(Manifest); // Only the explicit standalone fixture waits.
        Source->AdmitDamageLibrary(Load.Take());
    }
    const auto* Asset=Source->Asset(Source->Data().Content);
    if(!Asset||Asset->Data.DamageUV.IsEmpty()){Error=TEXT("Damage fixture lacks optional source projection");return false;}
    const auto& Data=Asset->Data;
    const auto* Bound=Source->Binding(Data.OwnerEpoch,Data.Revision,Data.ModelIdentity,Data.SourceIdentity);
    if(!Bound){Error=TEXT("Damage fixture lacks retained source binding");return false;}
    if(Instances.Num()!=Owners.Num())Instances.SetNum(Owners.Num());
    for(int32 I=0;I<Owners.Num();++I){
        auto* Component=Cast<UStaticMeshComponent>(Owners[I]->GetRootComponent());if(!Component)return false;
        auto& State=Instances[I];State.Eligible=true;State.Content=Asset->Data.Content;State.FixedBreakDamageFamily=Bound->FixedBreakDamageFamily;State.DamageProjection=Bound->DamageProjection;
        const bool SurfaceChanged=State.SurfaceLayoutKey!=Bound->SurfaceLayoutKey;
        State.SurfaceLayoutKey=Bound->SurfaceLayoutKey;
        State.Requested=State.Applied=Source->Data().Revision;
        if(SurfaceChanged||!State.OwnMaterials)BindOwnerMaterials(Component,*Asset,State);
        FSFCSourceInstance Input;Input.Owner=Source->Data().OwnerEpoch;Input.Revision=Source->Data().Revision;
        Input.Damage={Input.Owner,Input.Revision,0,0,1};const float Scalar=Tier<0?0.f:(Tier+1)*.25f;
        FMemory::Memcpy(&Input.Damage.scalar,&Scalar,4);ApplyOwnerDamage(Component,Input,State);
        // Standalone pixel fixture only. Live source playback never enters SetDamageFixture.
        double Seconds=0;
        uint32 Parent=0;
        if(Bound->Fragment.IsValid()&&Bound->Fragment->TryGetNumberField(TEXT("parent_owner_epoch"),Parent)&&Parent&&
           FParse::Value(FCommandLine::Get(),TEXT("SFCBreakProbeSeconds="),Seconds)&&Seconds>=0&&Seconds<=10){
            State.BreakParent=Parent;
            auto& Group=BreakPower.FindOrAdd(Parent);
            Group.Clock.age=Seconds;
            Group.Gains.Reset();
            ApplyBreakPower(I);
        }
    }
    return true;
}

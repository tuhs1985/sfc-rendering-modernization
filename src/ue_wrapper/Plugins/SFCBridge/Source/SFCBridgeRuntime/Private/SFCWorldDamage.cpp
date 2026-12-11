#include "SFCWorldSubsystem.h"
#include "SFCSessionSubsystem.h"
#include "SFCLiveSource.h"
#include "SFCAppearance.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/Material.h"
#include "Engine/Texture2D.h"
#include "SFCDamagePreparation.h"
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
}

void USFCWorldSubsystem::BindOwnerMaterials(UStaticMeshComponent* Component,const FSFCRetainedAsset& Asset,FInstance& State){
    const bool Own=SFCAppearance().Lit()&&!Asset.Data.DamageUV.IsEmpty();State.OwnMaterials=Own;
    Component->SetCustomPrimitiveDataVector4f(sfc_ue_damage::Transition::PrimitiveDataIndex,FVector4f(0,0,0,0));
    for(int32 G=0;G<Asset.Materials.Num();++G){
        auto* Original=Asset.Materials[G].Get();
        if(!Own||!Original){Component->SetMaterial(G,Original);continue;}
        auto* Instance=Cast<UMaterialInstanceDynamic>(Component->GetMaterial(G));
        if(!Instance||Instance==Original||Instance->GetOuter()!=Component)
            Instance=UMaterialInstanceDynamic::Create(Original->GetMaterial(),Component);
        if(!Instance){Component->SetMaterial(G,Original);State.OwnMaterials=false;continue;}
        // UE rejects a dynamic instance as a parent. Copy the small set of
        // overrides from the shared asset MID; keep a static material parent.
        Instance->CopyInterpParameters(Original);Instance->SetScalarParameterValue(TEXT("UseDamage"),0);
        for(int32 Tier=0;Tier<3;++Tier){
            Instance->SetScalarParameterValue(*FString::Printf(TEXT("UseDamageEmission%d"),Tier),0);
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
    if(State.DamageTier==Applied&&State.DamageFamily==Family&&State.DamageGeneration==Source->DamageGeneration)return;
    if(Family>=0){
        if(State.DamageBlendFamily!=Family){State.DamageBlend={};State.DamageBlendFamily=Family;}
        for(int32 G=0;G<Component->GetNumMaterials();++G)if(auto* Material=Cast<UMaterialInstanceDynamic>(Component->GetMaterial(G))){
            if(Material->GetOuter()!=Component)continue;
            for(int32 Level=0;Level<3;++Level){
                auto* Image=Source->DamageTexture(Family*3+Level);
                auto* SI=Source->DamageTexture(Family*3+Level,true);
                auto* Rough=Source->DamageRoughnessTexture(Family*3+Level);
                if(Rough)Material->SetTextureParameterValue(*FString::Printf(TEXT("DamageRoughnessTexture%d"),Level),Rough);
                Material->SetScalarParameterValue(*FString::Printf(TEXT("UseDamageRoughness%d"),Level),Rough?1:0);
                if(Image)Material->SetTextureParameterValue(*FString::Printf(TEXT("DamageTexture%d"),Level),Image);
                if(SI)Material->SetTextureParameterValue(*FString::Printf(TEXT("DamageEmissionTexture%d"),Level),SI);
                Material->SetScalarParameterValue(*FString::Printf(TEXT("UseDamageEmission%d"),Level),SI?1:0);
            }
            Material->SetScalarParameterValue(TEXT("UseDamage"),1);
        }
    }
    if(Fixed){
        // A newly born fragment starts at its native fixed damage, not clean.
        State.DamageBlend={};if(Applied==2)State.DamageBlend.weights[2]=1;
    }else State.DamageBlend.target(Applied,GetWorld()->GetTimeSeconds(),DamageTransitionSeconds());
    State.DamageBlend.advance(GetWorld()->GetTimeSeconds());ApplyDamageWeights(Component,State);
    State.DamageTier=Applied;State.DamageFamily=Family;State.DamageGeneration=Source->DamageGeneration;
    RecordDamage(Input,State,Qualified);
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
void USFCWorldSubsystem::RecordDamage(const FSFCSourceInstance& Input,const FInstance& State,bool Qualified){
    const FString Root=DamageLogRoot();if(Root.IsEmpty())return;
    ++DamageTelemetryEvents;
    const FString Text=FString::Printf(TEXT("{\"frame\":%u,\"sequence\":%llu,\"owner\":%u,\"revision\":%u,\"scalar_bits\":%u,\"family\":%u,\"qualified\":%s,\"applied_tier\":%d,\"native_fixed_heavy\":%s,\"applied_family\":%d,\"library_generation\":%u,\"observed_seconds\":%.9f}\n"),
        DamageSourceFrame,DamageSourceSequence,Input.Owner,Input.Revision,Input.Damage.scalar,Input.Damage.family,Qualified?TEXT("true"):TEXT("false"),State.DamageTier,State.FixedBreakDamageFamily>=0?TEXT("true"):TEXT("false"),State.DamageFamily,State.DamageGeneration,FPlatformTime::Seconds());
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
        TArray<TSharedPtr<FJsonValue>> Weights;for(float Weight:S.DamageBlend.weights)Weights.Add(MakeShared<FJsonValueNumber>(Weight));
        V->SetArrayField(TEXT("weights"),Weights);Rows.Add(MakeShared<FJsonValueObject>(V));}
    R->SetArrayField(TEXT("instances"),Rows);R->SetNumberField(TEXT("geometry_builds"),Source?Source->AssetBuilds:0);
    R->SetNumberField(TEXT("library_generation"),Source?Source->DamageGeneration:0);R->SetNumberField(TEXT("library_seconds"),Source?Source->DamagePreparationSeconds:0);
    R->SetNumberField(TEXT("transition_seconds"),DamageTransitionSeconds());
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
    if(Instances.Num()!=Owners.Num())Instances.SetNum(Owners.Num());
    for(int32 I=0;I<Owners.Num();++I){
        auto* Component=Cast<UStaticMeshComponent>(Owners[I]->GetRootComponent());if(!Component)return false;
        auto& State=Instances[I];State.Eligible=true;State.Content=Asset->Data.Content;State.FixedBreakDamageFamily=Asset->Data.FixedBreakDamageFamily;
        State.Requested=State.Applied=Source->Data().Revision;
        if(!State.OwnMaterials)BindOwnerMaterials(Component,*Asset,State);
        FSFCSourceInstance Input;Input.Owner=Source->Data().OwnerEpoch;Input.Revision=Source->Data().Revision;
        Input.Damage={Input.Owner,Input.Revision,0,0,1};const float Scalar=Tier<0?0.f:(Tier+1)*.25f;
        FMemory::Memcpy(&Input.Damage.scalar,&Scalar,4);ApplyOwnerDamage(Component,Input,State);
    }
    return true;
}

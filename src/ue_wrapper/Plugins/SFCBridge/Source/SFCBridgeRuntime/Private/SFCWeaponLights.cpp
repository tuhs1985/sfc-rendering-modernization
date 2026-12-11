#include "SFCWorldSubsystem.h"
#include "SFCLiveSource.h"
#include "SFCAppearance.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Dom/JsonObject.h"

void USFCWorldSubsystem::UpdateWeaponLights(const FSFCSourceSnapshot& Snapshot,const SFCSource::Point& Offset){
    WeaponLightFrameReady=!Snapshot.Instances.IsEmpty()&&Snapshot.EffectLightStatus==sfc_source_lights::Status::Ready&&Snapshot.EffectLights.frame==Snapshot.Frame;
    WeaponLightFrame=WeaponLightFrameReady?Snapshot.EffectLights:sfc_source_lights::Frame{};
    WeaponLightOffset=Offset;ApplyWeaponLights();
}

TSharedPtr<FJsonObject> USFCWorldSubsystem::WeaponLightReceipt()const{
    auto R=MakeShared<FJsonObject>();TArray<TSharedPtr<FJsonValue>> Lights;
    for(int Slot=2;Slot<WeaponLights.Num();++Slot)if(const auto* L=WeaponLights[Slot].Get()){
        auto V=MakeShared<FJsonObject>();const auto P=L->GetComponentLocation();const auto C=L->GetLightColor();
        V->SetNumberField(TEXT("slot"),Slot);V->SetBoolField(TEXT("visible"),L->IsVisible());
        V->SetNumberField(TEXT("intensity"),L->Intensity);V->SetNumberField(TEXT("source_radius_cm"),L->SourceRadius);
        V->SetNumberField(TEXT("attenuation_radius_cm"),L->AttenuationRadius);
        V->SetArrayField(TEXT("position_cm"),{MakeShared<FJsonValueNumber>(P.X),MakeShared<FJsonValueNumber>(P.Y),MakeShared<FJsonValueNumber>(P.Z)});
        V->SetArrayField(TEXT("rgb"),{MakeShared<FJsonValueNumber>(C.R),MakeShared<FJsonValueNumber>(C.G),MakeShared<FJsonValueNumber>(C.B)});
        Lights.Add(MakeShared<FJsonValueObject>(V));
    }
    R->SetNumberField(TEXT("source_frame"),WeaponLightFrame.frame);R->SetBoolField(TEXT("source_ready"),WeaponLightFrameReady);
    R->SetNumberField(TEXT("retained_components"),Lights.Num());R->SetArrayField(TEXT("lights"),Lights);return R;
}

void USFCWorldSubsystem::ApplyWeaponLights(){
    const auto& A=SFCAppearance();
    const bool Enabled=A.Lit()&&A.Bool(TEXT("weapon_lights_enabled"))&&WeaponLightFrameReady;
    for(unsigned Slot=2;Slot<64;++Slot){
        sfc_source_lights::Light Input{};
        bool Active=Enabled&&sfc_source_lights::light(WeaponLightFrame,Slot,Input)==1;
        const float Peak=FMath::Max3(Input.rgb[0],Input.rgb[1],Input.rgb[2]);
        const double Intensity=Peak*(Enabled?A.Number(TEXT("weapon_intensity")):0);
        const auto P=SFCSource::PositionToUE({Input.position[0]+WeaponLightOffset[0],Input.position[1]+WeaponLightOffset[1],Input.position[2]+WeaponLightOffset[2],1});
        Active=Active&&Peak>0&&Intensity>0&&FMath::IsFinite(Intensity)&&Intensity<=MAX_flt;
        for(int I=0;I<3;++I)Active=Active&&FMath::IsFinite(P[I]);
        UPointLightComponent* L=WeaponLights.IsValidIndex(Slot)?WeaponLights[Slot].Get():nullptr;
        if(!Active){if(L)L->SetVisibility(false);continue;}
        if(!L){
            if(!WeaponLightOwner){
                WeaponLightOwner=GetWorld()->SpawnActor<AActor>();
                if(!WeaponLightOwner)return;
                auto* Root=NewObject<USceneComponent>(WeaponLightOwner);WeaponLightOwner->SetRootComponent(Root);
                Root->SetMobility(EComponentMobility::Movable);Root->RegisterComponent();WeaponLights.SetNum(64);
            }
            L=NewObject<UPointLightComponent>(WeaponLightOwner);WeaponLights[Slot]=L;
            L->SetupAttachment(WeaponLightOwner->GetRootComponent());L->SetMobility(EComponentMobility::Movable);
            L->SetUseInverseSquaredFalloff(true);L->SetIntensityUnits(ELightUnits::Nits);
            L->SetSourceLength(0);L->RegisterComponent();
        }
        L->SetWorldLocation(FVector(P[0],P[1],P[2]));
        L->SetLightColor(FLinearColor(Input.rgb[0]/Peak,Input.rgb[1]/Peak,Input.rgb[2]/Peak));
        L->SetSourceRadius(sfc_ue_units::Length(A.Number(TEXT("weapon_source_radius"))));
        L->SetAttenuationRadius(sfc_ue_units::Length(A.Number(TEXT("weapon_attenuation_radius"))));
        L->SetIntensity(Intensity);L->SetCastShadows(A.Bool(TEXT("weapon_shadows")));
        L->SetCastRaytracedShadows(A.Bool(TEXT("weapon_shadows"))?ECastRayTracedShadow::Enabled:ECastRayTracedShadow::Disabled);
        L->SetVisibility(true);
    }
}

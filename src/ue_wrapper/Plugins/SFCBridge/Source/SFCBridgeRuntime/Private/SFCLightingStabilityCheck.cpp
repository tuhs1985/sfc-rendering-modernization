#include "SFCInspectionMode.h"
#include "SFCAppearance.h"
#include "SFCSessionSubsystem.h"
#include "SFCWorldSubsystem.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Serialization/JsonSerializer.h"
#include "RenderingThread.h"
#include "Modules/ModuleManager.h"
#include "Components/SceneCaptureComponent2D.h"
#include "SFCLightingHistoryReader.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SFCLiveSource.h"

void ASFCInspectionMode::TickLightingStability(){
    if(Finished)return;
    static FString DamageManifest;
    static const bool DamageProbe=FParse::Value(FCommandLine::Get(),TEXT("SFCDamageProbe="),DamageManifest);
    if(DamageProbe){
        const int32 Stages[]={-1,0,1,2,1,0,-1};
        const int32 Phase=FMath::Clamp((Ticks-64)/2,0,6);FString Why;
        if(!Diagnostics||!SceneWorld->SetDamageFixture(Stages[Phase],DamageManifest,Why)){Fail(Why.IsEmpty()?TEXT("Invalid damage fixture"):Why);return;}
        if(Ticks>=64){FString Text;FJsonSerializer::Serialize(SceneWorld->DamageReceipt().ToSharedRef(),TJsonWriterFactory<>::Create(&Text));
            IFileManager::Get().MakeDirectory(*OutputDirectory,true);FFileHelper::SaveStringToFile(Text,*(OutputDirectory/FString::Printf(TEXT("damage-%d.json"),Ticks)));}
    }
    // Explicit, bounded standalone adapter fixture. Normal play never reads it.
    static FString WeaponFixture;
    static const bool WeaponProbe=FParse::Value(FCommandLine::Get(),TEXT("SFCWeaponLightProbe="),WeaponFixture);
    if(WeaponProbe){
        static TArray<uint8> Raw;
        if(Raw.IsEmpty()&&!FFileHelper::LoadFileToArray(Raw,*WeaponFixture)){Fail(TEXT("Missing weapon-light fixture"));return;}
        if(!Diagnostics||Raw.Num()!=sizeof(sfc_source_lights::Frame)){Fail(TEXT("Invalid weapon-light fixture"));return;}
        FSFCSourceSnapshot Fixture;FMemory::Memcpy(&Fixture.EffectLights,Raw.GetData(),Raw.Num());
        Fixture.Frame=Fixture.EffectLights.frame;Fixture.EffectLightStatus=sfc_source_lights::Status::Ready;Fixture.Instances.AddDefaulted();
        if(FParse::Param(FCommandLine::Get(),TEXT("SFCWeaponLightOffStep"))&&Ticks>=72)Fixture.EffectLights.gate=0;
        SceneWorld->UpdateWeaponLights(Fixture,{0,0,0,0});
        if(Ticks==64||Ticks==73){
            FString Text;FJsonSerializer::Serialize(SceneWorld->WeaponLightReceipt().ToSharedRef(),TJsonWriterFactory<>::Create(&Text));
            IFileManager::Get().MakeDirectory(*OutputDirectory,true);
            FFileHelper::SaveStringToFile(Text,*(OutputDirectory/FString::Printf(TEXT("weapon-%d.json"),Ticks)));
        }
    }
    static const bool Response=FParse::Param(FCommandLine::Get(),TEXT("SFCStillLightingResponse"));
    if(Response){
        const int32 Next=Ticks+1;
        if(Next==72||Next==88){
            auto Values=MakeShared<FJsonObject>();Values->Values=SFCAppearance().Values->Values;
            Values->SetNumberField(TEXT("emissive_raytraced_multiplier"),Next==72?0:20);
            auto Root=MakeShared<FJsonObject>();Root->SetNumberField(TEXT("schema_version"),1);Root->SetObjectField(TEXT("values"),Values);
            FString Text;FJsonSerializer::Serialize(Root,TJsonWriterFactory<>::Create(&Text));
            if(!SFCAcceptLiveAppearance(Text)){Fail(TEXT("Diagnostic emission step rejected"));return;}
            GetGameInstance()->GetSubsystem<USFCSessionSubsystem>()->ApplyLiveAppearance(SFCAppearanceChanges());
        }
        if(Next==104)SceneWorld->SetIndirectViewAway(true);
        if(Next==108)SceneWorld->SetIndirectViewAway(false);
    }
    SceneWorld->Capture();
    if(!SceneWorld->RenderReady()){Ticks=0;return;}
    ++Ticks;FString Error;
    static const bool HistoryProbe=FParse::Param(FCommandLine::Get(),TEXT("SFCStillLightingHistory"));
    if(HistoryProbe&&(Ticks==1||Ticks==2||Ticks==4||Ticks==8||Ticks==16||Ticks==32||(Ticks>=64&&Ticks<64+StillLightingSamples)))
        if(!SceneWorld->ReadDiagnosticLightingHistory(OutputDirectory,Ticks,Error)){Fail(Error);return;}

    if(Ticks>=64&&Ticks<64+StillLightingSamples){
        IFileManager::Get().MakeDirectory(*OutputDirectory,true);
        auto* Target=SceneWorld->Target();TArray<FColor> Pixels;
        FReadSurfaceDataFlags Flags(RCM_UNorm);Flags.SetLinearToGamma(false);
        if(!Target->GameThread_GetRenderTargetResource()->ReadPixels(Pixels,Flags)||
           !FFileHelper::CreateBitmap(*(OutputDirectory/FString::Printf(TEXT("still-%d"),Ticks)),Target->SizeX,Target->SizeY,Pixels.GetData())){
            Fail(TEXT("Still-lighting readback failed"));return;
        }
    }
    if(StillLightingPasses==TEXT("depth")||StillLightingPasses==TEXT("both"))SceneWorld->CapturePersistentDepth();
    if(StillLightingPasses==TEXT("owner")||StillLightingPasses==TEXT("both"))SceneWorld->CaptureOwnerIndices(Error);
    if(!Error.IsEmpty()){Fail(Error);return;}
    if(Ticks<64+StillLightingSamples)return;
    Finished=true;IFileManager::Get().MakeDirectory(*OutputDirectory,true);
    SceneWorld->CaptureOwnerIndices(Error);FlushRenderingCommands();
    auto* Coverage=SceneWorld->CaptureOwnerIndices(Error);TArray<FLinearColor> Owners;
    if(!Coverage||!Coverage->GameThread_GetRenderTargetResource()->ReadLinearColorPixels(Owners)){Fail(TEXT("Still-lighting coverage failed"));return;}
    TArray<uint8> Mask;Mask.Reserve(Owners.Num());for(const auto& C:Owners)Mask.Add(C.R>.5f?1:0);
    if(!FFileHelper::SaveArrayToFile(Mask,*(OutputDirectory/TEXT("physical-ship-mask.bin")))){Fail(TEXT("Still-lighting coverage save failed"));return;}
    auto Receipt=SceneWorld->IndirectProbeReceipt();
    Receipt->SetStringField(TEXT("passes"),StillLightingPasses);
    Receipt->SetBoolField(TEXT("sky_enabled"),SFCAppearance().Bool(TEXT("sky_enabled")));
    Receipt->SetNumberField(TEXT("sky_intensity"),SFCAppearance().Number(TEXT("sky_intensity")));
    Receipt->SetNumberField(TEXT("samples"),StillLightingSamples);
    FString Json;FJsonSerializer::Serialize(Receipt,TJsonWriterFactory<>::Create(&Json));
    if(!FFileHelper::SaveStringToFile(Json,*(OutputDirectory/TEXT("still-lighting.json")))){Fail(TEXT("Still-lighting receipt failed"));return;}
    FPlatformMisc::RequestExit(false);
}

bool USFCWorldSubsystem::ReadDiagnosticLightingHistory(const FString& Folder,int32 Tick,FString& Error){
    if(!Camera||!FParse::Param(FCommandLine::Get(),TEXT("SFCDiagnostics"))||
       !FParse::Param(FCommandLine::Get(),TEXT("SFCStillLightingProbe"))||
       !FParse::Param(FCommandLine::Get(),TEXT("SFCStillLightingHistory"))){Error=TEXT("History reader requires bounded diagnostic probe");return false;}
    auto* Reader=FModuleManager::LoadModulePtr<ISFCLightingHistoryReader>(TEXT("SFCBridgeDiagnostics"));
    if(!Reader){Error=TEXT("Missing diagnostic history reader module");return false;}
    TArray<uint8> Packed;FIntPoint Extent;TSharedPtr<FJsonObject> Receipt;
    if(!Reader->Read(Camera->GetViewState(0),Packed,Extent,Receipt,Error))return false;
    if(GIsEditor){Error=TEXT("History weight decoder requires unedited packaged fixture");return false;}
    const float UpdateSpeed=Camera->PostProcessSettings.LumenFinalGatherLightingUpdateSpeed;
    const auto* MaxHistory=IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.ScreenProbeGather.Temporal.MaxFramesAccumulated"));
    if(!MaxHistory){Error=TEXT("Missing native history cap");return false;}
    Receipt->SetNumberField(TEXT("final_gather_update_speed"),UpdateSpeed);
    Receipt->SetNumberField(TEXT("effective_max_frames"),FMath::RoundToInt(MaxHistory->GetFloat()/FMath::Sqrt(FMath::Clamp(UpdateSpeed,.5f,8.f))));
    Receipt->SetBoolField(TEXT("packaged_unedited_fixture"),true);
    Receipt->SetNumberField(TEXT("ray_emission_multiplier"),SFCAppearance().Number(TEXT("emissive_raytraced_multiplier")));
    IFileManager::Get().MakeDirectory(*Folder,true);Receipt->SetNumberField(TEXT("tick"),Tick);
    FString Json;FJsonSerializer::Serialize(Receipt.ToSharedRef(),TJsonWriterFactory<>::Create(&Json));
    const auto Prefix=Folder/FString::Printf(TEXT("history-%d"),Tick);
    if(!FFileHelper::SaveStringToFile(Json,*(Prefix+TEXT(".json")))||
       (!Packed.IsEmpty()&&!FFileHelper::SaveArrayToFile(Packed,*(Prefix+TEXT(".bin"))))){Error=TEXT("History evidence write failed");return false;}
    return true;
}

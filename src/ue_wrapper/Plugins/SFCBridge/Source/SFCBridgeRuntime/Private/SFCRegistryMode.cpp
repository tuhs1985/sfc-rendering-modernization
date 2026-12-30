#include "SFCInspectionMode.h"
#include "SFCGameOutput.h"
#include "ue_spatial.h"
#include "SFCLiveSource.h"
#include "SFCAssetPreparation.h"
#include "SFCRegistryCheck.h"
#include "SFCSceneTiming.h"
#include "SFCInspectionView.h"
#include "SFCSessionSubsystem.h"
#include "SFCDamagePreparation.h"
#include "Misc/Parse.h"
#include "Misc/CommandLine.h"
#include "SFCWorldSubsystem.h"
#include "Engine/GameInstance.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Kismet/GameplayStatics.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SConstraintCanvas.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Text/STextBlock.h"
#include "Styling/SlateBrush.h"

#include "Windows/WindowsHWrapper.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include <bcrypt.h>
#include "Windows/HideWindowsPlatformTypes.h"

namespace {
// Immutable, optional copy of an already published fragment definition.
// No file opens, background waits, mesh creation or texture decoding here.
bool ResidentFragment(const FString& SessionName,uint32 Pid,const sfc_source_view::Asset& A,
                      USFCSessionSubsystem* Session,FSFCAssetPreparation::FResult& Result){
    const FString Content=FSFCAssetPreparation::Content(A);
    if(!Session->Asset(Content))return false;
    const FString Name=FString::Printf(TEXT("%s_BRK1_%u_%u"),*SessionName,A.owner,A.revision);
    constexpr uint32 Capacity=65536,Header=36;
    HANDLE Mapping=OpenFileMappingW(FILE_MAP_READ,false,*Name);
    if(!Mapping)return false;
    const auto* View=static_cast<const uint8*>(MapViewOfFile(Mapping,FILE_MAP_READ,0,0,Capacity));
    CloseHandle(Mapping);
    if(!View)return false;
    uint32 Size=0;FMemory::Memcpy(&Size,View,sizeof(Size));
    TArray<uint8> Copy;
    if(Size&&Size<=Capacity-Header)Copy.Append(View+4,Size+32);
    UnmapViewOfFile(View);
    uint8 Hash[32];
    if(Copy.IsEmpty()||BCryptHash(BCRYPT_SHA256_ALG_HANDLE,nullptr,0,Copy.GetData()+32,Size,Hash,32)!=0||
       FMemory::Memcmp(Hash,Copy.GetData(),32))return false;
    const FUTF8ToTCHAR Decoded(reinterpret_cast<const ANSICHAR*>(Copy.GetData()+32),Size);
    const FString Text(Decoded.Length(),Decoded.Get());
    auto& Data=Result.Data;
    if(!LoadSFCPreparedScene(FString(),Data,Result.Error,true,Session->TextureSnapshot(),Result.Images,&Text)||
       Data.Session!=SessionName||Data.SourcePid!=Pid||Data.OwnerEpoch!=A.owner||Data.Revision!=A.revision||
       Data.Content!=Content||Data.ModelIdentity!=A.model||Data.SourceIdentity!=A.source||
       !Data.FragmentRelationship.IsValid()||!Data.DamageProjection.Qualified||Data.SurfaceLayoutKey.IsEmpty()||
       Data.GeometryContent!=Session->Asset(Content)->Data.GeometryContent)return false;
    uint64 Prefix=0;
    for(int32 I=0;I<8;++I)Prefix|=uint64(FCString::Strtoi(*Data.PacketHash.Mid(I*2,2),nullptr,16))<<(8*I);
    if((Prefix?Prefix:1)!=A.replay_hash)return false;
    Result.Descriptor=A;Result.Loaded=true;
    return true;
}
}

bool ASFCInspectionMode::TickRegistry(){
    const uint64 TickStarted=FPlatformTime::Cycles64();
    FString Error;bool Changed=false,Stopped=false;
    if(RegistryTiming){
        RegistryTiming->Poll();
        if(RegistryTiming->Finished()){
            if(!RegistryTiming->Write(GetGameInstance()->GetSubsystem<USFCSessionSubsystem>(),SceneWorld,OutputDirectory,Error)){Fail(Error);return false;}
            FPlatformMisc::RequestExit(false);return true;
        }
    }
    if(!LiveSource->PollScene(Changed,Stopped,Error)){Fail(Error);return false;}
    if(Stopped){FPlatformMisc::RequestExit(false);return true;}
    auto* Session=GetGameInstance()->GetSubsystem<USFCSessionSubsystem>();
    static FString DamageManifest;
    static const bool HasDamage=FParse::Value(FCommandLine::Get(),TEXT("SFCDamageManifest="),DamageManifest);
    if(HasDamage&&!DamagePreparationStarted){DamagePreparation=MakeShared<FSFCDamagePreparation>(DamageManifest);DamagePreparationStarted=true;}
    if(DamagePreparation&&DamagePreparation->Ready()){
        Session->AdmitDamageLibrary(DamagePreparation->Take());DamagePreparation.Reset();
    }
    const auto& Snapshot=LiveSource->Snapshot();
    if(!AssetPreparation)AssetPreparation=MakeShared<FSFCAssetPreparation>();
    for(uint32 Epoch:Snapshot.Retirements){Session->Retire(Epoch);AssetPreparation->CancelOwner(Epoch);}
    auto Completed=AssetPreparation->Collect();
    int32 InlineBudget=4;
    for(const auto& Descriptor:LiveSource->NewAssets()){
        if(Session->IsRetired(Descriptor.owner)){++Session->RegistryLateDiscards;continue;}
        if(GameOutput&&(Descriptor.owner&0x80000000u)&&InlineBudget>0){
            --InlineBudget;
            FSFCAssetPreparation::FResult Ready;
            if(ResidentFragment(SourceMap,LiveSource->Pid(),Descriptor,Session,Ready)){
                Completed.Add(MoveTemp(Ready));continue;
            }
        }
        AssetPreparation->Enqueue(Descriptor);
    }
    for(const auto& Descriptor:LiveSource->SurfaceUpdates()){
        if(!Session->IsRetired(Descriptor.owner))AssetPreparation->Enqueue(Descriptor,true);
    }
    bool Admitted=false;
    // Completed results may be collected out of order; never wait during Tick.
    for(auto& Prepared:Completed){
        const auto& Descriptor=Prepared.Descriptor;
        auto TraceAdmission=[&](const TCHAR* Stage){
            const bool AdmissionProbe=Diagnostics&&FParse::Param(FCommandLine::Get(),TEXT("SFCAdmissionProbe"));
            const bool ReadinessProbe=Diagnostics&&FParse::Param(FCommandLine::Get(),TEXT("SFCReadinessProbe"));
            if((ReadinessProbe||AdmissionProbe)&&RegistryReadinessRecords<128){
                ++RegistryReadinessRecords;
                UE_LOG(LogTemp,Display,TEXT("SFC_ADMISSION_READINESS stage=%s owner=%u revision=%u"),Stage,Descriptor.owner,Descriptor.revision);
                if(AdmissionProbe)FFileHelper::SaveStringToFile(FString::Printf(TEXT("%s owner=%u revision=%u"),Stage,Descriptor.owner,Descriptor.revision),*(OutputDirectory/TEXT("admission-readiness.txt")));
            }
        };
        TraceAdmission(TEXT("definition-loaded"));
        if(Session->IsRetired(Descriptor.owner)){++Session->RegistryLateDiscards;continue;}
        auto& Candidate=Prepared.Data;
        const FString Content=FSFCAssetPreparation::Content(Descriptor);
        if(!Prepared.Warm.IsEmpty()){
            FString Ignored;
            if(Prepared.Loaded&&Candidate.Session==SourceMap&&Candidate.Content==Prepared.Warm&&
               Candidate.SourcePid==LiveSource->Pid()&&!Session->Asset(Candidate.Content)&&
               Session->Binding(Descriptor.owner,Descriptor.revision,Descriptor.model,Descriptor.source)){
                Candidate.OwnerEpoch=Descriptor.owner;Candidate.Revision=Descriptor.revision;
                Candidate.ModelIdentity=Descriptor.model;Candidate.SourceIdentity=Descriptor.source;
                if(Session->Admit(MoveTemp(Candidate),Diagnostics,Ignored,nullptr,true))++AssetPreparation->WarmBuilt;
            }
            continue;
        }
        if(!Prepared.Loaded||Candidate.Session!=SourceMap||Candidate.SourcePid!=LiveSource->Pid()||
           Candidate.OwnerEpoch!=Descriptor.owner||Candidate.Revision!=Descriptor.revision||Candidate.Content!=Content||
           Candidate.ModelIdentity!=Descriptor.model||Candidate.SourceIdentity!=Descriptor.source){
            ++Session->RegistryAssetRejected;
            if(Diagnostics)FFileHelper::SaveStringToFile(Prepared.Error.IsEmpty()?TEXT("Source definition/catalog identity mismatch"):Prepared.Error,*(OutputDirectory/TEXT("registry-admission-error.txt")));
            continue;
        }
        TraceAdmission(Prepared.SurfaceUpdate?TEXT("surface-update"):TEXT("asset-build"));
        const double AdmissionStart=FPlatformTime::Seconds();
        bool RetryImages=false;
        bool Deferred=false;
        if(!Prepared.SurfaceUpdate&&Candidate.FragmentRelationship.IsValid()){
            if(Session->Asset(Content))++AssetPreparation->WarmHits;else ++AssetPreparation->WarmMisses;
        }
        const bool Accepted=Prepared.SurfaceUpdate?Session->AdmitSurface(Candidate,Diagnostics,Error,&Deferred):Session->Admit(MoveTemp(Candidate),Diagnostics,Error,&RetryImages);
        const double AdmissionSeconds=FPlatformTime::Seconds()-AdmissionStart;
        RegistryAdmissionSeconds+=AdmissionSeconds;RegistryAdmissionMaxSeconds=FMath::Max(RegistryAdmissionMaxSeconds,AdmissionSeconds);
        if(Deferred){
            AssetPreparation->DeferSurface(MoveTemp(Prepared));
            continue;
        }
        // A forced read has no snapshot and therefore cannot retry again.
        if(!Accepted&&RetryImages&&Prepared.Images.Reuses){
            AssetPreparation->Enqueue(Descriptor,false,true);Error.Empty();continue;
        }
        if(!Accepted){
            ++Session->RegistryAssetRejected;
            if(Diagnostics)FFileHelper::SaveStringToFile(Error,*(OutputDirectory/TEXT("registry-admission-error.txt")));
            Error.Empty();continue;
        }
        if(Prepared.SurfaceUpdate)AssetPreparation->Preload(Descriptor,Candidate.BreakPreloads);
        Admitted=true;TraceAdmission(TEXT("admitted"));
    }
    AssetPreparation->Dispatch(DefinitionDirectory,[&](const FString& Content){return Session->Asset(Content)!=nullptr;},
        [&](const sfc_source_view::Asset& A){
            const auto* Binding=Session->Binding(A.owner,A.revision,A.model,A.source);
            return Binding&&Binding->Pid==LiveSource->Pid()&&Binding->Content==FSFCAssetPreparation::Content(A);
        },Session->TextureSnapshot());
    // Don't synchronously rewrite two diagnostic files between dispatch and
    // collection of a new BRK binding. Flush on a subsequent quiet tick.
    const bool FragmentWork=GameOutput&&Diagnostics&&(
        LiveSource->NewAssets().ContainsByPredicate([](const auto& A){return (A.owner&0x80000000u)!=0;})||
        (Admitted&&Snapshot.Instances.ContainsByPredicate([](const auto& I){return (I.Owner&0x80000000u)!=0;})));
    if(Diagnostics&&!FragmentWork&&(!GameOutput||!GameOutput->AwaitingFragment(Snapshot.Sequence))&&RegistryDiagnosticCounter!=LiveSource->CatalogPublications()+AssetPreparation->Completed){
        RegistryDiagnosticCounter=LiveSource->CatalogPublications()+AssetPreparation->Completed;
        const auto& Images=AssetPreparation->Images;
        FFileHelper::SaveStringToFile(FString::Printf(TEXT("built=%u hits=%u misses=%u"),AssetPreparation->WarmBuilt,AssetPreparation->WarmHits,AssetPreparation->WarmMisses),*(OutputDirectory/TEXT("break-preload.txt")));
        const FString State=FString::Printf(TEXT("{\"catalog\":%u,\"received\":%d,\"admissions\":%d,\"rejected\":%d,\"geometry_builds\":%d,\"materials\":%d,\"preparation_jobs\":%u,\"preparation_total_ms\":%.3f,\"preparation_max_ms\":%.3f,\"admission_total_ms\":%.3f,\"admission_max_ms\":%.3f,\"image_reads\":%llu,\"image_reuses\":%llu,\"image_reused_bytes\":%llu,\"json_total_ms\":%.3f,\"image_total_ms\":%.3f}"),
            LiveSource->CatalogPublications(),LiveSource->NewAssets().Num(),Session->AssetAdmissions,Session->RegistryAssetRejected,Session->AssetBuilds,Session->MaterialBuilds,
            AssetPreparation->Completed,AssetPreparation->TotalSeconds*1000,AssetPreparation->MaximumSeconds*1000,RegistryAdmissionSeconds*1000,RegistryAdmissionMaxSeconds*1000,
            Images.Reads,Images.Reuses,Images.ReusedBytes,Images.JsonSeconds*1000,Images.ImageSeconds*1000);
        FFileHelper::SaveStringToFile(State,*(OutputDirectory/TEXT("registry-admission.json")));
    }
    if(!SceneWorld&&Session->Mesh()&&Snapshot.Sequence){
        SceneWorld=GetWorld()->GetSubsystem<USFCWorldSubsystem>();
        if(!SceneWorld->StartRegistry(Session,Snapshot.Camera,Error)){Fail(Error);return false;}
        if(GEngine&&GEngine->GameViewport&&Overlay.IsValid())GEngine->GameViewport->RemoveViewportWidgetContent(Overlay.ToSharedRef());
        const auto& View=Snapshot.Camera.Viewport;
        Brush=MakeShared<FSlateBrush>();Brush->SetResourceObject(SceneWorld->Target());Brush->ImageSize=FVector2D(View[2],View[3]);
        Overlay=SFCInspectionView(Brush.Get());
        if(GEngine&&GEngine->GameViewport)GEngine->GameViewport->AddViewportWidgetContent(Overlay.ToSharedRef());
        Changed=true;
    }
    if(!SceneWorld||!Snapshot.Sequence)return true;
    if((Changed||Admitted)&&!SceneWorld->Synchronize(Snapshot,Error)){Fail(Error);return false;}
    RegistryDirty|=Changed||Admitted;
    if(!GameOutput&&!SceneWorld->EnsureSourceExtent(Snapshot.Camera,Error)){
        if(!Error.IsEmpty()){Fail(Error);return false;}return true;
    }
    if(GameOutput){
        bool Capture=false;
        if(!GameOutput->BeforeCapture(SceneWorld,Session,*LiveSource,Capture,Error)){Fail(Error);return false;}
        if(Capture){
            SceneWorld->Capture();
            if(!GameOutput->AfterCapture(SceneWorld,Error)){Fail(Error);return false;}
        }
        return true;
    }
    if(RegistryDirty||!RegistryReadyCapture){
        const int32 TimingSlot=RegistryTiming&&SceneWorld->RenderReady()?RegistryTiming->BeforeCapture(Snapshot.Sequence,Snapshot.Offered,
            FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64()-TickStarted),SceneWorld->EligibleCount()):INDEX_NONE;
        const uint64 CaptureStarted=FPlatformTime::Cycles64();SceneWorld->Capture();
        if(RegistryTiming)RegistryTiming->AfterCapture(TimingSlot,FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64()-CaptureStarted));
        RegistryReadyCapture=SceneWorld->RenderReady();RegistryDirty=false;
    }
    if(!SceneWorld->RenderReady())return true;
    if(RegistryCheck){
        bool Done=false,Restart=false;
        if(!RegistryCheck->Tick(Session,SceneWorld,Snapshot,OutputDirectory,Done,Restart,Error)){Fail(Error);return false;}
        if(Restart){UGameplayStatics::OpenLevel(this,FName(TEXT("/Game/BridgeMap")));return true;}
        if(Done)FPlatformMisc::RequestExit(false);
    }
    return true;
}

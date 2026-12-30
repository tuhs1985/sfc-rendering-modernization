#include "SFCGameOutput.h"
#include "ue_spatial.h"
#include "SFCAppearance.h"
#include "SFCSessionSubsystem.h"
#include "SFCWorldSubsystem.h"
#include "ue_source_identity.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
void FSFCGameOutput::TraceReadiness(const TCHAR* Stage){
    if(ReadinessProbe&&LastReadiness!=Stage&&ReadinessRecords<128){
        LastReadiness=Stage;++ReadinessRecords;
        UE_LOG(LogTemp,Display,TEXT("SFC_OUTPUT_READINESS stage=%s owner=%u revision=%u submitted=%llu completed=%llu"),
            Stage,BoundOwner,BoundRevision,Producer.Submitted,Producer.Completed);
        // Shipping omits UE_LOG. Keep the bounded transition history so a final
        // stop/target-unavailable notice cannot hide the original blocked stage.
        if(!ReadinessFile.IsEmpty()){
            ReadinessHistory+=FString::Printf(TEXT("stage=%s owner=%u revision=%u submitted=%llu completed=%llu records=%u\n"),
                Stage,BoundOwner,BoundRevision,Producer.Submitted,Producer.Completed,ReadinessRecords);
            FFileHelper::SaveStringToFile(ReadinessHistory,*ReadinessFile);
        }
    }
}
bool FSFCGameOutput::Start(const FString& Receiver,const FString& SourceMap,const SFCSource::Point& WorldOffset,FString& Error,bool Cohort){
    const FString Prefix=TEXT("Local\\SFCBridge_");
    if(Started||Receiver.IsEmpty()||!SourceMap.StartsWith(Prefix)||SourceMap.Len()!=Prefix.Len()+32||WorldOffset[3]!=0){
        Error=TEXT("Incomplete additive output startup");return false;
    }
    for(double Value:WorldOffset)if(!std::isfinite(Value)){Error=TEXT("Invalid world offset");return false;}
    uint32 Words[4]{};
    for(int32 I=0;I<4;++I){
        const FString Hex=SourceMap.Mid(Prefix.Len()+I*8,8);
        for(TCHAR C:Hex)if(!FChar::IsHexDigit(C)){Error=TEXT("Invalid output session");return false;}
        Words[I]=uint32(FCString::Strtoui64(*Hex,nullptr,16));
    }
    Session={uint64(Words[0])|(uint64(Words[1])<<32),uint64(Words[2])|(uint64(Words[3])<<32)};
    // Passive start: no asset, camera or target dependency. The receiver binds
    // only after it independently recovers the first exact native transaction.
    if(!Producer.Start(Receiver,FString(),Session,Error,false,0,true))return false;
    ReadinessProbe=FParse::Param(FCommandLine::Get(),TEXT("SFCDiagnostics"))&&FParse::Param(FCommandLine::Get(),TEXT("SFCReadinessProbe"));
    FString DiagnosticDirectory;
    if(ReadinessProbe&&FParse::Value(FCommandLine::Get(),TEXT("SFCOutput="),DiagnosticDirectory)&&!DiagnosticDirectory.IsEmpty())
        ReadinessFile=DiagnosticDirectory/TEXT("output-readiness.txt");
    ComparisonAllowed=FPlatformMisc::GetEnvironmentVariable(TEXT("SFC_UE_COMPARISON"))==TEXT("1");
    SessionName=SourceMap;Offset=WorldOffset;CohortMode=Cohort;Started=true;return true;
}
bool FSFCGameOutput::BeforeCapture(USFCWorldSubsystem* World,USFCSessionSubsystem* Retained,const FSFCLiveSource& Source,bool& Capture,FString& Error){
    Capture=false;Prepared=false;
    if(!Started||Source.SessionName()!=SessionName){Error=TEXT("Output source session changed");return false;}
    if(!Producer.Poll(Error))return false;
    sfc_source_view::NativeTarget Target{};
    const auto State=Source.Target(Target);using S=sfc_source_view::Status;
    if(State==S::Empty||State==S::Retry||State==S::Stopped){TraceReadiness(TEXT("target-unavailable"));return true;}
    if(State!=S::Ready){Error=TEXT("Native output target identity changed");return false;}
    const auto& Snapshot=Source.Snapshot();
    if(!World||!Retained||!Snapshot.Sequence||Snapshot.Sequence==LastSequence||!Snapshot.FrameHash){TraceReadiness(TEXT("no-new-source"));return true;}
    const FSFCSourceInstance* Selected=Snapshot.Instances.FindByPredicate([&](const FSFCSourceInstance& Item){
        return Item.Owner==Snapshot.Anchor&&Item.Revision==Snapshot.AnchorRevision;
    });
    if(!Selected||!Selected->PoseQualified||Selected->Sequence!=Snapshot.Sequence||!Selected->CameraPoseHash){TraceReadiness(TEXT("anchor-pose"));return true;}
    const auto* Binding=Retained->Binding(Selected->Owner,Selected->Revision,Selected->Model,Selected->Source);
    if(!Binding){TraceReadiness(TEXT("anchor-binding"));return true;}
    const bool BindingChanged=BoundOwner&&(BoundOwner!=Selected->Owner||BoundRevision!=Selected->Revision||
        BoundModel!=Selected->Model||BoundSource!=Selected->Source||BoundContent!=Binding->Content);
    // A camera/selection change is not lifetime evidence.
    if(!CohortMode&&BindingChanged&&BoundOwner!=Selected->Owner&&!Retained->IsRetired(BoundOwner))return true;
    auto Packet=sfc_ue_export::Packet{};
    Packet.flags=sfc_ue_output::SourceFrame|sfc_ue_output::SourceSequence|(CohortMode?sfc_ue_export::Cohort:0);
    Packet.identity.session=Session;Packet.identity.owner_epoch=Selected->Owner;Packet.identity.revision=Selected->Revision;
    if(Binding->Content.Len()!=64){Error=TEXT("Invalid retained asset identity");return false;}
    for(int32 I=0;I<32;++I)Packet.identity.asset[I]=uint8(FCString::Strtoi(*Binding->Content.Mid(I*2,2),nullptr,16));
    Packet.identity.frame=Snapshot.Frame;Packet.identity.sequence=Snapshot.Sequence;
    Packet.identity.camera_pose=Selected->CameraPoseHash;Packet.identity.cohort=Snapshot.FrameHash;
    Packet.identity.output=Producer.Submitted+1;
    Packet.identity.activation=sfc_ue_game::activation_tag(Selected->Owner,Selected->Revision);Packet.identity.device=Target.device;Packet.identity.target=Target.generation;
    const auto& Camera=Snapshot.Camera;
    Packet.viewport_x=uint32(Camera.Viewport[0]);Packet.viewport_y=uint32(Camera.Viewport[1]);
    Packet.width=uint32(Camera.Viewport[2]);Packet.height=uint32(Camera.Viewport[3]);
    Packet.target_width=Target.width;Packet.target_height=Target.height;
    Packet.p22=Camera.Projection[2][2];Packet.p23=Camera.Projection[2][3];
    if(!World->EnsureSourceExtent(Camera,Error,sfc_spatial::percent(),
        CohortMode?FIntPoint(Target.width,Target.height):FIntPoint::ZeroValue)){
        TraceReadiness(TEXT("target-allocation"));return Error.IsEmpty();
    }
    if(!CaptureGeneration.describe(Packet)){Error=TEXT("UE capture resource epoch exhausted");return false;}
    if(!BoundOwner){
        if(!Producer.Prepare(Packet,Error))return false;
        BoundOwner=Selected->Owner;BoundRevision=Selected->Revision;BoundModel=Selected->Model;BoundSource=Selected->Source;BoundContent=Binding->Content;
    }else{
        if(!Producer.Reactivate(Packet,Error)){TraceReadiness(TEXT("reactivation-drain"));return Error.IsEmpty();}
        if(BindingChanged){
            BoundOwner=Selected->Owner;BoundRevision=Selected->Revision;BoundModel=Selected->Model;
            BoundSource=Selected->Source;BoundContent=Binding->Content;
        }
    }
    if(!Producer.CanSubmit()){TraceReadiness(Producer.Ready()?TEXT("export-busy"):TEXT("producer-initialization"));return true;}
    SFCSource::Point DisplayOffset=Offset;
    const bool Compare=SFCAppearance().Present&&SFCAppearance().Bool(TEXT("comparison_enabled"));
    if(Compare){
        if(!CohortMode||!ComparisonAllowed){
            Error=TEXT("Side-by-side comparison requires the calibration launcher");return false;
        }
        if(!SFCSource::CameraLeftOffset(Snapshot.Camera.View,SFCAppearance().Number(TEXT("comparison_separation")),DisplayOffset)){
            Error=TEXT("Invalid comparison camera offset");return false;
        }
        Packet.comparisonViewX=static_cast<float>(SFCSource::Apply(Snapshot.Camera.View,DisplayOffset)[0]);
        Packet.flags|=sfc_ue_export::Comparison;
    }
    if(CohortMode){
        Packet.flags|=sfc_ue_export::Cohort;
        if(!World->PrepareDiagnosticCohort(Snapshot,DisplayOffset,Packet.members,Error)){
            if(ReadinessProbe&&ReadinessRecords<128&&LastReadiness!=TEXT("cohort-draw-readiness")){
                UE_LOG(LogTemp,Display,TEXT("SFC_OUTPUT_WORLD_READY ready=%d"),World->RenderReady());
            }
            TraceReadiness(TEXT("cohort-draw-readiness"));return Error.IsEmpty();
        }
        // A successful submission seals membership for this sequence. Give
        // first-seen BRK rows a chance to bind on another registry tick.
        // One shared window from the original offer, never per piece or retry.
        PendingFragments.Reset();
        bool MissingNewFragment=false;
        for(const auto& Input:Snapshot.Instances){
            if(!(Input.Owner&0x80000000u)||!Input.PoseQualified)continue;
            const uint64 Key=(uint64(Input.Owner)<<32)|Input.Revision;
            PendingFragments.Add(Key);
            if(!sfc_ue_export::member(Packet.members,Input.SourceRow)&&!PreviousFragments.Contains(Key))
                MissingNewFragment=true;
        }
        if(MissingNewFragment&&Snapshot.Offered){
            const uint64 Now=FPlatformTime::Cycles64();
            // Reserve the bulk of the 33.33 ms frame for rendering and return.
            if(Now>=Snapshot.Offered&&FPlatformTime::ToMilliseconds64(Now-Snapshot.Offered)<12.0){
                DeferredSequence=Snapshot.Sequence;
                TraceReadiness(TEXT("fragment-admission"));return true;
            }
        }
    }else if(!World->PrepareDiagnosticOwner(*Selected,Offset,Error))return Error.IsEmpty();
    World->UpdateWeaponLights(Snapshot,DisplayOffset);
    TraceReadiness(TEXT("capture"));Pending=Packet;Prepared=true;Capture=true;return true;
}
bool FSFCGameOutput::AfterCapture(USFCWorldSubsystem* World,FString& Error){
    if(!Prepared||!World)return true;
    Prepared=false;
    auto* Depth=World->CapturePersistentDepth();if(!Depth){TraceReadiness(TEXT("depth-allocation"));return true;}
    auto* Owners=CohortMode?World->CaptureOwnerIndices(Error):nullptr;
    if(CohortMode&&!Owners){TraceReadiness(TEXT("owner-image-allocation"));return Error.IsEmpty();}
    const bool Sent=Producer.Submit(Pending,World->Target(),Depth,Error,0,Owners);
    if(Sent){
        LastSequence=Pending.identity.sequence;
        if(CohortMode)Swap(PreviousFragments,PendingFragments);
    }
    return Error.IsEmpty();
}

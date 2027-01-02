// Only the separately staged Shipping proof includes this file.
// Drive the existing retained world without a gate, anchor, native image or game.
#include "Misc/Compression.h"
#include "SFCDamagePreparation.h"
#include "Serialization/JsonSerializer.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "HAL/PlatformProcess.h"
#include "ue_spatial.h"

namespace {
struct FRecordedWorld {
    struct FPlacement {
        FSFCSourceInstance Instance;
        uint32 Ordinal=0;
    };
    struct FView {
        FSFCSourceSnapshot State;
        TArray<FPlacement> Draws;
        uint32 Mission=0;
    };
    TArray<FView> Views;
    int32 Index=0,Passes=0,Attempts=0;
    const TCHAR* Waiting=TEXT("initial");
    int64 SavedBytes=0;
    double Started=0;
    bool Active=false,Damage=false;

    const FSFCFrame& First() const { return Views[0].State.Camera; }

    bool Start(USFCSessionSubsystem* Session,const FString& Folder,FString& Error){
        FString Manifest;
        Damage=FParse::Value(FCommandLine::Get(),TEXT("SFCWorldDamage="),Manifest);
        if(Damage){
            if(Manifest.IsEmpty()||FParse::Param(FCommandLine::Get(),TEXT("SFCWorldBackdrop")))return false;
            FSFCDamagePreparation Library(Manifest);
            Session->AdmitDamageLibrary(Library.Take());
            if(!Session->DamageGeneration){Error=TEXT("No library for recorded damage");return false;}
        }
        TArray<FString> Files;
        IFileManager::Get().FindFiles(Files,*(Folder/TEXT("*.json")),true,false);
        if(Files.IsEmpty()||Files.Num()>int32(sfc_source_view::Owners)||Active)return false;
        Files.Sort();
        TMap<uint32,FView> ByScene;
        TMap<uint32,uint32> Admitted;
        for(const FString& File:Files){
            FSFCSceneData Data;
            if(!LoadSFCScene(Folder/File,Data,Error))return false;
            if(Data.OwnerEpoch<1||Data.OwnerEpoch>UINT32_MAX||Data.Revision!=Data.OwnerEpoch||
               Admitted.Contains(uint32(Data.OwnerEpoch))||Data.Frames.IsEmpty()||Data.Frames.Num()>64)return false;
            uint32 ActiveMission=0;
            for(const auto& Pose:Data.Frames){
                uint32 Scene=0,Frame=0,Ordinal=0,Count=0,Mission=0;
                const auto& J=Pose.Original;
                if(!J->TryGetNumberField(TEXT("source_sequence"),Scene)||!Scene||
                   !J->TryGetNumberField(TEXT("source_frame"),Frame)||
                   !J->TryGetNumberField(TEXT("ordinal"),Ordinal)||!Ordinal||
                   !J->TryGetNumberField(TEXT("mission"),Mission)||!Mission||Mission>2||(ActiveMission&&Mission!=ActiveMission)||
                   !J->TryGetNumberField(TEXT("count"),Count)||!Count||Count>sfc_source_view::Owners)return false;
                ActiveMission=Mission;
                FView& View=ByScene.FindOrAdd(Scene);
                auto& S=View.State;
                if(!S.Sequence){
                    View.Mission=Mission;S.Frame=Frame;S.Sequence=Scene;S.SourceCount=Count;S.Camera=Pose;
                }else if(View.Mission!=Mission||S.Frame!=Frame||S.SourceCount!=Count||
                         S.Camera.View!=Pose.View||S.Camera.Projection!=Pose.Projection||
                         S.Camera.Viewport!=Pose.Viewport)return false;
                FPlacement& Draw=View.Draws.AddDefaulted_GetRef();
                Draw.Ordinal=Ordinal;
                auto& Item=Draw.Instance;
                Item.Owner=uint32(Data.OwnerEpoch);Item.Revision=uint32(Data.Revision);
                Item.Model=uint32(Data.ModelIdentity);Item.Source=uint32(Data.SourceIdentity);
                Item.Pose=Pose.Model;Item.PoseQualified=true;Item.Sequence=Scene;
                if(Damage){
                    auto& H=Item.Damage;
                    int Tier=-1;
                    if(!J->TryGetNumberField(TEXT("hit_owner"),H.owner)||
                       !J->TryGetNumberField(TEXT("hit_revision"),H.revision)||
                       !J->TryGetNumberField(TEXT("hit_scalar_bits"),H.scalar)||
                       !J->TryGetNumberField(TEXT("hit_family"),H.family)||
                       !J->TryGetNumberField(TEXT("hit_qualified"),H.qualified)||
                       !sfc_source_damage::interpret(H,Item.Owner,Item.Revision,Tier))return false;
                }else if(J->HasField(TEXT("hit_scalar_bits")))return false;
            }
            Admitted.Add(uint32(Data.OwnerEpoch),ActiveMission);
            if(!Session->Admit(MoveTemp(Data),true,Error))return false;
        }
        if(ByScene.IsEmpty()||ByScene.Num()>64)return false;
        TArray<uint32> Keys;ByScene.GetKeys(Keys);Keys.Sort();
        for(uint32 Key:Keys){
            FView& V=ByScene.FindChecked(Key);
            auto& S=V.State;
            if(S.SourceCount!=uint32(V.Draws.Num()))return false;
            V.Draws.Sort([](const FPlacement& A,const FPlacement& B){return A.Ordinal<B.Ordinal;});
            uint32 Ordinal=0;
            TSet<uint32> Seen;
            for(auto& D:V.Draws){
                if(D.Ordinal<=Ordinal||Seen.Contains(D.Instance.Owner))return false;
                Ordinal=D.Ordinal;Seen.Add(D.Instance.Owner);
                D.Instance.SourceRow=uint32(S.Instances.Num());S.Instances.Add(D.Instance);
            }
            if(!Views.IsEmpty()){
                const auto& Prev=Views.Last();
                if(S.Frame<=Prev.State.Frame||V.Mission<Prev.Mission)return false;
                if(V.Mission!=Prev.Mission)for(const auto& Entry:Admitted)
                    if(Entry.Value==Prev.Mission)S.Retirements.Add(Entry.Key);
            }
            Views.Add(MoveTemp(V));
        }
        Active=true;
        return true;
    }

    bool Save(const FString& Name,const void* Bytes,int32 Size){
        int32 Bound=FCompression::CompressMemoryBound(NAME_Zlib,Size);
        TArray<uint8> Packed;Packed.SetNumUninitialized(Bound);
        if(!FCompression::CompressMemory(NAME_Zlib,Packed.GetData(),Bound,Bytes,Size))return false;
        SavedBytes+=Bound;
        if(SavedBytes>384ll*1024*1024||IFileManager::Get().FileExists(*Name))return false;
        Packed.SetNum(Bound,EAllowShrinking::No);
        return FFileHelper::SaveArrayToFile(Packed,*Name);
    }

    bool Scalar(UTextureRenderTarget2D* Target,const FString& Name,int32 Count){
        TArray<FLinearColor> Linear;
        FReadSurfaceDataFlags Flags(RCM_MinMax);Flags.SetLinearToGamma(false);
        if(!Target->GameThread_GetRenderTargetResource()->ReadLinearColorPixels(Linear,Flags)||
           Linear.Num()!=Count)return false;
        TArray<float> Values;Values.Reserve(Count);
        for(const FLinearColor& C:Linear)Values.Add(C.R);
        return Save(Name,Values.GetData(),Count*4);
    }

    bool Next(USFCWorldSubsystem* World,const FString& Out,FString& Error){
        // The offscreen worker ticks without a display clock. Let asynchronous
        // shader and mesh setup run on wall time before declaring a fixture bad.
        if(!Attempts)Started=FPlatformTime::Seconds();
        else if(!Passes)FPlatformProcess::SleepNoStats(.002f);
        ++Attempts;
        if(!Views.IsValidIndex(Index)||FPlatformTime::Seconds()-Started>12){
            Error=FString::Printf(TEXT("Recorded world not ready at %d, %s, eligible %d, meshes %d, ready %d, passes %d"),Index,Waiting,World->EligibleCount(),World->ActualMeshCount(),World->RenderReady(),Passes);
            for(TActorIterator<AActor> It(World->GetWorld());It;++It){
                const auto* Mesh=Cast<UStaticMeshComponent>(It->GetRootComponent());
                if(Mesh)Error+=FString::Printf(TEXT(" mesh %s pso=%d state=%d proxy=%d visible=%d"),
                    *It->GetName(),Mesh->IsPSOPrecaching(),Mesh->IsRenderStateCreated(),Mesh->SceneProxy!=nullptr,Mesh->IsVisible());
            }
            return false;
        }
        auto& V=Views[Index];
        auto& S=V.State;
        if(Attempts==1&&!World->Synchronize(S,Error))return false;
        Waiting=TEXT("extent");
        if(!World->EnsureSourceExtent(S.Camera,Error,sfc_spatial::percent(),FIntPoint(1920,1080)))
            return Error.IsEmpty();
        sfc_ue_export::Membership Members{};
        Waiting=TEXT("cohort");
        if(!World->PrepareDiagnosticCohort(S,{0.,0.,0.,0.},Members,Error))return Error.IsEmpty();
        Waiting=TEXT("member");
        for(uint32 I=0;I<S.SourceCount;++I)if(!sfc_ue_export::member(Members,I))return true;
        // Capture advances the actual gameplay transition. Discard its in-flight samples.
        World->Capture();
        if(Damage){
            Waiting=TEXT("damage");
            auto Receipt=World->DamageReceipt();
            for(const auto& Entry:Receipt->GetArrayField(TEXT("instances")))
                if(Entry->AsObject()->GetBoolField(TEXT("transition_active")))return true;
        }
        const bool Backdrop=FParse::Param(FCommandLine::Get(),TEXT("SFCWorldBackdrop"));
        auto* Depth=Backdrop?nullptr:World->CapturePersistentDepth();
        auto* Owners=Backdrop?nullptr:World->CaptureOwnerIndices(Error);
        if(!Error.IsEmpty())return false;
        Waiting=!Depth?TEXT("depth"):TEXT("indices");
        if((!Backdrop&&(!Depth||!Owners))||++Passes<3)return true;
        auto* Colour=World->Target();
        TArray<FColor> Pixels;
        FReadSurfaceDataFlags Flags(RCM_UNorm);Flags.SetLinearToGamma(false);
        const int32 Count=Colour->SizeX*Colour->SizeY;
        const FString Base=Out/FString::Printf(TEXT("scene-%llu"),S.Sequence);
        if(!Colour->GameThread_GetRenderTargetResource()->ReadPixels(Pixels,Flags)||
           Pixels.Num()!=Count||!Save(Base+TEXT(".bgra.z"),Pixels.GetData(),Count*4)||
           (!Backdrop&&(!Scalar(Depth,Base+TEXT(".depth.z"),Count)||!Scalar(Owners,Base+TEXT(".ids.z"),Count)))){
            Error=TEXT("World colour, depth or ID readback failed");return false;
        }
        if(Damage){
            FString Text;
            if(!FJsonSerializer::Serialize(World->DamageReceipt().ToSharedRef(),TJsonWriterFactory<>::Create(&Text))||
               !FFileHelper::SaveStringToFile(Text,*(Base+TEXT(".damage.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM)){
                Error=TEXT("Unable to save damage evidence");return false;
            }
        }
        FString Result=FString::Printf(TEXT("%u %llu %u %d %d %d %d"),S.Frame,S.Sequence,V.Mission,
            Colour->SizeX,Colour->SizeY,Attempts,World->RetiredOwners);
        for(const auto& D:V.Draws)Result+=FString::Printf(TEXT(" %u %u %u"),D.Instance.Owner,D.Instance.Revision,D.Ordinal);
        if(!FFileHelper::SaveStringToFile(Result,*(Base+TEXT(".txt")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
            return false;
        Attempts=Passes=0;
        if(++Index==Views.Num()){
            Active=false;
            FPlatformMisc::RequestExit(false);
        }
        return true;
    }
};
FRecordedWorld RecordedWorld;
}

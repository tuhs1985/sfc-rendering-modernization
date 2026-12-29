// Included only in the staged inspection project, inside Tick.
if (FParse::Param(FCommandLine::Get(),TEXT("InspectorLive"))) {
    if (IFileManager::Get().FileExists(*(OutputDirectory/TEXT("stop")))) { FPlatformMisc::RequestExit(false); return; }
    static uint32 Generation=1, Pending=0, CameraSeq=0;
    static int Settled=0;
    static FSFCFrame AppliedPose;
    bool Reloaded=false;
    const FString Packet=OutputDirectory/TEXT("next.bin");
    if (!Pending && IFileManager::Get().FileSize(*Packet)==140) {
        TArray<uint8> Bytes;
        if (FFileHelper::LoadFileToArray(Bytes,*Packet) && Bytes.Num()==140) {
            uint32 Seq, Next;
            FMemory::Memcpy(&Seq,Bytes.GetData(),4);
            FMemory::Memcpy(&Next,Bytes.GetData()+4,4);
            if (!IFileManager::Get().Delete(*Packet,true,false,true)) return;
            if (Next!=Generation) {
                const FString Folder=OutputDirectory/FString::FromInt(Next);
                FString Profile;
                if (Next!=Generation+1 || !FFileHelper::LoadFileToString(Profile,*(Folder/TEXT("profile.json"))) ||
                    !InspectorAppearance(Profile)) { Fail(TEXT("Invalid inspector generation")); return; }
                SceneWorld->Stop();
                GetGameInstance()->GetSubsystem<USFCSessionSubsystem>()->ResetInspection();
                ActivateScene(Folder/TEXT("scene.json"));
                if (!SceneWorld->Target()) return;
                Generation=Next;Reloaded=true;
            }
            auto Pose=GetGameInstance()->GetSubsystem<USFCSessionSubsystem>()->Data().Frames[0];
            for (int r=0;r<4;r++) for (int c=0;c<4;c++) {
                double Value;
                FMemory::Memcpy(&Value,Bytes.GetData()+8+8*(4*r+c),8);
                Pose.View[r][c]=Value;
            }
            if (!SceneWorld->InspectorCamera(Pose)) { Fail(TEXT("Invalid inspector camera")); return; }
            uint32 Stage;
            FMemory::Memcpy(&Stage,Bytes.GetData()+136,4);
            if(Stage>3){ Fail(TEXT("Invalid inspector stage"));return; }
            GetGameInstance()->GetSubsystem<USFCSessionSubsystem>()->InspectorDamage(Stage);
            AppliedPose=Pose;
            CameraSeq=Pending=Seq;
            Settled=0;
        }
    }
    static FString Name;
    static const bool Embedded=FParse::Value(FCommandLine::Get(),TEXT("InspectorPixels="),Name);
    static const bool GPU=FParse::Param(FCommandLine::Get(),TEXT("InspectorGPU"));
    static auto* Region=Embedded ? FPlatformMemory::MapNamedSharedMemoryRegion(
        Name,false,FPlatformMemory::ESharedMemoryAccess::Write,InspectorLink::Capacity) : nullptr;
    if (Embedded && !Region) { Fail(TEXT("Inspector image channel unavailable")); return; }
    auto* Header=Region?static_cast<int32*>(Region->GetAddress()):nullptr;
    auto* Link=Header?reinterpret_cast<InspectorLink::Channel*>(Header+InspectorLink::Offset/4):nullptr;
    if(Header){
        static int32 Applied=0;
        const int32 Degrees=FMath::Clamp(FPlatformAtomics::InterlockedCompareExchange(Header+8,0,0),-180,180);
        if(Applied!=Degrees || (Reloaded && Applied!=0)){
            SceneWorld->InspectorRig(Degrees);
            Applied=Degrees;
        }
    }
    if(Link && GPU && FPlatformAtomics::InterlockedCompareExchange(&Link->cameraLock,1,0)==0){
        if(Link->sequence>CameraSeq && Link->generation==Generation){
            auto Pose=GetGameInstance()->GetSubsystem<USFCSessionSubsystem>()->Data().Frames[0];
            for(int r=0;r<4;r++)for(int c=0;c<4;c++)Pose.View[r][c]=Link->view[4*r+c];
            if(SceneWorld->InspectorCamera(Pose)){CameraSeq=Link->sequence;AppliedPose=Pose;}
        }
        FPlatformAtomics::InterlockedExchange(&Link->cameraLock,0);
    }
    SceneWorld->Capture();
    if (!SceneWorld->RenderReady()) return;
    // One unread frame at most. Never wait on the UI or write frames to disk.
    const auto& InspectorScene=GetGameInstance()->GetSubsystem<USFCSessionSubsystem>()->Data();
    if (!CameraSeq) AppliedPose=InspectorScene.Frames[0];
    if (Embedded && GPU && FPlatformAtomics::InterlockedCompareExchange(&Link->fallback,0,0)==0) {
        InspectorExport::Submit(Link,SceneWorld->Target(),Generation,CameraSeq,SceneWorld,InspectorScene,AppliedPose);
    } else if (Embedded) {
        static double NextCopy=0;
        if (FPlatformAtomics::InterlockedCompareExchange(Header,0,0)==0 &&
            (Pending || FPlatformTime::Seconds()>=NextCopy)) {
            auto* RT=SceneWorld->Target();
            TArray<FColor> Pixels;
            FReadSurfaceDataFlags Flags(RCM_UNorm);
            Flags.SetLinearToGamma(false);
            if (RT->SizeX>1920 || RT->SizeY>1080 ||
                !RT->GameThread_GetRenderTargetResource()->ReadPixels(Pixels,Flags) ||
                Pixels.Num()!=RT->SizeX*RT->SizeY) { Fail(TEXT("Inspector pixel read failed")); return; }
            auto* Session=GetGameInstance()->GetSubsystem<USFCSessionSubsystem>();
            const bool AppliedAA=InspectorCoverage::Apply(SceneWorld,Session->Data(),AppliedPose,Pixels);
            Header[9]=(Session->Data().InspectorAA?(AppliedAA?1:2):0)|(InspectorCoverage::AppliedInterior<<2);
            Header[1]=RT->SizeX; Header[2]=RT->SizeY; Header[3]=Generation;
            Header[4]=CameraSeq;
            FMemory::Memcpy(reinterpret_cast<uint8*>(Header)+InspectorLink::Pixels,Pixels.GetData(),Pixels.Num()*4);
            FPlatformAtomics::InterlockedExchange(Header,1);
            NextCopy=FPlatformTime::Seconds()+1./30.;
        }
    }
    if (Pending) {
        if (FParse::Param(FCommandLine::Get(),TEXT("InspectorTest"))) {
            if (++Settled<8) return;
            auto* RT=SceneWorld->Target();
            TArray<FColor> Pixels;
            FReadSurfaceDataFlags Flags(RCM_UNorm);
            Flags.SetLinearToGamma(false);
            if (!RT->GameThread_GetRenderTargetResource()->ReadPixels(Pixels,Flags)){Fail(TEXT("Preview test readback failed"));return;}
            auto* Session=GetGameInstance()->GetSubsystem<USFCSessionSubsystem>();
            InspectorCoverage::Apply(SceneWorld,Session->Data(),AppliedPose,Pixels);
            if (!FFileHelper::CreateBitmap(*(OutputDirectory/TEXT("check.bmp")),RT->SizeX,RT->SizeY,Pixels.GetData())) {
                Fail(TEXT("Preview test readback failed")); return;
            }
        }
        const FString Ack=OutputDirectory/FString::Printf(TEXT("ready-%u"),Pending);
        if (FFileHelper::SaveStringToFile(TEXT("ok"),*Ack)) Pending=0;
    }
    return;
}

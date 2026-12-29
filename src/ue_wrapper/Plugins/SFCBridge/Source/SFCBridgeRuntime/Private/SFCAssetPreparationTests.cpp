#include "Misc/AutomationTest.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "SFCAssetPreparation.h"
#include "HAL/PlatformProcess.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace {
FEvent* PreparationGate=nullptr;
bool ControlledLoad(const FString& Name,FSFCSceneData&,FString&,bool){
    if(Name.EndsWith(TEXT("-1-1.json")))return PreparationGate->Wait(3000);
    return true;
}
std::atomic<int32> StartedLoads{0};
std::atomic<int32> SurfaceLoads{0},MetadataLoads{0};
bool SurfaceLoad(const FString& Name,FSFCSceneData&,FString&,bool MetadataOnly){
    if(Name.EndsWith(TEXT(".surface.json"))){++SurfaceLoads;if(MetadataOnly)++MetadataLoads;return PreparationGate->Wait(3000);}
    return true;
}
bool GatedLoad(const FString&,FSFCSceneData&,FString&,bool){
    ++StartedLoads;return PreparationGate->Wait(3000);
}
sfc_source_view::Asset Descriptor(uint32 Owner);
bool Unbound(const sfc_source_view::Asset&){return false;}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFCSurfaceQueueTest,"SFC.Preparation.OptionalSurfaceNeverGatesBase",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSFCSurfaceQueueTest::RunTest(const FString&){
    PreparationGate=FPlatformProcess::GetSynchEventFromPool(true);SurfaceLoads=MetadataLoads=0;
    FSFCAssetPreparation Queue(&SurfaceLoad);
    const auto A=Descriptor(1);Queue.Enqueue(A);Queue.Enqueue(A,true);
    // First observation at guard 4: another owner has cached this content,
    // but the requested owner/revision is not bound yet.
    auto Bound=[&](const sfc_source_view::Asset& D){return D.owner==A.owner&&D.revision==A.revision;};
    int32 CheckedBindings=0;
    Queue.Dispatch(TEXT("."),[](const FString&){return true;},[&](const auto&){++CheckedBindings;return false;});
    TestEqual(TEXT("first guard 4 tests binding, not just content"),CheckedBindings,1);
    TArray<FSFCAssetPreparation::FResult> Ready;
    double End=FPlatformTime::Seconds()+2;
    while(Ready.IsEmpty()&&FPlatformTime::Seconds()<End){Ready=Queue.Collect();FPlatformProcess::Sleep(.001f);}
    TestEqual(TEXT("base completion before map request is dispatched"),Ready.Num(),1);
    if(Ready.Num())TestFalse(TEXT("base request stays normal"),Ready[0].SurfaceUpdate);
    TestEqual(TEXT("no premature map load"),SurfaceLoads.load(),0);
    Queue.Dispatch(TEXT("."),[](const FString&){return true;},Bound);
    End=FPlatformTime::Seconds()+2;
    while(MetadataLoads.load()==0&&FPlatformTime::Seconds()<End)FPlatformProcess::Sleep(.001f);
    TestEqual(TEXT("late map uses metadata-only loader"),MetadataLoads.load(),1);
    auto B=Descriptor(2);B.content[0]=A.content[0];
    auto C=Descriptor(3);C.content[0]=A.content[0];
    Queue.Enqueue(B,true);Queue.Enqueue(B);Queue.Enqueue(C);
    Queue.Dispatch(TEXT("."),[](const FString&){return true;},[](const auto&){return true;});
    Ready.Reset();End=FPlatformTime::Seconds()+2;
    while(Ready.Num()<2&&FPlatformTime::Seconds()<End){Ready.Append(Queue.Collect());FPlatformProcess::Sleep(.001f);}
    TestEqual(TEXT("two cached base bindings pass blocked same-content map"),Ready.Num(),2);
    for(const auto& Result:Ready)TestTrue(TEXT("late base only"),!Result.SurfaceUpdate&&Result.Descriptor.owner!=1);
    TestEqual(TEXT("only one optional worker"),SurfaceLoads.load(),1);
    Queue.CancelOwner(2);
    Queue.CancelOwner(1);PreparationGate->Trigger();Queue.Stop();
    TestEqual(TEXT("cancelled map cannot commit"),Queue.Collect().Num(),0);
    FPlatformProcess::ReturnSynchEventToPool(PreparationGate);PreparationGate=nullptr;return true;
}
sfc_source_view::Asset Descriptor(uint32 Owner){
    sfc_source_view::Asset A{};A.owner=Owner;A.revision=Owner;A.content[0]=uint8(Owner);return A;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFCPreparationPriorityTest,"SFC.Preparation.BasePriorityAndSingleFlight",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSFCPreparationPriorityTest::RunTest(const FString&){
    PreparationGate=FPlatformProcess::GetSynchEventFromPool(true);StartedLoads=0;
    FSFCAssetPreparation Queue(&GatedLoad);
    const auto A=Descriptor(1);auto B=Descriptor(2);B.content[0]=A.content[0];
    Queue.Enqueue(A);Queue.Enqueue(B);
    Queue.Dispatch(TEXT("."),[](const FString&){return false;},Unbound);
    double End=FPlatformTime::Seconds()+2;
    while(!StartedLoads.load()&&FPlatformTime::Seconds()<End)FPlatformProcess::Sleep(.001f);
    PreparationGate->Trigger();
    TArray<FSFCAssetPreparation::FResult> Ready;
    while(!Ready.Num()&&FPlatformTime::Seconds()<End){Ready=Queue.Collect();FPlatformProcess::Sleep(.001f);}
    Queue.Stop();TestEqual(TEXT("only one uncached decode"),StartedLoads.load(),1);
    FPlatformProcess::ReturnSynchEventToPool(PreparationGate);PreparationGate=nullptr;
    FSFCAssetPreparation Priority(&GatedLoad);
    PreparationGate=FPlatformProcess::GetSynchEventFromPool(true);
    Priority.Enqueue(A,true);
    for(uint32 Owner=2;Owner<=5;++Owner)Priority.Enqueue(Descriptor(Owner));
    Priority.Dispatch(TEXT("."),[](const FString&){return true;},[](const auto&){return true;});
    PreparationGate->Trigger();End=FPlatformTime::Seconds()+2;Ready.Reset();
    while(Ready.Num()<4&&FPlatformTime::Seconds()<End){Ready.Append(Priority.Collect());FPlatformProcess::Sleep(.001f);}
    TestEqual(TEXT("all four slots available to bases"),Ready.Num(),4);
    for(const auto& Result:Ready)TestFalse(TEXT("queued map cannot take a base slot"),Result.SurfaceUpdate);
    Priority.Stop();FPlatformProcess::ReturnSynchEventToPool(PreparationGate);PreparationGate=nullptr;
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFCPreparationCancellationTest,"SFC.Preparation.BoundedQueueAndShutdown",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSFCPreparationCancellationTest::RunTest(const FString&){
    PreparationGate=FPlatformProcess::GetSynchEventFromPool(true);StartedLoads=0;
    FSFCAssetPreparation Queue(&GatedLoad);
    for(uint32 Owner=1;Owner<=5;++Owner)Queue.Enqueue(Descriptor(Owner));
    Queue.Dispatch(TEXT("."),[](const FString&){return false;},Unbound);
    const double End=FPlatformTime::Seconds()+2;
    while(StartedLoads.load()<4&&FPlatformTime::Seconds()<End)FPlatformProcess::Sleep(.001f);
    TestEqual(TEXT("preparation concurrency bounded, not ship count"),StartedLoads.load(),4);
    Queue.CancelOwner(5);PreparationGate->Trigger();Queue.Stop();Queue.Stop();
    TestEqual(TEXT("queued retired owner never started"),StartedLoads.load(),4);
    TestEqual(TEXT("shutdown cannot return completed work"),Queue.Collect().Num(),0);
    FPlatformProcess::ReturnSynchEventToPool(PreparationGate);PreparationGate=nullptr;return true;
}
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFCPreparationTest,"SFC.Preparation.OutOfOrderAndRetirement",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSFCPreparationTest::RunTest(const FString&){
    PreparationGate=FPlatformProcess::GetSynchEventFromPool(true);
    FSFCAssetPreparation Queue(&ControlledLoad);
    Queue.Enqueue(Descriptor(1));Queue.Enqueue(Descriptor(2));
    Queue.Dispatch(TEXT("."),[](const FString&){return false;},Unbound);
    TArray<FSFCAssetPreparation::FResult> Ready;
    const double End=FPlatformTime::Seconds()+2;
    while(Ready.IsEmpty()&&FPlatformTime::Seconds()<End){Ready=Queue.Collect();FPlatformProcess::Sleep(.001f);}
    TestEqual(TEXT("fast definition is not blocked by oldest load"),Ready.Num(),1);
    if(Ready.Num()==1)TestEqual(TEXT("fast owner"),Ready[0].Descriptor.owner,2u);
    Queue.CancelOwner(1);PreparationGate->Trigger();Queue.Stop();
    TestEqual(TEXT("retired completion cannot be collected"),Queue.Collect().Num(),0);
    FPlatformProcess::ReturnSynchEventToPool(PreparationGate);PreparationGate=nullptr;
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFCPreparationFileTest,"SFC.Preparation.ActualFileFailure",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSFCPreparationFileTest::RunTest(const FString&){
    const FString Folder=FPaths::ProjectSavedDir()/TEXT("PreparationTest");
    IFileManager::Get().MakeDirectory(*Folder,true);
    auto A=Descriptor(2);const FString Name=FSFCAssetPreparation::Filename(Folder,A);
    FFileHelper::SaveStringToFile(TEXT("{invalid"),*Name);
    FSFCAssetPreparation Queue;Queue.Enqueue(A);Queue.Dispatch(Folder,[](const FString&){return false;},Unbound);
    TArray<FSFCAssetPreparation::FResult> Ready;const double End=FPlatformTime::Seconds()+2;
    while(Ready.IsEmpty()&&FPlatformTime::Seconds()<End){Ready=Queue.Collect();FPlatformProcess::Sleep(.001f);}
    TestEqual(TEXT("real file load completed"),Ready.Num(),1);
    if(Ready.Num()==1)TestFalse(TEXT("malformed file rejected"),Ready[0].Loaded);
    Queue.Stop();IFileManager::Get().Delete(*Name);return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFCSurfaceMetadataTest,"SFC.Preparation.SurfaceMetadataOnly",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSFCSurfaceMetadataTest::RunTest(const FString&){
    const FString Folder=FPaths::ProjectSavedDir()/TEXT("SurfaceMetadataTest");
    IFileManager::Get().MakeDirectory(*Folder,true);
    const FString Name=Folder/TEXT("patch.surface.json");
    const FString Raw=TEXT(R"JSON({"proof_schema":"sfc.ue5.offline-proof.v1","session":"test","owner_epoch":1,
"source_packet_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
"asset":{"content":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","geometry_content":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","model":"fixture","revision":1},
"asset_reference":"missing-base.json","frames":[{"owner":1,"revision":1,"model":[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]],"view":[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]],"projection":[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]],"viewport":[0,0,64,64]}],
"ue_surface_damage":{"schema":"sfc.ue.surface-damage.v1","source_geometry":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","geometry_key":"dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd","uv":[[0,0],[1,0],[0,1]],"regions":[0,0,0]}})JSON");
    FFileHelper::SaveStringToFile(Raw,*Name);FSFCSceneData Data;FString Error;
    TestTrue(TEXT("metadata reads without referenced geometry or images"),LoadSFCScene(Name,Data,Error,true));
    TestEqual(TEXT("late UV count"),Data.SurfaceUV.Num(),3);
    TestTrue(TEXT("raw geometry identity independent of layout"),Data.GeometryContent!=Data.SurfaceLayoutKey);
    TestTrue(TEXT("no geometry loaded"),Data.Corners.IsEmpty()&&Data.Images.IsEmpty());
    const FString Invalid=Raw.Replace(TEXT("\"regions\":[0,0,0]"),TEXT("\"regions\":[0,1,0]"));
    FFileHelper::SaveStringToFile(Invalid,*Name);
    TestTrue(TEXT("invalid optional map does not reject base metadata"),LoadSFCScene(Name,Data,Error,true));
    TestTrue(TEXT("mixed regions cannot become a map"),Data.SurfaceLayoutKey.IsEmpty()&&Data.SurfaceUV.IsEmpty());
    IFileManager::Get().Delete(*Name);return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFCDeferredSurfaceTest,"SFC.Preparation.DeferredSurface",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSFCDeferredSurfaceTest::RunTest(const FString&){
    FSFCAssetPreparation Queue;
    FSFCAssetPreparation::FResult Result;
    Result.Descriptor=Descriptor(1);Result.SurfaceUpdate=true;
    Result.Data.BreakPreloads.Add(TEXT("piece"));
    Queue.DeferSurface(MoveTemp(Result));
    Queue.CancelOwner(2);
    auto Batch=Queue.Collect();
    if(!TestEqual(TEXT("One continuation"),Batch.Num(),1))return false;
    TestEqual(TEXT("Break metadata survives"),Batch[0].Data.BreakPreloads.Num(),1);
    TestEqual(TEXT("No duplicate worker accounting"),Queue.Completed,0u);
    Queue.DeferSurface(MoveTemp(Batch[0]));
    Queue.CancelOwner(1);
    TestTrue(TEXT("Retired surface discarded"),Queue.Collect().IsEmpty());
    return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFCPreparationImageTest,"SFC.Preparation.RetainedImageReads",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSFCPreparationImageTest::RunTest(const FString&){
    const FString Folder=FPaths::ProjectSavedDir()/TEXT("RetainedImageTest");
    IFileManager::Get().MakeDirectory(*Folder,true);
    const auto A=Descriptor(1);const FString Name=FSFCAssetPreparation::Filename(Folder,A);
    const FString Hash=FString::ChrN(64,'a'),Original=FString::ChrN(64,'b');
    const FString ImagePath=Folder/(Hash+TEXT(".bgra"));
    const TArray<uint8> Bytes={0,1,2,3,4,5,6,7};
    const FString Raw=FString::Printf(TEXT(R"JSON({"proof_schema":"sfc.ue5.offline-proof.v1","session":"test","owner_epoch":1,
"source_packet_sha256":"%s","asset":{"content":"%s","model":"fixture","revision":1},
"positions":[[0,0,0],[1,0,0],[0,1,0]],"indices":[0,1,2],
"corners":[[0,[0,0,1],[0,0]],[1,[0,0,1],[1,0]],[2,[0,0,1],[0,1]]],
"groups":[{"first_index":0,"index_count":3,"primary":{"filename":"test"}}],
"images":{"test":{"width":2,"height":1,"sha256":"%s","original_sha256":"%s","file":"%s.bgra"}},
"frames":[{"owner":1,"revision":1,"model":[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]],"view":[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]],"projection":[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]],"viewport":[0,0,64,64]}]})JSON"),*Hash,*Original,*Hash,*Original,*Hash);
    FFileHelper::SaveStringToFile(Raw,*Name);FFileHelper::SaveArrayToFile(Bytes,*ImagePath);
    FSFCSceneData Data;FString Error;
    FSFCSceneData::FImage Expected;Expected.Width=2;Expected.Height=1;Expected.DecodedHash=Hash;Expected.OriginalHash=Original;
    auto Keys=MakeShared<TSet<FString>,ESPMode::ThreadSafe>();
    Keys->Add(Expected.DescriptorIdentity(true));
    auto Other=Expected;Other.Width=1;Other.Height=2;Keys->Add(Other.DescriptorIdentity());
    Other=Expected;Other.OriginalHash=Hash;Keys->Add(Other.DescriptorIdentity());
    FSFCImageReadStats Stats;
    TestTrue(TEXT("cold descriptor reads"),LoadSFCPreparedScene(Name,Data,Error,false,Keys,Stats));
    TestTrue(TEXT("different role, extent or original cannot skip"),Stats.Reads==1&&Stats.Reuses==0);
    Keys->Add(Expected.DescriptorIdentity());
    TestTrue(TEXT("retained descriptor loads"),LoadSFCPreparedScene(Name,Data,Error,false,Keys,Stats));
    const auto* Image=Data.Images.Find(TEXT("test"));
    TestTrue(TEXT("retained descriptor has no second pixel copy"),Image&&Image->Pixels.IsEmpty()&&Stats.Reads==1&&Stats.Reuses==1&&Stats.ReusedBytes==8);
    FSFCAssetPreparation Queue;Queue.Enqueue(A,false,true);
    Queue.Dispatch(Folder,[](const FString&){return false;},Unbound,Keys);
    TArray<FSFCAssetPreparation::FResult> Ready;const double End=FPlatformTime::Seconds()+2;
    while(!Ready.Num()&&FPlatformTime::Seconds()<End){Ready=Queue.Collect();FPlatformProcess::Sleep(.001f);}
    const auto* Reloaded=Ready.Num()?Ready[0].Data.Images.Find(TEXT("test")):nullptr;
    TestTrue(TEXT("forced retry always reads actual file"),Reloaded&&Reloaded->Pixels==Bytes&&Queue.Images.Reads==1&&Queue.Images.Reuses==0);
    Queue.Stop();IFileManager::Get().Delete(*ImagePath);
    TestFalse(TEXT("retained descriptor still requires valid file extent"),LoadSFCPreparedScene(Name,Data,Error,false,Keys,Stats));
    IFileManager::Get().Delete(*Name);return true;
}
#endif

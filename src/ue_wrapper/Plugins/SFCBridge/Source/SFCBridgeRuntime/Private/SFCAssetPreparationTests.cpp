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
bool GatedLoad(const FString&,FSFCSceneData&,FString&,bool){
    ++StartedLoads;return PreparationGate->Wait(3000);
}
sfc_source_view::Asset Descriptor(uint32 Owner){
    sfc_source_view::Asset A{};A.owner=Owner;A.revision=Owner;A.content[0]=uint8(Owner);return A;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFCPreparationCancellationTest,"SFC.Preparation.BoundedQueueAndShutdown",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSFCPreparationCancellationTest::RunTest(const FString&){
    PreparationGate=FPlatformProcess::GetSynchEventFromPool(true);StartedLoads=0;
    FSFCAssetPreparation Queue(&GatedLoad);
    for(uint32 Owner=1;Owner<=5;++Owner)Queue.Enqueue(Descriptor(Owner));
    Queue.Dispatch(TEXT("."),[](const FString&){return false;});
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
    Queue.Dispatch(TEXT("."),[](const FString&){return false;});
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
    FSFCAssetPreparation Queue;Queue.Enqueue(A);Queue.Dispatch(Folder,[](const FString&){return false;});
    TArray<FSFCAssetPreparation::FResult> Ready;const double End=FPlatformTime::Seconds()+2;
    while(Ready.IsEmpty()&&FPlatformTime::Seconds()<End){Ready=Queue.Collect();FPlatformProcess::Sleep(.001f);}
    TestEqual(TEXT("real file load completed"),Ready.Num(),1);
    if(Ready.Num()==1)TestFalse(TEXT("malformed file rejected"),Ready[0].Loaded);
    Queue.Stop();IFileManager::Get().Delete(*Name);return true;
}
#endif

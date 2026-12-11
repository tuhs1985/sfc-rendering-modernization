#pragma once
#include "CoreMinimal.h"
#include "Async/Async.h"
#include "SFCLiveSource.h"
#include "Misc/Paths.h"
#include <atomic>

// Owns values/futures only. No worker accesses live source, a world or UObject.
class FSFCAssetPreparation {
public:
    using FLoader=bool(*)(const FString&,FSFCSceneData&,FString&,bool);
    struct FResult {
        sfc_source_view::Asset Descriptor{};
        FSFCSceneData Data;
        FString Error;
        bool Loaded=false;
        double Seconds=0;
    };
    explicit FSFCAssetPreparation(FLoader InLoader=&LoadSFCScene):Loader(InLoader){}
    ~FSFCAssetPreparation(){Stop();}
    static FString Content(const sfc_source_view::Asset& A){
        FString Value;for(uint8 Byte:A.content)Value+=FString::Printf(TEXT("%02x"),Byte);return Value;
    }
    static FString Filename(const FString& Folder,const sfc_source_view::Asset& A){
        return Folder/FString::Printf(TEXT("%s-%u-%u.json"),*Content(A),A.owner,A.revision);
    }
    void Enqueue(const sfc_source_view::Asset& A){if(!Stopped)Pending.Add(A);}
    void CancelOwner(uint32 Owner){
        Pending.RemoveAll([&](const auto& A){return A.owner==Owner;});
        for(auto& Job:Active)if(Job.Descriptor.owner==Owner)Job.Cancel->store(true);
    }
    void Dispatch(const FString& Folder,TFunctionRef<bool(const FString&)> Cached){
        if(Stopped)return;
        for(int32 Index=0;Index<Pending.Num()&&Active.Num()<4;){
            const auto A=Pending[Index];
            // Do not decode the same new content concurrently for several owners.
            if(Active.ContainsByPredicate([&](const auto& Job){return !FMemory::Memcmp(Job.Descriptor.content,A.content,32);})){++Index;continue;}
            const FString Path=Filename(Folder,A);const bool MetadataOnly=Cached(Content(A));
            auto Cancel=MakeShared<std::atomic<bool>,ESPMode::ThreadSafe>(false);
            const auto Load=Loader;
            FJob Job;Job.Descriptor=A;Job.Cancel=Cancel;
            Job.Future=Async(EAsyncExecution::ThreadPool,[A,Path,MetadataOnly,Cancel,Load](){
                FResult Result;Result.Descriptor=A;const double Start=FPlatformTime::Seconds();
                if(!Cancel->load())Result.Loaded=Load(Path,Result.Data,Result.Error,MetadataOnly);
                if(Cancel->load()){Result.Loaded=false;Result.Data=FSFCSceneData();}
                Result.Seconds=FPlatformTime::Seconds()-Start;return Result;
            });
            Active.Add(MoveTemp(Job));Pending.RemoveAt(Index,1,EAllowShrinking::No);
        }
    }
    TArray<FResult> Collect(){
        TArray<FResult> Results;
        for(int32 Index=Active.Num()-1;Index>=0;--Index){
            auto& Job=Active[Index];if(!Job.Future.IsReady())continue;
            auto Result=Job.Future.Consume();
            ++Completed;TotalSeconds+=Result.Seconds;MaximumSeconds=FMath::Max(MaximumSeconds,Result.Seconds);
            if(!Job.Cancel->load())Results.Add(MoveTemp(Result));
            Active.RemoveAtSwap(Index,1,EAllowShrinking::No);
        }
        return Results;
    }
    void Stop(){
        if(Stopped)return;Stopped=true;Pending.Empty();
        for(auto& Job:Active)Job.Cancel->store(true);
        // Teardown only: drain owned work before module/resource lifetime ends.
        // Cancellation cannot interrupt an already running synchronous file read.
        for(auto& Job:Active)Job.Future.Wait();
        Active.Empty();
    }
    uint32 Completed=0;
    double TotalSeconds=0,MaximumSeconds=0;
private:
    struct FJob {
        sfc_source_view::Asset Descriptor{};
        TSharedPtr<std::atomic<bool>,ESPMode::ThreadSafe> Cancel;
        TFuture<FResult> Future;
    };
    FLoader Loader;
    TArray<sfc_source_view::Asset> Pending;
    TArray<FJob> Active;
    bool Stopped=false;
};

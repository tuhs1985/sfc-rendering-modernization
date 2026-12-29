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
        bool Loaded=false,SurfaceUpdate=false;
        FString Warm;
        FSFCImageReadStats Images;
        double Seconds=0;
    };
    explicit FSFCAssetPreparation(FLoader InLoader=nullptr):Loader(InLoader){}
    ~FSFCAssetPreparation(){Stop();}
    static FString Content(const sfc_source_view::Asset& A){
        FString Value;for(uint8 Byte:A.content)Value+=FString::Printf(TEXT("%02x"),Byte);return Value;
    }
    static FString Filename(const FString& Folder,const sfc_source_view::Asset& A,bool SurfaceUpdate=false){
        return Folder/FString::Printf(TEXT("%s-%u-%u%s.json"),*Content(A),A.owner,A.revision,SurfaceUpdate?TEXT(".surface"):TEXT(""));
    }
    void Enqueue(const sfc_source_view::Asset& A,bool SurfaceUpdate=false,bool ForcePixels=false){if(!Stopped)Pending.Add({A,SurfaceUpdate,ForcePixels});}
    void Preload(const sfc_source_view::Asset& Parent,const TArray<FString>& Contents){
        for(const auto& Hash:Contents)WarmQueue.Add({Parent,false,false,Hash});
    }
    // Keep the worker's validated bytes in the single surface flight. Base
    // requests can still dispatch while the game thread uploads the planes.
    void DeferSurface(FResult&& Result){
        check(Result.SurfaceUpdate&&!DeferredSurface.IsSet()&&!Stopped);
        DeferredSurface.Emplace(MoveTemp(Result));
    }
    void CancelOwner(uint32 Owner){
        if(DeferredSurface&&DeferredSurface->Descriptor.owner==Owner)DeferredSurface.Reset();
        WarmQueue.RemoveAll([&](const auto& Request){return Request.Descriptor.owner==Owner;});
        Pending.RemoveAll([&](const auto& Request){return Request.Descriptor.owner==Owner;});
        for(auto& Job:Active)if(Job.Descriptor.owner==Owner)Job.Cancel->store(true);
    }
    void Dispatch(const FString& Folder,TFunctionRef<bool(const FString&)> Cached,
                  TFunctionRef<bool(const sfc_source_view::Asset&)> Bound,const FSFCTextureSnapshot& Retained={}){
        if(Stopped||Active.Num()>=4)return;
        if(Pending.IsEmpty()&&Active.IsEmpty()){
            while(!WarmQueue.IsEmpty()){
                auto Next=WarmQueue.Pop(EAllowShrinking::No);
                if(!Cached(Next.Warm)&&Bound(Next.Descriptor)){Pending.Add(MoveTemp(Next));break;}
            }
        }
        if(Pending.IsEmpty())return;
        // Bind all available bases first. Only uncached geometry needs a
        // single flight per content. Metadata belongs to an owner/revision.
        for(bool Surface:{false,true}){
            if(Surface&&(DeferredSurface.IsSet()||Active.ContainsByPredicate([](const auto& Job){return Job.SurfaceUpdate;})))break;
            for(int32 Index=0;Index<Pending.Num()&&Active.Num()<4;){
                const auto Request=Pending[Index];const auto A=Request.Descriptor;
                if(Request.SurfaceUpdate!=Surface){++Index;continue;}
                const bool MetadataOnly=Request.Warm.IsEmpty()&&Cached(Content(A));
                if(Surface&&(!MetadataOnly||!Bound(A))){++Index;continue;}
                if(!MetadataOnly&&Active.ContainsByPredicate([&](const auto& Job){
                    return !FMemory::Memcmp(Job.Descriptor.content,A.content,32);
                })){++Index;continue;}
                const FString Path=Request.Warm.IsEmpty()?Filename(Folder,A,Surface):Folder/(Request.Warm+TEXT(".warm"));
                const FSFCTextureSnapshot Snapshot=(MetadataOnly&&!Surface&&!(A.owner&0x80000000u))||Request.ForcePixels?FSFCTextureSnapshot():Retained;
                auto Cancel=MakeShared<std::atomic<bool>,ESPMode::ThreadSafe>(false);
                const auto Load=Loader;
                FJob Job;Job.Descriptor=A;Job.Cancel=Cancel;Job.SurfaceUpdate=Request.SurfaceUpdate;
                Job.Future=Async(EAsyncExecution::ThreadPool,[A,Path,MetadataOnly,Cancel,Load,Snapshot,SurfaceUpdate=Request.SurfaceUpdate,Warm=Request.Warm](){
                    FResult Result;Result.Warm=Warm;Result.Descriptor=A;Result.SurfaceUpdate=SurfaceUpdate;const double Start=FPlatformTime::Seconds();
                    if(!Cancel->load())Result.Loaded=Load?Load(Path,Result.Data,Result.Error,MetadataOnly):
                        LoadSFCPreparedScene(Path,Result.Data,Result.Error,MetadataOnly,Snapshot,Result.Images);
                    if(Cancel->load()){Result.Loaded=false;Result.Data=FSFCSceneData();}
                    Result.Seconds=FPlatformTime::Seconds()-Start;return Result;
                });
                Active.Add(MoveTemp(Job));Pending.RemoveAt(Index,1,EAllowShrinking::No);
                if(Surface)break;
            }
        }
    }
    TArray<FResult> Collect(){
        TArray<FResult> Results;
        for(int32 Index=Active.Num()-1;Index>=0;--Index){
            auto& Job=Active[Index];if(!Job.Future.IsReady())continue;
            auto Result=Job.Future.Consume();
            Images.Reads+=Result.Images.Reads;Images.Reuses+=Result.Images.Reuses;Images.ReusedBytes+=Result.Images.ReusedBytes;
            Images.JsonSeconds+=Result.Images.JsonSeconds;Images.ImageSeconds+=Result.Images.ImageSeconds;
            ++Completed;TotalSeconds+=Result.Seconds;MaximumSeconds=FMath::Max(MaximumSeconds,Result.Seconds);
            if(!Job.Cancel->load())Results.Add(MoveTemp(Result));
            Active.RemoveAtSwap(Index,1,EAllowShrinking::No);
        }
        if(DeferredSurface){
            Results.Add(MoveTemp(DeferredSurface.GetValue()));
            DeferredSurface.Reset();
        }
        return Results;
    }
    void Stop(){
        if(Stopped)return;Stopped=true;Pending.Empty();DeferredSurface.Reset();WarmQueue.Empty();
        for(auto& Job:Active)Job.Cancel->store(true);
        // Teardown only: drain owned work before module/resource lifetime ends.
        // Cancellation cannot interrupt an already running synchronous file read.
        for(auto& Job:Active)Job.Future.Wait();
        Active.Empty();
    }
    FSFCImageReadStats Images;
    uint32 WarmBuilt=0,WarmHits=0,WarmMisses=0;
    uint32 Completed=0;
    double TotalSeconds=0,MaximumSeconds=0;
private:
    struct FJob {
        sfc_source_view::Asset Descriptor{};
        bool SurfaceUpdate=false;
        TSharedPtr<std::atomic<bool>,ESPMode::ThreadSafe> Cancel;
        TFuture<FResult> Future;
    };
    FLoader Loader;
    struct FRequest {sfc_source_view::Asset Descriptor{};bool SurfaceUpdate=false,ForcePixels=false;FString Warm{};};
    TOptional<FResult> DeferredSurface;
    TArray<FRequest> WarmQueue;
    TArray<FRequest> Pending;
    TArray<FJob> Active;
    bool Stopped=false;
};

#pragma once
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/FileHelper.h"
#include "Framework/Application/SlateApplication.h"
#include <atomic>

// Compiled into the isolated simulator host only. No ini or driver changes.
namespace SFCPairProbe {
inline FString Directory;
struct FStamp {uint64 At,Stage,Frame;};
inline constexpr uint32 MaxStamps=65536;
inline FStamp Stamps[MaxStamps]{};
inline std::atomic<uint32> Count{0};
inline std::atomic<bool> Recording{false};
inline bool HidePreview=false;
inline int32 PreviewCalls=0;
inline bool PresentFirst=false;
inline int32 Requests=0,PostTicks=0;
inline FDelegateHandle Post;
inline uint64 QueuedFrame=0;
inline TFunction<bool()> Queued;
inline void CancelPost(){
    if(Post.IsValid()&&FSlateApplication::IsInitialized())FSlateApplication::Get().OnPostTick().Remove(Post);
    Post.Reset();
    Queued=nullptr;
}
inline bool DrawPreview(){
    ++PreviewCalls;
    return !HidePreview;
}
inline void Mark(uint64 Stage,uint64 Frame){
    if(!Recording.load(std::memory_order_relaxed))return;
    const uint32 Index=Count.fetch_add(1,std::memory_order_relaxed);
    if(Index<MaxStamps)Stamps[Index]={FPlatformTime::Cycles64(),Stage,Frame};
}
inline float Limit(){
    int32 Rate=360;
    if(!FParse::Param(FCommandLine::Get(),TEXT("SFCDuplexProof")))return 360.f;
    FParse::Value(FCommandLine::Get(),TEXT("SFCPairHz="),Rate);
    switch(Rate){
        case 180:case 240:case 300:case 360:case 450:case 480:case 540:case 600:case 720:
            return float(Rate);
        default:return 360.f;
    }
}
struct FPump {
    static constexpr int32 Capacity=16384;
    struct FSample {uint64 At,Source,Sequence;};
    TArray<FSample> Samples;
    FPump(){
        if(FParse::Param(FCommandLine::Get(),TEXT("SFCPairIntervals")))Samples.Reserve(Capacity);
    }
    void Record(uint64 At,uint64 Source,uint64 Sequence){
        if(Samples.Max()&&Samples.Num()<Capacity)Samples.Add(FSample{At,Source,Sequence});
    }
    void Save(){
        // After the render delegate is removed and its work has drained.
        Recording.store(false);
        if(Directory.IsEmpty())return;
        FFileHelper::SaveStringToFile(FString::Printf(TEXT("%d %d"),PreviewCalls,int32(HidePreview)),
            *(Directory/TEXT("pair-preview.txt")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        FFileHelper::SaveStringToFile(FString::Printf(TEXT("%d %d %d"),int32(PresentFirst),Requests,PostTicks),
            *(Directory/TEXT("pair-order.txt")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        if(!Samples.Num()||Samples.Num()==Capacity||Count.load()>=MaxStamps)return;
        static_assert(sizeof(FStamp)==24);
        FFileHelper::SaveArrayToFile(TArrayView<const uint8>(
            reinterpret_cast<const uint8*>(Stamps),Count.load()*sizeof(FStamp)),*(Directory/TEXT("pair-stages.bin")));
        static_assert(sizeof(FSample)==24);
        FFileHelper::SaveArrayToFile(TArrayView<const uint8>(
            reinterpret_cast<const uint8*>(Samples.GetData()),Samples.Num()*sizeof(FSample)),
            *(Directory/TEXT("pair-pump.bin")));
    }
};
}

inline bool RecordPairSchedule(const FString& Directory){
    SFCPairProbe::Directory=Directory;
    SFCPairProbe::HidePreview=FParse::Param(FCommandLine::Get(),TEXT("SFCDuplexProof"))&&
        FParse::Param(FCommandLine::Get(),TEXT("SFCPairHidePreview"));
    SFCPairProbe::PresentFirst=FParse::Param(FCommandLine::Get(),TEXT("SFCDuplexProof"))&&
        FParse::Param(FCommandLine::Get(),TEXT("SFCPairPresentFirst"));
    SFCPairProbe::Recording.store(FParse::Param(FCommandLine::Get(),TEXT("SFCPairIntervals")));
    int32 Mode=0;
    if(!FParse::Value(FCommandLine::Get(),TEXT("SFCPairSchedule="),Mode)||Mode<0||Mode>3)return false;
    auto& Manager=IConsoleManager::Get();
    IConsoleVariable* Lag=Manager.FindConsoleVariable(TEXT("r.OneFrameThreadLag"));
    IConsoleVariable* Finish=Manager.FindConsoleVariable(TEXT("r.FinishCurrentFrame"));
    if(!Lag||!Finish)return false;
    const int32 OldLag=Lag->GetInt(),OldFinish=Finish->GetInt();
    if(Mode&1)Lag->Set(0,ECVF_SetByCode);
    if(Mode&2)Finish->Set(-1,ECVF_SetByCode);
    const int32 MeasuredLag=Lag->GetInt(),MeasuredFinish=Finish->GetInt();
    return FFileHelper::SaveStringToFile(
        FString::Printf(TEXT("%d %d %d %d %d"),Mode,OldLag,OldFinish,MeasuredLag,MeasuredFinish),
        *(Directory/TEXT("pair-schedule.txt")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM)
        &&MeasuredLag==((Mode&1)?0:OldLag)&&MeasuredFinish==((Mode&2)?-1:OldFinish);
}

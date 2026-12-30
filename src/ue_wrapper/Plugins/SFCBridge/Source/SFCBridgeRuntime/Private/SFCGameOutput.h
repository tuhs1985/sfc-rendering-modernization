#pragma once
#include "CoreMinimal.h"
#include "SFCOutputProducer.h"
#include "ue_capture_layout.h"
#include "SFCLiveSource.h"
class USFCSessionSubsystem;
class USFCWorldSubsystem;
// Default-off additive backend component. Source ownership/identity stays with
// the retained scene; capture changes only the diagnostic actor's world pose.
// Caller must supply the existing parent's uniquely selected player anchor.
class FSFCGameOutput {
    bool ComparisonAllowed=false;
public:
    bool Start(const FString& Receiver,const FString& SourceMap,const SFCSource::Point& WorldOffset,FString& Error,bool Cohort=false);
    bool BeforeCapture(USFCWorldSubsystem* World,USFCSessionSubsystem* Session,const FSFCLiveSource& Source,bool& Capture,FString& Error);
    bool AfterCapture(USFCWorldSubsystem* World,FString& Error);
    bool AwaitingFragment(uint64 Sequence)const{return DeferredSequence&&DeferredSequence==Sequence&&LastSequence!=Sequence;}
    void Stop(){Producer.Stop();Prepared=false;}
    ~FSFCGameOutput(){Stop();}
private:
    void TraceReadiness(const TCHAR* Stage);
    FSFCOutputProducer Producer;
    sfc_ue_capture::Generation CaptureGeneration;
    FString LastReadiness,ReadinessFile,ReadinessHistory;
    bool ReadinessProbe=false;
    uint32 ReadinessRecords=0;
    FString SessionName,BoundContent;
    std::array<uint64_t,2> Session{};
    SFCSource::Point Offset{};
    sfc_ue_export::Packet Pending;
    uint64 LastSequence=0,DeferredSequence=0;
    TSet<uint64> PreviousFragments, PendingFragments;
    uint32 BoundOwner=0,BoundRevision=0,BoundModel=0,BoundSource=0;
    bool Started=false,Prepared=false,CohortMode=false;
};

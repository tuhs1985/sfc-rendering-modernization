#pragma once
#include "Performance/LatencyMarkerModule.h"
#include "Misc/ScopeLock.h"

// Slate passes this same render frame number to both D3D12 Present callbacks.
// Correlate by number, never by assuming the RHI is one image behind Slate.
// A late callback with an expired tag leaves a visible hole in the audit.
namespace sfc_pair {
class FPairedTiming final : public ILatencyMarkerModule {
    FCriticalSection Guard;
    DeliveryPage* Target=nullptr;
    std::atomic<uint64> Source[256]{};
    void Mark(uint64 Frame,bool Begin){
        const uint64 Time=ticks();
        const uint64 Key=Source[Frame%256].load(std::memory_order_acquire);
        if(!Key||(Key>>32)!=Frame)return;
        FScopeLock Lock(&Guard);
        if(!Target)return;
        const uint32 Id=uint32(Key);
        if(!Id||Id>Limit)return;
        auto& D=Target->rows[Id-1];
        uint64& Value=Begin?D.begin:D.end;
        if(Value||D.ueFrame!=Frame){word(Target->header.faults).fetch_add(1);return;}
        Value=Time;
    }
public:
    static FPairedTiming& Instance(){static FPairedTiming Timing;return Timing;}
    void Attach(DeliveryPage* Page){
        {FScopeLock Lock(&Guard);Target=Page;}
        IModularFeatures::Get().RegisterModularFeature(GetModularFeatureName(),this);
    }
    void Detach(){
        IModularFeatures::Get().UnregisterModularFeature(GetModularFeatureName(),this);
        FScopeLock Lock(&Guard);
        Target=nullptr;
    }
    void Tag(DeliverySample& D,uint64 Id){
        D.ueFrame=GFrameCounterRenderThread;
        Source[D.ueFrame%256].store((D.ueFrame<<32)|Id,std::memory_order_release);
    }
    void SetPresentLatencyMarkerStart(uint64 Frame) override{Mark(Frame,true);}
    void SetPresentLatencyMarkerEnd(uint64 Frame) override{Mark(Frame,false);}
    // Passive observer in the isolated presenter only. No driver controls.
    void Initialize() override{}
    void SetEnabled(bool) override{}
    bool GetEnabled() override{return true;}
    bool GetAvailable() override{return true;}
    void SetFlashIndicatorEnabled(bool) override{}
    bool GetFlashIndicatorEnabled() override{return false;}
    void SetInputSampleLatencyMarker(uint64) override{}
    void SetSimulationLatencyMarkerStart(uint64) override{}
    void SetSimulationLatencyMarkerEnd(uint64) override{}
    void SetRenderSubmitLatencyMarkerStart(uint64) override{}
    void SetRenderSubmitLatencyMarkerEnd(uint64) override{}
    void SetFlashIndicatorLatencyMarker(uint64) override{}
    void SetCustomLatencyMarker(uint32,uint64) override{}
    float GetTotalLatencyInMs() override{return 0;}
    float GetGameLatencyInMs() override{return 0;}
    float GetRenderLatencyInMs() override{return 0;}
    float GetSimulationLatencyInMs() override{return 0;}
    float GetRenderSubmitLatencyInMs() override{return 0;}
    float GetPresentLatencyInMs() override{return 0;}
    float GetDriverLatencyInMs() override{return 0;}
    float GetOSRenderQueueLatencyInMs() override{return 0;}
    float GetGPURenderLatencyInMs() override{return 0;}
    float GetRenderSubmitOffsetFromFrameStartInMs() override{return 0;}
    float GetPresentOffsetFromFrameStartInMs() override{return 0;}
    float GetDriverOffsetFromFrameStartInMs() override{return 0;}
    float GetOSRenderQueueOffsetFromFrameStartInMs() override{return 0;}
    float GetGPURenderOffsetFromFrameStartInMs() override{return 0;}
};
}

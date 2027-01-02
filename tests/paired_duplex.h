#pragma once
// Simulator only. Publish the result of the existing Acquire/Commit decision,
// never feed the returned colour back into the next native draw.
#include "paired_producer.h"
#include "paired_fence_observer.h"

class DuplexProbe {
    sfc_pair::Producer image;
    FinalFenceObserver observer;
    bool enabled=false;
public:
    DuplexProbe(){
        enabled=GetEnvironmentVariableW(L"SFC_PAIR_LINK",nullptr,0)!=0;
        if(enabled&&!image.link.mapSession())throw std::runtime_error("Simulator link missing");
    }
    void publish(ID3D11DeviceContext* context, native_gate::Fixture& target,
                 uint32_t frame, uint64_t decisionEnd){
        using namespace sfc_pair;
        // Both controls pay the 8x native final resolve. Only D exports it.
        context->ResolveSubresource(target.resolved.Get(),0,target.colour.Get(),0,
                                    DXGI_FORMAT_R8G8B8A8_UNORM);
        if(!enabled||image.link.stopping())return;
        auto& link=image.link;
        auto& ctl=link.page->control;
        if(!word(ctl.phase).load())return;
        if(!link.bind(true)||frame>Limit){link.fail(BadSession);return;}
        word(ctl.generation).store(1);
        word(ctl.nativeEvents).store(int32_t(frame));
        auto* sample=link.row(frame);
        sample->source=frame;
        sample->start=decisionEnd;
        // A busy slot is a counted miss. Never poll it from this frame.
        if(image.submit(target.resolved.Get(),frame,decisionEnd,{0,0,target.w,target.h},frame)
             &&sample->serial==1&&GetEnvironmentVariableW(L"SFC_SIM_OBSERVE_FENCE",nullptr,0)){
            const uint64_t slot=link.detail(frame)->slot;
            if(!slot||slot>2)throw std::runtime_error("Invalid first native export slot");
            observer.start(context,link.page->slots[slot-1].packet.readyFence);
        }
    }
    void save(const std::filesystem::path& path){observer.save(path);}
};

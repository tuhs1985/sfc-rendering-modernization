#pragma once
#include <cstdint>
namespace trial {
enum Mode:unsigned {Full,Plain,Selective,Hidden,Stale,Missing,Dependent,Clipped,Swapped,After,ModeCount};
constexpr unsigned Samples=64*48*8;
struct Stats {
    uint64_t iaVertices,iaPrimitives,vertexCalls,pixelCalls,clipIn,clipOut;
    uint32_t copies,hiddenDraws,witnesses,feature,hardware,submissions;
};
static_assert(sizeof(Stats)==72);
struct Clock {
    uint64_t cpuHz,first,beforeLock,locked,complete,gpuHz,begin,resolve,end,packed,returnCopy,unpack;
};
static_assert(sizeof(Clock)==96);
struct Probe {
    bool (*begin)(Mode);
    bool (*finish)(Stats*,void*,void*);
    void (*close)();
    unsigned barrier,error,monitor;
    Clock clock;
};
struct Record {
    uint32_t view,style,mode,epoch,visited,hash,called,indices,omitted,mixed,admitted,edited;
    Stats gpu;
};
static_assert(sizeof(Record)==120);
} // namespace trial

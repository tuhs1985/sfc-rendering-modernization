#pragma once
#include <cstdint>

// Session-private memory. A slot has exactly one writer until publication.
// Consumer returns it only after the import GPU has finished reading.
namespace InspectorLink {
struct Slot {
    volatile int32_t phase; // 0 free, 1 writing, 2 published, 3 reading
    uint32_t process, width, height, generation, sequence;
    uint64_t luid, fence, texture, value, epoch;
};
struct Channel {
    volatile int32_t fallback;
    volatile int32_t cameraLock;
    uint32_t sequence, generation;
    double view[16];
    Slot slots[3];
};
constexpr int Offset=64;
constexpr int Pixels=4096;
constexpr int Capacity=Pixels+1920*1080*4;
static_assert(sizeof(Slot)==64 && sizeof(Channel)==336 && sizeof(Channel)+Offset<Pixels);
}

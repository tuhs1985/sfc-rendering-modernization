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
// The producer pins the immutable mesh until every referring slot is free.
// Zero generation means the old colour-only path, with no auxiliary transfers.
struct Coverage {
    uint64_t depth, epoch, mesh;
    uint32_t vertices, indices, generation, sequence;
    float clip[16], pitch, farDepth, numerator;
    uint32_t flags; // Reuses tail padding. Bit 0 is coverage, bit 1 enables 200% depth blend, bits 2-3 are interior AA.
};
struct Channel {
    volatile int32_t fallback;
    volatile int32_t cameraLock;
    uint32_t sequence, generation;
    double view[16];
    Slot slots[3];
    Coverage coverage[3];
};
constexpr int Offset=64;
constexpr int Pixels=4096;
constexpr int Capacity=Pixels+1920*1080*4;
static_assert(sizeof(Slot)==64 && sizeof(Coverage)==120 && sizeof(Channel)==696 && sizeof(Channel)+Offset<Pixels);
}

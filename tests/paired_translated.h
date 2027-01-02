#pragma once
// Process-local handoff between the isolated DirectDraw fixture and its SDK add-on.
struct TranslatedCheck {
    enum Mode : unsigned { Full, Absent, Mirror, Remove, Fault, Reuse, Unknown,
        BatchMirror, ShipLast, ShipFirst, MissingSpan, ExpiredSpan };
    struct Span { unsigned epoch,owner,count; };
    unsigned epoch=0;
    struct Batch { Span spans[2]; unsigned offset,count; } batch{};
    static_assert(sizeof(Batch)==8*sizeof(unsigned));
    static constexpr unsigned Bytes=64*48*8*8;
    // This witness is explicit fixture input, unavailable in an ordinary SDK draw.
    struct Edit {
        unsigned left,top,right,bottom;
        unsigned op,word,glyphX,glyphY;
        unsigned coverage[8]{}; // six 4-bit columns per row, seven rows
    } edit{};
    unsigned step = 0, n = 0, mode = 0;
    unsigned issued = 0, rejected = 0, mask = 0, error = 0;
    bool (*finish)(void*,void*,void*,void*) = nullptr;
    void (*close)() = nullptr;
    struct Row {
        unsigned step, op, count, colour, depth, secondary, samples;
    } events[512]{};
    void record(unsigned op, unsigned count=0, unsigned colour=0, unsigned depth=0,
                unsigned secondary=0, unsigned samples=0) noexcept {
        if (step && n < 512) events[n++]={step,op,count,colour,depth,secondary,samples};
    }
};

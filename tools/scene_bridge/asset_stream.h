#pragma once
#include <cstdint>
namespace asset_stream {
constexpr uint32_t Offset=160,Magic=0x31545341,Version=1,SlotBytes=2*1024*1024;
struct Capability {uint32_t magic=0,version=0,bytes=0,budget=0,slot=0,flags=0,reserved[2]{};};
static_assert(sizeof(Capability)==32);
inline bool valid(const Capability& c){return c.magic==Magic&&c.version==Version&&c.bytes==sizeof(c)&&
    c.budget>=SlotBytes&&c.budget<=128*1024*1024&&c.slot==SlotBytes&&c.flags==1&&!c.reserved[0]&&!c.reserved[1];}
template<class Word>inline bool final_chunk(const Word* d){static_assert(sizeof(Word)==4);return d&&d[11]==Version&&d[10]==1&&d[7]<=d[8]&&d[2]==d[8]-d[7];}
}

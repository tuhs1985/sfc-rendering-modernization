#pragma once
#include "source_ranges.h"
#include <cstring>

// Byte-for-byte inverse is in source_delta.py. Only the dump reader
// compresses to disk. Physical slots and their limits are unchanged.
namespace sfc_source {
template<class Pipe> class Compact {
    Pipe& pipe;
    unsigned char buffer[40]{};
    U previous[32][9]{};
    U used=0,count=0;
    bool bad=false,ended=false;
    bool emit(){
        Event record{};
        std::memcpy(&record,buffer,sizeof(record));
        used=0;
        if(!pipe.put(record)){bad=true;return false;}
        return true;
    }
    bool append(const unsigned char* data,U length){
        while(length){
            U n=length<40-used?length:40-used;
            std::memcpy(buffer+used,data,n);
            used+=n;length-=n;data+=n;
            if(used==40&&!emit())return false;
        }
        return true;
    }
public:
    explicit Compact(Pipe& target):pipe(target){}
    bool put(const Event& row){
        if(bad||ended||!row.kind||row.kind>=32||count>=(1u<<24)){bad=true;return false;}
        ++count;
        U mask=row.kind;
        U* before=previous[row.kind];
        unsigned char bytes[2+9*5]{};
        U size=2;
        for(U i=0;i<9;++i){
            U v=i?row.p[i-1]:row.scene;
            if(before[i]==v)continue;
            mask|=32u<<i;
            const U d=v-before[i];
            before[i]=v;
            U z=(d<<1)^(0u-(d>>31));
            while(z>=128){
                bytes[size++]=static_cast<unsigned char>(128|(z&127));
                z>>=7;
            }
            bytes[size++]=static_cast<unsigned char>(z);
        }
        bytes[0]=static_cast<unsigned char>(mask&255);
        bytes[1]=static_cast<unsigned char>(mask>>8);
        return append(bytes,size);
    }
    bool finish(){
        if(!count||bad||ended)return false;
        ended=true;
        std::memset(buffer+used,0,40-used);
        return emit()&&pipe.finish();
    }
};
} // namespace sfc_source

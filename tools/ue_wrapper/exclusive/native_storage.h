#pragma once
#include <windows.h>

// One private mapping kept by the post-exit reader. The x86 recorder only
// addresses one current block per stream. Retiring a view never reuses bytes.
namespace sfc_observe {
template<class T,DWORD Offset,DWORD Capacity,DWORD Block>
class Stream {
    static_assert(Offset%65536==0 && (Block*sizeof(T))%65536==0 && Capacity%Block==0);
    T* data=nullptr;
    DWORD base=0;
public:
    void release() {
        if(data) UnmapViewOfFile(data);
        data=nullptr;
    }
    // Single writer under the recorder lock. A failed block seals the prefix
    // of just this stream. Do not retry a failed mapping on every draw.
    void put(HANDLE file,volatile LONG& written,volatile LONG& lost,const T& value) {
        const auto index=static_cast<DWORD>(written);
        if(lost || index>=Capacity) {InterlockedIncrement(&lost);return;}
        if(!data || index-base>=Block) {
            release();
            base=index;
            data=static_cast<T*>(MapViewOfFile(file,FILE_MAP_WRITE,0,
                Offset+base*sizeof(T),Block*sizeof(T)));
            if(!data) {InterlockedIncrement(&lost);return;}
        }
        data[index-base]=value;
        written=static_cast<LONG>(index+1);
    }
};
}

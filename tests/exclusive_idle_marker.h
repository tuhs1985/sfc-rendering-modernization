// Synthetic idle-only lifetime check. These tokens are owned by the EXE and
// cannot hold either a device or a buffer alive. They outlive the test DLL.
namespace marker {
struct Ref final : IUnknown {
    volatile LONG refs=1,adds=0,releases=0;
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID id,void** p) override {
        if(!p)return E_POINTER;
        *p=nullptr;
        if(!IsEqualGUID(id,__uuidof(IUnknown)))return E_NOINTERFACE;
        *p=this;
        AddRef();
        return S_OK;
    }
    ULONG STDMETHODCALLTYPE AddRef() override {
        InterlockedIncrement(&adds);
        return InterlockedIncrement(&refs);
    }
    ULONG STDMETHODCALLTYPE Release() override {
        InterlockedIncrement(&releases);
        return InterlockedDecrement(&refs);
    }
};
static Ref refs[1024];
inline void report(const char* point) {
    for(unsigned i=0;i<_countof(refs);++i){
        auto& r=refs[i];
        if(r.adds)std::cout<<point<<' '<<i<<' '<<r.adds<<' '<<r.releases<<' '<<r.refs<<'\n';
    }
    std::cout.flush();
}
}
extern "C" __declspec(dllexport) IUnknown* IdleMarker(unsigned ordinal){
    return ordinal<_countof(marker::refs) ? &marker::refs[ordinal] : nullptr;
}

// The EXE holds the callback code and the storage until process exit.
// The add-on may unload between its device_end and the real destruction.
// No resource pointer or device reference is kept. No file I/O in callbacks.
namespace receipt {
struct Entry {
    LONG count;
    DWORD tid;
    LARGE_INTEGER tick;
};
static Entry rows[2049]{};
static void WINAPI retired(void* item){
    auto& r=*static_cast<Entry*>(item);
    if(InterlockedIncrement(&r.count)!=1)return;
    r.tid=GetCurrentThreadId();
    QueryPerformanceCounter(&r.tick);
}
inline void save(){
    std::ofstream file("retirements.bin",std::ios::binary|std::ios::out);
    static_assert(sizeof(Entry)==16);
    file.write(reinterpret_cast<const char*>(rows),sizeof(rows));
    file.close();
    if(!file)throw std::runtime_error("No resource retirement evidence");
}
}
// Key zero records the time at which the SDK reports device shutdown.
extern "C" __declspec(dllexport) void* NoticeSlot(unsigned key){
    return key<_countof(receipt::rows)?&receipt::rows[key]:nullptr;
}
extern "C" __declspec(dllexport) void WINAPI NoticeDone(void* entry){
    receipt::retired(entry);
}

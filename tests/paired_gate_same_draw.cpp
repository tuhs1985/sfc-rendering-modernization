// Additional hidden-test observer. Use the same comparator and trial API,
// with a second draw listener for Full and Absent only. No gameplay code.
#define GATE_OBSERVER
#define OpenPair OpenOrdinaryComparison
#include "paired_gate_split.cpp"
#undef OpenPair

namespace {
Pair sliced;
U observedCalls=0,pieces=0,records=0;
bool fixed_draw(api::command_list* cmd,U n,U instances,U start,INT base,U first){
    if(!enabled||busy||t.mode>Absent||t.error)return false;
    busy=true;
    try{
        auto* c=reinterpret_cast<ID3D11DeviceContext*>(uintptr_t(cmd->get_native()));
        if(c!=work.ctx.Get()||first||instances!=1||!n||n%3||++observedCalls!=t.calls)
            throw std::runtime_error("Unmatched callback");
        ComPtr<ID3D11RenderTargetView> rt;
        ComPtr<ID3D11DepthStencilView> ds;
        c->OMGetRenderTargets(1,&rt,&ds);
        if(!rt||!ds)throw std::runtime_error("No drawing surface");
        if(observedCalls==1){
            if(!sliced.c)sliced.init(work.d.Get());
            work.side.copy(c,work.main);
            work.scratch.copy(c,work.main);
            sliced.copy(c,work.main);
        }
        // These two receive identical commands. All three draws use the
        // already bound buffers, constants, shaders, textures and viewport.
        for(auto* target:{&work.side,&work.scratch}){
            c->OMSetRenderTargets(1,target->rt.GetAddressOf(),target->ds.Get());
            c->DrawIndexed(n,start,base);
        }
        c->OMSetRenderTargets(1,sliced.rt.GetAddressOf(),sliced.ds.Get());
        // Preserve every complete triangle, in order, with different cuts.
        while(n){
            const U take=n<141?n:141;
            c->DrawIndexed(take,start,base);++pieces;
            start+=take;n-=take;
        }
        c->OMSetRenderTargets(1,rt.GetAddressOf(),ds.Get());
    }catch(...){t.error=21;}
    busy=false;
    return false;
}
void fixed_begin(U mode){
    observedCalls=pieces=0;
    begin(mode);
}
bool fixed_finish(U* output){
    if(!finish(output))return false;
    if(t.mode>Absent)return true;
    if(!observedCalls||observedCalls!=t.calls||pieces<=observedCalls||++records>96)return false;
    U differences[12]{};
    const Pair& native=t.mode==Full?work.full:work.absent;
    try{
        work.diff(native,work.side,differences,differences+2);
        work.diff(work.side,work.scratch,differences+4,differences+6);
        work.diff(work.side,sliced,differences+8,differences+10);
    }catch(...){return false;}
    FILE* f=nullptr;
    if(fopen_s(&f,"same-draw.txt",records==1?"wx":"a")||!f)return false;
    std::fprintf(f,"%u %u %u %u",records,t.mode,observedCalls,pieces);
    for(auto n:differences)std::fprintf(f," %u",n);
    std::fprintf(f,"\n");
    return std::fclose(f)==0;
}
void fixed_release(){
    reshade::unregister_event<reshade::addon_event::draw_indexed>(fixed_draw);
    sliced=Pair{};
    release();
}
}
extern "C" __declspec(dllexport) Trial* OpenPair(){
    wchar_t path[MAX_PATH]{};
    const DWORD n=GetModuleFileNameW(nullptr,path,MAX_PATH);
    if(!n||n>=MAX_PATH||!wcsrchr(path,L'\\')||_wcsicmp(wcsrchr(path,L'\\')+1,L"gatepair.exe")||
       !GetEnvironmentVariableW(L"SFC_OFFLINE_SAME_DRAW",nullptr,0))return nullptr;
    reshade::register_event<reshade::addon_event::draw_indexed>(fixed_draw);
    t.start=fixed_begin;t.finish=fixed_finish;t.release=fixed_release;
    return &t;
}

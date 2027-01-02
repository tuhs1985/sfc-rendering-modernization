// Drive the real x86 recorder past all four limits of the 003 engagement.
#include "exclusive_manager.h"

struct Draw {
    DWORD ecx=Fake::Manager,arg1=40,arg2=80,arg3=1,return_address=0x0042e55d;
};
// The same label appears across view changes and after the former sample ceiling.
struct Example {
    DWORD ship=Fake::Manager,ship_vtable=0x007b8d4c,return_address=0x004efc49;
    DWORD visual=0xb000,manager=Fake::Manager,owner_id=0,source=0xb800,model0=0xc000;
};
struct FleetRead:Fake {
    bool operator()(DWORD at,void* dst,DWORD size) {
        constexpr Example example{};
        if(at==example.visual+0x14 && size==256) {
            const char name[256]="synthetic\\dart.mod";
            std::memcpy(dst,name,size);
            return true;
        }
        if(size==4 && (at==example.visual+0x158 || at==example.model0+0x10 || at==example.model0+0x14)) {
            const DWORD value=at==example.visual+0x158?example.source:(at==example.model0+0x10?40u:80u);
            std::memcpy(dst,&value,size);
            return true;
        }
        return Fake::operator()(at,dst,size);
    }
};
struct State { DWORD owner_id,ship=1,visual=2,model0=3,source=4; };
struct Owner {
    struct Id { DWORD owner,ship=1,visual=2,model=3,source=4,thread,manager=Fake::Manager,list=80,count=40; } identity;
    DWORD revision=0;
    bool retired=false,failed=false;
};
struct Registry {
    DWORD owner_count=64,last_capture_frame=0,persistentFrame=0;
    Owner owners[64]{};
    struct Table {
        struct Store { struct Header { DWORD frame=0; } header; } data,*store=&data;
        struct Batch {
            DWORD frame=0,count=0,anchor=0,revision=0;
            std::uint64_t offered=0,sequence=0,checksum=0;
            std::array<DWORD,96> rows[64]{};
        } pending;
    } cohort;
};

static void check_overflow() {
    // Fill one real block, cross its ceiling and keep the other stream usable.
    const auto file=CreateFileMappingW(INVALID_HANDLE_VALUE,nullptr,PAGE_READWRITE,0,131072,nullptr);
    require(file!=nullptr,"test mapping failed");
    ob::Stream<DWORD,0,16384,16384> first;
    ob::Stream<DWORD,65536,16384,16384> second;
    volatile LONG a=0,b=0,lost=0,other=0;
    for(DWORD i=1;i<=16386;++i)first.put(file,a,lost,i);
    second.put(file,b,other,73);
    first.release();second.release();
    auto* words=static_cast<const DWORD*>(MapViewOfFile(file,FILE_MAP_READ,0,0,131072));
    require(words && a==16384 && lost==2 && b==1 && !other && words[0]==1 &&
            words[16383]==16384 && words[16384]==73,"overflow touched the wrong stream");
    UnmapViewOfFile(words);
    CloseHandle(file);
}

int main() {
    try {
        check_overflow();
        ob::Trace t;
        require(t.open(),"expected private fleet mapping");
        FleetRead read;
        read.view(0,1720);
        Registry live;
        const Draw draw{};
        const auto tid=GetCurrentThreadId();
        constexpr DWORD m=Fake::Manager;
        for(DWORD i=0;i<64;++i) {
            auto& entry=live.owners[i];
            entry.identity.owner=i+1;entry.identity.thread=tid;
            entry.revision=i<62?i+1:0;
            entry.failed=i==63;
        }
        for(DWORD n=1;n<=11226;++n) {
            read.depth=0;
            t.start(m,tid,0x4012f8,n,read);
            read.depth=1;
            t.set_view(m,tid,Fake::Input,read);
            if(n>3626) {
                live.persistentFrame=live.last_capture_frame=n;
                auto& p=live.cohort.pending;
                p.count=62;
                for(DWORD i=0;i<65;++i) {
                    State state{i%64+1};
                    t.visit(tid,state.owner_id,ob::Visited|ob::Model);
                    t.model(tid,state.owner_id,m,0,read);
                    t.polygon(m,tid,state.owner_id,true,read);
                    t.dispatch(tid,draw,1,&state,live,read);
                    if(i<p.count) {
                        auto& row=p.rows[i];
                        row[1]=row[7]=i+1;row[2]=n;row[4]=row[48]=1;
                        std::memcpy(row.data()+8,read.words.data(),68);
                        std::memcpy(row.data()+49,read.words.data(),160);
                    }
                }
                if(n==4097) for(DWORD i=65;i<=ob::Owners;++i)t.visit(tid,i,ob::Visited);
                t.boundary(tid);
                for(DWORD i=0;i<(n==4097?29u:6u);++i) {
                    if(i<2) {
                        constexpr Example example{};
                        t.visual(tid,example,2);
                        t.model_evidence(tid,example,true,read);
                        t.model(tid,0,m,0,read);
                    }
                    t.polygon(m,tid,0,false,read);
                    t.dispatch(tid,draw,3,static_cast<const State*>(nullptr),live,read);
                }
                t.batch_finished(tid);
            }
            t.seal(tid,live);
            t.finish(m,tid,0x401313,read);
        }
        require(t.entries()==11226,"missing fleet scenes");
        return 0;
    } catch(const std::exception& e) {
        std::fprintf(stderr,"%s\n",e.what());
        return 1;
    }
}

// Exercise the same staged callbacks in an ordinary local test executable.
// Only synthetic state. Never start the component or open a game process.
#include "observed.cpp"
#include <cstdio>
#include <cstdlib>

// Run the existing lifecycle bodies with synthetic callbacks. Never enter a
// real game process. Check the indexed list, stale child and reused address.
namespace debris_test {
DWORD child[64]{},visual[128]{},model[32]{},ends[]{1,3};
DWORD polygons[3]{},overlay[3]{};
float positions[]{-2.f,1.f,0.f,0.f,2.f,1.f,3.f,0.f,-1.f};
DWORD mode=0;
DWORD addr(void* p) {return reinterpret_cast<DWORD>(p);}
DWORD __fastcall born(void* self,void*,DWORD,DWORD,DWORD,DWORD) {return addr(self);}
DWORD __fastcall retire(void* self,void*) {return addr(self);}
DWORD __cdecl factory(DWORD,DWORD v) {
    return BreakChildBody(child,nullptr,v,1,0,0,0x0041bafb);
}
void __fastcall draw(void*,void*,DWORD manager) {
    for (DWORD second=0;second<2;++second) {
        DWORD list=second?addr(overlay+1):addr(polygons+1);
        if (mode==1) list-=4;
        DWORD args[]{second?0x0042eb34u:0x0042ea92u,2,list,1,0};
        DWORD saved[8]{};
        saved[0]=mode==2?0:addr(model);
        saved[3]=addr(args)-4;
        saved[6]=manager;
        RecordHook(kWrapper,saved);
    }
}
void exercise(DWORD* ship,DWORD m) {
    const auto parent=g_owners.find_by_ship(addr(ship));
    if (parent!=1 || g_break_requested) std::abort();
    ship[0x8c/4]=addr(visual);
    visual[0]=kVisualVtable;visual[0x158/4]=addr(ends);visual[0x160/4]=addr(model);
    model[0]=kModel0Vtable;model[2]=3;model[3]=addr(positions);model[4]=3;
    model[5]=addr(polygons);model[6]=addr(overlay);model[11]=1;
    model[12]=addr(ends);model[13]=2;
    child[0x9c/4]=addr(visual);
    g_tramp_break_factory=reinterpret_cast<void*>(&factory);
    g_tramp_break_child=reinterpret_cast<void*>(&born);
    g_tramp_break_draw=reinterpret_cast<void*>(&draw);
    g_tramp_break_retire=reinterpret_cast<void*>(&retire);
    const auto call=[&](DWORD n) {mode=n;BreakDrawBody(child,nullptr,m);};
    BreakFactoryBody(addr(ship),addr(visual),0x00416754);
    call(0);call(1);call(2);
    child[0x9c/4]=0;call(0);child[0x9c/4]=addr(visual);
    BreakRetireBody(child,nullptr);
    call(0);
    BreakFactoryBody(addr(ship),addr(visual),0x00416754);
    call(0);
    BreakRetireBody(child,nullptr);
    // Verify chunk boundaries, the previous 8K limit and a changing
    // position block. No pending observation can acquire a live revision.
    static DWORD points[9235*3]{};
    points[3*1024]=0x3f800000;points[3*9235-1]=0xbf800000;
    model[2]=9235;model[3]=addr(points);
    sfc_observe::Detail d{};
    d.kind=sfc_observe::Main;
    auto& origin=g_outer.origins;
    origin.pending(d,addr(model),addr(polygons),3,safe_copy);
    if (d.flags!=sfc_observe::PendingGeometry || d.revision ||
        d.sequence!=((3ull<<32)|9235) ||
        d.checksum!=sfc_source_view::hash(points,sizeof(points))) std::abort();
    d={};d.kind=sfc_observe::Main;
    DWORD seen=0;
    auto tear=[&](DWORD at,void* to,DWORD size) {
        if(at==addr(points) && ++seen==2) points[3*1024]=0;
        return safe_copy(at,to,size);
    };
    origin.pending(d,addr(model),addr(polygons),3,tear);
    if (d.flags || d.sequence || d.checksum || seen!=2) std::abort();
    if (g_outer.origins.children.serial!=2 || g_live_scene.breaks.serial ||
        g_live_scene.owners[0].retired || g_live_scene.owner_count!=2) std::abort();
}
}

int main(int argc,char** argv) {
    const bool extras=argc==2 && !std::strcmp(argv[1],"--models");
    const bool origins=argc==2 && !std::strcmp(argv[1],"--origins");
    if(argc!=1 && !extras && !origins) return 3;
    if(!g_outer.open()) return 1;
    std::array<DWORD,8192> manager{};
    const auto m=reinterpret_cast<DWORD>(manager.data());
    manager[0]=0x007b8d4c;
    manager[0x7f64/4]=1;
    manager[0x3c54/4]=2;
    for(auto offset:{0x628/4,0x55c/4,0x6f4/4}) {
        for(int i=0;i<=15;i+=5) manager[offset+i]=0x3f800000;
        manager[offset+16]=0x100;
    }
    const float v[]={200,30,1720,1020,860,510};
    std::memcpy(manager.data()+0x75c/4,v,sizeof(v));
    auto signal=[&](DWORD kind,DWORD caller,DWORD self=0,DWORD visual=0,
                    DWORD a=0,DWORD b=0,DWORD c=0,DWORD ebx=0) {
        DWORD args[]{caller,kind==kObservedView?m+0x628:a,b,c,0};
        DWORD saved[8]{};
        saved[3]=reinterpret_cast<DWORD>(args)-4;
        saved[6]=self?self:m;
        saved[1]=visual;
        saved[4]=ebx;
        RecordHook(kind,saved);
    };
    DWORD ships[2][128]{},visuals[2][64]{};
    DWORD model[64]{kModel0Vtable};
    const auto geometry=reinterpret_cast<DWORD>(model);
    if(origins) {model[2]=3;model[3]=debris_test::addr(debris_test::positions);}
    model[4]=1; model[5]=geometry+32; model[6]=geometry+36;
    // Real v3 seal, fake assets. The first cohort closes before ship 2 is
    // drawn, then a later cohort retains ship 2 while it is offscreen.
    static multi_scene::Store store{};
    auto& batch=g_live_scene.cohort;
    batch.store=&store;
    const auto ship=[&](int index,bool visible) {
        const auto id=reinterpret_cast<DWORD>(ships[index]);
        const auto visual=reinterpret_cast<DWORD>(visuals[index]);
        ships[index][0]=kShipVtable;
        ships[index][0x88/4]=visual;
        visuals[index][0]=kVisualVtable;
        signal(kShip,0,id);
        if(!visible) return;
        signal(kModel0,kVisualMainlineReturn,geometry,visual,m,model[5]);
        const auto frame=static_cast<DWORD>(g_frame);
        const auto owner=static_cast<DWORD>(index+1);
        auto& o=g_live_scene.owners[index];
        o.identity={owner,GetCurrentThreadId(),frame,10,id,visual,geometry,m,model[5],0x0042e55d,model[5],1};
        o.revision=owner;
        if(owner>g_live_scene.owner_count) g_live_scene.owner_count=owner;
        manager[0x6f4/4+3]=index?0xc3960000:0x43960000;
        if(index==0) {
            g_live_scene.persistentFrame=frame;
            batch.begin();
            for(DWORD j=1;j<=g_live_scene.owner_count;++j) {
                live_owner::Row r{};
                r[1]=j;r[2]=frame;r[4]=1;r[5]=10+j;r[6]=20+j;r[7]=j;
                std::memcpy(r.data()+8,manager.data()+0x6f4/4,68);
                if(j==2) r[11]=0xc3960000;
                r[48]=1;
                std::memcpy(r.data()+49,manager.data()+0x628/4,68);
                std::memcpy(r.data()+66,manager.data()+0x55c/4,68);
                std::memcpy(r.data()+83,manager.data()+0x75c/4,24);
                const auto tick=sfc_observe::now();
                r[89]=DWORD(tick);r[90]=DWORD(tick>>32);r[94]=frame;
                batch.offer(r);
            }
            if(!batch.publish(0x100000001ULL))std::abort();
        }
        signal(kWrapper,0x0042E55D,m,0,1,model[5],1);
        signal(kWrapper,0x0042E626,m,0,1,model[6],1);
        signal(kVisualExit,0);
    };
    // Exercise callbacks without adding a synthetic ship, roster entry or
    // primary. The same visual can serve multiple simultaneous submissions.
    DWORD foreign[2][128]{{kVisualVtable},{kVisualVtable}};
    DWORD nonManager=0x0069f280;
    const auto extra=[&](int test) {
        const auto base=reinterpret_cast<DWORD>(foreign[0]);
        const auto unrelated=reinterpret_cast<DWORD>(foreign[1]);
        auto* name=reinterpret_cast<char*>(foreign[0])+0x14;
        const char path[]="assets\\models\\example\\Dart.MOD";
        std::memcpy(name,path,sizeof(path));
        foreign[0][0x158/4]=test==5?0:model[5];
        const bool second=test==2;
        signal(kVisual,second?0x00413b2d:0x004efc49,base,0,0,0,0,
               second?reinterpret_cast<DWORD>(&nonManager):m);
        signal(kModel0,kVisualMainlineReturn,geometry,test==4?unrelated:base,m,model[5]);
        if(test==3) signal(kVisualExit,0); // stale scope
        if(test==6) name[22]='X';         // label changed after model entry
        manager[0x6f4/4+3]=test==1?0x40000000:0x3f800000;
        signal(kWrapper,0x0042E55D,m,0,test==7?2:1,model[5],1);
        if(test!=3) signal(kVisualExit,0);
    };
    InitializeCriticalSection(&g_lock);
    g_running=1;
    for (DWORD i=0;i<8;++i) {
        g_gate=i?1:0;
        manager[0x3c30/4]=0;
        signal(kScene,0x4012f8);
        manager[0x3c30/4]=1;
        if(extras && i==3) {
            extra(0);extra(1);extra(2);
        }
        const float x=float(i);
        std::memcpy(manager.data()+0x628/4+3,&x,4);
        if(i==6) {
            const float resized[]={0,30,1920,1020,960,510};
            std::memcpy(manager.data()+0x75c/4,resized,sizeof(resized));
        }
        signal(kObservedView,0);
        if(extras && i==3) for(int test=3;test<=7;++test) extra(test);
        if(i==4) {ship(0,true);ship(1,true);}
        if(i==5 || i==6) ship(0,false);
        if(origins && i==5) debris_test::exercise(ships[0],m);
        if(i==7) ship(0,true);
        if(i==1) {
            // Same origin as the real alternate below, wrong polygon count.
            signal(kModel0,kKnownExceptionReturn,geometry,0,m,model[5]);
            signal(kWrapper,0x0042E55D,m,0,2,model[5],1);
        }
        if(i==2) {
            signal(kModel0,kKnownExceptionReturn,geometry,0,m,model[5]);
            signal(kWrapper,0x0042E55D,m,0,1,model[5],1);
            manager[0x3c54/4]=3;
        }
        signal(kObservedEnd,0x401313);
    }
    batch.store=nullptr;
    g_running=0;
    DeleteCriticalSection(&g_lock);
    if(g_outer.entries()!=8 || g_frame!=7 || g_counts[kObservedEnd]!=8 ||
       g_counts[kObservedView]!=8 || g_in_recorders || g_counts[kShip]!=5 ||
       g_wrapper_outcomes[1]!=3 || g_wrapper_outcomes[2]!=3 ||
       g_live_scene_mode || g_native_gate || g_replacement) return 2;
    g_outer.close();
    std::puts("PASS staged callbacks, device change, original clock, two ships, empty view, resize, return");
    return 0;
}

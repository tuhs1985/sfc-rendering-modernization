#pragma once
// Same staged callbacks as the OP component. All objects below are local
// synthetic fixtures. Neither M1StartW nor an installed game is invoked.
#include <cstdio>
#include <cstdlib>
#include <array>

namespace contact_fixture {
using U=unsigned;
using Batch=sfc_source::op::Batch;
static U front[36]{},back[36]{},device[2]{},table[64]{},texture[3]{};
extern U halDevice;
void baseline(U,U,U);
void compareImage();
static U called,expected,observed,tests;
static bool fault;
template<class P> static inline U addr(P p){return reinterpret_cast<U>(p);}
static void check(bool condition){
    if(!condition){std::fprintf(stderr,"OP fixture check %u failed\n",tests+1);std::fflush(stderr);std::abort();}
    ++tests;}
static Batch& queue(U m){return *reinterpret_cast<Batch*>(m+0x3bfc);}
static U vertices(U m){return m+0x1f4c;}
static void reset(U m){queue(m)={0,0,vertices(m),~0u,halDevice?halDevice:addr(device)};}
static U __stdcall triangles(U dev,U type,U fvf,U data,U n,U indices,U length,U flags){
    check(dev==addr(device)&&type==4&&fvf==0x1c4&&n&&length&&flags==28&&
          indices==data+6912&&length==expected);
    observed+=length;++called;SetLastError(9234);return fault?0x8876086cu:0;
}
// Same calling sequence as the pinned indexed drain. A test double stands
// in for the device. The observers must leave the stack and return intact.
__declspec(naked) void originalIndexed(){
    __asm { push 4 }
    __asm { push eax }
    __asm { call dword ptr [edx+74h] }
    __asm { jmp AfterContactBatchTri }
}
__declspec(naked) void resumeIndexed(){__asm { ret }}
__declspec(naked) U __cdecl submit(U,U,U,U,U){
    __asm { mov eax, [esp+20] }
    __asm { mov edx, [eax] }
    __asm { push 28 }
    __asm { push dword ptr [esp+20] }
    __asm { push dword ptr [esp+20] }
    __asm { push dword ptr [esp+20] }
    __asm { push dword ptr [esp+20] }
    __asm { push 1c4h }
    __asm { jmp HookContactBatchTri }
}
static void drain(U m){
    const auto& b=queue(m);
    if(!b.vertices)return;
    expected=b.triangles*3;
    if(halDevice)baseline(vertices(m),b.vertices,expected);
    const auto result=submit(vertices(m),b.vertices,vertices(m)+6912,expected,b.device);
    if(halDevice){
        check(!result);
        compareImage();
        observed+=expected;++called;
    }else check(GetLastError()==9234&&result==(fault?0x8876086cu:0));
    reset(m);
}
static U __fastcall fan(U m,U,U n,U,U,U){
    auto& q=queue(m);
    if(q.triangles+n-2>=72)drain(m);
    auto* ix=reinterpret_cast<unsigned short*>(vertices(m)+6912);
    for(U i=0;i<n-2;++i){
        * (ix+q.triangles*3)=static_cast<unsigned short>(q.vertices);
        ix[q.triangles*3+1]=static_cast<unsigned short>(q.vertices+i+1);
        ix[q.triangles*3+2]=static_cast<unsigned short>(q.vertices+i+2);
        ++q.triangles;
    }
    q.vertices+=n;q.next+=n*32;q.mode=4;
    return 0x12345601;
}
static U __fastcall select(U m,U,U pass,U n,U list,U flags){
    check(pass<=2&&list!=0&&n!=0&&flags==1);
    for(U i=0;i<n;++i){
        const U s[]={pass==2?0x6ac503u:0x6ac520u,4,0,4,0};
        check(ContactBodyGeometry(m,s)==0x12345601);
    }
    return fault&&pass==2?0u:1u;
}
static U __fastcall list(U m,U,U n,U p,U flags){
    using F=U(__thiscall*)(U,U,U,U,U);
    auto next=reinterpret_cast<F>(&HookPrepare);
    check(next(m,2,n,p,flags)==(fault?0u:1u));
    return next(m,1,n,p,flags);
}
static U __fastcall begin(U m,U){
    *reinterpret_cast<U*>(m+0x3c30)=1;
    g_contact.event(sfc_contact::DeviceStart,0);
    return 1;
}
static U __fastcall end(U m,U){
    drain(m);
    *reinterpret_cast<U*>(m+0x3c30)=0;
    g_contact.event(sfc_contact::DeviceEnd,0);
    return 1;
}
static U __fastcall lock(U m,U){
    auto* s=reinterpret_cast<U*>(m);
    s[24]++;s[25]=m==addr(back)?0x02000000u:0x04000000u;s[26]=4096;
    return 1;
}
static U __fastcall unlock(U m,U){
    --reinterpret_cast<U*>(m)[24];return 1;
}
static U __fastcall textureCall(U,U,U h,U slot){
    const auto result=h==9?0x80004005u:0u;
    g_contact.event(sfc_contact::BindTexture,result,slot,222);
    return !result;
}
// Exercise the actual nine-word cdecl entry, including the saved ESP.
using Ink=U(__cdecl*)(U,U,U,U,U,U,U,U,U);
static U inkCalls=0;
#include "exclusive_contact_world.h"
static U __cdecl originalInk(U clip,U colour,U x,U y,U stride,U pen,U w,U h,U mask){
    check(clip==clipWord()&&colour==9&&w==3&&h==4&&mask==maskWord());
    ++inkCalls;
    return x^y^stride^pen;
}
static void ink(Ink writer,U x,U y,U stride,U pen){
    const auto n=inkCalls;
    SetLastError(8302);
    const U value=writer(clipWord(),9,x,y,stride,pen,3,4,maskWord());
    check(value==(x^y^stride^pen)&&inkCalls==n+1&&GetLastError()==8302&&!g_in_hook_spans);
}
static void exercise(U m){
    using L=U(__thiscall*)(U);
    using T=U(__thiscall*)(U,U,U);
    auto bind=reinterpret_cast<T>(&HookContactBind);
    auto acquire=reinterpret_cast<L>(&HookContactLock);
    auto release=reinterpret_cast<L>(&HookContactUnlock);
    check(bind(m,4,0)==1&&bind(m,9,0)==0&&bind(m,4,0)==1);
    const auto rgb555=reinterpret_cast<Ink>(&HookContactInk555);
    const auto rgb565=reinterpret_cast<Ink>(&HookContactInk565);
    check(acquire(addr(back))&&acquire(addr(back)));
    const U base=back[25],pitch=back[26];
    ink(rgb565,0,0,pitch,base);
    ink(rgb555,1,2,pitch,base+2+2*pitch);
    ink(rgb565,U(-2),1,pitch,base-4+pitch);  // pen starts left of the clip
    ink(rgb555,3,U(-1),pitch,base+6-pitch);
    check(release(addr(back)));
    ink(rgb565,17,5,pitch,base+34+5*pitch);
    ink(rgb565,17,5,pitch,base);  // the old base-only test was a false match
    ink(rgb555,0,0,pitch+2,base);
    check(release(addr(back)));
    ink(rgb565,0,0,pitch,base);
    check(acquire(addr(front)));
    ink(rgb555,5,2,pitch,front[25]+10+2*pitch);
    check(release(addr(front)));
    check(!front[24]&&!back[24]&&!g_in_hook_spans);
}
static void start(DWORD* manager){
    check(g_contact.open());
    checkSamples();
    fault=GetEnvironmentVariableW(L"SFC_CONTACT_FIXTURE_FAIL",nullptr,0)!=0;
    const U m=addr(manager);
    front[22]=44;back[22]=45;device[0]=addr(table);texture[1]=222;
    table[0x74/4]=addr(&triangles);
    manager[0x7f64/4]=halDevice?halDevice:addr(device);
    manager[0x3c20/4]=addr(front);manager[0x3c24/4]=addr(back);
    manager[0x3f60/4+3]=addr(texture);
    reset(m);
    g_contact_BatchTri=reinterpret_cast<void*>(&originalIndexed);
    g_contact_BatchTriReturn=reinterpret_cast<void*>(&resumeIndexed);
    g_tramp_geometry=reinterpret_cast<void*>(&fan);
    g_tramp_prepare=reinterpret_cast<void*>(&select);
    g_tramp_wrapper=reinterpret_cast<void*>(&list);
    g_tramp_scene=reinterpret_cast<void*>(&begin);
    g_observed_end=reinterpret_cast<void*>(&end);
    g_contact_Bind=reinterpret_cast<void*>(&textureCall);
    g_contact_Lock=reinterpret_cast<void*>(&lock);
    g_contact_Unlock=reinterpret_cast<void*>(&unlock);
    g_contact_Ink555=reinterpret_cast<void*>(&originalInk);
    g_contact_Ink565=reinterpret_cast<void*>(&originalInk);
}
static bool measuring=false;
static U measureDraws=0;
static void stress(U m){
    if(measuring||!GetEnvironmentVariableW(L"SFC_CONTACT_BENCH",nullptr,0))return;
    measuring=true;
    LARGE_INTEGER hz{};
    QueryPerformanceFrequency(&hz);
    for(U round=0;round<66;++round){
        LONGLONG cost[2]{};
        for(U pair=0;pair<2;++pair){
            const U enabled=pair^(round%2);
            const U start=observed;
            LARGE_INTEGER t{},endTime{};
            QueryPerformanceCounter(&t);
            for(U i=0;i<1250;++i){
                for(U j=0;j<8;++j){
                    if(enabled){
                        const U words[]={0x006ac8eb,4,0,4,0};
                        check(ContactBodyGeometry(m,words)==0x12345601);
                    }else check(fan(m,0,4,0,4,0)==0x12345601);
                }
                if(enabled)drain(m);
                else{
                    expected=48;
                    check(triangles(addr(device),4,0x1c4,vertices(m),32,vertices(m)+6912,48,28)==0);
                    reset(m);
                }
            }
            QueryPerformanceCounter(&endTime);
            check(observed-start==60000);
            cost[enabled]=endTime.QuadPart-t.QuadPart;
            if(enabled)measureDraws+=1250;
        }
        if(round>=2)std::printf("OP_COST %lld %lld %lld\n",cost[0],cost[1],hz.QuadPart);
    }
}
// Scene five in the sealed fixture contains two current primary draws.
// Record a direct grid line before either, then a shield fan after both.
static U scenario=0;
static void worldShape(U m,bool grid,U direct=0){
    drain(m);
    U pos[4][8]={
        {0x41000000,0x41000000,0x3e800000,0x3f800000,0xff112233,0,0,0},
        {0x42000000,0x41000000,0x3e800000,0x3f800000,0xff445566,0,0x3f800000,0},
        {0x42000000,0x42000000,0x3e800000,0x3f800000,0xff778899,0,0x3f800000,0x3f800000},
        {0x41000000,0x42000000,0x3e800000,0x3f800000,0xff112233,0,0,0x3f800000}};
    const U words[]={direct?direct:grid?0x004b0775u:0x00426606u,direct?7u:grid?1u:4u};
    const sfc_contact::Call first{sfc_contact::BeginPrimitive,m,addr(words),words[0],words+1};
    auto ticket=g_contact.before(first);
    g_contact.after(first,ticket,1);
    if(grid){
        const U stack[]={0x1c4,addr(pos),2,12};
        g_contact.startDraw(sfc_contact::LineSelf,stack,addr(device));
        g_contact.result(sfc_contact::LineSelf,0);
    }else{
        std::memcpy(reinterpret_cast<void*>(vertices(m)),pos,sizeof(pos));
        const U stack[]={0x006ac8eb,4,0,4,0};
        check(ContactBodyGeometry(m,stack)==0x12345601);
        drain(m);
    }
    const sfc_contact::Call last{sfc_contact::EndPrimitive,m,addr(words),words[0],words+1};
    ticket=g_contact.before(last);
    g_contact.after(last,ticket,0);
}
static void call(DWORD kind,DWORD m,const DWORD* args){
    const U stack[]{args[0],args[1],args[2],args[3]};
    if(kind==kWrapper)check(ContactBodyWrapper(m,stack)==1);
    if(kind==kScene){
        check(ContactBodyScene(m,stack)==1);
        if(!g_contact_channel.world())exercise(m);
        else if(++scenario==5)worldShape(m,true);
        const U words[]={0x004bad6f,7};
        const sfc_contact::Call immediate{sfc_contact::BeginPrimitive,m,addr(words),words[0],words+1};
        auto ticket=g_contact.before(immediate);
        g_contact.after(immediate,ticket,1);
        stress(m);
        const sfc_contact::Call done{sfc_contact::EndPrimitive,m,addr(words),words[0],words+1};
        ticket=g_contact.before(done);g_contact.after(done,ticket,0);
    }
    if(kind==kObservedEnd){
        if(g_contact_channel.world()){
            if(scenario==5){
                worldShape(m,false);
                if(g_contact_channel.effects()){
                    worldShape(m,false,0x004ffff6u); // atlas lead 52
                    worldShape(m,false,0x12345u); // unmatched
                }
            }
            exercise(m);
        }
        check(ContactBodyObservedEnd(m,stack)==1);
    }
}
static void finish(){
    check(!g_in_hook_spans&&called>0&&observed>0);
    g_contact.close();
    std::printf("OP_CONTACT_CHECK %u %u %u\n",called,observed,tests);
}
}

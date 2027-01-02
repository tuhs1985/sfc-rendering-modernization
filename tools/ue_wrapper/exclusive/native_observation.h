#pragma once
// Developer-only observations for the pinned native client. Called under the
// existing recorder lock. No drawing decisions, resource handles or game pointers
// go into this page. The reader consumes it only after the producer has exited.
#include <windows.h>
#include "native_origins.h"
#include "native_storage.h"
#include "../../scene_bridge/scene_capacity.h"
#include "../../../src/transport/passive_scene.h"

namespace sfc_observe {
using Camera=sfc_passive::Camera;
using Tick=std::uint64_t;
constexpr DWORD Owners=scene_capacity::Owners, Limit=32768;
enum Seen:DWORD { Visited=1, Model=2, Primary=4, Secondary=8 };
enum Problem:DWORD {
    Context=1, Thread=2, Depth=4, Unstable=8, Full=16, OtherCamera=32,
    ChangedDevice=64, BadOwner=128, Order=256
};
struct Identity { DWORD id,mask; };
template<DWORD N> struct SceneRow {
    Tick start,finish,firstSet,lastSet,primaryTime;
    DWORD seq,frame,faults,sets,wrappers,primary,unbound,owners,epoch,distinctSets;
    Identity ids[N];
    Camera begin,first,last,unqualified,draw,end;
};
using Row=SceneRow<32>; // v61 packaged reader fixtures
using FleetRow=SceneRow<Owners>;
struct Page {
    DWORD magic,version,size,unused,token[4];
    volatile LONG pid,thread,written,dropped,abandoned,orphans;
    Tick hz;
    volatile LONG drawCount,drawLost,modelCount,modelLost;
};
static_assert(sizeof(Row)==1296 && sizeof(FleetRow)==3088 && sizeof(Page)==80);
static_assert(offsetof(Page,drawCount)==64 && offsetof(Page,modelCount)==72);
constexpr DWORD RowsStart=65536, DrawsStart=RowsStart+Limit*sizeof(FleetRow);
constexpr DWORD ModelsStart=DrawsStart+DetailLimit*sizeof(Detail);
constexpr DWORD PageBytes=ModelsStart+ModelLimit*sizeof(ModelSample);
inline Tick now() {
    LARGE_INTEGER q{};
    QueryPerformanceCounter(&q);
    return static_cast<Tick>(q.QuadPart);
}

class Trace {
    Page* page=nullptr;
    HANDLE file=nullptr;
    Stream<FleetRow,RowsStart,Limit,4096> rows;
    Stream<Detail,DrawsStart,DetailLimit,32768> draws;
    Stream<ModelSample,ModelsStart,ModelLimit,8192> models;
    FleetRow row{};
    Scope scope{};
    Candidate candidate{};
    DWORD alternateModel=0;
    Tick batchTick=0;
    DWORD manager=0,device=0,surface=0,serial=0,generation=0;
    bool active=false;

    void append(const Detail& d) {
        draws.put(file,page->drawCount,page->drawLost,d);
    }

    bool current(DWORD thread) {
        if(!active) return false;
        if(thread!=static_cast<DWORD>(page->thread)) {
            row.faults|=Thread;
            return false;
        }
        return true;
    }

    template<class Read>
    void context(DWORD m,DWORD depth,Read& read) {
        DWORD v=0,d=0,dev=0,swap=0;
        if(!m || m>MAXDWORD-0x7f68 || !read(m,&v,4) || v!=0x007b8d4c ||
           !read(m+0x7f64,&dev,4) || !read(m+0x3c54,&swap,4) || !dev || !swap) {
            row.faults|=Context;
            return;
        }
        if(!read(m+0x3c30,&d,4) || d!=depth) row.faults|=Depth;
        if(manager!=m || device!=dev || surface!=swap) {
            if(generation || depth) row.faults|=ChangedDevice;
            manager=m; device=dev; surface=swap;
            ++generation;
        }
        row.epoch=generation;
    }

    template<class Read>
    void capture(DWORD m,Camera& dst,Read& read,DWORD input=0) {
        Camera a{},b{};
        if(!m || m!=manager || m>MAXDWORD-0x7f68 || input>MAXDWORD-68) {
            row.faults|=Context;
            return;
        }
        // A view setter has not committed yet. Sample its proposed view and
        // current projection and viewport. Validate against the installed view.
        const auto sample=[&](Camera& v) {
            return read(input?input:m+0x628,v.data(),68) &&
                   read(m+0x55c,v.data()+17,68) && read(m+0x75c,v.data()+34,24);
        };
        if(!sample(a) || !sample(b) || a!=b) row.faults|=Unstable;
        else dst=a;
    }

public:
    Origins origins{};
    bool observing() const {return page!=nullptr;}
    Trace()=default;
    Trace(const Trace&)=delete;
    Trace& operator=(const Trace&)=delete;
    ~Trace() { close(); }
    void close() {
        if(page) {
            if(active) InterlockedIncrement(&page->abandoned);
            active=false;
            rows.release();draws.release();models.release();
            UnmapViewOfFile(page);
            CloseHandle(file);
            file=nullptr;
            page=nullptr;
        }
    }
    bool open() {
        constexpr wchar_t prefix[]=L"Local\\SFCSceneObs_";
        constexpr size_t n=_countof(prefix)-1;
        wchar_t name[64]{};
        if(page || GetEnvironmentVariableW(L"SFC_SCENE_OBS",name,_countof(name))!=n+32 ||
           wcsncmp(name,prefix,n)) return false;
        DWORD token[4]{};
        for(size_t i=0;i<32;++i) {
            const auto x=name[n+i];
            if(!(x>=L'0'&&x<=L'9') && !(x>=L'a'&&x<=L'f')) return false;
            token[i/8]=(token[i/8]<<4)|DWORD(x<L'a'?x-L'0':x-L'a'+10);
        }
        auto f=OpenFileMappingW(FILE_MAP_WRITE|FILE_MAP_READ,FALSE,name);
        if(!f) return false;
        auto* p=static_cast<Page*>(MapViewOfFile(f,FILE_MAP_WRITE|FILE_MAP_READ,0,0,sizeof(Page)));
        if(!p) {CloseHandle(f);return false;}
        LARGE_INTEGER hz{};
        if(p->magic!=0x31424c53 || p->version!=65 || p->size!=PageBytes || p->unused ||
           p->drawCount || p->drawLost || p->modelCount || p->modelLost ||
           std::memcmp(token,p->token,sizeof(token)) || p->written || p->dropped || p->abandoned ||
           p->orphans || p->thread || p->hz || !QueryPerformanceFrequency(&hz) ||
           InterlockedCompareExchange(&p->pid,LONG(GetCurrentProcessId()),0)) {
            UnmapViewOfFile(p);
            CloseHandle(f);
            return false;
        }
        p->hz=static_cast<Tick>(hz.QuadPart);
        manager=device=surface=serial=generation=0;
        file=f;
        page=p;
        return true;
    }
    DWORD entries() const { return page?static_cast<DWORD>(page->written):0; }

    template<class Read>
    void start(DWORD m,DWORD tid,DWORD caller,DWORD frame,Read& read) {
        if(!page) return;
        if(active) InterlockedIncrement(&page->abandoned);
        active=false;
        if(entries()>=Limit || page->dropped) {
            InterlockedIncrement(&page->dropped);
            return;
        }
        if(!page->thread) page->thread=static_cast<LONG>(tid);
        row={};scope={};candidate={};alternateModel=0;batchTick=0;
        row.start=now(); row.seq=++serial; row.frame=frame;
        active=true;
        if(!current(tid) || caller!=0x4012f8) row.faults|=Order;
        context(m,0,read);
        capture(m,row.begin,read);
    }
    template<class Read>
    void set_view(DWORD m,DWORD tid,DWORD input,Read& read) {
        if(!current(tid)) return;
        row.lastSet=now();
        Camera c{};
        if(!input) row.faults|=Context;
        else capture(m,c,read,input);
        if(!row.sets || c!=row.last) ++row.distinctSets;
        row.last=c;
        if(!row.sets++) {
            row.first=c;
            row.firstSet=row.lastSet;
        }
    }
    void boundary(DWORD tid,DWORD issue=0) {
        if(!current(tid))return;
        scope.boundary();
        alternateModel=0;
        candidate={};
        scope.issues|=issue;
    }
    template<class Event>
    void visual(DWORD tid,const Event& e,DWORD reason) {
        if(!current(tid))return;
        boundary(tid,reason?RejectedVisual:0u);
        candidate.visit(e,manager,reason);
    }
    template<class Event,class Read>
    void model_evidence(DWORD tid,const Event& e,bool unowned,Read& read) {
        if(current(tid)) candidate.select(e,manager,unowned,read);
    }
    template<class Read>
    void model(DWORD tid,DWORD owner,DWORD m,DWORD alternate,Read& read) {
        if(!current(tid))return;
        scope.boundary();
        alternateModel=0;
        if(m!=manager) {scope.issues|=WrongManager;return;}
        if(owner) {scope.owner=owner;return;}
        // Associate one known alternate Model0 call with its own list, on
        // this thread, manager and scene. Never infer its visual purpose.
        DWORD count=0,list=0;
        if(!alternate || alternate>MAXDWORD-0x18 || !read(alternate+0x10,&count,4) ||
           !read(alternate+0x14,&list,4) || !count || count>65536 || !list) {
            scope.issues|=UnknownModel;
            return;
        }
        alternateModel=alternate;
        scope.alternateCount=count;
        scope.alternateList=list;
    }
    template<class Event,class State,class Live,class Read>
    void dispatch(DWORD tid,const Event& e,DWORD outcome,const State* state,const Live& live,Read& read,const FragmentContext& fragment={}) {
        if(!current(tid))return;
        Detail d{};
        d.scene=row.seq;d.frame=row.frame;d.ordinal=row.wrappers;
        d.tick=now();d.outcome=outcome;
        if(state && (outcome==1 || outcome==2)) {
            d.owner=state->owner_id;
            d.kind=outcome==1?Main:Second;
            if(scope.owner!=d.owner || manager!=e.ecx) scope.issues|=Detached;
            if(d.kind==Main) {
                scope.submitted=true;
                Pose a{},b{};
                if(e.ecx!=manager || !manager || manager>MAXDWORD-0x7f68 ||
                   !read(manager+0x6f4,a.data(),68) || !read(manager+0x6f4,b.data(),68) || a!=b)
                    d.flags=TornPose;
                else {canonical(a);d.pose=a;}
                // A captured mesh may already exist while its images are still loading.
                // Never substitute the previous revision of an owner or another LOD.
                for(DWORD i=0;i<live.owner_count;++i) {
                    const auto& o=live.owners[i];
                    const auto& id=o.identity;
                    if(id.owner==d.owner && !o.retired && id.thread==tid &&
                       id.ship==state->ship && id.visual==state->visual && id.model==state->model0 &&
                       id.manager==manager && id.source==state->source && id.list==e.arg2 &&
                       id.count==e.arg1) {
                        if(o.failed) d.flags|=CaptureFailed;
                        else if(o.revision) d.revision=o.revision;
                        else if(row.frame && live.last_capture_frame==row.frame)
                            d.flags|=CaptureSlotUsed;
                        break;
                    }
                }
            }
        } else {
            if(outcome!=3) d.flags=RejectedScope;
            else if(!scope.alternateCount) d.flags=NoAlternate;
            else if(e.ecx!=manager) d.flags=AlternateManager;
            else if(e.return_address!=0x0042e55d) d.flags=AlternateCaller;
            else if(scope.alternateCount!=e.arg1) d.flags=AlternateCount;
            else if(scope.alternateList!=e.arg2) d.flags=AlternateList;
            else if(e.arg3!=1) d.flags=AlternateMode;
            d.kind=d.flags?Unknown:Alternate;
        }
        if(d.kind==Main && state && e.ecx==manager && e.return_address==0x0042e55d && e.arg3==1)
            origins.pending(d,state->model0,e.arg2,e.arg1,read);
        if(d.kind==Unknown || d.kind==Alternate) {
            ModelSample sample{};
            candidate.sample(sample,e,manager,d,row.begin,read);
            if(d.kind==Alternate) origins.alternate(sample,alternateModel,e.arg2,read);
            else if(outcome==3) origins.indexed(sample,fragment,e,manager,read);
            models.put(file,page->modelCount,page->modelLost,sample);
        }
        candidate={};
        alternateModel=0;
        scope.alternateCount=scope.alternateList=0;
        append(d);
    }
    void batch_finished(DWORD tid) {
        if(current(tid) && !batchTick) batchTick=now();
    }
    template<class Live>
    void seal(DWORD tid,const Live& live) {
        if(!current(tid))return;
        scope.boundary();
        alternateModel=0;
        Detail end{};
        end.scene=row.seq;end.frame=row.frame;end.kind=Seal;end.tick=now();
        const auto& g=live.cohort;
        const auto& p=g.pending;
        if(g.store && row.frame && batchTick && live.persistentFrame==row.frame) {
            const bool sent=static_cast<DWORD>(g.store->header.frame)==row.frame;
            if(p.count>Owners || (sent && (p.frame!=row.frame || !p.count))) {
                scope.issues|=IncompleteBatch;
            } else {
                if(sent) {
                    end.outcome=2;end.owner=p.anchor;end.revision=p.revision;
                    end.tick=p.offered;end.sequence=p.sequence;end.checksum=p.checksum;
                } else if(p.count) end.outcome=1;
                for(DWORD i=0;i<p.count;++i) {
                    const auto& r=p.rows[i];
                    if(r[2]!=row.frame || !r[1] || !r[7] || r[4]!=1 || !r[48] ||
                       std::memcmp(r.data()+49,row.draw.data(),160)) {
                        scope.issues|=BadBatch;
                        continue;
                    }
                    Detail d{};
                    d.scene=row.seq;d.frame=row.frame;d.kind=Roster;d.tick=batchTick;
                    d.owner=r[1];d.revision=r[7];d.ordinal=++end.ordinal;
                    std::memcpy(d.pose.data(),r.data()+8,68);
                    canonical(d.pose);
                    append(d);
                }
            }
        }
        end.flags=scope.issues;
        append(end);
    }
    void visit(DWORD tid,DWORD id,DWORD mask) {
        if(!current(tid)) return;
        if(!id) {row.faults|=BadOwner;return;}
        for(DWORD i=0;i<row.owners;++i) {
            if(row.ids[i].id==id) {row.ids[i].mask|=mask;return;}
        }
        if(row.owners==Owners) {row.faults|=Full;return;}
        row.ids[row.owners++]={id,mask};
    }
    template<class Read>
    void polygon(DWORD m,DWORD tid,DWORD id,bool primary,Read& read) {
        if(!current(tid)) return;
        ++row.wrappers;
        if(m!=manager) row.faults|=Context;
        if(!id) {
            if(!row.unbound++) capture(m,row.unqualified,read);
            return;
        }
        visit(tid,id,primary?Primary:Secondary);
        if(!primary) return;
        Camera sample{};
        capture(m,sample,read);
        if(!row.primary++) {
            row.primaryTime=now(); row.draw=sample;
        } else if(row.draw!=sample) row.faults|=OtherCamera;
    }
    template<class Read>
    void finish(DWORD m,DWORD tid,DWORD caller,Read& read) {
        if(!page || entries()>=Limit || page->dropped) return;
        if(!active) {InterlockedIncrement(&page->orphans);return;}
        if(!current(tid) || caller!=0x401313) row.faults|=Order;
        context(m,1,read);
        capture(m,row.end,read);
        row.finish=now();
        rows.put(file,page->written,page->dropped,row);
        active=false;
    }
};
}

#pragma once
// Private v63 supplement. Only callbacks that already ran for v62 can
// contribute. Never use this journal to register or replace a game object.
#include "native_draws.h"
#include "../../../src/transport/passive_scene.h"

namespace sfc_observe {
constexpr DWORD ModelLimit=262144;
enum Route:DWORD { NoRoute, ManagerVisual, SecondVisual, OtherVisual, KnownAlternate };
enum ModelBits:DWORD { LinkedList=1, LinkedSource=2, HasLabel=4, HasPose=8, HasView=16, SameView=32 };
using Label=std::array<char,68>;
struct ModelSample {
    DWORD scene,frame,ordinal,route,polygons,bits;
    std::uint64_t tick;
    Pose pose;
    Label name;
};
static_assert(sizeof(ModelSample)==168 && offsetof(ModelSample,pose)==32 &&
              offsetof(ModelSample,name)==100);

// Never save the path. The same bounded, embedded filename as M1 texture
// references is observed at model selection and again at list submission.
template<class Read>
bool basename(DWORD visual,Label& out,Read& read) {
    char path[256]{};
    if(!visual || visual>MAXDWORD-0x114 || !read(visual+0x14,path,256)) return false;
    size_t start=0,n=0;
    for(;n<sizeof(path) && path[n];++n) {
        if(path[n]<32 || path[n]>126) return false;
        if(path[n]=='\\' || path[n]=='/') start=n+1;
    }
    if(n==sizeof(path) || n-start<5 || n-start>=out.size()) return false;
    Label name{};
    for(size_t i=start;i<n;++i) {
        auto c=path[i];
        if(c>='A' && c<='Z') c=char(c-'A'+'a');
        if(!(c>='a' && c<='z') && !(c>='0' && c<='9') &&
           c!='+' && c!='-' && c!='_' && !(i>start && (c==' ' || c=='.'))) return false;
        name[i-start]=c;
    }
    if(std::memcmp(name.data()+n-start-4,".mod",4)) return false;
    out=name;
    return true;
}

struct Candidate {
    DWORD visual=0,route=0,list=0,count=0,source=0;
    Label label{};
    template<class Event>
    void visit(const Event& e,DWORD manager,DWORD reason) {
        // The second historic caller is only a route. Do not interpret its
        // register as a typed owner. No SFC ship classification is relaxed.
        if(reason!=2 || !e.visual) return;
        visual=e.visual;
        if(e.return_address==0x004efc49 && manager && e.ship==manager &&
           e.ship_vtable==0x007b8d4c) route=ManagerVisual;
        else if(e.return_address==0x00413b2d) route=SecondVisual;
        else route=OtherVisual;
    }
    template<class Event,class Read>
    void select(const Event& e,DWORD manager,bool unowned,Read& read) {
        // One eligible visual, one Model0, one list. A second selection
        // cannot inherit the provenance of the first.
        if(!visual || count || !unowned || e.owner_id || e.visual!=visual ||
           e.manager!=manager || !manager || !e.model0 || e.model0>MAXDWORD-0x18 ||
           visual>MAXDWORD-0x15c || !read(e.model0+0x10,&count,4) ||
           !count || count>65536 || !read(e.model0+0x14,&list,4) || !list) {
            *this={};
            return;
        }
        DWORD linked=0;
        if(e.source && read(visual+0x158,&linked,4) && linked==e.source) {
            source=linked;
            basename(visual,label,read);
        }
    }
    template<class Event,class Read>
    void sample(ModelSample& result,const Event& e,DWORD manager,const Detail& d,
                const sfc_passive::Camera& initial,Read& read) const {
        result.scene=d.scene;result.frame=d.frame;result.ordinal=d.ordinal;result.tick=d.tick;
        result.polygons=e.arg1<=65536?e.arg1:0;
        if(!manager || manager>MAXDWORD-0x7f68 || e.ecx!=manager) return;
        if(d.kind==Alternate) {
            result.route=KnownAlternate;
            result.bits=LinkedList;
        } else if(route && count && d.outcome==3 && e.return_address==0x0042e55d &&
                  count==e.arg1 && list==e.arg2 && e.arg3==1) {
            result.route=route;
            result.bits=LinkedList;
            DWORD linked=0;
            if(source && read(visual+0x158,&linked,4) && linked==source) {
                result.bits|=LinkedSource;
                Label confirm{};
                if(label[0] && basename(visual,confirm,read) && label==confirm) {
                    result.name=label;
                    result.bits|=HasLabel;
                }
            }
        }
        Pose a{},b{};
        if(read(manager+0x6f4,a.data(),68) && read(manager+0x6f4,b.data(),68) && a==b) {
            canonical(a);
            result.pose=a;
            result.bits|=HasPose;
        }
        sfc_passive::Camera x{},y{};
        const auto sampleView=[&](sfc_passive::Camera& v) {
            return read(manager+0x628,v.data(),68) && read(manager+0x55c,v.data()+17,68) &&
                   read(manager+0x75c,v.data()+34,24);
        };
        if(sampleView(x) && sampleView(y) && x==y) {
            result.bits|=HasView;
            if(x==initial) result.bits|=SameView;
        }
    }
};
}

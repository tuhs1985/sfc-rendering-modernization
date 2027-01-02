// Exercise the original x86 selector with real primary order but private
// model storage and a synthetic one-pixel glyph. No game addresses or text.
#define NOMINMAX
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <io.h>
#include <fcntl.h>
#include "world_presence.h"
namespace sfc_contact {
using sfc_source::Event;
using sfc_source::U;
namespace op=sfc_source::op;
enum Kind:U { WorldStart=27,WorldLetter,WorldDraw,WorldPoint };
#include "contact_world.h"
}

namespace {
using namespace sfc_observe;
using sfc_source::U;
static_assert(sizeof(void*)==4);
constexpr U manager=0x10100,storage=0x20100,faces=0x30100;
struct Call {U ecx=manager,return_address=0x0042e55d,arg1=3,arg2=faces,arg3=1;};
struct Memory {
    U calls=0;
    bool torn=false;
    bool operator()(U p,void* to,U n) {
        if(p!=storage||n!=28)return false;
        U block[]{0x007983e8,0,0,0,3,faces,0};
        if(++calls>1 && torn)block[5]=0;
        std::memcpy(to,block,n);
        return true;
    }
};
static bool glyph(U p,void* to,U n) {
    const U clip[]={0,0,1920,1080};
    if(p==0x40100&&n==16)std::memcpy(to,clip,16);
    else if(p==0x50100&&n==1)std::memset(to,255,1);
    else return false;
    return true;
}
struct Sink {
    U starts=0,letters=0;
    void emit(sfc_source::Event e) {
        if(e.kind==sfc_contact::WorldStart)++starts;
        else if(e.kind==sfc_contact::WorldLetter && e.p[0]==0)++letters;
        else std::abort();
    }
};
void require(bool ok){if(!ok)std::abort();}
static void negatives(const Detail& main,const Scope& scope) {
    for(U n=0;n<22;++n) {
        auto d=main;
        auto s=scope;
        Call e;
        Memory read;
        U addr=storage,bad=0,seq=d.scene,ordinal=d.ordinal;
        switch(n) {
          case 0:s.owner++;break;
          case 1:s.submitted=false;break;
          case 2:s.issues|=WrongManager;break;
          case 3:s.issues|=InvalidShip;break;
          case 4:s.issues|=IncompleteModel;break;
          case 5:s.issues|=Detached;break;
          case 6:bad=2;break;
          case 7:seq++;break;
          case 8:ordinal++;break;
          case 9:d.kind=Second;break;
          case 10:d.outcome=3;break;
          case 11:d.flags=TornPose;break;
          case 12:d.revision=0;break;
          case 13:e.ecx++;break;
          case 14:e.arg2++;break;
          case 15:e.return_address++;break;
          case 16:e.arg3=0;break;
          case 17:e.arg1=2;break;
          case 18:s.alternateCount=1;break;
          case 19:addr=0;break;
          case 20:read.torn=true;break;
          case 21:s.issues=UnknownModel;break;
        }
        require(!sfc_contact::local_primary(d,s,bad,seq,ordinal,manager,e,addr,read));
    }
}
}
int main() {
    _setmode(_fileno(stdin),_O_BINARY);
    U n=0,restored=0,native=0,different=0;
    require(std::fread(&n,4,1,stdin)==1 && n>0 && n<100000);
    for(U i=0;i<n;++i) {
        Sink a,b;
        using Sampler=sfc_contact::Samples<Sink,decltype(&glyph)>;
        // Each trial begins at the first regular sample so both selectors
        // see an identical eligible view. Preserve the real draw order.
        Sampler prior(a,glyph),candidate(b,glyph);
        U scene[3]{};
        require(std::fread(scene,4,3,stdin)==3 && scene[0] && scene[1]<1000 && scene[2]<=1024);
        prior.begin(true,scene[0]);candidate.begin(true,scene[0]);
        U previous=0;
        Scope scope{};
        for(U j=0;j<scene[1];++j) {
            Detail d{};
            require(std::fread(&d,sizeof(d),1,stdin)==1 && d.scene==scene[0] && d.ordinal>previous);
            previous=d.ordinal;
            if(d.kind==sfc_observe::Unknown){scope.issues|=UnknownModel|RejectedVisual;continue;}
            if(d.kind==Alternate)continue;
            require(d.kind==Main && d.owner && d.revision && d.outcome==1 && d.flags==0);
            scope.submitted=true;scope.owner=d.owner;
            Memory read;
            Call e;
            sfc_source::op::Links original;
            original.observe(d,e.ecx,manager,scope.issues,e,storage,ModelSample{},read);
            auto before=original.take();
            if(before) {
                prior.placed();
                candidate.placed();
                ++native;
            }else{
                if(!restored)negatives(d,scope);
                require(sfc_contact::local_primary(d,scope,0,scene[0],previous,manager,e,storage,read));
                require(!original.take() && original.unresolved==1 && !original.known &&
                        scope.issues==(UnknownModel|RejectedVisual));
                ++restored;
                candidate.placed();
            }
        }
        U pen[]={0x40100,0x321,0,0,3840,0,1,1,0x50100};
        for(U k=0;k<scene[2];++k){prior.ink(pen);candidate.ink(pen);}
        prior.end();candidate.end();
        candidate.ink(pen);
        require(b.starts==1 && b.letters==scene[2] && a.starts<=1 && a.letters==a.starts*scene[2]);
        if(!a.starts){++different;std::printf("%u %u %u\n",scene[0],a.letters,b.letters);}
    }
    require(std::fgetc(stdin)==EOF && restored && native);
    std::printf("SUMMARY %u %u %u %u\n",n,native,restored,different);
}

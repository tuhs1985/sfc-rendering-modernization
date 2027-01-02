#pragma once
// Private M1 callback adapter. The linked model and list pointers live only
// through the synchronous call. Every identity starts at a validated producer.
// Only stable numeric IDs and local range offsets may leave the observer.
#include "native_origins.h"
#include "source_calls.h"
namespace sfc_source::op {
class Links {
    Link prior{};
    U previous=0;
    bool consecutive(const Link& next)const{
        const auto& a=prior.role;
        const auto& b=next.role;
        return prior&&prior.scene==next.scene&&prior.ordinal+1==next.ordinal&&
               prior.manager==next.manager&&prior.model==next.model&&
               a.id==b.id&&a.primary==b.primary&&a.faces==b.faces&&
               a.first==b.first&&a.end==b.end&&a.pieceToken==b.pieceToken;
    }
public:
    Link current{};
    U known=0,unresolved=0;
    void reset(){prior={};current={};}
    template<class Event,class Read>
    void observe(const sfc_observe::Detail& d,U receiver,U expected,U issues,
                 const Event& e,U model,const sfc_observe::ModelSample& sample,Read& read){
        current={};
        ++unresolved;
        const auto last=prior;
        prior={};
        if(!d.scene||d.scene<previous||issues||!receiver||receiver!=expected||!model||
           model>~0u-28||e.arg3!=1||e.ecx!=receiver)return;
        previous=d.scene;
        U words[7]{},again[7]{};
        if(!read(model,words,sizeof(words))||words[0]!=0x007983e8u||
           !words[4]||words[4]>65536||!words[5]||words[5]>~0u-4*words[4]||
           !read(model,again,sizeof(again))||std::memcmp(words,again,sizeof(words)))return;
        Link next{d.scene,d.ordinal,receiver,model,{d.owner,d.revision,words[5],words[6],
                  words[4],0,words[4],0},{},{e.arg1,e.arg2,e.arg3}};
        bool second=false;
        if(d.kind==sfc_observe::Main||d.kind==sfc_observe::Second){
            second=d.kind==sfc_observe::Second;
            if(!d.owner||d.flags||d.outcome!=(second?2u:1u)||(!second&&!d.revision)||
               e.return_address!=(second?0x0042e626u:0x0042e55du))return;
            next.kind=second?Overlay:Primary;
        }else{
            // An alternate or an unknown origin cannot borrow a previous
            // mesh. An indexed fragment needs its own observed birth token.
            if(d.kind!=sfc_observe::Unknown||d.outcome!=3||
               !(sample.bits&sfc_observe::HasOrigin)||sample.scene!=d.scene||sample.ordinal!=d.ordinal||
               sample.frame!=d.frame||sample.tick!=d.tick||sample.polygons!=e.arg1||
               (sample.route!=sfc_observe::IndexedPrimary&&sample.route!=sfc_observe::IndexedOverlay))return;
            sfc_observe::Origin info{};
            std::memcpy(&info,sample.name.data(),sizeof(info));
            second=sample.route==sfc_observe::IndexedOverlay;
            if(!info.child||info.child>~0u||!info.parent||info.piece>=info.pieces||
               !info.digest||info.total!=words[4]||info.first>info.total||e.arg1>info.total-info.first||
               e.return_address!=(second?0x0042eb34u:0x0042ea92u))return;
            next.kind=second?PieceOverlay:PieceList;
            next.role.id=info.parent;
            next.role.pieceToken=U(info.child);
            // Piece IDs form a different namespace from intact mesh revisions.
            next.role.revision=next.role.pieceToken;
            next.role.first=info.first;
            next.role.end=info.first+e.arg1;
        }
        if(second){
            prior=last;
            const bool paired=consecutive(next)&&last.kind==(next.kind==Overlay?Primary:PieceList)&&
                (!next.role.revision||next.role.revision==last.role.revision);
            prior={};
            if(!paired||!next.role.secondary||next.role.secondary>~0u-4*words[4])return;
            next.role.revision=last.role.revision;
        }
        if((!e.arg1&&next.kind!=PieceList)||e.arg1!=next.role.end-next.role.first||
           e.arg2!=(second?words[6]:words[5])+4*next.role.first)return;
        current=next;
        if(!second)prior=next;
        ++known;--unresolved;
    }
    Link take(){const auto result=current;current={};return result;}
};
} // namespace sfc_source::op

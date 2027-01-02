#pragma once
#include "source_ranges.h"

// 32-bit OP submission contract. The supplier must observe actual calls,
// supply an independently checked owner/revision and classify the caller.
// All raw words are local and transient. Only Owner/Queue leave the adapter.
namespace sfc_source::op {
constexpr U BatchOffset=0x1f4c,IndexOffset=216*32;
struct Session {U tid,manager,device;State state;};
// Consecutive 32-bit values after B's TL vertices and 216 ushort indices.
struct Batch {U vertices,triangles,next,mode,device;};
constexpr U CountersOffset=IndexOffset+216*2;
static_assert(sizeof(Batch)==20&&CountersOffset==0x1cb0);
struct Ticket {Queue queue{};};

inline bool capture(Session s,U receiver,bool batchRelative,Batch b,Ticket& result){
    result={};
    if(!s.tid||!s.manager||s.manager>~0u-BatchOffset-CountersOffset-sizeof(Batch)||
       !s.state.device||!s.state.target||!s.state.epoch||!s.device||b.device!=s.device||
       receiver!=s.manager+(batchRelative?BatchOffset:0))return false;
    Queue q{b.mode,b.vertices,b.triangles};
    if(!q.valid()||(b.mode!=Points&&b.mode!=Triangles&&b.mode!=~0u)||
       b.next!=s.manager+BatchOffset+32*q.vertices)return false;
    result.queue=q;
    return true;
}

// A line is its own direct call, never part of the older work it drained.
struct Draw {U site,device,mode,fvf,vertices,count,indices,length,flags;};
inline bool arguments(Session s,Batch b,Draw d){
    Ticket t;
    if(!capture(s,s.manager,false,b,t)||d.device!=s.device||!d.site||d.site>5||
       d.fvf!=0x1c4||!d.vertices)return false;
    if(d.site==5)return !b.vertices&&d.mode==Lines&&d.count==2&&
        !d.length&&!d.indices&&d.flags==0x0c;
    if(!b.vertices||d.mode!=b.mode||d.vertices!=s.manager+BatchOffset||
       d.count!=b.vertices||d.flags!=0x1c)return false;
    if(d.mode==Points)return !d.indices&&!d.length;
    return d.indices==s.manager+BatchOffset+IndexOffset&&d.length==t.queue.indices();
}

enum List:U {Primary=1,Overlay,PieceList,PieceOverlay};
struct Role {
    U id,revision,primary,secondary,faces,first,end,pieceToken; // nonzero token for a piece
};
struct Frame {U tid,manager,stack,caller;};
struct Arguments {U count,array,flags;};
inline bool match(Frame x,Frame y){
    return x.tid==y.tid&&x.manager==y.manager&&x.stack==y.stack&&x.caller==y.caller;
}
inline bool succeeded(U value){return (value&255)!=0;}

struct Link {
    U scene=0,ordinal=0,manager=0,model=0;
    Role role{};
    List kind{};
    Arguments arguments{};
    explicit operator bool()const{return kind!=0;}
};

class Pair {
    Frame outer{},inner{};
    Arguments faces{};
    Owner identity{};
    U passes=0,choice=0;
    bool failed=false;
    bool reject(){failed=true;return false;}
public:
    bool valid()const{return !failed;}
    bool closed()const{return !failed&&!outer.stack&&!inner.stack;}
    Owner owner()const{return identity;}
    bool list(Session s,Frame entry,Role model,List kind,Arguments a){
        if(!closed()||!s.tid||!s.manager||s.tid!=entry.tid||s.manager!=entry.manager||
           !entry.stack||!entry.caller||!model.id||!model.revision||!model.primary||
           kind<Primary||kind>PieceOverlay||(a.flags&255)>1||
           model.first>model.end||model.end>model.faces||model.faces>65536||
           a.count!=model.end-model.first)return reject();
        const bool piece=kind==PieceList||kind==PieceOverlay;
        const bool overlay=kind==Overlay||kind==PieceOverlay;
        const U base=overlay?model.secondary:model.primary;
        if(bool(model.pieceToken)!=piece||(!piece&&(model.first||model.end!=model.faces))||
           (!a.count&&kind!=PieceList)||!base||base>~0u-4*model.end||
           a.array!=base+4*model.first)return reject();
        identity={model.id,kind,model.revision};
        outer=entry;passes=0;faces=a;
        return true;
    }
    bool selection(Frame entry,U selected,Arguments a){
        if(failed||!outer.stack||inner.stack||!entry.caller||!entry.stack||
           outer.tid!=entry.tid||outer.manager!=entry.manager||entry.stack>=outer.stack||
           selected>2||passes>=2||(passes&&(choice!=2||selected!=1))||
           a.count!=faces.count||a.array!=faces.array||((a.flags^faces.flags)&255))return reject();
        ++passes;inner=entry;choice=selected;
        return true;
    }
    bool append(U site,U first,U corners){
        // Site is the independently identified selection call site. Neither
        // requested handle is evidence of a successful device binding.
        if(failed||!inner.stack||site!=choice||(site&&first)||
           !faces.count||corners<3||corners>74)return reject();
        return true;
    }
    bool selected(Frame exit,U value){
        if(failed||!inner.stack||!match(exit,inner)||!succeeded(value))return reject();
        inner={};
        return true;
    }
    bool leave(Frame exit,U value){
        if(failed||!outer.stack||inner.stack||!match(exit,outer)||!succeeded(value)||
           (!passes&&faces.count))return reject();
        outer={};identity={};faces={};
        return true;
    }
};
} // namespace sfc_source::op

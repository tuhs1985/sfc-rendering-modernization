#pragma once
// Standalone contract for one qualified two-list ticket on one uninterrupted
// Device3 indexed triangle stream. No detours or effects on the native queue.
#include <cstdint>
#include <cstring>
#include <array>
#pragma warning(push,0)
#include "../tools/native_insertion/gate_contract.h"
#pragma warning(pop)

namespace gate_lab {
using native_gate::Ticket;

// These are fixture identifiers, never pointers into the game. The same
// ticket layout and deadline calculation are used as in the player.
inline Ticket fixture(DWORD frame,DWORD owner,DWORD revision){
    native_gate::Header h{};
    h.pid=GetCurrentProcessId();h.session[0]=77;h.generation=1;
    h.frequency=1000000;h.adaptive=native_gate::MissionTiming;
    Ticket t{};
    t.session[0]=77;t.pid=h.pid;t.thread=GetCurrentThreadId();t.generation=1;
    t.frame=frame;t.owner=owner;t.revision=revision;t.sequence=frame;t.hash=9;
    t.model=1;t.source=2;t.primary=3;t.secondary=4;t.manager=5;t.count=100;
    t.frameStart=100;t.offered=110;t.deadline=native_gate::deadline(h,t.frameStart);
    if(!native_gate::valid(t,h))throw std::runtime_error("Invalid fixture ticket");
    return t;
}

class Intervals {
    struct Span {unsigned first=0,last=0;} spans[2];
    // End offsets of successful Device3 draws. Buffer cap for this offline
    // experiment only. Overflow discards the private comparison.
    std::array<unsigned,2100> ends{};
    Ticket source{};
    unsigned calls=0,accepted=0,cursor=0,step=0,consumed=0;
    bool invalid=false,closed=false;
    bool reject(){invalid=true;return false;}
    bool mark(const Ticket& t,unsigned pass,unsigned pending,bool entering){
        if(invalid||closed||pass>1||pending>72||step!=2*pass+unsigned(!entering)||
           !native_gate::same(source,t)||GetCurrentThreadId()!=source.thread)return reject();
        // A flush may occur inside the very first append. The older indices
        // were already counted as pending at the start of this list.
        const unsigned at=accepted+3*pending;
        if(at<cursor)return reject();
        if(entering)spans[pass].first=at;
        else{
            if(spans[pass].first>=at)return reject();
            spans[pass].last=at;
        }
        cursor=at;++step;return true;
    }
public:
    explicit Intervals(const Ticket& t){
        std::memcpy(&source,&t,sizeof(t));
        if(!t.owner||!t.revision||!t.primary||!t.secondary||!t.frame)reject();
    }
    bool enter(const Ticket& t,unsigned pass,unsigned pending){return mark(t,pass,pending,true);}
    bool leave(const Ticket& t,unsigned pass,unsigned pending){return mark(t,pass,pending,false);}
    bool accept(unsigned sequence,unsigned n,bool successful){
        if(invalid||closed||!successful||sequence!=calls+1||calls==ends.size()||n>216||
           n%3||!n||accepted+n<cursor||GetCurrentThreadId()!=source.thread)return reject();
        accepted+=n;ends[calls++]=accepted;cursor=accepted;return true;
    }
    bool seal(const Ticket& t,unsigned pending,unsigned submitted){
        if(invalid||closed||!native_gate::same(source,t)||step!=4||pending||calls!=submitted||
           accepted!=cursor||GetCurrentThreadId()!=source.thread)return reject();
        closed=true;return true;
    }
    // Compact a private copy only, retaining all original indices in order.
    // Validate the exact packet partition as well as the scene total.
    unsigned retain(unsigned first,unsigned short* indices,unsigned n){
        if(invalid||!closed||!indices||consumed>=calls||
           first!=(consumed?ends[consumed-1]:0)||n!=ends[consumed]-first){
            reject();return UINT32_MAX;
        }
        unsigned kept=0;
        for(unsigned i=0;i<n;i+=3){
            const unsigned at=first+i;
            if((at>=spans[0].first&&at<spans[0].last)||
               (at>=spans[1].first&&at<spans[1].last))continue;
            for(unsigned j=0;j<3;++j)indices[kept++]=indices[i+j];
        }
        ++consumed;return kept;
    }
    bool done()const{return closed&&!invalid&&consumed==calls;}
};
}

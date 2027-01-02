#pragma once
// Source-side accounting only. The tracker cannot issue, skip or alter a
// graphics command. All values crossing the sink are numbers local to the run.
#include <cstdint>
#include <array>
namespace sfc_source {
using U=std::uint32_t;
enum Kind:U {Start=1, ListEnter, ListExit, SelectionEnter, SelectionExit,
             DirectEnter,DirectExit,Request,Piece,Return,End,Failure,Surface,Writer};
enum Topology:U {Points=1,Lines=2,Triangles=4};
enum Problem:U {Order=1,Changed=2,Bounds=4,Gap=8,DrawFailed=16,PassFailed=32,
                Lost=64,Unknown=128,WrongIndex=256,Overflow=512};
struct State {U device,target,epoch;};
struct Owner {U id,role,revision;};
struct Queue {
    U mode,vertices,triangles;
    U indices()const{return triangles*3;}
    bool valid()const{
        if(!vertices)return !triangles;
        if(vertices>216)return false;
        if(mode==Points)return !triangles;
        return mode==Triangles&&triangles&&triangles<=72;
    }
};
struct Event {U scene,kind,p[8];};
static_assert(sizeof(Event)==40);
struct Part {
    Owner owner;
    U pass,first,count,material,extra,winding;
};
struct Attempt {U serial,generation,vertices,triangles,corners;};
inline bool same(State a,State b){
    return a.device==b.device&&a.target==b.target&&a.epoch==b.epoch;
}
inline bool same(Owner a,Owner b){
    return a.id==b.id&&a.role==b.role&&a.revision==b.revision;
}
// A single ordered Device3 stream per instance. No heap, locks, per-face
// logging, callbacks into the device, or soft success after a missed drain.
// The SFC producer emits a fixed vertex fan. Generic Device3 controls also
// exercise other legal index orders and never claim to be native batches.
template<class Sink,bool NativeFan=false> class Tracker {
    Sink& out;
    State origin{};
    U scene=0,active=0,sequence=0,generation=0,step=0,opens=0,pass=0;
    U depth=0,pending=0,parts=0,cursor=0,attempt=0,failed=0,added=0;
    U draws=0,queuedIndices=0,queuedVertices=0,inlineCount=0;
    U listStart=0,passStart=0,passCount=0,listCount=0;
    Owner owner{};
    Queue queue{};
    // At most one nonempty run per point, or per accepted triangle. For
    // indexed work retain a per-triangle vertex interval until submission.
    Part pieces[216]{};
    struct Corners {U first,end,triangle;} corners[72]{};
    bool fault(U reason){
        if(!(errors&reason))note(Failure,reason,sequence,step,queue.mode,queue.vertices,queue.triangles);
        errors|=reason;
        return false;
    }
    void note(U kind,U a=0,U b=0,U c=0,U d=0,U e=0,U f=0,U g=0,U h=0){
        if(!out.put(Event{scene,kind,{a,b,c,d,e,f,g,h}}))errors|=Lost;
    }
    bool stable(State s){
        return (active&&same(s,origin))||fault(Changed);
    }
    bool verify(Queue q){
        if(!q.valid())return fault(Bounds);
        if(q.vertices!=queue.vertices||q.triangles!=queue.triangles||
           (q.vertices&&q.mode!=queue.mode))return fault(Gap);
        if(successful+q.indices()!=cursor)return fault(Gap);
        return true;
    }
    void add(U first,U count,U texture,U extra,U winding){
        if(!owner.id||!owner.role||!owner.revision)fault(Unknown);
        if(!count||first>216||count>216-first){fault(Bounds);return;}
        if(parts){
            auto& p=pieces[parts-1];
            if(p.first+p.count!=first){fault(Gap);return;}
            if(p.pass==pass&&same(p.owner,owner)&&p.material==texture&&
               p.extra==extra&&p.winding==winding){
                p.count+=count;
                return;
            }
        }else if(first){fault(Gap);return;}
        if(parts>=216){fault(Overflow);return;}
        pieces[parts++]={owner,pass,first,count,texture,extra,winding};
    }
public:
    explicit Tracker(Sink& sink):out(sink){}
    U errors=0,successful=0;
    U queued()const{return parts;}
    bool begin(U stamp,State s,Queue q){
        if(!stamp||stamp<=scene||active||!s.device||!s.target||!s.epoch)return fault(Order);
        origin=s;scene=stamp;active=1;
        queue={};owner={};
        errors=successful=cursor=step=sequence=depth=pending=parts=0;
        failed=added=draws=inlineCount=listCount=attempt=opens=pass=0;
        generation=1;
        note(Start,s.device,s.target,s.epoch);
        return verify(q);
    }
    void enter(Owner who,State s,Queue q,U count){
        if(!stable(s)||!verify(q))return;
        if(depth||opens||pending){fault(Order);return;}
        depth=1;owner=who;passCount=0;listStart=cursor;
        ++listCount;
        note(ListEnter,who.id,who.role,who.revision,count,successful,q.triangles,q.vertices,listCount);
    }
    void select(U choice,Queue q){
        if(depth!=1||choice>2||opens||pending||!verify(q)){fault(Order);return;}
        if(passCount>=2||(passCount==1&&(pass!=3||choice!=1))){fault(Order);return;}
        pass=choice+1;passStart=cursor;depth=2;++passCount;
        note(SelectionEnter,choice,listCount,successful,q.triangles,q.vertices);
    }
    void selected(bool ok,Queue q){
        if(depth!=2||opens||pending||!verify(q)){fault(Order);return;}
        note(SelectionExit,ok,listCount,successful,q.triangles,q.vertices,cursor-passStart);
        if(!ok)fault(PassFailed);
        depth=1;
    }
    void leave(bool ok,State s,Queue q){
        if(!stable(s)||depth!=1||opens||pending||!verify(q)){fault(Order);return;}
        note(ListExit,ok,listCount,successful,q.triangles,q.vertices,cursor-listStart,passCount);
        if(!ok)fault(PassFailed);
        depth=pass=0;owner={};
    }
    void direct(Owner who){
        if(!active||depth||opens||pending){fault(Order);return;}
        depth=3;owner=who;pass=0;
        note(DirectEnter,who.id,who.role,who.revision,cursor);
    }
    void endDirect(){
        if(depth!=3||opens||pending){fault(Order);return;}
        depth=0;owner={};
        note(DirectExit,cursor);
    }
    Attempt before(Queue q,U n){
        if((depth!=2&&depth!=3)||pending||opens||!verify(q)){fault(Order);return {};}
        if(n<3||n>74){fault(Bounds);return {};}
        opens=++attempt;
        return {opens,generation,q.vertices,q.triangles,n};
    }
    void after(Attempt a,bool ok,Queue post,U material,U extra,bool reversed){
        if(pending||!opens||opens!=a.serial||generation<a.generation||
           generation-a.generation>1){fault(Order);return;}
        opens=0;
        if(!ok){
            ++failed;
            verify(post);
            return;
        }
        const U n=a.corners;
        if(n<3||n>74||!post.valid()||post.mode!=Triangles||
           (queue.vertices&&queue.mode!=Triangles)||post.triangles<n-2||post.vertices<n||
           (generation==a.generation&&a.vertices&&a.triangles+n-2>=72)){
            fault(Bounds);return;
        }
        const U v=post.vertices-n,t=post.triangles-(n-2);
        if(v!=queue.vertices||t!=queue.triangles){fault(Gap);return;}
        for(U i=t;i<post.triangles;i++)corners[i]={v,post.vertices,i-t};
        add(3*t,3*(n-2),material,extra,reversed);
        queue=post;cursor+=3*(n-2);++added;
        if(cursor<3*(n-2))fault(Overflow);
    }
    void points(U n,U material){
        if(depth!=3||pending||opens||!n||n>216-queue.vertices||
           (queue.vertices&&queue.mode!=Points)){fault(Bounds);return;}
        add(queue.vertices,n,material,0,0);
        queue.mode=Points;queue.vertices+=n;
    }
    // The actual public Draw[Indexed]Primitive request is the only drain.
    // The callback origin is a small known ID, never a process address.
    U call(U source,State s,Queue q,U mode,U vertices,U indices,const unsigned short* values){
        if(!stable(s)||pending||!verify(q)){fault(Order);return 0;}
        if(!source||source>5){fault(Unknown);return 0;}
        if(mode==Lines){
            if(source!=5||depth!=3||vertices!=2||indices||values||q.vertices){
                fault(Bounds);return 0;
            }
            add(0,2,0,0,0);
        }else{
            if(source==5||mode!=queue.mode||!vertices||vertices!=queue.vertices||
               indices!=queue.indices()||((mode==Triangles)!=(values!=nullptr))){
                fault(Gap);return 0;
            }
            for(U k=0;k<indices;++k){
                const auto v=corners[k/3];
                if(values[k]<v.first||values[k]>=v.end){fault(WrongIndex);return 0;}
                if constexpr(NativeFan){
                    const U slot=k%3;
                    if(values[k]!=v.first+(slot?v.triangle+slot:0)){
                        fault(WrongIndex);return 0;
                    }
                }
            }
        }
        const U elements=indices?indices:vertices;
        if(!parts||pieces[parts-1].first+pieces[parts-1].count!=elements){
            fault(Gap);return 0;
        }
        if(source!=1)++inlineCount;
        pending=++sequence;step=source;queuedIndices=indices;queuedVertices=vertices;
        note(Request,pending,source,generation,mode,vertices,indices,parts,successful);
        for(U i=0;i<parts;++i){
            const auto& p=pieces[i];
            note(Piece,p.owner.id,p.owner.role,p.owner.revision,p.first,p.count,p.pass|(p.winding<<8),
                 p.material,p.extra);
        }
        return pending;
    }
    void result(U id,std::int32_t hr){
        if(!id||pending!=id){fault(Order);return;}
        if(hr<0)fault(DrawFailed);
        else{successful+=queuedIndices;++draws;}
        note(Return,pending,U(hr),successful,generation,queuedVertices);
        ++generation;
        // A failure still retires the captured batch but invalidates this stream.
        pending=parts=0;queue={};
    }
    bool finish(State s,Queue q){
        if(!stable(s)||!verify(q)||q.vertices||parts||depth||opens||pending)fault(Gap);
        note(End,successful,cursor,draws,inlineCount,added,failed,errors,listCount);
        active=0;
        return !errors;
    }
};
} // namespace sfc_source

#pragma once
// Synchronous entry/return observer for a verified 32-bit view. This header
// never installs an observer, changes a draw result or issues graphics calls.
#include "source_calls.h"
namespace sfc_source::op {
template<class Sink> class Intake {
    Tracker<Sink,true> trace;
    Pair pair{};
    Session input{};
    Frame list{},selection{},fan{};
    Attempt attempt{};
    U stamp=0,material=0,extra=0,draw=0;
    bool winding=false,bad=false;
    bool reject(){bad=true;return false;}
    bool context(Frame f)const{
        return !bad&&stamp&&f.tid==input.tid&&f.manager==input.manager&&f.caller&&f.stack;
    }
    bool queue(Batch b,Ticket& t)const{return capture(input,input.manager,false,b,t);}
public:
    explicit Intake(Sink& sink):trace(sink){}
    bool begin(U id,Session s,Batch b){
        Ticket t;
        if(stamp||!capture(s,s.manager,false,b,t)||!trace.begin(id,s.state,t.queue))return reject();
        input=s;stamp=id;bad=false;list=selection=fan={};pair={};attempt={};draw=0;
        return true;
    }
    bool enter(const Link& m,Frame f,Batch b){
        Ticket t;
        if(!context(f)||!m||stamp!=m.scene||m.manager!=input.manager||!queue(b,t)||!pair.closed()||
           !pair.list(input,f,m.role,m.kind,m.arguments))return reject();
        list=f;
        trace.enter(pair.owner(),input.state,t.queue,m.arguments.count);
        return !trace.errors;
    }
    bool select(Frame f,Arguments a,U pass,Batch b){
        Ticket t;
        if(!context(f)||!pair.selection(f,pass,a)||!queue(b,t))return reject();
        selection=f;
        trace.select(pass,t.queue);
        return !trace.errors;
    }
    bool before(Frame f,U choice,U count,U first,U second,bool reversed,Batch b){
        Ticket t;
        if(!context(f)||f.stack>=selection.stack||attempt.serial||!queue(b,t)||
           !pair.append(choice,first,count))return reject();
        fan=f;material=first;extra=second;winding=reversed;
        attempt=trace.before(t.queue,count);
        return attempt.serial&&!trace.errors;
    }
    bool after(Frame f,U result,Batch b){
        Ticket t;
        if(!context(f)||!attempt.serial||!match(f,fan)||!queue(b,t))return reject();
        trace.after(attempt,succeeded(result),t.queue,material,extra,winding);
        attempt={};fan={};
        return !trace.errors;
    }
    bool selected(Frame f,U result,Batch b){
        Ticket t;
        if(!context(f)||!match(f,selection)||!queue(b,t))return reject();
        trace.selected(succeeded(result),t.queue);
        selection={};
        return pair.selected(f,result)&&!trace.errors;
    }
    bool leave(Frame f,U result,Batch b){
        Ticket t;
        if(!context(f)||!match(f,list)||!queue(b,t))return reject();
        trace.leave(succeeded(result),input.state,t.queue);
        list={};
        return pair.leave(f,result)&&!trace.errors;
    }
    bool request(U tid,State state,Batch b,Draw d,const unsigned short* copy,U copied){
        Ticket t;
        if(bad||!stamp||tid!=input.tid||draw||copied!=d.length||
           !arguments(input,b,d)||!queue(b,t))return reject();
        draw=trace.call(d.site,state,t.queue,d.mode,d.count,d.length,copy);
        return draw&&!trace.errors;
    }
    bool returned(U tid,std::int32_t hr){
        if(bad||!stamp||tid!=input.tid||!draw)return reject();
        trace.result(draw,hr);draw=0;
        return !trace.errors;
    }
    bool end(State s,Batch b){
        Ticket t;
        if(!stamp||!queue(b,t))return reject();
        stamp=0;
        const bool result=trace.finish(s,t.queue);
        return result&&pair.closed()&&!bad&&!draw&&!attempt.serial;
    }
};
}

#pragma once
// Separate offline observer. Never send these extended records to the v71 reader.
// IDs are monotone local tokens, never game pointers.
#include "source_intake.h"
#include "source_surface.h"

namespace sfc_source::audit {
enum Tag:U {ImageChange=16,Placement,Applied,TextureWrite,TextureUse,Gate,ImageMap,ImageClip,Branch};
enum Face:U {Front=1,Back=2};

// Resolve stable local wrapper and backing identities from two coherent reads.
// No process address is ever emitted. The caller still supplies an independent
// backing generation for loss, rebind and flip with identical pointer values.
struct ViewWords {
    U framework,device,front,back,frontStorage,backStorage;
    bool operator==(const ViewWords& b)const{
        return framework==b.framework&&device==b.device&&front==b.front&&back==b.back&&
               frontStorage==b.frontStorage&&backStorage==b.backStorage;
    }
};
template<class Read> bool sample(U manager,Read& read,ViewWords& result){
    result={};
    auto get=[&](U address,U offset,U& word){
        return address&&address<=~0u-offset-3&&read(address+offset,&word,4)&&word;
    };
    auto once=[&](ViewWords& v){
        U table=0;
        return get(manager,0,table)&&table==0x007b8d4c&&
            get(manager,0x3c54,v.framework)&&get(manager,0x7f64,v.device)&&
            get(manager,0x3c20,v.front)&&get(manager,0x3c24,v.back)&&
            get(v.front,0x58,v.frontStorage)&&get(v.back,0x58,v.backStorage);
    };
    ViewWords a{},b{};
    if(!once(a)||!once(b)||!(a==b))return false;
    result=a;return true;
}

// The cache can change before a failed device call. Only a fresh effective
// observation can reestablish a binding after that failure.
struct Stage {
    U cached=0,storage=0,revision=0;
    bool known=false;
    void issue(U handle,bool succeeded,U backing,U content){
        cached=handle;
        known=succeeded&&backing&&content;
        storage=known?backing:0;revision=known?content:0;
    }
    bool matches(U request,U backing,U content)const{
        return known&&cached==request&&storage==backing&&revision==content;
    }
};

struct Camera {
    U mission,view,projection,viewport;
    bool sameAs(Camera b)const{
        return mission&&view&&projection&&viewport&&mission==b.mission&&view==b.view&&
               projection==b.projection&&viewport==b.viewport;
    }
};

// Validate a hardware application tick independently from queue accounting.
// An accepted sequence can describe a failed frame. It never certifies display.
enum Action:U {Tick=1, BeginAttempt, Dispatch, EndAttempt, Paint, GuardIn,
               Lock, Unlock, GuardOut, EndReturn, Present, Post, Complete};
template<class Out> class HardwareOrder {
    Out& out;
    U scene=0,begins=0,ends=0,locks=0,last=0,mouse=0,surface=0;
    bool bad=false,beginOK=false,endOK=false,guardDone=false,observed=false;
    bool beginSkipped=false,endSkipped=false,disableGraphics=false;
public:
    HardwareOrder(Out& o,U id):out(o),scene(id){}
    bool gates(bool before,bool after,bool disabled){
        if(bad||last||observed){bad=true;return false;}
        beginSkipped=before;endSkipped=after;disableGraphics=disabled;
        if(!out.put(Event{scene,Branch,{before,after,disabled}})){bad=true;return false;}
        observed=true;return true;
    }
    bool record(Action a,U value=0,U object=0){
        if(bad||!scene||value>1){bad=true;return false;}
        bool ok=false;
        switch(a){
        case Tick: ok=!last&&observed;break;
        case BeginAttempt:
            ok=!beginSkipped&&(last==Tick||last==BeginAttempt)&&!beginOK&&begins<2;
            ++begins;beginOK=value!=0;break;
        case Dispatch: ok=beginSkipped?last==Tick:last==BeginAttempt;break;
        case EndAttempt:
            ok=!endSkipped&&(last==Dispatch||last==EndAttempt)&&!endOK&&ends<2;
            ++ends;endOK=value!=0;break;
        case Paint:ok=last==EndAttempt&&endOK;break;
        case GuardIn:ok=last==Paint&&object;mouse=object;break;
        case Lock:
            ok=(last==GuardIn||last==Lock||last==Unlock)&&object&&object!=mouse&&
               (!surface||surface==object)&&locks<65535;
            surface=object;locks+=value;break;
        case Unlock:
            ok=(last==Lock||last==Unlock)&&locks&&surface==object&&value;
            if(ok)--locks;
            break;
        case GuardOut:
            ok=(last==Lock||last==Unlock)&&!locks&&mouse==object;
            guardDone=ok;break;
        case EndReturn:
            ok=(last==EndAttempt||(guardDone&&last==GuardOut))&&endOK==bool(value);break;
        case Present:ok=!disableGraphics&&last==EndReturn;break;
        case Post:ok=last==Present;break;
        case Complete:
            // value records the independently observed decision to skip display.
            ok=value?((last==Dispatch&&endSkipped&&!beginOK)||
                      (last==EndReturn&&disableGraphics)):last==Post;break;
        default:break;
        }
        if(!ok||!out.put(Event{scene,Gate,{a,value,object,begins,ends,locks,last}})){
            bad=true;return false;
        }
        last=a;return true;
    }
    bool complete()const{return !bad&&last==Complete;}
};
struct Binding {
    U wrapper,storage,depth,format;
    bool operator==(const Binding& b)const{
        return wrapper==b.wrapper&&storage==b.storage&&depth==b.depth&&format==b.format;
    }
};

// Storage and depth are independent birth tokens. A restore or physical
// exchange invalidates prior tickets even if every wrapper is reused.
template<class Out> class Images {
    Out& out;
    Binding image[2]{};
    U device=0,framework=0,serial=0,version[2]{};
    bool valid=false;
public:
    explicit Images(Out& o):out(o){}
    void invalidate(){valid=false;}
    bool observe(U scene,U dev,U fw,Binding front,Binding back,bool replaced=false){
        if(!scene||!dev||!fw||!back.depth){invalidate();return false;}
        Binding now[]={front,back};
        bool reset=!valid||dev!=device||fw!=framework||replaced;
        valid=false;
        for(U i=0;i<2;i++){
            auto b=now[i];
            if(!b.wrapper||!b.storage||(b.format!=555&&b.format!=565))return false;
            if(reset||!(image[i]==b)){
                if(serial==~0u)return false;
                version[i]=++serial;
                if(!out.put(Event{scene,ImageChange,{i+1,dev,fw,b.wrapper,b.storage,b.depth,b.format,serial}}))
                    return false;
                image[i]=b;
            }
        }
        device=dev;framework=fw;valid=true;return true;
    }
    State ticket(Face f)const{
        if(!valid||(f!=Front&&f!=Back))return {};
        return {device,image[f-1].storage,version[f-1]};
    }
    bool live(Face f,State t)const{return t.epoch&&same(t,ticket(f));}
};

// Adapt the existing CPU writer records without discarding pitch or clip.
template<class Out> struct WriterSink {
    Out& out;
    Images<Out>& images;
    U scene;
    Face face;
    bool put(const sfc_cpu::Record& r){
        auto t=images.ticket(face);
        if(!t.epoch||r.target!=t.target||r.revision!=t.epoch)return false;
        auto c=r.clip;
        return out.put(Event{scene,ImageMap,{r.target,r.revision,r.phase,r.writer,r.depth,r.mapping,r.pitch,r.detail}})
            &&out.put(Event{scene,ImageClip,{r.source,r.generation,U(c.x),U(c.y),U(c.r),U(c.b),face,r.revision}});
    }
};

// Key pending fragments by (scene,ordinal). Keep the original identity
// in a separate record. Two placements may have identical transforms.
template<class Out> class Ordinals {
    Out& out;
    U scene=0,last=0;
    bool bad=false;
public:
    explicit Ordinals(Out& o):out(o){}
    bool label(const op::Link& input,U effective,op::Link& result){
        result={};
        if(bad||!input||!input.scene||!input.ordinal||!input.role.id||!input.role.revision||
           !effective||input.scene<scene||(input.scene==scene&&input.ordinal<=last)){
            bad=true;return false;
        }
        scene=input.scene;last=input.ordinal;
        const auto& r=input.role;
        if(!out.put(Event{scene,Placement,{last,r.id,input.kind,r.revision,r.pieceToken,
                                           effective,r.first,r.end}})){bad=true;return false;}
        result=input;result.role.id=last;return true;
    }
};

// Effective state is supplied at acceptance and rechecked at the actual drain.
// Raw setter results cannot establish this state.
struct Effective {
    U test,write,comparison,blend,raster,stage0,stage1;
    bool operator==(Effective b)const{
        return test==b.test&&write==b.write&&comparison==b.comparison&&blend==b.blend&&
               raster==b.raster&&stage0==b.stage0&&stage1==b.stage1;
    }
};
template<class Out> class Snapshot {
    Out& out;
    Effective last{};
    U version=0;
    bool bad=false;
public:
    explicit Snapshot(Out& o):out(o){}
    U accept(U scene,Effective e,bool pending){
        if(bad||!scene||e.test>1||e.write>1||!e.comparison||!e.raster){
            bad=true;return 0;
        }
        if(version&&e==last)return version;
        if(pending||version==~0u||!out.put(Event{scene,Applied,{version+1,e.test,e.write,
            e.comparison,e.blend,e.raster,e.stage0,e.stage1}})){bad=true;return 0;}
        last=e;return ++version;
    }
    bool drain(U token,Effective applied){
        if(!version||token!=version||!(last==applied))bad=true;
        return !bad;
    }
};

// A failed write leaves the previous revision usable only when independently
// confirmed unchanged. The outer API result is diagnostic, never evidence.
template<class Out> class Content {
    Out& out;
    U handle=0,birth=0,revision=0;
    bool known=false,bad=false;
public:
    explicit Content(Out& o):out(o){}
    bool allocate(U key,U generation){
        if(bad||!key||generation<=birth){bad=true;return false;}
        handle=key;birth=generation;revision=0;known=false;return true;
    }
    bool update(U scene,bool reported,bool locked,bool copied,bool full,bool unchanged){
        if(bad||!handle||!scene||(copied&&(!locked||unchanged||revision==~0u))){
            bad=true;return false;
        }
        if(copied){++revision;known=full||known;}
        else if(!unchanged)known=false;
        if(!out.put(Event{scene,TextureWrite,{handle,birth,revision,reported,locked,copied,full,known}}))bad=true;
        return !bad;
    }
    bool use(U scene,U key,U storage,U content,bool bound,U slot){
        if(!out.put(Event{scene,TextureUse,{key,storage,content,bound,slot,handle,birth,revision}}))bad=true;
        return !bad&&scene&&known&&bound&&key==handle&&storage==birth&&content==revision&&slot<128;
    }
};
}

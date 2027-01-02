#pragma once
// Only the isolated OP 2.5.6.4 observation component includes this file.
// No graphics calls, pixel reads or writes. Keep accepted runs until a real
// device submission. A translation callback alone never closes a native call.
#include "contact_pipe.h"
#include "source_link.h"
#pragma push_macro("min")
#pragma push_macro("max")
#undef min
#undef max
#include "source_boundary.h"
#pragma pop_macro("max")
#pragma pop_macro("min")

namespace sfc_contact {
namespace op=sfc_source::op;
namespace audit=sfc_source::audit;
enum Method:U {
    Scene=1,SceneEnd,List,Select,Fan,Line,Points,BeginPrimitive,FlushPrimitive,EndPrimitive,
    Bind,Allocate,Upload,Lock,Unlock,Restore,Rebind,Blit,Transparent,Sprite,PreCursor,
    PostCursor,Flip,Show,Recover,Release,Ink555,Ink565,LogicalRelease,DoneTextures
};
enum Site:U {
    BatchTri=1,BatchPoint,LineTri,LinePoint,LineSelf,PointTri,PointPoint,FullTri,FullPoint,
    BindNull,BindTexture,DeviceStart,DeviceEnd,AppFirst,AppLast,DisplayGate,
    PreScene,PostScene,SourceLock,SourceCopy,FlipFull,FlipWindow,GuardIn,GuardOut,
    DrawUI,FramePost,SpriteEmpty
};
enum Record:U {
    Open=1,Closed,Placed,Listed,Pass,Selected,Immediate,Primitive,Accepted,Device,Result,
    Image,Texture,Applied,Content,Gate,Surface,Writer,Glyph,Cursor,Invalid,Geometry,
    Copy,State,Retire,GlyphMiss,WorldStart,WorldLetter,WorldDraw,WorldPoint,WorldCue
};
#include "contact_direct.h"
#include "contact_world.h"
enum InkReason:U {NoData=1,NoExtent,NoLock,Stride,UnknownPen,Ambiguous};
enum Issue:U {
    BadImage=1,WrongManager,BadPair,Unbound,InvalidCount,Unaccounted,Indices,
    UnknownDevice,WrongSite,NoStage,BadSurface,UnknownMap,NoSource,Reset,Overlapping,
    NoContent,NoDepth,Untracked,Scope,MissingReturn
};
struct Call {
    U kind,receiver,stack,caller;
    const U* a;
};
struct Map {
    U object=0,backing=0,bits=0,pitch=0,locks=0,generation=0;
};
struct Range {
    U placement=0,pass=0,first=0,count=0,firstHandle=0,secondHandle=0,flags=0,origin=0;
};
struct TextureSlot {U object=0,birth=0,content=0;};
struct Window {
    U depth=0,before=0,ordinal=0,tag=0;
    Map original{};
};
inline U low(U v){return v&255u;}
inline U handle(U v){return v<=4096?v:~0u;}
inline U caller(U address){
    switch(address){
    case 0x42e55d:return 1;case 0x42e626:return 2;
    case 0x42ea92:return 3;case 0x42eb34:return 4;
    case 0x40d5d0:return 5;case 0x40f8c1:return 6;
    case 0x42e7ab:return 7;case 0x42e90a:return 8;
    case 0x4b0775:return 9;case 0x426606:return 10;
    case 0x4efd00:return 11;case 0x4bad6f:return 12;
    case 0x6ac503:return 13;case 0x6ac520:return 14;case 0x6ac540:return 15;
    case 0x6ac8eb:return 16;
    case 0x40b380:return 17;case 0x40b392:return 18;
    case 0x6a6a43:return 19;case 0x6a6c63:return 20;
    case 0x4012f8:return 21;case 0x401313:return 22;
    default:return 0;
    }
}

// The x86 component's guarded read is the only way to examine OP data.
template<class Output,class Read> class Trace {
    Output& out;
    Read read;
    Samples<Output,Read> sample;
    U manager=0,scene=0,seq=0,ordinal=0,primitive=0,source=0,pass=0,request=0;
    U device=0,image=0,textureBirth=0,textureRevision=0,bindSerial=0,newMap=0;
    U late=0,visible=0,accepted=0,rejected=0,submitted=0,draws=0,unmatched=0;
    U active=0,openDraw=0,pointAt=0,pointTexture=0;
    U listFaces=0,listMode=0,passAttempts=0,passAccepted=0,passOrigin=0;
    U bindHandle=0,bindSlot=0,bindActual=0,bindResult=0;
    U upload=0,copyIssued=0,locked=0,clippedEmpty=0,stageHandle[2]{},stageKnown=0;
    bool playing=false,pointOpen=false,linked=false;
    audit::ViewWords view{};

    op::Pair pair;
    op::Frame listFrame{},selectionFrame{};
    op::Link placement{};
    Map front{},back{};
    TextureSlot slots[4097]{};
    U nextKey=0;
    struct ID {U word,token;};
    ID ids[16384]{};
    Range run{};
    U vertices=0,triangles=0,topology=0;
    void record(U kind,U a=0,U b=0,U c=0,U d=0,U e=0,U f=0,U g=0,U h=0){
        out.emit(Event{scene,kind,{a,b,c,d,e,f,g,h}});
    }
    static std::uint64_t tick(){
        LARGE_INTEGER t{};
        QueryPerformanceCounter(&t);return std::uint64_t(t.QuadPart);
    }
    U key(U word){
        if(!word)return 0;
        U index=(word*2654435761u)>>18;
        for(U i=0;i<256;++i){
            auto& v=ids[(index+i)&16383u];
            if(v.word==word)return v.token;
            if(!v.word){v={word,++nextKey};return v.token;}
        }
        ++late;return 0;
    }
    U word(U address,U offset){
        U v=0;return address&&address<=(~0u-offset-3)&&read(address+offset,&v,4)?v:0;
    }
    void issue(U why,U context=0,U extra=0){
        ++unmatched;
        record(Invalid,why,context,extra,ordinal,draws,pass);
    }
    op::Batch batch(){
        op::Batch b{};
        if(!manager||manager>~0u-0x7f68||!read(manager+op::BatchOffset+op::CountersOffset,&b,sizeof(b))){
            issue(InvalidCount);return {};
        }
        return b;
    }
    op::Session session()const{return {GetCurrentThreadId(),manager,device,{1,image,seq}};}
    op::Frame frame(const Call& c)const{return {GetCurrentThreadId(),c.receiver,c.stack,c.caller};}
    void refresh(U reason,bool force){
        audit::ViewWords next{};
        const bool valid=audit::sample(manager,read,next);
        if(!valid)issue(BadImage,reason);
        if(!force&&valid&&next==view)return;
        if(!valid||next.device!=device||force)stageKnown=0;
        device=next.device;
        view=next;
        ++image;
        front={view.front,view.frontStorage};back={view.back,view.backStorage};
        record(Image,image,key(view.framework),key(device),key(front.object),key(front.backing),
               key(back.object),key(back.backing),reason);
    }
    void emitRange(){
        if(!run.count)return;
        sample.range(run.flags,run.origin);
        record(Accepted,run.placement,run.pass,run.first,run.count,run.firstHandle,
               run.secondHandle,run.flags,run.origin);
        run={};
    }
    void interval(U first,U count,U a,U b,U flags){
        const U id=ordinal?ordinal:primitive;
        const U origin=ordinal?source:passOrigin;
        const U attr=flags|(ordinal?256u:0u);
        if(run.count&&run.placement==id&&run.pass==pass&&run.first+run.count==first&&
           run.firstHandle==a&&run.secondHandle==b&&run.flags==attr&&run.origin==origin){
            run.count+=count;return;
        }
        emitRange();
        run={id,pass,first,count,a,b,attr,origin};
    }
    void fan(const Call& c,U result){
        const U n=c.a[0],a=handle(c.a[1]),b=handle(c.a[2]),route=caller(c.caller);
        ++passAttempts;
        if(!low(result)){++rejected;return;}
        const auto q=batch();
        if(c.receiver!=manager||n<3||n>74||q.mode!=4||q.device!=device||!device||
           q.vertices>216||q.triangles>72||q.vertices<n||q.triangles<n-2||
           q.next!=manager+op::BatchOffset+32*q.vertices){
            issue(InvalidCount,Fan);return;
        }
        const U v=q.vertices-n,t=q.triangles-(n-2);
        if(vertices!=v||triangles!=t||(vertices&&topology!=4))issue(Unaccounted,Fan);
        if(ordinal){
            if(!pass||route<13||route>15||pass!=16-route)issue(WrongSite,Fan,route);
            if(linked&&!pair.append(pass-1,a,n))issue(BadPair,Fan);
        }else if(!primitive||route!=16)issue(Unbound,Fan,route);
        // OP fans are independent even when the near-capacity test drained
        // inside this call. Read only the newly accepted indices.
        unsigned short indices[216];
        if(!read(manager+op::BatchOffset+op::IndexOffset+6*t,indices,6*(n-2)))issue(Indices);
        else for(U i=0;i<n-2;++i){
            if(indices[3*i]!=v||indices[3*i+1]!=v+i+1||indices[3*i+2]!=v+i+2){
                issue(Indices,Fan,i);break;
            }
        }
        interval(t*3,(n-2)*3,a,b,low(c.a[3]));
        vertices=q.vertices;triangles=q.triangles;topology=4;
        ++accepted;++passAccepted;
    }
    void addPoints(U end){
        if(end<pointAt||end>216||!pointOpen){issue(Unaccounted,Points);return;}
        if(end!=pointAt)interval(pointAt,end-pointAt,pointTexture,0,0);
        pointAt=end;vertices=end;triangles=0;topology=1;
    }
    Map* target(U object){
        if(!object)return nullptr;
        return object==back.object?&back:object==front.object?&front:nullptr;
    }
    U role(const Map* p)const{return p==&front?1u:p==&back?2u:0u;}
    Map mapping(U m){
        Map info{m,word(m,0x58)};
        U fields[3]{};
        if(!m||m>~0u-108||!read(m+0x60,fields,sizeof(fields)))issue(BadSurface);
        else {info.locks=fields[0];info.bits=fields[1];info.pitch=fields[2];}
        return info;
    }
    TextureSlot resolve(U h,bool fresh){
        if(!h||h>4096||!manager)return {};
        auto& slot=slots[h];
        const U obj=word(word(manager,0x3f60+4*(h-1)),4);
        if(fresh||slot.object!=obj)slot={obj,++textureBirth,0};
        return slot;
    }
public:
    Trace(Output& o,Read r):out(o),read(r),sample(o,r){}
    bool open(){return out.open();}
    void close(){out.seal(active+unsigned(playing)+unsigned(openDraw!=0),unmatched,late);}
    void sceneStart(U m,U label,U number,U issues){
        if(!out.accept(true))return;
        if(playing||openDraw||vertices||run.count)issue(Reset);
        emitRange();
        scene=label;manager=m;++seq;
        sample.begin(out.world(),scene,out.effects());
        ordinal=pass=source=primitive=passOrigin=0;
        listFaces=listMode=passAttempts=passAccepted=0;
        vertices=triangles=topology=draws=accepted=rejected=submitted=0;
        pair={};linked=false;playing=true;
        const auto t=tick();
        record(Open,number,issues,U(t),U(t>>32),seq);
        refresh(Scene,false);
        auto q=batch();
        if(q.vertices||q.triangles)issue(Unaccounted,Scene);
    }
    void link(const sfc_observe::Detail& d,U address,const op::Link& current,bool localCue){
        if(!out.accept()||!playing)return;
        placement=current;
        ordinal=d.ordinal;source=caller(address);
        const auto& role=placement.role;
        record(Placed,ordinal,source,d.kind,role.id,role.revision,role.pieceToken,role.first,role.end);
        if(current&&current.kind==op::Primary&&role.id&&role.revision&&role.end>role.first)sample.placed();
        else if(localCue&&!current&&out.effects()){
            // The original unlinked placement and issues remain unchanged.
            record(WorldCue,ordinal);sample.placed();
        }
    }
    Window before(const Call& c){
        Window w{};
        if(!out.accept())return w;
        ++active;w.depth=active;
        const U* a=c.a;
        switch(c.kind){
        case List:{
            listFrame=frame(c);listFaces=a[0];listMode=a[2]&255;pass=0;
            linked=playing&&placement&&placement.scene==scene&&placement.ordinal==ordinal&&
                placement.manager==c.receiver&&placement.arguments.count==listFaces&&
                placement.arguments.array==a[1]&&low(placement.arguments.flags)==listMode&&
                pair.list(session(),listFrame,placement.role,placement.kind,{listFaces,a[1],listMode});
            if(!linked)issue(Unbound,List,caller(c.caller));
            w.ordinal=ordinal;w.before=accepted;
            break;}
        case Select:
            selectionFrame=frame(c);
            if(pass||a[0]>2||a[1]!=listFaces||low(a[3])!=listMode)issue(BadPair,Select);
            pass=a[0]+1;
            if(linked&&!pair.selection(selectionFrame,a[0],{a[1],a[2],a[3]}))issue(BadPair,Select);
            passAttempts=passAccepted=0;
            record(Pass,ordinal,pass,a[1],low(a[3]),linked);
            break;
        case BeginPrimitive:
            passOrigin=out.effects()?direct_origin(c.caller):caller(c.caller);
            primitive=++visible;
            record(Immediate,primitive,passOrigin,a[0]);break;
        case FlushPrimitive:
            record(Geometry,primitive,passOrigin,low(a[0]),word(c.receiver,0x1ef0));break;
        case Points:
            pointOpen=true;pointTexture=handle(a[0]);pointAt=topology==1?vertices:0;break;
        case Bind:
            bindHandle=handle(a[0]);bindSlot=a[1];bindActual=2;bindResult=~0u;break;
        case Upload:
            upload=handle(a[0]);locked=copyIssued=0;break;
        case Lock:case Unlock:case Restore:case Rebind:
            if(auto* m=target(c.receiver)){
                w.original=mapping(m->object);w.tag=role(m);
            }else if(c.kind==Rebind)w.tag=3;
            break;
        case Blit:case Transparent:case Sprite:{
            const U destination=c.kind==Sprite?a[0]:c.receiver;
            if(auto* m=target(destination)){
                w.original=mapping(destination);w.tag=role(m);
                w.before=clippedEmpty;
                record(Writer,c.kind,w.tag,image,m->generation,w.original.locks,0,
                       c.kind==Sprite?0u:role(target(a[1])),caller(c.caller));
            }
            break;}
        case PreCursor:case PostCursor:
            sample.end();
            record(Cursor,c.kind,role(target(a[0])),image,back.generation,back.locks,0);break;
        default:break;
        }
        return w;
    }
    void after(const Call& c,Window w,U result){
        if(!w.depth)return;
        if(w.depth!=active)issue(Scope,c.kind);
        if(active)--active;
        const auto v=low(result);
        switch(c.kind){
        case Scene:
            record(Gate,Scene,v,image,word(c.receiver,0x3c30));break;
        case SceneEnd:{
            emitRange();
            const auto q=batch();
            if(openDraw||vertices||triangles||q.vertices||q.triangles||pass||ordinal||pointOpen)
                issue(Unaccounted,SceneEnd);
            const auto t=tick();
            record(Closed,v,draws,accepted,rejected,submitted,U(t),U(t>>32),image);
            playing=false;break;}
        case List:
            if(linked&&!pair.leave(frame(c),result)){issue(BadPair,List);pair={};}
            record(Listed,ordinal,v,listFaces,accepted-w.before,linked,listMode);
            ordinal=source=0;linked=false;placement={};break;
        case Select:
            if(linked&&!pair.selected(frame(c),result))issue(BadPair,Select);
            record(Selected,ordinal,pass,v,passAttempts,passAccepted);pass=0;break;
        case Fan:fan(c,result);break;
        case Line:
            if(!v)issue(Unaccounted,Line);
            break;
        case Points:{
            auto b=batch();
            if(v&&b.mode==1)addPoints(b.vertices);
            else if(!v)issue(Unaccounted,Points);
            pointOpen=false;break;}
        case BeginPrimitive:
            if(!v){issue(Unbound,BeginPrimitive);primitive=passOrigin=0;}break;
        case FlushPrimitive:
            record(Primitive,primitive,FlushPrimitive,v,passOrigin);break;
        case EndPrimitive:
            record(Primitive,primitive,EndPrimitive,0,passOrigin);
            primitive=passOrigin=0;break;
        case Bind:{
            const auto tex=resolve(bindHandle,false);
            const bool applied=bindActual<2&&bindResult==0&&v;
            if(applied){
                stageKnown|=1u<<bindActual;
                stageHandle[bindActual]=bindHandle;
            }else if(bindActual<2)stageKnown&=~(1u<<bindActual);
            else if(bindSlot<2)stageKnown&=~(1u<<bindSlot);
            record(Texture,++bindSerial,bindHandle,bindSlot,bindActual,v,bindResult,tex.birth,tex.content);
            break;}
        case DoneTextures:
            for(auto& s:slots)s={};
            stageKnown=0;
            record(Retire,c.kind,image);break;
        case LogicalRelease:
            record(Retire,c.kind,handle(c.a[0]),result);break;
        case Allocate:case Upload:{
            const U h=handle(c.a[0]);
            auto tex=resolve(h,false);
            if(c.kind==Upload&&h&&h<=4096){
                // A copy invocation is evidence of an attempt only. It cannot
                // turn an unavailable native operation into proven content.
                if(locked&&copyIssued)slots[h].content=++textureRevision;
                tex=slots[h];
            }
            record(Content,c.kind,h,tex.birth,key(tex.object),tex.content,
                   c.kind==Upload?v:0u,c.kind==Upload?locked:0u,c.kind==Upload?copyIssued:0u);
            if(c.kind==Upload)upload=locked=copyIssued=0;
            break;}
        case Lock:case Unlock:case Restore:case Rebind:{
            if(!w.tag)break;
            auto* m=target(c.receiver);
            if(m){
                Map now=mapping(m->object);
                const bool changed=c.kind==Rebind||c.kind==Restore||
                    w.original.backing!=now.backing||w.original.bits!=now.bits||
                    w.original.pitch!=now.pitch||(!w.original.locks&&now.locks);
                now.generation=changed?++newMap:m->generation;*m=now;
                if(now.locks&&(!now.bits||!now.pitch||now.pitch>131072))issue(BadSurface,c.kind);
                record(Surface,c.kind,w.tag,image,m->generation,w.original.locks,now.locks,
                       now.locks?now.pitch:0u,c.kind==Rebind?0u:v);
                if(c.kind==Rebind||c.kind==Restore)refresh(c.kind,true);
            }else record(Retire,c.kind,key(c.receiver),key(word(c.receiver,0x58)),image);
            break;}
        case Blit:case Transparent:case Sprite:
            if(w.tag){
                auto* m=target(w.original.object);
                if(!m){issue(BadSurface,c.kind);break;}
                const auto afterMap=mapping(m->object);
                record(Writer,c.kind,w.tag,image,m->generation,afterMap.locks,1,v,
                       c.kind==Sprite&&clippedEmpty!=w.before);
            }
            break;
        case PreCursor:case PostCursor:
            record(Cursor,c.kind,role(target(c.a[0])),image,back.generation,back.locks,1);break;
        case Flip:case Show:case Recover:case Release:
            sample.end();
            record(Gate,c.kind,c.kind==Show?result:(c.kind==Flip?v:0u),image);
            if(c.kind==Release){view={};front={};back={};device=stageKnown=0;}
            else if(c.kind==Recover)refresh(c.kind,true);
            break;
        default:break;
        }
    }
    void startDraw(U site,const U* stack,U self){
        if(!out.accept())return;
        const bool indexed=site==BatchTri||site==LineTri||site==PointTri||site==FullTri;
        const U mode=indexed?4u:(site==LineSelf?2u:1u);
        const U group=site<=BatchPoint?1u:site<=LinePoint?2u:site==LineSelf?5u:site<=PointPoint?3u:4u;
        const U n=stack[2],length=indexed?stack[4]:0;
        const auto b=batch();
        const op::Draw draw{group,self,mode,stack[0],stack[1],n,indexed?stack[3]:0u,
                            length,stack[indexed?5:3]};
        const bool validDraw=op::arguments(session(),b,draw);
        if(!validDraw)issue(UnknownDevice,site);
        if(openDraw)issue(Overlapping,site);
        openDraw=++request;
        if(mode==1&&pointOpen&&n<=216)addPoints(n);
        if(mode==2){
            interval(0,2,0,0,0);
        }else if(n!=vertices||length!=triangles*3||mode!=topology)issue(Unaccounted,site);
        emitRange();
        const U c0=handle(word(manager,0x3f5c)),c1=handle(word(manager,0x3f58));
        record(Device,request,site,mode,n,length,bindSerial,image,playing);
        record(Applied,request,c0,c1,stageKnown,stageHandle[0],stageHandle[1],key(self));
        if(playing)sample.geometry(draw,request,validDraw);
        ++draws;submitted+=indexed?length:n;
        vertices=triangles=topology=pointAt=0;
    }
    void result(U site,U hr){
        if(!out.accept())return;
        if(!openDraw)issue(MissingReturn,site);
        record(Result,openDraw,site,hr,U(tick()));
        openDraw=0;
    }
    void event(U site,U value,U x=0,U y=0){
        if(!out.accept(site==AppFirst))return;
        switch(site){
        case AppFirst:case AppLast:case DisplayGate:
            record(Gate,32+site,value,word(x,0x10)==manager,U(tick()));break;
        case BindNull:case BindTexture:
            bindActual=x;bindResult=value;
            record(State,site,x,value,bindHandle,bindSlot,key(y));break;
        case SourceLock:locked=low(value);record(Copy,site,upload,locked);break;
        case SourceCopy:++copyIssued;record(Copy,site,upload,copyIssued);break;
        case SpriteEmpty:++clippedEmpty;break;
        case DeviceStart:case DeviceEnd:case FlipFull:case FlipWindow:
            record(Gate,32+site,value,image,U(tick()));break;
        default:record(Gate,32+site,0,image,U(tick()));break;
        }
    }
    void glyph(U kind,const U* args){
        if(!out.accept())return;
        // Both OP bitmap writers receive the pen's destination, not a
        // surface base. Coordinates are signed and can precede clipping.
        // Match by address only. Never read the pen or destination.
        // Only opt-in v74 can look up the clip and coverage fingerprint.
        const auto miss=[&](U why){record(GlyphMiss,kind,why,image);};
        if(!args[5]||!args[8]){miss(NoData);return;}
        if(!args[6]||!args[7]){miss(NoExtent);return;}
        if(!args[4]||args[4]>131072||(args[4]&1u)){miss(Stride);return;}
        const auto x=static_cast<std::int32_t>(args[2]);
        const auto y=static_cast<std::int32_t>(args[3]);
        const auto activeMap=[](const Map& m){
            return m.object&&m.backing&&m.generation&&m.locks&&m.bits&&m.pitch;
        };
        const auto matches=[&](const Map& m){
            if(!activeMap(m)||args[4]!=m.pitch)return false;
            const auto pen=std::int64_t(m.bits)+std::int64_t(y)*m.pitch+std::int64_t(x)*2;
            return pen==std::int64_t(args[5]); // reject wraparound and near misses
        };
        const bool a=matches(front),b=matches(back);
        if(a&&b){miss(Ambiguous);return;}
        if(!a&&!b){
            if(!activeMap(front)&&!activeMap(back))miss(NoLock);
            else if(!(activeMap(front)&&front.pitch==args[4])&&
                    !(activeMap(back)&&back.pitch==args[4]))miss(Stride);
            else miss(UnknownPen);
            return;
        }
        Map* dst=a?&front:&back;
        // A destination association is not proof of coverage or a store.
        record(Glyph,kind,role(dst),image,dst->generation,args[2],args[3],args[6],args[7]);
        sample.ink(args);
    }
};
}

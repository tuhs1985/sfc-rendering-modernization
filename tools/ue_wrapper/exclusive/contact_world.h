#pragma once
// Extra records for the explicit world sample only. This header is included
// after the contact enums, in sfc_contact. No additional call sites or draws.
template<class Output,class Read> class Samples {
    Output& out;
    Read copy;
    U seq=0,total=0,candidates=0,vertices=0,letters=0,firstEffects=0,batch=0;
    bool enabled=false,considered=false,selected=false,ship=false,done=false;
    bool nextView=false,extended=false;
    static U eventBit(U tag,bool effects){
        if(tag>=10&&tag<=12)return 1u<<(tag-10);
        if(!effects)return 0;
        switch(tag){
        // Five atlas leads for effects, never a verdict about the pixels.
        case 152:return 8;case 153:return 16;case 131:return 32;
        case 149:return 64;case 125:return 128;
        default:return 0;
        }
    }
    U routine=0;
    struct Vertex { U x,y,z,rhw,colour,specular,u,v; };
    static_assert(sizeof(Vertex)==32);
    Vertex points[216]{};
    unsigned short indices[216]{};
    unsigned char coverage[4096]{};

    bool load(U p,void* to,U length){
        return p>=65536u&&length&&p<=~0u-(length-1u)&&copy(p,to,length);
    }
    static bool finite(U n){return (n&0x7f800000u)!=0x7f800000u;}
    void choose(U tag){
        if(!enabled||done||total>=96)return;
        bool first=false;
        if(const U bit=eventBit(tag,extended)){
            first=!(firstEffects&bit);
            firstEffects|=bit;
        }
        // The first shield hit may occur minutes into combat. Spend at
        // most 90 regular samples (80 in the extended option). The other
        // slots cover a first event and a following tactical view.
        U reason=0;
        if(!considered){
            considered=true;
            const U k=candidates++;
            if(nextView){reason=3;nextView=false;}
            else if(routine<(extended?80u:90u)&&(k<288?k%12==0:(k-288)%96==0)){
                ++routine;
                reason=1;
            }
        }
        if(first){
            nextView=true;
            if(!reason)reason=2;
        }
        if(selected||!reason)return;
        selected=true;
        out.emit(Event{seq,WorldStart,{++total,tag,candidates,reason}});
    }
public:
    Samples(Output& o,Read r):out(o),copy(r){}
    void begin(bool extra,U scene,bool effects=false){
        extended=effects&&extra;
        enabled=extra;
        seq=scene;
        selected=considered=ship=done=false;
        vertices=letters=batch=0;
    }
    void placed(){ship=true;choose(0);}
    void end(){done=true;}
    void range(U flags,U tag){
        if(!enabled||done)return;
        // Every accepted range in the eventual submission must agree.
        U next=(!(flags&256u)&&tag>=9&&tag<=12)?tag:~0u;
        if(extended&&!(flags&256u)){
            if(!tag)next=200; // unidentified call, not a new classified role
            if(tag>=101&&tag<=167)next=tag;
        }
        batch=batch&&batch!=next?~0u:next;
    }
    void geometry(const op::Draw& d,U request,bool valid){
        const U tag=batch;
        batch=0;
        const bool direct=extended&&((tag>=101&&tag<=167)||tag==200);
        if(!enabled||done||(!direct&&(tag<9||tag>12)))return;
        // A verified tactical point call may precede the grid. Other
        // unfamiliar geometry needs an existing tactical sample or ship.
        if(tag!=9&&!ship&&!(direct&&(selected||(tag==119&&d.mode==1))))return;
        choose(tag);
        const U limit=extended?4096:2048;
        if(!selected||vertices>limit)return;
        const bool line=tag==9||(direct&&d.mode==2);
        const bool simple=line||(direct&&d.mode==1);
        const U count=simple?d.count:d.length;
        U error=0;
        if(!valid||!d.count||d.count>216||!count||count>216||
           (tag==119&&d.mode!=1)||(simple?(d.length!=0||(line&&(d.mode!=2||d.count!=2))):
           (d.mode!=4||count%3)))error=1;
        else if(count>limit-vertices){error=2;vertices=limit+1;}
        else if(!load(d.vertices,points,d.count*32)||
                (!simple&&!load(d.indices,indices,count*2)))error=3;
        else for(U k=0;k<count;++k){
            U i=simple?k:indices[k];
            if(i>=d.count){error=4;break;}
            const auto& p=points[i];
            if(!finite(p.x)||!finite(p.y)||!finite(p.z)||
               (!simple&&(!finite(p.rhw)||!finite(p.u)||!finite(p.v)))){error=5;break;}
        }
        out.emit(Event{seq,WorldDraw,{request,tag,error?0u:count,error}});
        if(error)return;
        vertices+=count;
        for(U k=0;k<count;++k){
            U i=simple?k:indices[k];
            const auto& p=points[i];
            out.emit(Event{seq,WorldPoint,{i,p.x,p.y,p.z,p.colour,
                                          simple?0u:p.rhw,simple?0u:p.u,simple?0u:p.v}});
        }
    }
    void ink(const U* args){
        if(!enabled||done||!selected||!ship||letters>1024)return;
        const U w=args[6],h=args[7];
        U clip[4]{},error=0;
        if(++letters>1024)error=1;
        else if(!w||!h||w>128||h>128||w*h>sizeof(coverage))error=2;
        else if(!load(args[0],clip,16)||clip[2]>16384||clip[3]>16384||
                clip[0]>clip[2]||clip[1]>clip[3])error=3;
        else if(!load(args[8],coverage,w*h))error=4;
        if(error){
            out.emit(Event{seq,WorldLetter,{error}});
            return;
        }
        // Local font lookup only. This can identify a glyph. Do not expose
        // the key or the drawing operations through the MCP reader.
        std::uint64_t key=14695981039346656037ull;
        for(U i=0;i<w*h;++i)key=(key^coverage[i])*1099511628211ull;
        out.emit(Event{seq,WorldLetter,{0,args[1]&65535u,clip[0],clip[1],clip[2],clip[3],
                                      U(key),U(key>>32)}});
    }
};

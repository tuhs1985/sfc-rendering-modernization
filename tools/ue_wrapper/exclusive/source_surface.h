#pragma once
// Offline reference for 16-bit surface writers. Deliberately separate from
// translated R16 planes and from the artificial 15-step HAL fixture.
#include <cstdint>
#include <array>
#include <algorithm>
#include <cstddef>

namespace sfc_cpu {
using U=std::uint32_t;
using Word=std::uint16_t;
struct Rect {int x,y,r,b;};
inline bool valid(Rect box,int w,int h){
    return box.x>=0&&box.x<=box.r&&box.r<=w&&box.y>=0&&box.y<=box.b&&box.b<=h;
}
struct Image {
    Word* data;
    int width,height,pitch;
    bool six;
    bool valid()const{
        return data&&width>0&&height>0&&width<=16384&&height<=16384&&
               pitch>=2*width&&pitch<=131072&&!(pitch&1);
    }
    Word& at(int x,int y)const{return data[std::size_t(y)*(pitch/2)+x];}
};
inline U channel(U base,U ink,U a){
    return (base*(255-a)+127)/255+(ink*a+127)/255;
}
inline Word tint(Word base,Word ink,U a,bool six){
    if(!a)return base;
    if(a==255)return ink;
    auto part=[&](U s,U mask){
        return channel((base>>s)&mask,(ink>>s)&mask,a)<<s;
    };
    return Word(part(six?11:10,31)|part(5,six?63:31)|part(0,31));
}
inline bool glyph(Image dst,Rect clip,int left,int top,int w,int h,Word ink,
                  const unsigned char* alpha,std::size_t length){
    if(!dst.valid()||!valid(clip,dst.width,dst.height)||!alpha||w<1||w>16384||
       h<1||h>16384||std::size_t(w)*h!=length)return false;
    if(left<=-w||top<=-h||left>=clip.r||top>=clip.b)return true;
    for(int y=std::max(top,clip.y);y<std::min(top+h,clip.b);++y)
    for(int x=std::max(left,clip.x);x<std::min(left+w,clip.r);++x){
        const auto a=alpha[std::size_t(y-top)*w+x-left];
        if(a){auto& d=dst.at(x,y);d=tint(d,ink,a,dst.six);}
    }
    return true;
}
// Model one non-stretching operation. Separate surfaces have independent
// storage. Overlap on one surface is evaluated in snapshot order.
inline bool blit(Image dst,Image src,Rect roi,int left,int top,Rect clip,bool keyed,Word key){
    if(!dst.valid()||!src.valid()||dst.six!=src.six||!valid(clip,dst.width,dst.height)||
       !valid(roi,src.width,src.height))return false;
    bool same=dst.data==src.data;
    if(same&&(src.pitch!=dst.pitch||src.width!=dst.width||src.height!=dst.height))return false;
    const int w=roi.r-roi.x,h=roi.b-roi.y;
    if(left<=-w||top<=-h||left>=clip.r||top>=clip.b)return true;
    for(int k=0;k<h;k++){
        int row=same&&top>roi.y?h-1-k:k;
        int y=top+row;
        if(y<clip.y||y>=clip.b)continue;
        for(int p=0;p<w;p++){
            int col=same&&left>roi.x?w-1-p:p;
            int x=left+col;
            if(x<clip.x||x>=clip.r)continue;
            Word v=src.at(roi.x+col,roi.y+row);
            if(!keyed||v!=key)dst.at(x,y)=v;
        }
    }
    return true;
}

enum Writer:U{Glyph=1,Mask,Panel,Keyed,Fill,FrontCursor,BackCursor};
enum Phase:U{Birth,Acquire,Write,Release,Suspend,Copy,Resume,Retire,Loss};
struct Record {
    U target,revision,phase,writer,source,generation,depth,mapping,pitch;
    Rect clip;
    U detail;
};
static_assert(sizeof(Record)==56);
// Correlate a logical nesting count with an observed physical acquisition.
// Mapping is a monotone acquisition token, never a pointer. A reacquisition
// requires a new token even if the driver happens to reuse its address.
template<class Sink> class Surface {
    Sink& sink;
    U id=0,revision=0,mapping=0,depth=0,pitch=0;
    int width=0,height=0;
    bool bad=false,away=false;
    bool reject(){bad=true;return false;}
    bool emit(U phase,U who=0,U src=0,U generation=0,Rect clip={},U detail=0){
        return (!bad&&sink.put({id,revision,phase,who,src,generation,depth,mapping,
                               pitch,clip,detail}))||reject();
    }
    bool stride(U n)const{return n>=2*U(width)&&n<=131072&&!(n&1);}
    bool source(U who,U src,U generation)const{
        if(who<Glyph||who>BackCursor)return false;
        bool requiresSource=who==Panel||who==Keyed||who==BackCursor||who==FrontCursor;
        return requiresSource?(src&&generation):(!src&&!generation);
    }
public:
    explicit Surface(Sink& s):sink(s){}
    bool good()const{return !bad;}
    bool create(U key,U revisionId,int w,int h,bool six){
        // A Surface tracks one identity across loss and re-creation.
        if(bad||id||!key||revisionId<=revision||w<1||h<1||w>16384||h>16384)return reject();
        id=key;revision=revisionId;width=w;height=h;
        return emit(Birth,0,0,0,{0,0,w,h},six?565:555);
    }
    bool acquire(U count,U bytes,U token,bool physical,int result=0){
        if(bad||!id||away||result<0||!stride(bytes)||depth>=65535||count!=depth+1||
           (physical!=(depth==0))||(physical?token<=mapping:(mapping!=token||bytes!=pitch)))
            return reject();
        depth=count;mapping=token;pitch=bytes;
        return emit(Acquire,0,0,0,{},physical);
    }
    bool release(U count,bool physical,int result=0){
        if(bad||!id||away||!depth||result<0||count!=depth-1||physical!=(count==0))return reject();
        depth=count;
        return emit(Release,0,0,0,{},physical);
    }
    bool write(U gen,U token,U who,Rect clip,U src,U version){
        if(bad||!id||away||gen!=revision||!depth||mapping!=token||
           !source(who,src,version)||!valid(clip,width,height))return reject();
        return emit(Write,who,src,version,clip);
    }
    bool yield(int result){
        if(bad||!id||!depth||away||result<0)return reject();
        away=true;return emit(Suspend);
    }
    bool copy(U src,U version,U who,Rect clip,int result,U key){
        if(bad||!id||(!away&&depth)||result<0||!source(who,src,version)||
           (who!=Keyed&&who!=Panel&&who!=Fill)||key>65535||!valid(clip,width,height))return reject();
        return emit(Copy,who,src,version,clip,key);
    }
    bool resume(int result,U token,U bytes){
        if(bad||!id||!depth||!away||result<0||token<=mapping||!stride(bytes))return reject();
        away=false;mapping=token;pitch=bytes;
        return emit(Resume);
    }
    void lost(){emit(Loss);reject();}
    bool close(){
        if(bad||!id||depth||away||!emit(Retire))return reject();
        id=0;return true;
    }
};
} // namespace sfc_cpu

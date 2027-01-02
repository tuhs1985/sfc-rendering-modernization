// Isolated CPU surface semantics. No game data or graphics context.
#include "source_surface.h"
#include <cstdio>
#include <cstdlib>
using namespace sfc_cpu;
static U checks=0;
#define CHECK(test) do{++checks;if(!(test)){std::fprintf(stderr,"failed at %d\n",__LINE__);std::exit(1);}}while(false)
struct Sink{
    U records=0,limit=100;
    bool put(const Record&){return ++records<=limit;}
};
// Save-under on the back plane, flip, then restore and move on the front.
// Transparent pixels in a dirty rectangle still retain their own background.
static void cursor(bool six){
    struct History{
        U back=0,front=0;
        bool put(const Record& e){
            if(e.phase==Write){
                if(e.writer==FrontCursor)++front;
                else if(e.writer==BackCursor)++back;
                else return false;
                return e.target==7&&e.revision==4&&e.source&&e.generation;
            }
            return true;
        }
    } history;
    Surface<History> access{history};
    CHECK(access.create(7,4,8,6,six));
    std::array<Word,60> pixels{};
    for(unsigned i=0;i<pixels.size();++i)pixels[i]=Word(i+31);
    const auto clear=pixels;
    std::array<Word,12> sprite{0,1,0,1,1,1,1,0,0,0,1,0},under{};
    Image plane{pixels.data(),8,6,20,six},old{under.data(),4,3,8,six};
    Image arrow{sprite.data(),4,3,8,six};
    const Rect frame{0,0,8,6},stamp{0,0,4,3};
    U token=0;
    int lastX=0,lastY=0;
    const std::array<std::array<int,2>,5> path{{{2,1},{3,2},{-1,3},{6,5},{0,0}}};
    for(auto pos:path){
        CHECK(access.acquire(1,20,++token,true));
        if(token>1){
            CHECK(access.write(4,token,FrontCursor,frame,9,token-1));
            CHECK(blit(plane,old,stamp,lastX,lastY,frame,false,0));
            CHECK(pixels==clear);
        }
        lastX=pos[0];lastY=pos[1];
        under.fill(0xdeed);
        CHECK(blit(old,plane,frame,-lastX,-lastY,stamp,false,0));
        CHECK(access.write(4,token,token==1?BackCursor:FrontCursor,frame,8,1));
        CHECK(blit(plane,arrow,stamp,lastX,lastY,frame,true,0));
        CHECK(access.release(0,true));
        for(int i=0;i<60;++i){
            int x=i%10-lastX,y=i/10-lastY;
            bool show=i%10<8&&x>=0&&x<4&&y>=0&&y<3&&sprite[y*4+x];
            CHECK(pixels[i]==(show?1:clear[i]));
        }
    }
    CHECK(access.acquire(1,20,token+1,true));
    CHECK(access.write(4,token+1,FrontCursor,frame,9,token));
    CHECK(blit(plane,old,stamp,lastX,lastY,frame,false,0)&&pixels==clear);
    CHECK(access.release(0,true)&&access.close());
    CHECK(history.back==1&&history.front==9);
    CHECK(!access.create(7,4,8,6,six)); // stale surface generation
}
int main(){
    cursor(false);cursor(true);
    U equal=0,different=0;
    for(U mask:{31u,63u})for(U back=0;back<=mask;back++){
        for(U a=0;a<256;a++){
            CHECK(channel(back,back,a)==back);++equal;
            for(U ink=0;ink<=mask;ink++){
                U x=channel(back,ink,a);
                U ref=U(back*(255-a)/255.0+0.5)+U(ink*a/255.0+0.5);
                CHECK(x==ref&&x<=mask);
                different+=(x!=(back*(255-a)+ink*a+127)/255);
            }
        }
    }
    for(bool six:{false,true}){
        U shift=six?11:10;
        Word red=Word(31u<<shift);
        for(U a:{0u,255u,128u}){
            CHECK(tint(red,red,a,six)==red);
            CHECK(tint(0,red,a,six)==((a==0?0u:a==255?31u:16u)<<shift));
        }
        CHECK(tint(0x8000,0,0,six)==0x8000);
        CHECK(tint(0,0x8000,255,six)==0x8000);
        std::array<Word,45> storage{};storage.fill(0x1234);
        Image target{storage.data(),7,5,18,six};
        CHECK(target.valid());
        Rect clip{1,1,5,4};
        unsigned char ink[]{0,0,0,0,0,0,0,0,255,0,128,255,127,0,0,0,0,0,0,0,0};
        CHECK(glyph(target,clip,-1,0,7,3,red,ink,sizeof(ink)));
        CHECK(storage[10]==0x1234&&storage[11]==tint(0x1234,red,128,six));
        CHECK(storage[12]==red&&storage[13]==tint(0x1234,red,127,six));
        for(U i=0;i<storage.size();++i)if(i<11||i>13)CHECK(storage[i]==0x1234);
        auto copy=storage;
        CHECK(glyph(target,clip,-7,-3,7,3,red,ink,sizeof(ink))&&storage==copy);
        CHECK(!glyph(target,clip,1,1,7,3,red,ink,20)&&storage==copy);
        CHECK(!glyph(target,clip,1,1,7,3,red,nullptr,21)&&storage==copy);
        for(U i=0;i<7;i++)storage[i]=Word(i);
        CHECK(blit(target,target,{0,0,6,1},1,0,{0,0,7,5},true,3));
        CHECK(storage[4]==4&&storage[6]==5&&storage[1]==0&&storage[3]==2);
        std::array<Word,60> cached{};cached.fill(99);
        Image panel{cached.data(),8,5,24,six};
        CHECK(blit(panel,target,{0,0,7,4},0,1,{1,1,6,3},false,0));
        for(U i=0;i<60;i++){
            auto x=i%12,y=i/12;
            CHECK(cached[i]==(x>=1&&x<6&&y>=1&&y<3?storage[(y-1)*9+x]:99));
        }
        panel.pitch=15; CHECK(!panel.valid());
    }
    Sink out;
    Surface<Sink> s{out};
    CHECK(s.create(10,1,64,48,true));
    CHECK(s.acquire(1,128,1,true));
    CHECK(s.acquire(2,128,1,false));
    CHECK(s.write(1,1,Glyph,{0,0,20,20},0,0));
    CHECK(s.yield(0)&&s.copy(20,3,Keyed,{2,2,4,4},0,0)&&s.resume(0,2,160));
    CHECK(s.write(1,2,Panel,{0,0,0,0},20,3));
    CHECK(s.release(1,false)&&s.release(0,true));
    CHECK(s.close()&&out.records>5);
    for(U failure=0;failure<15;failure++){
        Sink log;
        Surface<Sink> u{log};
        CHECK(u.create(5,7,10,10,false));
        CHECK(u.acquire(1,20,21,true));
        switch(failure){
        case 0: u.acquire(2,20,21,false);break; // empty sprite leaked a lock
        case 1: u.release(0,false);break;
        case 2: u.release(0,true,-1);break;
        case 3: u.yield(0);u.resume(0,22,24);u.write(7,21,Glyph,{0,0,2,2},0,0);break;
        case 4: u.write(6,21,Panel,{1,1,2,2},4,1);break;
        case 5: u.yield(0);u.copy(1,0,Keyed,{1,1,2,2},0,0);break;
        case 6: u.write(7,21,Panel,{-2,1,3,4},4,1);break;
        case 7: u.release(0,true);u.release(0,true);break;
        case 8: u.acquire(2,22,21,false);break;
        case 9: u.lost();break;
        case 10: u.yield(0);u.resume(0,21,20);break;
        case 11: u.yield(0);u.resume(-1,22,20);break;
        case 12: log.limit=log.records;u.write(7,21,Panel,{0,0,1,1},1,1);break;
        case 13: u.write(7,21,99,{1,1,2,2},4,1);break;
        case 14: u.yield(0);u.copy(1,1,Keyed,{0,0,1,1},-1,0);break;
        }
        if(failure)CHECK(!u.good());
        CHECK(!u.close());
    }
    std::printf("Surface checks %u equal %u distinct from single rounding %u failures 15\n",checks,equal,different);
}

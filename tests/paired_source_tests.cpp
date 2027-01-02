// Offline exercise of split, merged, clipped and rejected native batches.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <array>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include "paired_source_intervals.h"
using namespace gate_lab;
static unsigned checks=0;
static void require(bool ready){
    if(!ready){std::fprintf(stderr,"failed interval check %u\n",checks+1);std::exit(1);}
    ++checks;
}
int main(){
    const auto key=fixture(545,2,2);
    using Index=unsigned short;
    unsigned cases=0;
    // Oracle records a unique index pattern per triangle. The tracker
    // receives only wrapper boundaries, pending counts and actual results.
    for(unsigned prefix=0;prefix<=72;++prefix)
    for(unsigned length:{1u,23u,71u,72u,73u,193u})
    for(unsigned between:{0u,1u,71u,72u}){
        Intervals sample(key);
        std::vector<Index> plain,want,got;
        unsigned pending=0,calls=0;
        auto flush=[&](){
            if(!pending)return;
            require(sample.accept(++calls,pending*3,true));
            pending=0;
        };
        auto push=[&](unsigned n,bool retain){
            for(unsigned k=0;k<n;++k){
                if(pending==72)flush(); // older batch inside a later append
                for(unsigned m=0;m<3;++m){
                    const auto id=Index(215-(pending*3+m));
                    plain.push_back(id);
                    if(retain)want.push_back(id);
                }
                ++pending;
            }
        };
        push(prefix,true);
        require(sample.enter(key,0,pending));push(length,false);
        require(sample.leave(key,0,pending));push(between,true);
        require(sample.enter(key,1,pending));push(length+1,false);
        require(sample.leave(key,1,pending));push(5,true);flush();
        require(sample.seal(key,0,calls));
        unsigned first=0;
        while(first<plain.size()){
            const auto n=(std::min)(216u,unsigned(plain.size()-first));
            auto* p=plain.data()+first;
            const auto kept=sample.retain(first,p,n);
            require(kept<=n&&kept%3==0);
            got.insert(got.end(),p,p+kept);
            first+=n;
        }
        require(got==want&&sample.done());
        ++cases;
    }
    for(unsigned i=0;i<10;++i){
        auto wrong=key;
        DWORD* fields[]={&wrong.owner,&wrong.revision,&wrong.frame,&wrong.generation,&wrong.session[2],
                         &wrong.manager,&wrong.source,&wrong.thread,&wrong.model,&wrong.secondary};
        *fields[i]^=1;
        Intervals sample(key);
        require(sample.enter(key,0,0)&&!sample.leave(wrong,0,1));
        require(!sample.seal(key,0,0));
    }
    for(unsigned i=0;i<17;++i){
        Intervals test(key);
        if(i==0)require(!test.enter(key,1,0));
        if(i==1)require(!test.enter(key,0,73));
        if(i==2)require(!test.leave(key,0,0));
        if(i==3)require(!test.accept(1,3,false));
        if(i==4)require(!test.accept(1,4,true));
        if(i==5)require(!test.accept(1,219,true));
        if(i==6)require(!test.accept(2,3,true));
        if(i==7)require(test.enter(key,0,4)&&!test.accept(1,9,true));
        if(i==8)require(test.enter(key,0,1)&&!test.leave(key,0,0));
        if(i==9)require(test.enter(key,0,0)&&!test.enter(key,0,0));
        if(i==10)require(test.enter(key,0,0)&&!test.leave(key,0,0));
        if(i==11)require(test.enter(key,0,0)&&test.leave(key,0,1)&&!test.seal(key,0,0));
        if(i>=12){
            require(test.enter(key,0,0)&&test.leave(key,0,2)&&test.enter(key,1,2)&&test.leave(key,1,3));
            require(test.accept(1,12,true));
            if(i==12)require(!test.seal(key,1,1));
            if(i==13)require(!test.seal(key,0,2));
            if(i>=14){
                require(test.seal(key,0,1));
                if(i==14)require(!test.accept(2,3,true));
                Index block[12]{};
                if(i==15)require(test.retain(3,block,12)>12);
                if(i==16)require(test.retain(0,block,9)>9);
            }
        }
        require(!test.done());
    }
    std::printf("Source ranges verified %u cases and %u assertions\n",cases,checks);
}

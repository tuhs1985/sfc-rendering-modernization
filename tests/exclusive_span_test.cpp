// Pure, offline delivery tests. No process or driver access.
#include "exclusive_span.h"
#include <cstdio>
#include <utility>
#include <initializer_list>
using namespace trial;
int main(){
    List a{12,2,{{9,0,6,World},{9,6,6,Interface}}};
    List b{6,1,{{9,0,6,World},{}}};
    List s[]={a,b};
    auto valid=[&](){return eligible(s,2,9);};
    if(!valid())return 1;
    for(unsigned sel=0;sel<2;++sel){
        unsigned put=0,skip=0;
        for(auto& l:s)if(!submit(l,sel!=0,[&](unsigned start,unsigned n) {
            if(sel && start!=6)return false;
            put+=n;return true;
        },skip))return 2;
        if(put!=(sel?6u:18u)||put+skip!=18)return 3;
    }
    s[1].spans[0].epoch=8;
    if(valid())return 4;
    s[1]=b;
    for(auto bad: {Span{9,0,6,Interface},Span{9,9,3,Interface},Span{9,6,3,Interface},
                  Span{9,6,6,Unknown},Span{9,6,6,NeedsWorld},Span{8,6,6,Interface},
                  Span{9,6,~0u,World}}){
        s[0].spans[1]=bad;
        if(valid())return 5;
    }
    s[0]=a;
    std::swap(s[0].spans[0].role,s[0].spans[1].role);
    unsigned skip=0;
    if(!valid() || !submit(s[0],true,[](unsigned st,unsigned n){return !st&&n==6;},skip) || skip!=6)return 6;
    s[0].count=3;
    if(valid())return 7;
    if(eligible(nullptr,0,0))return 8;
    if(submit(a,true,[](unsigned,unsigned){return false;},skip))return 9;
    std::puts("PASS complete typed spans, inverted order, partial, stale and hidden outputs");
}

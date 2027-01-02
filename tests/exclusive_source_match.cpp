// Simulation of source calls and translated copies in both orders.
#include "source_match.h"
#include <array>
#include <cstdlib>
#include <cstdio>
using namespace sfc_match;
static unsigned checks=0;
#define VERIFY(x) do{++checks;if(!(x)){std::printf("join failed %d\n",__LINE__);return 1;}}while(false)
static Ledger join;
int main(){
    const unsigned short ix[]{0,1,2,0,2,3},tri[]{0,1,2};
    Corner v[4]{};
    for(U i=0;i<4;++i)v[i].word[0]=i;
    auto point=[&](U k){v[0].word[4]=k;};
    auto echo=[&](const unsigned short* idx,U count){
        const U draw=join.beginRange(count);
        if(!draw)return false;
        for(U i=0;i<count;++i)if(!join.corner(v[idx[i]]))return false;
        return true;
    };
    VERIFY(join.begin(1));
    VERIFY(join.accept(1,1,v,4,ix,6));
    VERIFY(echo(tri,3)); // a real submission can translate before its result
    VERIFY(join.returned(1,true));
    VERIFY(join.beginRange(6)==2);
    for(U k=3;k<6;++k)VERIFY(join.corner(v[ix[k]]));
    // No source yet for the tail of that merged draw is not valid.
    VERIFY(!join.corner(v[0])&&!join.end());
    for(U s=2;s<500;++s){
        VERIFY(join.begin(s));
        point(0);
        VERIFY(join.accept(1,1,v,4,ix,6)&&join.returned(1,true));
        point(1);
        VERIFY(join.accept(2,2,v,3,tri,3)&&join.returned(2,true));
        point(0);
        VERIFY(echo(tri,3));
        VERIFY(join.beginRange(6)==2);
        for(U k=3;k<6;++k)VERIFY(join.corner(v[ix[k]]));
        point(1);
        for(U k=0;k<3;++k)VERIFY(join.corner(v[tri[k]]));
        VERIFY(join.end());
        VERIFY(join.result.calls==2&&join.result.draws==2&&join.result.spans==3);
    }
    U serial=500;
    for(U bad=0;bad<14;++bad){
        VERIFY(join.begin(++serial));
        point(0);
        VERIFY(join.accept(1,1,v,4,ix,6));
        if(bad!=0)VERIFY(join.returned(1,bad!=1)==(bad!=1));
        switch(bad){
        case 0: echo(ix,6);break;
        case 1: break;
        case 2: point(12);echo(ix,6);break;
        case 3: join.accept(2,1,v,3,tri,3);break;
        case 4: echo(ix,6);join.accept(2,2,v,4,ix,6);break;
        case 5: echo(ix,6);join.beginRange(1);break;
        case 6: echo(ix,6);join.corner(v[0]);break;
        case 7: echo(tri,3);break;
        case 8: join.beginRange(6);join.corner(v[1]);break;
        case 9: echo(ix,6);join.returned(1,true);break;
        case 10: echo(ix,6);join.accept(2,0,v,4,ix,6);break;
        case 11: echo(ix,6);join.accept(3,2,v,4,ix,6);break;
        case 12: echo(ix,6);join.accept(2,2,v,4,ix,5);break;
        case 13: echo(ix,6);join.beginRange(3);join.beginRange(3);break;
        }
        VERIFY(!join.end());
    }
    VERIFY(join.begin(++serial));
    for(U i=1;i<=MaxTriangles;++i){
        point(i);
        VERIFY(join.accept(i,i,v,3,tri,3)&&join.returned(i,true));
        VERIFY(echo(tri,3));
    }
    point(MaxTriangles+1);
    VERIFY(!join.accept(MaxTriangles+1,MaxTriangles+1,v,3,tri,3)&&!join.end());
    VERIFY(join.begin(++serial));
    VERIFY(join.accept(1,1,v,4,ix,6)&&join.returned(1,true)&&echo(ix,6)&&join.end());
    VERIFY(!join.begin(serial));
    std::printf("Join checks %u capacity %u triangles, %zu bytes\n",checks,MaxTriangles,sizeof(join));
}

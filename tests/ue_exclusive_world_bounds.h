// Private replay candidate. Project the bounds of the exact uploaded
// vertices with the same float matrix used by the visibility draw.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstring>
#include <d3d11.h>

namespace world_lab {
struct Bounds {
    float lo[3]{},hi[3]{};
    bool valid=false;

    void include(const BYTE* vertices,UINT count){
        valid=vertices&&count;
        if(!valid)return;
        for(UINT i=0;i<count;++i){
            float v[3];
            std::memcpy(v,vertices+12*i,sizeof(v));
            for(UINT k=0;k<3;++k){
                if(!std::isfinite(v[k])){valid=false;return;}
                if(!i||v[k]<lo[k])lo[k]=v[k];
                if(!i||v[k]>hi[k])hi[k]=v[k];
            }
        }
    }

    D3D11_RECT project(const float* clip,D3D11_RECT full)const{
        if(!valid||!clip)return full;
        double x0=1,x1=-1,y0=1,y1=-1;
        for(UINT i=0;i<8;++i){
            double a=(i&1)?hi[0]:lo[0], b=(i&2)?hi[1]:lo[1], c=(i&4)?hi[2]:lo[2];
            auto dot=[&](UINT j){
                const auto* row=clip+4*j;
                return a*row[0]+b*row[1]+c*row[2]+row[3];
            };
            double w=dot(3),z=dot(2);
            if(!(w>0)||!std::isfinite(w)||!(z>0)||!std::isfinite(z))return full;
            double x=dot(0)/w,y=-dot(1)/w;
            if(!std::isfinite(x)||!std::isfinite(y))return full;
            x0=std::min(x0,x);x1=std::max(x1,x);
            y0=std::min(y0,y);y1=std::max(y1,y);
        }
        // Keep uncertain or offscreen input at the original extent. For
        // visible bounds retain four extra output pixels on each edge.
        if(x1<=-1||x0>=1||y1<=-1||y0>=1)return full;
        auto edge=[](double n,LONG s,LONG e,bool end){
            double p=s+.5*(1+std::clamp(n,-1.,1.))*(e-s);
            return std::clamp(LONG(end?std::ceil(p)+4:std::floor(p)-4),s,e);
        };
        return {edge(x0,full.left,full.right,false),edge(y0,full.top,full.bottom,false),
                edge(x1,full.left,full.right,true),edge(y1,full.top,full.bottom,true)};
    }
};
}

// Inspector-only deterministic eight-sample coverage. No graphics API or colour key.
#pragma once
#include <algorithm>
#if __has_include("ship_crease_cpu.h")
#include "ship_crease_cpu.h"
#else
#include "../remix_runtime/ship_crease_cpu.h"
#endif
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <vector>
namespace InspectorAA {
struct Vertex { double x,y,z,w; }; // homogeneous source clip coordinates
inline bool Resolve(unsigned width,unsigned height,const std::vector<Vertex>& vertices,
    const std::vector<unsigned>& indices,const std::vector<float>& depth,
    const std::vector<uint32_t>& colour,double pitch,std::vector<uint32_t>& output,
    const std::vector<uint32_t>* raw=nullptr,float farZ=1.f) {
    const size_t count=size_t(width)*height;
    if(!width||!height||width>1920||height>1080||colour.size()!=count||depth.size()!=count||
       indices.empty()||indices.size()%3||!(pitch>0&&std::isfinite(pitch)))return false;
    if(std::none_of(depth.begin(),depth.end(),[](float d){return d>=0&&d<1;}))return false;
    for(auto i:indices)if(i>=vertices.size())return false;
    for(const auto& v:vertices)if(!std::isfinite(v.x)||!std::isfinite(v.y)||!std::isfinite(v.z)||
       !std::isfinite(v.w)||v.w<=0||v.z<0||v.z>v.w)return false; // near clip uses original resolve
    constexpr int offsets[8][2]={{1,-3},{-1,3},{5,1},{-3,-5},{-5,5},{-7,-1},{3,7},{7,-7}};
    std::vector<float> samples(count*8,1.f);
    auto edge=[](const Vertex& a,const Vertex& b,double x,double y){return (b.x-a.x)*(y-a.y)-(b.y-a.y)*(x-a.x);};
    for(size_t t=0;t<indices.size();t+=3){
        Vertex v[3];for(int k=0;k<3;k++){const auto& p=vertices[indices[t+k]];v[k]={(1+p.x/p.w)*width*.5,(1-p.y/p.w)*height*.5,p.z/p.w,1};}
        for(auto& p:v){
            if(!std::isfinite(p.x)||!std::isfinite(p.y)||std::abs(p.x)>1.e7||std::abs(p.y)>1.e7)return false;
            p.x=std::round(p.x*256)/256.;p.y=std::round(p.y*256)/256.; // D3D subpixel grid
        }
        double area=edge(v[0],v[1],v[2].x,v[2].y);if(std::abs(area)<1e-12)continue;
        int left=std::max(0,int(std::floor(std::min({v[0].x,v[1].x,v[2].x}))));
        int right=std::min(int(width)-1,int(std::ceil(std::max({v[0].x,v[1].x,v[2].x}))));
        int top=std::max(0,int(std::floor(std::min({v[0].y,v[1].y,v[2].y}))));
        int bottom=std::min(int(height)-1,int(std::ceil(std::max({v[0].y,v[1].y,v[2].y}))));
        for(int y=top;y<=bottom;y++)for(int x=left;x<=right;x++)for(int s=0;s<8;s++){
            double px=x+.5+offsets[s][0]/16.,py=y+.5+offsets[s][1]/16.;
            double a=edge(v[1],v[2],px,py)/area,b=edge(v[2],v[0],px,py)/area,c=1-a-b;
            if(a<0||b<0||c<0)continue;
            auto& z=samples[(size_t(y)*width+x)*8+s];z=std::min(z,float(a*v[0].z+b*v[1].z+c*v[2].z));
        }
    }
    output=colour;
    for(unsigned y=0;y<height;y++)for(unsigned x=0;x<width;x++){
        unsigned sum[3]={};
        const size_t index=size_t(y)*width+x;
        uint32_t direct=colour[index];
        if(raw&&raw->size()==count&&x>=3&&y>=3&&x+3<width&&y+3<height){
            auto bounds=std::minmax_element(samples.data()+8*index,samples.data()+8*index+8);
            direct=ship_crease::blend(int(x),int(y),float(pitch),farZ,1.f,*bounds.first,*bounds.second,direct,
                [&](int i,int j){return depth[size_t(j)*width+i];},
                [&](int i,int j){return (*raw)[size_t(j)*width+i];});
        }
        for(int s=0;s<8;s++){
            float z=samples[(size_t(y)*width+x)*8+s];if(z>=1)continue; // known black clear, never inferred from RGB
            double best=1e30;size_t donor=0;
            const size_t centre=size_t(y)*width+x;float centreDepth=depth[centre];
            if(centreDepth>=0&&centreDepth<1&&std::abs(centreDepth-z)*pitch<=4*(farZ-centreDepth)){
                for(int channel=0;channel<3;channel++)sum[channel]+=(direct>>(channel*8))&255;
                continue;
            }
            for(int dy=-4;dy<=4;dy++)for(int dx=-4;dx<=4;dx++){
                int xx=int(x)+dx,yy=int(y)+dy;if(xx<0||yy<0||xx>=int(width)||yy>=int(height))continue;
                size_t q=size_t(yy)*width+xx;float d=depth[q];
                if(!(d>=0&&d<1)||std::abs(d-z)*pitch>4*(1-d))continue;
                double ex=dx-offsets[s][0]/16.,ey=dy-offsets[s][1]/16.,distance=ex*ex+ey*ey;
                if(distance<best){best=distance;donor=q;}
            }
            if(best==1e30){
                if(centreDepth>=0&&centreDepth<1)donor=centre;else continue;
            }
            for(int channel=0;channel<3;channel++)sum[channel]+=(colour[donor]>>(channel*8))&255;
        }
        output[size_t(y)*width+x]=0xff000000u|((sum[0]+4)/8)|(((sum[1]+4)/8)<<8)|(((sum[2]+4)/8)<<16);
    }
    return true;
}
}

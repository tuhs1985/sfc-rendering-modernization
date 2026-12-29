#pragma once

namespace ship_triangle {
// The current, original D3D projection already produces native normalized
// depth. The private MSAA attachments store visibility, never scene colour.
inline constexpr char visibilityShader[]=R"(
cbuffer Instance:register(b0){row_major float4x4 clipFromLocal;uint slot;};
float4 Project(float3 position:POSITION):SV_Position{return mul(clipFromLocal,float4(position,1));}
uint Visible():SV_Target{return slot;}
)";

inline constexpr char resolveShader[]=R"(
Texture2D<float4> colour:register(t0);
Texture2D<float> depth:register(t1);
Texture2D<float> id:register(t2);
Texture2DMS<uint,8> slots:register(t3);
Texture2DMS<float,8> triangleDepth:register(t4);
cbuffer Params:register(b0){uint owner;uint width;uint height;uint scale;float4 viewportMap;};
cbuffer Owners:register(b1){uint4 names[64];float pitch;float farDepth;uint2 reserved;};

// The isolated preview has one owner and receives UE linear centimetres.
// Everything from subpixel placement through neighbour selection is shared.
float sourceDepth(int2 q){
    float d=depth.Load(int3(q,0));
#ifdef SFC_INSPECTOR
    return d>0 ? farDepth+asfloat(reserved.x)/d : 1;
#else
    return d;
#endif
}
uint sourceOwner(int2 q){
#ifdef SFC_INSPECTOR
    return owner;
#else
    return asuint(id.Load(int3(q,0)));
#endif
}
bool compatible(int2 q, uint match, float z){
    if(sourceOwner(q)!=match)return false;
    float d=sourceDepth(q);
    return d>=0 && d<1 && abs(d-z)*pitch<=4*(farDepth-d);
}

Texture2D<float4> rawImage:register(t5);
bool neighbour(int2 p,int2 delta,uint m,float a){
    int2 at=p+delta;
    if(any(at<0)||any(at>=int2(width,height))||sourceOwner(at)!=m)return false;
    float v=sourceDepth(at);
    return v>=0 && v<1 && abs(v-a)*pitch<=4*(farDepth-max(v,a));
}
float3 crease(int2 q,uint2 target,uint expected,float3 result){
    // A 3-tap margin keeps the complete fit within the active viewport.
    int2 begin=int2(viewportMap.xy)*int(scale)/100;
    int2 endPos=min(int2(width,height),begin+(int2(viewportMap.zw)*int(scale)+99)/100);
    if(any(q<begin+3)||any(q>=endPos-3))return result;
    uint w,h;rawImage.GetDimensions(w,h);
    if(w!=width||h!=height)return result;
    float d=sourceDepth(q);
    if(!(d>=0 && d<1) || sourceOwner(q)!=owner)return result;
    float2 second=float2((sourceDepth(q+int2(1,0))-d)+(sourceDepth(q-int2(1,0))-d),
                         (sourceDepth(q+int2(0,1))-d)+(sourceDepth(q-int2(0,1))-d));
    float bend=max(abs(second.x),abs(second.y))*pitch/(farDepth-d);
    if(bend<=.32)return result;
    if(!neighbour(q,int2(1,0),owner,d)||!neighbour(q,int2(-1,0),owner,d)||
       !neighbour(q,int2(0,1),owner,d)||!neighbour(q,int2(0,-1),owner,d))return result;
    float lo=1,hi=0;
    [unroll] for(int i=0;i<8;i++){
        float v=triangleDepth.Load(target,i);
#ifndef SFC_INSPECTOR
        if(slots.Load(target,i)!=expected)return result;
#endif
        if(!(v>=0 && v<1))return result;
        lo=min(lo,v);hi=max(hi,v);
    }
    if((hi-lo)*pitch*100>4*scale*(farDepth-hi))return result;
    float4 current=rawImage.Load(int3(q,0));

    [branch] if (bend > .32) {
        int2 axis = abs(second.x) > abs(second.y) ? int2(1,0) : int2(0,1);
        uint srcId = sourceOwner(q);
        float units = pitch / (farDepth-d);
        // Only the closer tap needs recolouring. Test either direction
        // and reject ambiguous fits at narrow ridges.
        int fits = 0;
        float3 fitted = current.rgb;
        [unroll] for (int signIndex = -1; signIndex <= 1; signIndex += 2) {
            int2 stepAt = axis * signIndex;
            float a = sourceDepth(q-stepAt);
            float b = sourceDepth(q+stepAt);
            float c = sourceDepth(q+2*stepAt);
            if (!neighbour(q-stepAt,-stepAt,srcId,a) ||
                !neighbour(q+stepAt,stepAt,srcId,b) ||
                !neighbour(q+2*stepAt,stepAt,srcId,c)) continue;
            float left = (a-sourceDepth(q-2*stepAt))*units;
            float right = (sourceDepth(q+3*stepAt)-c)*units;
            float nearLeft = (a-d)*units + left;
            float nearRight = (c-d)*units - right;
            if (abs(left-right)<.75 || abs(nearLeft)>.08 ||
                abs(nearRight-(b-d)*units)>.08) continue;
            // Fit in unscaled depth differences to avoid cancellation at a tap.
            precise float dl=a-sourceDepth(q-2*stepAt);
            precise float dr=sourceDepth(q+3*stepAt)-c;
            precise float crossing=((c-a)-2*dr-dl)/(dl-dr);
            if (crossing < 0 || crossing > 1) continue;
            ++fits;
            // Quantize the weight once, then round in byte space consistently
            // across D3D UNORM targets and the independent CPU resolver.
            uint wgt=uint(round(max(0,.5-crossing)*4096));
            uint3 first=uint3(round(current.rgb*255));
            uint3 last=uint3(round(rawImage.Load(int3(q+stepAt,0)).rgb*255));
            fitted=float3((first*(4096-wgt)+last*wgt+2048)>>12)/255;
        }
        [branch] if (fits==1) {
            // Require support across the crease too. A single fine strut
            // or an oblique silhouette can pass the axial test in isolation.
            int2 across=axis.yx;
            bool safe=true;
            [unroll] for(int side=-1;side<=1;side+=2) {
                int2 sidePos=q+across*side;
                float center=sourceDepth(sidePos);
                safe=safe && neighbour(sidePos,side*across,srcId,center) &&
                    neighbour(sidePos,axis,srcId,center) && neighbour(sidePos,-axis,srcId,center);
            }
            if (safe) result=fitted;
        }
    }
    return result;
}
struct Output{float4 color:SV_Target;float z:SV_Depth;};
Output Resolve(float4 p:SV_Position,uint s:SV_SampleIndex){
    uint2 target=uint2(p.xy);
#ifdef SFC_INSPECTOR
    uint slot=1;
#else
    uint slot=slots.Load(target,s);
#endif
    if(!slot)discard;
    uint match=names[(slot-1)/4][(slot-1)%4];
    uint2 origin=uint2(viewportMap.xy), size=uint2(viewportMap.zw);
    uint2 base=origin*scale/100, extent=(size*scale+99)/100;
    uint2 sample16=(target-origin)*16+uint2(8+16*GetRenderTargetSamplePosition(s));
    uint2 numerator=sample16*extent, divisor=16*size;
    int2 q=int2(base+numerator/divisor);
    if(any(q<0)||q.x>=int(width)||q.y>=int(height))discard;
    uint original=sourceOwner(q);
    if(owner!=match && owner!=original)discard;
    float z=triangleDepth.Load(target,s);
    if(!(z>=0 && z<1))discard;
    int2 pick=q;
    const bool direct=compatible(q,match,z);
    if(!direct){
        // Distances are relative to the source texel. Dividing an absolute
        // coordinate first can round opposite sides of a tie differently.
        // At 2x both axes have an exact eighth-texel phase, even
        // on cropped viewports with non-power-of-two dimensions.
        float2 shift=scale==200 ? float2(sample16%8)*.125-.5 :
            float2(numerator%divisor)/float2(divisor)-.5;
        float best=100;
        [loop]for(int y=-4;y<=4;++y)[loop]for(int x=-4;x<=4;++x){
            int2 candidate=q+int2(x,y);
            if(any(candidate<int2(base))||any(candidate>=int2(base+extent))||
               candidate.x>=int(width)||candidate.y>=int(height))continue;
            float2 delta=float2(x,y)-shift;float d=dot(delta,delta);
            if(d<best && compatible(candidate,match,z)){pick=candidate;best=d;}
        }
        if(best==100){
            // Revert as a unit, including original owner and original depth.
            // A clear centre leaves the existing game sample untouched.
            match=original;z=sourceDepth(q);
            if(!(z>=0 && z<1))discard;
        }
    }
    if(owner!=match)discard;
    Output o;o.color=float4(colour.Load(int3(pick,0)).rgb,1);o.z=z;
    // The extra view is bound only for a successfully filtered Adaptive frame.
    if(direct)o.color.rgb=crease(q,target,slot,o.color.rgb);
    return o;
}
)";
}

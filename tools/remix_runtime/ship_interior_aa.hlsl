cbuffer Params:register(b0){float4 sizeInfo;float pitch;float farDepth;float numerator;float pad;};
#define SMAA_RT_METRICS sizeInfo
#define SMAA_HLSL_4

float4 main(uint i:SV_VertexID):SV_Position{
    float2 corners[3]={float2(-1,-1),float2(-1,3),float2(3,-1)};
    return float4(corners[i],0,1);
}

#include "SMAA.fxh"

Texture2D image:register(t0);
Texture2D<float> z:register(t1);
Texture2D<float> owner:register(t2);
Texture2D edgeMap:register(t3);
Texture2D areaMap:register(t4);
Texture2D searchMap:register(t5);
Texture2D weightMap:register(t6);

// Shared between the offline replay and the precompiled ship and inspector pass.
// Device depth and integer owner bits come from the player. The inspector has
// one isolated ship and UE linear depth in centimetres (negative numerator).
float deviceDepth(int2 p){
    float raw=z.Load(int3(p,0));
    if(numerator<0)return isfinite(raw)&&raw>0?farDepth+numerator/raw:1;
    return raw;
}
uint shipAt(int2 p){
    return numerator<0?1u:asuint(owner.Load(int3(p,0)));
}

bool compatible(int2 p,int2 offset,uint src,float d){
    int2 q=p+offset;
    if(any(q<0)||any(q>=int2(sizeInfo.zw)))return false;
    float v=deviceDepth(q);
    if(shipAt(q)!=src || !(v>=0 && v<1))return false;
#ifdef FIRST_LAB
    if(pitch==0)return abs(v-d)<.001;
#endif
    return abs(v-d)*pitch<=4*(farDepth-max(v,d));
}
bool interior(int2 p){
    uint src=shipAt(p);
    float d=deviceDepth(p);
    return src!=0 && d>=0 && d<1 &&
        compatible(p,int2(1,0),src,d) && compatible(p,int2(-1,0),src,d) &&
        compatible(p,int2(0,1),src,d) && compatible(p,int2(0,-1),src,d);
}
float2 Edge(float4 p:SV_Position):SV_Target{
    if(!interior(int2(p.xy)))discard;
    float2 uv=p.xy*sizeInfo.xy;
    float4 offsets[3];SMAAEdgeDetectionVS(uv,offsets);
    return Detect(uv,offsets,image);
}
float4 Weight(float4 p:SV_Position):SV_Target{
    float2 uv=p.xy*sizeInfo.xy,loc;
    if(!any(edgeMap.Load(int3(p.xy,0)).rg))return 0;
    float4 offsets[3];SMAABlendingWeightCalculationVS(uv,loc,offsets);
    return SMAABlendingWeightCalculationPS(uv,loc,offsets,edgeMap,areaMap,searchMap,float4(0,0,0,0));
}
float4 Blend(float4 p:SV_Position):SV_Target{
    int2 q=int2(p.xy);
    float4 current=image.Load(int3(q,0));
    if(!interior(q))return current;
    float2 uv=p.xy*sizeInfo.xy;
    float4 offset;SMAANeighborhoodBlendingVS(uv,offset);
    // Unchanged single-axis SMAA neighbourhood, evaluated only on a safe footprint.
    float3 result=SMAANeighborhoodBlendingPS(uv,offset,image,weightMap).rgb;
#ifdef HALF_STRENGTH
    result=lerp(current.rgb,result,.5);
#elif defined(SHAPE_WEIGHT)
    // Device depth is affine on a projected triangle. Its second difference
    // distinguishes changes in surface slope from a painted line on a flat
    // panel. Only scale the standard SMAA correction, never alter coverage.
    float d=deviceDepth(q);
    float2 second=float2((deviceDepth(q+int2(1,0))-d)+(deviceDepth(q-int2(1,0))-d),
                         (deviceDepth(q+int2(0,1))-d)+(deviceDepth(q-int2(0,1))-d));
    float bend=max(abs(second.x),abs(second.y))*pitch/(farDepth-d);
    float amount=smoothstep(.05,.8,bend);
#if SHAPE_WEIGHT == 1
    amount=lerp(.15,.8,amount);
#endif
    result=lerp(current.rgb,result,amount);
#endif
    return float4(result,current.a);
}

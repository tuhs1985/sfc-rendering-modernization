#pragma once
#include "ue_coverage_mesh_wire.h"
namespace coverage_lab {
static const char* hlsl=R"(
cbuffer Pose:register(b0){float4 placement;float bias;uint owner;uint width;uint height;float4 translation;};
Texture2D<float4> colour:register(t0);
Texture2D<float> depth:register(t1);
Texture2D<float> id:register(t2);
float4 Hull(float4 p:POSITION):SV_Position{
    return float4(p.xy*placement.xy+placement.zw*p.w,p.z+bias*p.w,p.w)+translation;
}
struct Pixel{float4 c:SV_Target0;uint tag:SV_Target1;};
cbuffer GuardParams:register(b1){
    float2 focal;float farDepth;float separation;float4 ownerBias[2];
};
uint GuardVisibility():SV_Target1{return owner;}
uint GuardOwner():SV_Target{return owner;}
bool donor(int2 q,float sampleDepth,uint match,float syntheticBias){
    uint inputWidth,inputHeight;
    colour.GetDimensions(inputWidth,inputHeight);
    if(any(q<0)||q.x>=int(inputWidth)||q.y>=int(inputHeight))return false;
    float d=depth.Load(int3(q,0));
    if(asuint(id.Load(int3(q,0)))!=match||!(d>=0&&d<1))return false;
    if(sampleDepth<0)return true;
    float pitch=min(inputWidth*focal.x,inputHeight*focal.y)*.5;
    return abs(d-sampleDepth)*pitch <= separation*(farDepth+syntheticBias-d);
}
Pixel SelectColour(float4 p,uint sampleIndex,float sampleDepth,uint match,float syntheticBias){
    uint inputWidth,inputHeight;
    colour.GetDimensions(inputWidth,inputHeight);
    uint2 elements=uint2(inputWidth,inputHeight);
    uint2 native=uint2(width,height);
    uint2 sample16=uint2(p.xy)*16+uint2(8+16*GetRenderTargetSamplePosition(sampleIndex));
    int2 q=int2(sample16*elements/(16*native));
    Pixel o=(Pixel)0;o.tag=match;
    if(donor(q,sampleDepth,match,syntheticBias)){
        o.c=float4(colour.Load(int3(q,0)).rgb,1);
    }else{
        // Work in the local texel, so dividing a large absolute coordinate
        // cannot round the two sides of a diagonal tie differently.
        uint2 residue=(sample16*elements)%(16*native);
        float2 shift=all(elements==native)?float2(sample16%16)/16.0-.5:
                     float2(residue)/(16.0*float2(native))-.5;
        float best=100;int2 target=q;
        [loop]for(int y=-4;y<=4;y++)[loop]for(int x=-4;x<=4;x++){
            int2 candidate=q+int2(x,y);
            float2 v=float2(x,y)-shift;float d=dot(v,v);
            if(d<best && donor(candidate,sampleDepth,match,syntheticBias)){best=d;target=candidate;}
        }
        if(best<100){
            int2 delta=target-q;
            o.tag|=(uint(delta.x+5)<<8)|(uint(delta.y+5)<<16);
            o.c=float4(colour.Load(int3(target,0)).rgb,1);
        }else{
            // The guard is diagnostic. Retain the coverage tag, explicitly mark
            // an unusable sample, and never classify its sentinel as output.
            o.c=float4(1,0,1,1);o.tag=sampleDepth<0?0xffff:(match|0x80000000);
        }
    }
    return o;
}
Pixel Shade(float4 p:SV_Position,uint sampleIndex:SV_SampleIndex){
    return SelectColour(p,sampleIndex,-1,owner,0);
}
struct Audit{float4 c:SV_Target0;float4 missing:SV_Target1;};
Audit Scaled(float4 p:SV_Position,uint sampleIndex:SV_SampleIndex){
    Pixel value=Shade(p,sampleIndex);
    Audit o;o.c=value.c;o.missing=value.tag==0xffff?1:0;return o;
}
float4 Full(uint i:SV_VertexID):SV_Position{
    float2 corners[3]={float2(-1,-1),float2(-1,3),float2(3,-1)};
    return float4(corners[i],0,1);
}
struct ShieldOut{float4 c:SV_Target;float z:SV_Depth;};
ShieldOut Shield(){ShieldOut o;o.c=float4(0,1,1,.5);o.z=.5;return o;}
float4 Hud():SV_Target{return float4(1,1,0,1);}
Texture2DMS<float4,8> pixels:register(t3);
Texture2DMS<uint,8> ids:register(t4);
Texture2DMS<float,8> depths:register(t5);
// The lab has already selected the closest triangle per sample. Never let
// a missing colour expose a triangle behind it. Fall back as a single unit.
struct ReturnSample{float4 c:SV_Target0;uint tag:SV_Target1;float z:SV_Depth;};
ReturnSample ResolveGuard(float4 p:SV_Position,uint s:SV_SampleIndex){
    uint2 q=uint2(p.xy);
    ReturnSample o;
    uint match=ids.Load(q,s);
    o.z=depths.Load(q,s);
    if(match==0){o.c=0;o.tag=0;return o;}
    float extra=ownerBias[(match-1)/4][(match-1)%4];
    Pixel selected=SelectColour(p,s,o.z,match,extra);
    o.tag=selected.tag;o.c=selected.c;
    if(o.tag & 0x80000000){
        uint w,h;colour.GetDimensions(w,h);
        uint2 sample16=q*16+uint2(8+16*GetRenderTargetSamplePosition(s));
        q=sample16*uint2(w,h)/(16*uint2(width,height));
        uint src=asuint(id.Load(int3(q,0)));float d=depth.Load(int3(q,0));
        bool valid=src>0 && d>=0 && d<1;
        o.tag=0x80000000|(valid?src:0);
        o.c=valid?colour.Load(int3(q,0)):float4(0,0,0,0);
        o.z=valid?d:1;
    }
    return o;
}
struct Checked{float4 c:SV_Target0;float4 flags:SV_Target1;float z:SV_Depth;};
Checked GuardDisplay(float4 p:SV_Position,uint s:SV_SampleIndex){
    uint expected=ids.Load(uint2(p.xy),s);
    if(expected==0)discard;
    ReturnSample sampleValue=ResolveGuard(p,s);
    uint effective=sampleValue.tag&255;
    Checked o;
    // A failed guard with an empty centre restores the lab background.
    // For production this must leave the previous native sample untouched.
    o.c=effective?sampleValue.c:float4(21./255,33./255,61./255,0);
    o.z=sampleValue.z;
    o.flags=float4(effective==0,(sampleValue.tag>>31)!=0,effective>6,effective!=expected);
    return o;
}
struct FinalSample{float4 c:SV_Target0;float z:SV_Depth;};
FinalSample GuardFinal(float4 p:SV_Position,uint s:SV_SampleIndex){
    ReturnSample chosen=ResolveGuard(p,s);
    if((chosen.tag&255)==0)discard;
    FinalSample o;o.c=chosen.c;o.z=chosen.z;return o;
}
float4 InspectCoverage(float4 p:SV_Position):SV_Target{
    uint2 q=uint2(p.xy);
    uint count=0;
    [unroll]for(uint i=0;i<8;i++){
        float z=depths.Load(q,i);
        float a=pixels.Load(q,i).a;
        if(!(z>=0&&z<=1)||a!=float(z<1))return float4(0,1,0,1);
        if(z<1)++count;
    }
    return float4(count/255.,0,0,1);
}
uint2 InspectLayers(float4 p:SV_Position):SV_Target{
    uint2 q=uint2(p.xy),location=q/uint2(4,2);uint s=q.x%4+4*(q.y%2);
    uint4 c=uint4(round(pixels.Load(location,s).bgra*255));
    return uint2(asuint(depths.Load(location,s)),c.x|(c.y<<8)|(c.z<<16)|(c.w<<24));
}
uint4 Inspect(float4 p:SV_Position):SV_Target{
    uint2 q=uint2(p.xy),location=q/uint2(4,2);uint s=q.x%4+4*(q.y%2);
    uint4 c=uint4(round(pixels.Load(location,s).bgra*255));
    return uint4(ids.Load(location,s),asuint(depths.Load(location,s)),
                 c.x|(c.y<<8)|(c.z<<16)|(c.w<<24),0);
}
)";
static ComPtr<ID3DBlob> compile(const char* entry,const char* profile){
    ComPtr<ID3DBlob> b,e;
    HRESULT hr=D3DCompile(hlsl,strlen(hlsl),nullptr,nullptr,nullptr,entry,profile,D3DCOMPILE_ENABLE_STRICTNESS,0,&b,&e);
    if(e)puts(static_cast<const char*>(e->GetBufferPointer()));
    check(hr);return b;
}
} // namespace coverage_lab

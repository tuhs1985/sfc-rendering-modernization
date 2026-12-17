#pragma once
#if WITH_EDITOR
#include "Materials/MaterialExpressionCustom.h"
#include "Materials/MaterialExpressionTextureObjectParameter.h"
#include "Materials/MaterialExpressionScalarParameter.h"
#include "Materials/MaterialExpressionVectorParameter.h"
#include "Materials/MaterialExpressionTextureCoordinate.h"
#include "Materials/MaterialExpressionTextureSampleParameter2D.h"
#include "ue_scene_units.h"

// Optional adapter-only graphs. The original SourceLit does not instantiate these
// expressions or consume the extra mesh channels. No world-position dependency.
namespace sfc_damage_projection_material {
template<class T> T* Add(UMaterial* Material){
    auto* Node=NewObject<T>(Material);Material->GetExpressionCollection().AddExpression(Node);return Node;
}
inline void Input(UMaterialExpressionCustom* Node,const TCHAR* Name,UMaterialExpression* Value,int32 Output=0){
    FCustomInput I;I.InputName=Name;I.Input.Connect(Output,Value);Node->Inputs.Add(I);
}
inline void Output(UMaterialExpressionCustom* Node,const TCHAR* Name,ECustomMaterialOutputType Type){
    FCustomOutput O;O.OutputName=Name;O.OutputType=Type;Node->AdditionalOutputs.Add(O);
}
inline UMaterialExpressionCustom* SurfaceCoordinates(UMaterial* Material,UTexture2D* LinearWhite){
    // Mesh UV2.x is constant per triangle. Each corner may land on a different
    // row, so compute all three texel centres from their linear indices.
    auto* Address=Add<UMaterialExpressionCustom>(Material);Address->OutputType=CMOT_Float2;
    Address->Description=TEXT("Surface damage corner addresses");
    auto* Triangle=Add<UMaterialExpressionTextureCoordinate>(Material);Triangle->CoordinateIndex=2;
    Input(Address,TEXT("TriangleID"),Triangle);
    auto Dimension=[&](const TCHAR* Name,float Default){
        auto* P=Add<UMaterialExpressionScalarParameter>(Material);P->ParameterName=Name;P->DefaultValue=Default;
        Input(Address,Name,P);
    };
    Dimension(TEXT("DamageSurfaceMapWidth"),256);
    Dimension(TEXT("DamageSurfaceMapHeight"),1);
    Output(Address,TEXT("Address1"),CMOT_Float2);Output(Address,TEXT("Address2"),CMOT_Float2);
    Address->Code=TEXT(R"HLSL(
float3 indices=round(TriangleID.x)*3+float3(0,1,2);
float3 rows=floor(indices/DamageSurfaceMapWidth);
float3 columns=indices-rows*DamageSurfaceMapWidth;
float2 sizeUV=float2(DamageSurfaceMapWidth,DamageSurfaceMapHeight);
Address1=(float2(columns.y,rows.y)+.5)/sizeUV;
Address2=(float2(columns.z,rows.z)+.5)/sizeUV;
return (float2(columns.x,rows.x)+.5)/sizeUV;
)HLSL");
    Address->RebuildOutputs();

    auto* C=Add<UMaterialExpressionCustom>(Material);C->OutputType=CMOT_Float2;
    C->Description=TEXT("Interpolate surface damage atlas coordinates");
    auto* Bary=Add<UMaterialExpressionTextureCoordinate>(Material);Bary->CoordinateIndex=3;
    Input(C,TEXT("Bary"),Bary);
    auto* Lookup=Add<UMaterialExpressionTextureObjectParameter>(Material);
    Lookup->ParameterName=TEXT("DamageLookup");Lookup->Texture=LinearWhite;Lookup->SamplerType=SAMPLERTYPE_LinearColor;
    Input(C,TEXT("Lookup"),Lookup);
    auto* Mode=Add<UMaterialExpressionScalarParameter>(Material);
    Mode->ParameterName=TEXT("DamageLookupEnabled");Mode->DefaultValue=0;
    Input(C,TEXT("UseLookup"),Mode);
    for(int32 Corner=0;Corner<3;++Corner){
        auto* T=Add<UMaterialExpressionTextureSampleParameter2D>(Material);
        T->ParameterName=TEXT("DamageSurfaceMap");T->Texture=LinearWhite;T->SamplerType=SAMPLERTYPE_LinearColor;
        T->Coordinates.Connect(Corner,Address);
        Input(C,*FString::Printf(TEXT("Corner%d"),Corner),T);
    }
    Output(C,TEXT("UnusedY"),CMOT_Float2);Output(C,TEXT("UnusedZ"),CMOT_Float2);Output(C,TEXT("AxisWeights"),CMOT_Float3);
    C->Code=TEXT(R"HLSL(
float2 Atlas=Corner0.xy*Bary.x+Corner1.xy*Bary.y+Corner2.xy*(1-Bary.x-Bary.y);
// Interpolate only neighbours belonging to the nearest chart. Adjacent
// scars can have completely different UVs even within one triangle.
if(UseLookup>.5){
    UnusedY=UnusedZ=float2(0,0); AxisWeights=float3(0,0,0);
    if(any(Atlas<0)||any(Atlas>=1))return float2(0,0);
    uint sx,sy;Lookup.GetDimensions(sx,sy);
    float2 q=Atlas*float2(sx,sy)-.5;
    int2 baseXY=int2(floor(q));
    float2 fracXY=frac(q);
    float4 centre=Lookup.Load(int3(int2(q+.5),0));
    if(centre.w==0)return float2(0,0);
    float2 coord=0;float total=0;
    [unroll]for(int k=0;k<4;k++){
        int2 delta=int2(k&1,k>>1);
        int2 tap=clamp(baseXY+delta,int2(0,0),int2(sx,sy)-1);
        float4 sampleUV=Lookup.Load(int3(tap,0));
        float2 factors=lerp(1-fracXY,fracXY,float2(delta));
        float weight=sampleUV.w==centre.w ? factors.x*factors.y : 0;
        total+=weight;coord+=sampleUV.xy*weight;
    }
    coord/=max(total,1e-6);
    AxisWeights.x=1;
    if(UseLookup>1.5){
        float cell=round(centre.z*65535)-1;
        // Original sheets use 0..15. Relief carries a 10-bit signed frame,
        // first visible damage level and cell in the same 16-bit channel.
        if(cell>=16){
            float code=cell-16;
            AxisWeights.z=1+floor(code/48);
            AxisWeights.y=floor(fmod(code,48)/16);
            cell=fmod(code,16);
        }
        coord=(float2(fmod(cell,4),floor(cell/4))+clamp(coord,.5/256.,255.5/256.))*.25;
    }
    return coord;
}
float Region=Corner0.z;
float2 pixel=Atlas*256-.5;
float selected=pixel.x+pixel.y<135?0:(pixel.x-pixel.y<-13?1:2);
float valid=Region>=0 && abs(selected-Region)<.1 && all(Atlas>=0) && all(Atlas<=1);
UnusedY=UnusedZ=Atlas;AxisWeights=float3(valid,0,0);return Atlas;
)HLSL");
    C->RebuildOutputs();return C;
}
inline UMaterialExpressionCustom* Coordinates(UMaterial* Material,bool Triplanar,bool Volume){
    auto* C=Add<UMaterialExpressionCustom>(Material);C->Description=TEXT("Source rest damage frame (metres, XYZ rotation)");C->OutputType=CMOT_Float2;
    auto Scalar=[&](const TCHAR* Name,float Default){auto* P=Add<UMaterialExpressionScalarParameter>(Material);P->ParameterName=Name;P->DefaultValue=Default;Input(C,Name,P);};
    auto Vector=[&](const TCHAR* Name){auto* P=Add<UMaterialExpressionVectorParameter>(Material);P->ParameterName=Name;P->DefaultValue=FLinearColor::Black;Input(C,Name,P);};
    for(int32 Channel=2;Channel<=5;++Channel){auto* UV=Add<UMaterialExpressionTextureCoordinate>(Material);UV->CoordinateIndex=Channel;Input(C,*FString::Printf(TEXT("Packed%d"),Channel),UV);}
    Scalar(TEXT("DamageFrameScale"),1);Vector(TEXT("DamageFrameOffset"));
    Scalar(TEXT("DamageMetresPerUnit"),float(sfc_ue_units::CentimetersPerSource/100.0));
    Scalar(TEXT("DamageProjectionTile"),100);Vector(TEXT("DamageProjectionRotation"));
    Vector(TEXT("DamageProjectionOffset"));Vector(TEXT("DamageProjectionVariation"));Scalar(TEXT("DamageProjectionSharpness"),4);
    Output(C,TEXT("UVY"),CMOT_Float2);Output(C,TEXT("UVZ"),CMOT_Float2);Output(C,TEXT("AxisWeights"),CMOT_Float3);
    C->Code=TEXT(R"HLSL(
float3 p=(float3(Packed2.xy,Packed3.x)*DamageFrameScale+DamageFrameOffset)*DamageMetresPerUnit;
float3 n=float3(Packed4.xy,Packed5.x);
float3 r=DamageProjectionRotation*0.017453292519943295;
float3 s=sin(r),c=cos(r);
p=float3(p.x,c.x*p.y-s.x*p.z,s.x*p.y+c.x*p.z);
n=float3(n.x,c.x*n.y-s.x*n.z,s.x*n.y+c.x*n.z);
p=float3(c.y*p.x+s.y*p.z,p.y,-s.y*p.x+c.y*p.z);
n=float3(c.y*n.x+s.y*n.z,n.y,-s.y*n.x+c.y*n.z);
p=float3(c.z*p.x-s.z*p.y,s.z*p.x+c.z*p.y,p.z);
n=float3(c.z*n.x-s.z*n.y,s.z*n.x+c.z*n.y,n.z);
p=(p+DamageProjectionOffset+DamageProjectionVariation)/max(DamageProjectionTile,0.0001);
float2 uvX=p.yz+0.5; UVY=p.xz+0.5; UVZ=p.xy+0.5;
)HLSL");
    if(Volume){
        Scalar(TEXT("DamageEdgeStart"),0);
        Scalar(TEXT("DamageEdgeStop"),.05f);
        // The fourth output carries nested tier coverage instead of plane weights.
        // This field has no face, lighting normal or material dependency.
        C->Code+=TEXT(R"HLSL(
float u=11*p.x+1.3*sin(17*p.y+3*p.z);
float v=13*p.y+1.3*sin(19*p.z+4*p.x);
float w=12*p.z+1.3*sin(16*p.x+5*p.y);
float field=sin(u)*cos(v)+sin(v)*cos(w)+sin(w)*cos(u)
    +.26*sin(3*u+2*v)*cos(4*w-v)
    +.12*sin(9*v-7*w)*cos(8*u+w)
    +.05*sin(19*w+11*u)*cos(21*v-u);
float3 edge=saturate(field-float3(1.19,.88,.50));
float3 t=saturate((edge-DamageEdgeStart)/max(DamageEdgeStop-DamageEdgeStart,0.000001));
AxisWeights=DamageEdgeStop>DamageEdgeStart ? t*t*(3-2*t) : sign(max(edge-DamageEdgeStart,0.0));
return uvX;
)HLSL");
    }
    else if(Triplanar)C->Code+=TEXT(R"HLSL(
// Scaling before the power cancels on normalization and avoids underflow at
// high sharpness for diagonal normals. At least one qualified axis becomes 1.
float3 a=abs(n); a/=max(max(a.x,max(a.y,a.z)),0.000001);
float3 w=pow(a,max(DamageProjectionSharpness,0.0001));
AxisWeights=w/max(w.x+w.y+w.z,0.000001);
return uvX;
)HLSL");
    else C->Code+=TEXT(R"HLSL(
// Relative 1e-5 dominant ties absorb captured rest-mesh float rounding.
// Deterministic X,Y,Z priority; explicit enhancement, never baseline SFC mode.
float3 a=abs(n); a/=max(max(a.x,max(a.y,a.z)),0.000001);AxisWeights=float3(1,0,0);
return a.x>=0.99999?uvX:(a.y>=0.99999?UVY:UVZ);
)HLSL");
    C->RebuildOutputs();return C;
}

// Outputs: 0 colour RGB, 1 alpha, 2 original SI RGB, 3 roughness scalar.
// Premultiply by each axis's DAMAGE alpha before blending all channels, then
// unpremultiply once because SourceLit's established tier graph applies alpha.
inline UMaterialExpressionCustom* Tier(UMaterial* Material,UMaterialExpressionCustom* Coordinates,
                                      bool Triplanar,bool Volume,bool Surface,int32 Level,UTexture2D* ColourWhite,UTexture2D* LinearWhite){
    auto* B=Add<UMaterialExpressionCustom>(Material);B->Description=TEXT("Alpha weighted damage axis blend");B->OutputType=CMOT_Float3;
    Output(B,TEXT("DamageAlpha"),CMOT_Float1);Output(B,TEXT("DamageSI"),CMOT_Float3);Output(B,TEXT("DamageRoughness"),CMOT_Float1);
    if(Surface)Output(B,TEXT("NormalDelta"),CMOT_Float3);
    Input(B,TEXT("Weights"),Coordinates,3);
    FString Colour=TEXT("float3 sumC=0,sumSI=0;float sumR=0;DamageAlpha=0;\n");
    for(int32 Axis=0;Axis<((Triplanar||Volume)?3:1);++Axis){
        auto Sample=[&](const TCHAR* Prefix,UTexture2D* White,EMaterialSamplerType Type){
            auto* T=Add<UMaterialExpressionTextureSampleParameter2D>(Material);T->ParameterName=*FString::Printf(TEXT("%s%d"),Prefix,Level);T->Texture=White;T->SamplerType=Type;
            T->Coordinates.Connect(Axis,Coordinates);return T;};
        auto* D=Sample(TEXT("DamageTexture"),ColourWhite,SAMPLERTYPE_Color);
        auto* SI=Sample(TEXT("DamageEmissionTexture"),ColourWhite,SAMPLERTYPE_Color);
        auto* R=Sample(TEXT("DamageRoughnessTexture"),LinearWhite,SAMPLERTYPE_LinearColor);
        Input(B,*FString::Printf(TEXT("C%d"),Axis),D);Input(B,*FString::Printf(TEXT("A%d"),Axis),D,4);
        Input(B,*FString::Printf(TEXT("SI%d"),Axis),SI);Input(B,*FString::Printf(TEXT("R%d"),Axis),R,1);
        if(Surface){
            Input(B,TEXT("PackedRelief"),R);
            Input(B,TEXT("HighByte"),R,4);
            Input(B,TEXT("LowByte"),SI,4);
            Colour+=TEXT(R"HLSL(
NormalDelta=0;
if(Weights.z>.5){
    float frame=Weights.z-1;
    float angle=fmod(frame,512)*(6.28318530718/512);
    float sn,cs; sincos(angle,sn,cs);
    float2 detail=clamp((PackedRelief.gb*255-128)/127,-1,1);
    detail.y*=frame>=512 ? -1 : 1;
    float2 rotated=float2(cs*detail.x-sn*detail.y,sn*detail.x+cs*detail.y);
    NormalDelta=normalize(float3(rotated,sqrt(max(1-dot(rotated,rotated),1e-5))))-float3(0,0,1);
    // Linear 16-bit reference. Only darken recessed diffuse detail, never emission.
    float depth=saturate(1-(HighByte*65280+LowByte*255)/32768);
    C0*=1-.22*depth;
}
)HLSL");
        }
        Colour+=FString::Printf(TEXT("float wa%d=Weights[%d]*A%d;DamageAlpha+=wa%d;sumC+=wa%d*C%d;sumSI+=wa%d*SI%d;sumR+=wa%d*R%d;\n"),Axis,Axis,Axis,Axis,Axis,Axis,Axis,Axis,Axis,Axis);
    }
    if(Volume){
        auto* Dark=Add<UMaterialExpressionScalarParameter>(Material);
        Dark->ParameterName=TEXT("DamageScorchRoughness");Dark->DefaultValue=.9f;
        Input(B,TEXT("Scorch"),Dark);
        // Artwork supplies embedded detail only. Never select a plane by normal.
        // Use strongest alpha as detail amount and average coincident marks.
        B->Code=FString::Printf(TEXT("DamageAlpha=Weights[%d];\n"),Level);
        B->Code+=TEXT(R"HLSL(
float detail=max(A0,max(A1,A2));
float k=detail/max(A0+A1+A2,0.000001);
DamageSI=k*(A0*SI0+A1*SI1+A2*SI2);
DamageRoughness=(1-detail)*Scorch+k*(A0*R0+A1*R1+A2*R2);
return (1-detail)*float3(.016,.012,.010)+k*(A0*C0+A1*C1+A2*C2);
)HLSL");
    }
    else B->Code=Colour+TEXT("float safeAlpha=max(DamageAlpha,0.000001);DamageSI=sumSI/safeAlpha;DamageRoughness=sumR/safeAlpha;return sumC/safeAlpha;");
    B->RebuildOutputs();return B;
}
}
#endif

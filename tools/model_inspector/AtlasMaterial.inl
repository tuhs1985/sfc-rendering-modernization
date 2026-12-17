// Inserted into the inspector's SourceLit graph. Negative stage is manual UV mode.
    auto* AtlasStage=Scalar(TEXT("InspectorStage"),-1);
    auto Custom=[&](ECustomMaterialOutputType Type){
        auto* Node=Expression<UMaterialExpressionCustom>(SourceLit);
        Node->Inputs.Reset();
        Node->OutputType=Type;
        return Node;
    };
    auto Connect=[](UMaterialExpressionCustom* Node,const TCHAR* Name,UMaterialExpression* Value,int32 Index=0){
        FCustomInput Port;Port.InputName=Name;Port.Input.Connect(Index,Value);Node->Inputs.Add(Port);
    };
    auto* DamageCoord=Custom(CMOT_Float2);
    auto* AtlasUV=Expression<UMaterialExpressionTextureCoordinate>(SourceLit);
    AtlasUV->CoordinateIndex=1;
    Connect(DamageCoord,TEXT("AtlasUV"),AtlasUV);
    Connect(DamageCoord,TEXT("StageIndex"),AtlasStage);
    for(const TCHAR* Key:{TEXT("AtlasLow"),TEXT("AtlasHigh")}){
        auto* Map=Expression<UMaterialExpressionTextureObjectParameter>(SourceLit);
        Map->ParameterName=Key;Map->Texture=White;Map->SamplerType=SAMPLERTYPE_LinearColor;
        Connect(DamageCoord,Key,Map);
    }
    for(const TCHAR* Key:{TEXT("CoverageGate"),TEXT("ReliefFrame")}){
        FCustomOutput Port;Port.OutputName=Key;Port.OutputType=CMOT_Float1;
        DamageCoord->AdditionalOutputs.Add(Port);
    }
    DamageCoord->Code=TEXT(R"HLSL(
CoverageGate=1; ReliefFrame=-1;
if(StageIndex<0) return AtlasUV;
CoverageGate=0;
if(StageIndex==0 || any(AtlasUV<0) || any(AtlasUV>=1)) return float2(0,0);
uint sx,sy;
AtlasLow.GetDimensions(sx,sy);
float2 p=AtlasUV*float2(sx,sy);
int3 centre=int3(int2(p),0);
float4 data=round(AtlasLow.Load(centre)*255)+256*round(AtlasHigh.Load(centre)*255);
if(data.w==0) return float2(0,0);
float code=data.z-17;
float age=StageIndex-1-floor(fmod(code,48)/16);
if(age<0) return float2(0,0);
float cell=fmod(code,16);
ReliefFrame=floor(code/48);
float2 q=p-.5, fracXY=frac(q), coord=0;
float total=0;
[unroll] for(int k=0;k<4;k++){
    int2 delta=int2(k&1,k>>1);
    int3 tap=int3(clamp(int2(floor(q))+delta,int2(0,0),int2(sx,sy)-1),0);
    float4 entry=round(AtlasLow.Load(tap)*255)+256*round(AtlasHigh.Load(tap)*255);
    float2 factors=lerp(1-fracXY,fracXY,float2(delta));
    float w=entry.w==data.w ? factors.x*factors.y : 0;
    coord+=entry.xy*w; total+=w;
}
coord=clamp(coord/(65535*max(total,1e-6)),.5/256.,255.5/256.);
CoverageGate=1;
return (float2(fmod(cell,4),floor(cell/4)+4*age)+coord)/float2(4,12);
)HLSL");
    DamageCoord->RebuildOutputs();

    auto Gate=[&](UMaterialExpression* Sample){
        auto* Alpha=Expression<UMaterialExpressionMultiply>(SourceLit);
        Alpha->A.Connect(4,Sample);Alpha->B.Connect(1,DamageCoord);
        return Alpha;
    };
    auto Recess=[&](UMaterialExpression* Paint,UMaterialExpression* Rough,UMaterialExpression* Heat){
        auto* Node=Custom(CMOT_Float3);
        Connect(Node,TEXT("Paint"),Paint);
        Connect(Node,TEXT("HiByte"),Rough,4);
        Connect(Node,TEXT("LoByte"),Heat,4);
        Connect(Node,TEXT("Orientation"),DamageCoord,2);
        Node->Code=TEXT("return Orientation<0 ? Paint : Paint*(1-.22*saturate(1-(HiByte*65280+LoByte*255)/32768));");
        Node->RebuildOutputs();
        return Node;
    };

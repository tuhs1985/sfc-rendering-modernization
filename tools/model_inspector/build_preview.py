"""Stage inspector-only shader additions. Never modify or cook the game project."""
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
STAGE=ROOT/'artifacts/inspector/u'
PROJECT=STAGE/'SFCUEWrapper.uproject'
ENGINE=Path(os.environ.get('SFC_INSPECT_ENGINE','C:/Project/Dependencies/UE_5.8'))/'Engine'

NORMAL="""
    auto* Detail=Expression<UMaterialExpressionTextureSampleParameter2D>(SourceLit);
    Detail->Texture=White; Detail->SamplerType=SAMPLERTYPE_LinearColor;
    Detail->Coordinates.Connect(0,DamageCoord);Detail->ParameterName=TEXT("InspectorNormal");
    auto* Unpack=Custom(CMOT_Float3);
    Connect(Unpack,TEXT("Detail"),Detail);
    Connect(Unpack,TEXT("Orientation"),DamageCoord,2);
    Unpack->Code=TEXT(R"HLSL(
if(Orientation<0) return (Detail*255-128)/127;
float2 xy=clamp((Detail.gb*255-128)/127,-1,1);
xy.y*=Orientation>=512 ? -1 : 1;
float sn,cs;
sincos(fmod(Orientation,512)*(6.28318530718/512),sn,cs);
return normalize(float3(cs*xy.x-sn*xy.y,sn*xy.x+cs*xy.y,sqrt(max(1-dot(xy,xy),1e-5))));
)HLSL");
    Unpack->RebuildOutputs();
    auto* Flat=Expression<UMaterialExpressionConstant3Vector>(SourceLit);
    Flat->Constant=FLinearColor(0,0,1);
    auto* NormalMix=Expression<UMaterialExpressionLinearInterpolate>(SourceLit);
    NormalMix->A.Connect(0,Flat);NormalMix->B.Connect(0,Unpack);NormalMix->Alpha.Connect(0,DamageMask);
    SourceLit->GetEditorOnlyData()->Normal.Connect(0,NormalMix);
"""

TANGENTS="""
    // Explicit corner triples. Derive surface tangents from displayed card coordinates.
    if(Candidate.InspectorStage<0 && !Candidate.DamageUV.IsEmpty()){
        for(int i=0;i<Candidate.Indices.Num();i+=3){
            const int a=Candidate.Indices[i],b=Candidate.Indices[i+1],c=Candidate.Indices[i+2];
            const auto p=Positions[D.GetVertexInstanceVertex(Corners[a])];
            const auto e=Positions[D.GetVertexInstanceVertex(Corners[b])]-p;
            const auto f=Positions[D.GetVertexInstanceVertex(Corners[c])]-p;
            const auto u=Candidate.DamageUV[b]-Candidate.DamageUV[a];
            const auto v=Candidate.DamageUV[c]-Candidate.DamageUV[a];
            const float det=u.X*v.Y-u.Y*v.X;
            if(FMath::Abs(det)<1.e-12f)continue;
            const FVector3f T=(e*v.Y-f*u.Y)/det;
            const FVector3f B=(f*u.X-e*v.X)/det;
            for(int k:{a,b,c}){
                const auto id=Corners[k];
                const FVector3f n=Normals[id];
                auto t=(T-n*FVector3f::DotProduct(T,n)).GetSafeNormal();
                if(t.IsNearlyZero())continue;
                Tangents[id]=t;
                Signs[id]=FVector3f::DotProduct(FVector3f::CrossProduct(n,t),B)<0?-1.f:1.f;
            }
        }
    }
"""

READ="""
    if(O->HasField(TEXT("inspector"))){
        const TSharedPtr<FJsonObject>* Art=nullptr;
        if(S.DamageUV.IsEmpty()||!O->TryGetObjectField(TEXT("inspector"),Art))return Fail(TEXT("Inspector UVs missing"));
        if(O->HasField(TEXT("inspector_stage"))){
            int64 Stage;
            if(!Integer(O,TEXT("inspector_stage"),Stage)||Stage<0||Stage>3)return Fail(TEXT("Invalid inspector stage"));
            S.InspectorStage=int32(Stage);
        }
        for(const TCHAR* Key:{TEXT("DamageTexture0"),TEXT("DamageEmissionTexture0"),TEXT("DamageRoughnessTexture0"),TEXT("InspectorNormal"),TEXT("AtlasLow"),TEXT("AtlasHigh")}){
            if(S.InspectorStage<0 && FString(Key).StartsWith(TEXT("Atlas")))continue;
            if(S.InspectorStage>=0 && FString(Key)==TEXT("InspectorNormal"))continue;
            const TSharedPtr<FJsonObject>* Desc=nullptr;
            FSFCSceneData::FImage Map;
            if(!(*Art)->TryGetObjectField(Key,Desc)||!ReadImage(*Desc,Map))return Fail(TEXT("Invalid artwork"));
            S.InspectorMaps.Add(Key,MoveTemp(Map));
        }
    }
"""

BIND="""
            if(!Candidate.InspectorMaps.IsEmpty()){
                for(const auto& Pair:Candidate.InspectorMaps){
                    auto* Art=Upload(Pair.Value,Pair.Key.StartsWith(TEXT("Atlas"))||Pair.Key==TEXT("InspectorNormal")||Pair.Key==TEXT("DamageRoughnessTexture0"),true);
                    if(!Art){Error=TEXT("Artwork upload failed");return false;}
                    Material->SetTextureParameterValue(FName(*Pair.Key),Art);
                    if(Candidate.InspectorStage>=0 && Pair.Key==TEXT("DamageRoughnessTexture0"))
                        Material->SetTextureParameterValue(TEXT("InspectorNormal"),Art);
                }
                if(Candidate.InspectorStage>=0){

                    Material->SetScalarParameterValue(TEXT("InspectorStage"),Candidate.InspectorStage);
                }
                Material->SetScalarParameterValue(TEXT("UseDamage"),1);
                Material->SetScalarParameterValue(TEXT("UseDamageRoughness0"),1);
                Material->SetScalarParameterValue(TEXT("UseDamageEmission0"),1);
                Material->SetVectorParameterValue(TEXT("DamageWeights"),FLinearColor(1,0,0,0));
            }
"""


def stage():
    source=ROOT/'src/ue_wrapper'
    for part in ('SFCUEWrapper.uproject','Config','Source','Plugins/SFCBridge/SFCBridge.uplugin','Plugins/SFCBridge/Source'):
        base=source/part
        for file in ([base] if base.is_file() else base.rglob('*')):
            if not file.is_file():continue
            data=file.read_bytes()
            if file.name.endswith('.Build.cs'):
                for folder in ('rendering/ue','transport'):
                    data=data.replace(('../../../../../'+folder).encode(),('../../../../../../../src/'+folder).encode())
            substitutions={
                'BuildBridgeCommandlet.cpp':[
                    ('#include "Materials/Material.h"', '#include "Materials/Material.h"\n#include "Materials/MaterialExpressionCustom.h"\n#include "Materials/MaterialExpressionTextureObjectParameter.h"'),
                    ('    UMaterialExpressionTextureCoordinate* DamageCoord=nullptr;',
                     Path(__file__).with_name('AtlasMaterial.inl').read_text()),
                    # Only SourceLit uses the inspector atlas. Leave the other projection graphs intact.
                    ('if(ProjectionMode==0){DamageCoord=Expression<UMaterialExpressionTextureCoordinate>(SourceLit);DamageCoord->CoordinateIndex=1;}',
                     'if(ProjectionMode==0){ /* AtlasMaterial supplies DamageCoord. */ }'),
                    ('auto* Rough=Expression<UMaterialExpressionTextureSampleParameter2D>(SourceLit);',
                     'auto* Rough=Expression<UMaterialExpressionTextureSampleParameter2D>(SourceLit);InspectorRough=Rough;'),
                    ('UMaterialExpression* RoughMix=nullptr;', 'UMaterialExpression* InspectorRough=nullptr;UMaterialExpression* RoughMix=nullptr;'),
                    ('Mask->A.Connect(DamageAlphaOutput,Damage);',
                     'if(ProjectionMode==0)Mask->A.Connect(0,Gate(Damage));else Mask->A.Connect(DamageAlphaOutput,Damage);'),
                    ('Color->A.Connect(0,Damage);','Color->A.Connect(0,ProjectionMode==0?Recess(Damage,InspectorRough,DamageSI):Damage);'),
                    ('DamageWeights->bUseCustomPrimitiveData=true;', 'DamageWeights->bUseCustomPrimitiveData=false;'),
                    ('    auto* BaseWeight=','    if(ProjectionMode==0){\n'+NORMAL+'    }\n    auto* BaseWeight=')],
                'SFCSceneData.h':[('TMap<FString,FImage> Images;', 'int32 InspectorStage=-1; TMap<FString,FImage> InspectorMaps, Images;')],
                'SFCSceneData.cpp':[('    const TSharedPtr<FJsonObject>* Rough=nullptr;',READ+'    const TSharedPtr<FJsonObject>* Rough=nullptr;')],
                'SFCAppearance.cpp':[
                    ('static FSFCAppearance& MutableAppearance()', '''static bool InspectorAO=false,InspectorContact=false;
static TArray<uint8> InspectorSky;
static float InspectorDepth=0;
static void InspectorOcclusion(bool Studio){
    // Lumen supports the adjustable SSAO pass when short-range AO is off.
    // Only the private viewer process uses this path. Restore its original
    // values before loading any non-studio generation.
    auto& Manager=IConsoleManager::Get();
    static auto* ShortAO=Manager.FindConsoleVariable(TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO"));
    static auto* SSAO=Manager.FindConsoleVariable(TEXT("r.Lumen.DiffuseIndirect.SSAO"));
    if(!ShortAO || !SSAO)return;
    static const int32 InitialShort=ShortAO->GetInt(), InitialSSAO=SSAO->GetInt();
    static bool Active=false;
    if(Studio==Active)return;
    ShortAO->Set(Studio?0:InitialShort,ECVF_SetByCode);
    SSAO->Set(Studio?1:InitialSSAO,ECVF_SetByCode);
    Active=Studio;
}
static void InspectorEffects(const FString& ProfilePath){
    InspectorSky.Reset();
    FFileHelper::LoadFileToArray(InspectorSky,*(ProfilePath+TEXT(".sky")),FILEREAD_Silent);
    FString Depth;
    InspectorDepth=0;
    if(!InspectorSky.IsEmpty() && FFileHelper::LoadFileToString(Depth,*(ProfilePath+TEXT(".shadow"))))
        InspectorDepth=FMath::Clamp(FCString::Atof(*Depth),0.f,1.f);
    InspectorOcclusion(!InspectorSky.IsEmpty());
    InspectorAO=InspectorDepth>0 || IFileManager::Get().FileExists(*(ProfilePath+TEXT(".ao")));
    InspectorContact=IFileManager::Get().FileExists(*(ProfilePath+TEXT(".contact")));
}
static FSFCAppearance& MutableAppearance()'''),
                    ('return SFCParseAppearance(Text);','InspectorEffects(Path);return SFCParseAppearance(Text);'),
                    ('Sky->CastShadows=false;', 'Sky->CastShadows=!InspectorSky.IsEmpty();'),
                    ('FMemory::Memset(Pixels,255,Data.GetBulkDataSize());',
                     'if(InspectorSky.Num()==Data.GetBulkDataSize())FMemory::Memcpy(Pixels,InspectorSky.GetData(),InspectorSky.Num());else FMemory::Memset(Pixels,255,Data.GetBulkDataSize());'),
                    ('P.AmbientOcclusionIntensity=0;', '''P.AmbientOcclusionIntensity=InspectorAO?1.f:0.f;
    if(InspectorAO){
        C->ShowFlags.SetAmbientOcclusion(true);
        if(!InspectorSky.IsEmpty()){
            P.AmbientOcclusionIntensity=InspectorDepth;
            P.bOverride_AmbientOcclusionPower=true;P.AmbientOcclusionPower=1.f+4.f*InspectorDepth;
        }
        P.bOverride_AmbientOcclusionQuality=true;P.AmbientOcclusionQuality=100.f;
        // FCA is 30,500 cm long. Default AO has already faded at its framed camera.
        P.bOverride_AmbientOcclusionFadeDistance=true;P.AmbientOcclusionFadeDistance=10000000.f;
        P.bOverride_AmbientOcclusionRadiusInWS=true;P.AmbientOcclusionRadiusInWS=true;
        P.bOverride_AmbientOcclusionRadius=true;P.AmbientOcclusionRadius=1200.f;
    }'''),
                    ('L->SetVisibility(true);', '''L->SetVisibility(true);
        L->ContactShadowLength=InspectorContact?.045f:0.f;
        L->MarkRenderStateDirty();'''),
                    ('static uint32 LastChanges=0;',
                    'bool InspectorAppearance(const FString& Text,const FString& ProfilePath){auto P=SFCParseAppearance(Text);if(!P.Valid)return false;MutableAppearance()=MoveTemp(P);InspectorEffects(ProfilePath);return true;}\nstatic uint32 LastChanges=0;')],
                'SFCWorldSubsystem.cpp':[('void USFCWorldSubsystem::ApplyLiveAppearance(uint32 Changes){','''void USFCWorldSubsystem::InspectorRig(int32 Degrees){
    // Recreate transforms from the immutable profile to prevent accumulated drift.
    SFCCreateAppearanceLights(GetWorld(),AppearanceLights);
    // A positive SFC azimuth turns SFC +X toward +Y, or UE +Y toward +Z.
    const FQuat Turn(FVector(1,0,0),FMath::DegreesToRadians(double(Degrees)));
    for(int32 I=0;I<2 && I<AppearanceLights.Num();++I){
        auto* Light=AppearanceLights[I].Get();
        if(IsValid(Light))Light->SetActorLocationAndRotation(
            Turn.RotateVector(Light->GetActorLocation()),Turn*Light->GetActorQuat());
    }
}
void USFCWorldSubsystem::ApplyLiveAppearance(uint32 Changes){''')],
                'SFCWorldSubsystem.h':[('    void Stop();','    void Stop();\n    void InspectorRig(int32 Degrees);\n    bool InspectorCamera(const FSFCFrame& F){return ApplyCamera(F);}')],
                'SFCSessionSubsystem.h':[('    virtual void Deinitialize()', '    void InspectorDamage(int32 Stage);\n    void ResetInspection();\n    virtual void Deinitialize()')],
                'SFCInspectionMode.cpp':[
                    ('ASFCInspectionMode::ASFCInspectionMode()', '#include "InspectorExport.inl"\nASFCInspectionMode::ASFCInspectionMode()'),
                    ('    if(SourceParent.IsValid())FPlatformProcess::CloseProc(SourceParent);',
                     '    InspectorExport::Active.Reset();\n    if(SourceParent.IsValid())FPlatformProcess::CloseProc(SourceParent);'),
                    ('ASFCInspectionMode::ASFCInspectionMode()', 'bool InspectorAppearance(const FString& Text,const FString& ProfilePath);\nASFCInspectionMode::ASFCInspectionMode()'),
                    ('    ActivateScene(Input);', '''    if(FParse::Param(FCommandLine::Get(),TEXT("InspectorLive"))){
        uint32 Parent=0;
        if(!FParse::Value(FCommandLine::Get(),TEXT("InspectorParent="),Parent)||!Parent||
           !(SourceParent=FPlatformProcess::OpenProcess(Parent)).IsValid()){Fail(TEXT("Inspector worker missing"));return;}
    }
    ActivateScene(Input);'''),
                    ('    if(StillLightingCheck){TickLightingStability();return;}',
                     Path(__file__).with_name('LiveTick.inl').read_text()+'    if(StillLightingCheck){TickLightingStability();return;}')],
                'SFCSessionSubsystem.cpp':[
                    ('void USFCSessionSubsystem::Deinitialize(){','''void USFCSessionSubsystem::InspectorDamage(int32 Stage){
    if(Data().InspectorStage<0)return;
    for(auto& Mat:Materials())if(Mat)Mat->SetScalarParameterValue(TEXT("InspectorStage"),Stage);
}
'''+'void USFCSessionSubsystem::Deinitialize(){ ResetInspection(); Super::Deinitialize(); }\nvoid USFCSessionSubsystem::ResetInspection(){'),
                    ('ArraysChecked=false;Super::Deinitialize();','ArraysChecked=false;'),
                    ('& I,bool Roughness)->UTexture2D*','& I,bool Roughness,bool Clamp=false)->UTexture2D*'),
                    ('const FString ImageKey=I.TextureIdentity(Roughness);','const FString ImageKey=I.TextureIdentity(Roughness)+(Clamp?TEXT("-stamp"):TEXT(""));'),
                    ('T->AddressX=TA_Wrap;T->AddressY=TA_Wrap;', 'T->AddressX=T->AddressY=Clamp?TA_Clamp:TA_Wrap;'),
                    ('    UStaticMesh* Mesh=NewObject',TANGENTS+'    UStaticMesh* Mesh=NewObject'),
                    ('            const int32 Slot=CachedSlots?', BIND+'            const int32 Slot=CachedSlots?')]}
            for key,value in substitutions.get(file.name,[]):
                if data.count(key.encode())!=1:raise ValueError('Recheck inspector extension against '+file.name)
                data=data.replace(key.encode(),value.encode())
            out=STAGE/file.relative_to(source)
            out.parent.mkdir(parents=True,exist_ok=True)
            if file.name=='SFCInspectionMode.cpp':
                for name in ('InspectorChannel.h','InspectorExport.inl'):
                    payload=Path(__file__).with_name(name).read_bytes()
                    dest=out.with_name(name)
                    if not dest.exists() or dest.read_bytes()!=payload:dest.write_bytes(payload)
            if not out.exists() or out.read_bytes()!=data:out.write_bytes(data)


if __name__=='__main__':
    v=json.loads((ENGINE/'Build/Build.version').read_text())
    if v['Changelist']!=58902052:raise ValueError('Expected UE 5.8.4 CL 58902052')
    marker=STAGE/'clay-sky-v3'
    marker.unlink(missing_ok=True)
    stage()
    for label,args in [
        ('editor',[ENGINE/'Build/BatchFiles/Build.bat','SFCUEWrapperEditor','Win64','Development',f'-Project={PROJECT}','-WaitMutex','-MaxParallelActions=2','-NoUBA']),
        ('content',[ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe',PROJECT,'-run=BuildBridge','-unattended','-nop4','-nosplash','-NullRHI','-stdout'])]:
        with (STAGE/(label+'.log')).open('wb') as log:
            subprocess.run(args,cwd=STAGE,stdout=log,stderr=subprocess.STDOUT,check=True)
    marker.touch()

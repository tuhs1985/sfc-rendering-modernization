#include "BuildBridgeCommandlet.h"
#include "damage_transition.h"
#if WITH_EDITOR
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Engine/Texture2D.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpressionTextureSampleParameter2D.h"
#include "Materials/MaterialExpressionConstant3Vector.h"
#include "Materials/MaterialExpressionSceneTexture.h"
#include "Materials/MaterialExpressionMultiply.h"
#include "Materials/MaterialExpressionAdd.h"
#include "Materials/MaterialExpressionRayTracingQualitySwitch.h"
#include "Materials/MaterialExpressionScalarParameter.h"
#include "Materials/MaterialExpressionVectorParameter.h"
#include "Materials/MaterialExpressionLinearInterpolate.h"
#include "Materials/MaterialExpressionSubtract.h"
#include "Materials/MaterialExpressionDivide.h"
#include "Materials/MaterialExpressionMax.h"
#include "Materials/MaterialExpressionSaturate.h"
#include "Materials/MaterialExpressionPower.h"
#include "Materials/MaterialExpressionDesaturation.h"
#include "Materials/MaterialExpressionTextureCoordinate.h"
#include "DamageProjectionMaterial.h"
#include "Misc/PackageName.h"
#include "UObject/SavePackage.h"
namespace {
template<class T> T* Expression(UMaterial* Material){
    auto* Node=NewObject<T>(Material);Material->GetExpressionCollection().AddExpression(Node);return Node;
}
}
#endif

int32 UBuildBridgeCommandlet::Main(const FString& Params)
{
#if WITH_EDITOR
    UPackage* MaterialPackage = CreatePackage(TEXT("/Game/Bridge/SourceColour"));
    MaterialPackage->FullyLoad();
    UMaterial* Material = NewObject<UMaterial>(MaterialPackage, TEXT("SourceColour"), RF_Public | RF_Standalone);
    Material->SetShadingModel(MSM_Unlit);
    Material->TwoSided = true;
    UMaterialExpressionTextureSampleParameter2D* Sample = NewObject<UMaterialExpressionTextureSampleParameter2D>(Material);
    Sample->ParameterName = TEXT("SourceTexture");
    Sample->SamplerType = SAMPLERTYPE_LinearColor;
    UTexture2D* White = NewObject<UTexture2D>(MaterialPackage, TEXT("LinearWhite"), RF_Public | RF_Standalone);
    const uint8 Pixel[] = {255, 255, 255, 255};
    White->Source.Init(1, 1, 1, 1, TSF_BGRA8, Pixel);
    White->SRGB = false;
    White->CompressionSettings = TC_VectorDisplacementmap;
    White->PostEditChange();
    Sample->Texture = White;
    Material->GetExpressionCollection().AddExpression(Sample);
    Material->GetEditorOnlyData()->EmissiveColor.Connect(0, Sample);
    Material->PostEditChange();
    FSavePackageArgs SaveArgs;
    SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
    FString MaterialFile = FPackageName::LongPackageNameToFilename(TEXT("/Game/Bridge/SourceColour"), FPackageName::GetAssetPackageExtension());
    if (!UPackage::SavePackage(MaterialPackage, Material, *MaterialFile, SaveArgs))
    {
        UE_LOG(LogTemp, Error, TEXT("Material save failed: %s"), *MaterialFile);
        return 1;
    }
    for(int32 ProjectionMode=0;ProjectionMode<5;++ProjectionMode){
    const TCHAR* SourceLitName=ProjectionMode==0?TEXT("SourceLit"):(ProjectionMode==1?TEXT("SourceLitHard"):ProjectionMode==2?TEXT("SourceLitTriplanar"):ProjectionMode==3?TEXT("SourceLitVolume"):TEXT("SourceLitSurface"));
    const FString SourceLitPath=FString(TEXT("/Game/Bridge/"))+SourceLitName;
    UPackage* SourceLitPackage=CreatePackage(*SourceLitPath);SourceLitPackage->FullyLoad();
    auto* SourceLit=NewObject<UMaterial>(SourceLitPackage,SourceLitName,RF_Public|RF_Standalone);
    SourceLit->SetShadingModel(MSM_DefaultLit);SourceLit->TwoSided=true;
    auto* LitSample=NewObject<UMaterialExpressionTextureSampleParameter2D>(SourceLit);
    LitSample->ParameterName=TEXT("SourceTexture");LitSample->SamplerType=SAMPLERTYPE_Color;
    auto* LitWhite=NewObject<UTexture2D>(SourceLitPackage,TEXT("DisplayWhite"),RF_Public|RF_Standalone);
    LitWhite->Source.Init(1,1,1,1,TSF_BGRA8,Pixel);LitWhite->SRGB=true;LitWhite->PostEditChange();LitSample->Texture=LitWhite;
    SourceLit->GetExpressionCollection().AddExpression(LitSample);
    auto Scalar=[&](const TCHAR* Key,float Value){auto* P=NewObject<UMaterialExpressionScalarParameter>(SourceLit);P->ParameterName=Key;P->DefaultValue=Value;SourceLit->GetExpressionCollection().AddExpression(P);return P;};
    // Layer original damage inside the opaque hull. Alpha is a colour-layer
    // weight only; it never enters Opacity or duplicates coplanar geometry.
    UMaterialExpressionTextureCoordinate* DamageCoord=nullptr;
    UMaterialExpressionCustom* ProjectionCoord=nullptr;
    if(ProjectionMode==0){DamageCoord=Expression<UMaterialExpressionTextureCoordinate>(SourceLit);DamageCoord->CoordinateIndex=1;}
    else if(ProjectionMode==4)ProjectionCoord=sfc_damage_projection_material::SurfaceCoordinates(SourceLit,White);
    else ProjectionCoord=sfc_damage_projection_material::Coordinates(SourceLit,ProjectionMode==2,ProjectionMode==3);
    auto DamageSample=[&](const TCHAR* Name){auto* T=Expression<UMaterialExpressionTextureSampleParameter2D>(SourceLit);
        T->ParameterName=Name;T->SamplerType=SAMPLERTYPE_Color;T->Texture=LitWhite;T->Coordinates.Connect(0,DamageCoord);return T;};
    auto* DamageWeights=Expression<UMaterialExpressionVectorParameter>(SourceLit);DamageWeights->ParameterName=TEXT("DamageWeights");DamageWeights->DefaultValue=FLinearColor::Black;
    DamageWeights->bUseCustomPrimitiveData=true;DamageWeights->PrimitiveDataIndex=sfc_ue_damage::Transition::PrimitiveDataIndex;
    auto* UseDamage=Scalar(TEXT("UseDamage"),0);
    auto* DamageStrength=Scalar(TEXT("damage_emissive_strength"),1);
    UMaterialExpression* Masks[3];UMaterialExpression* DamageColors[3];UMaterialExpression* DamageEmissions[3];UMaterialExpression* DamageRoughness[3];UMaterialExpression* Relief[3]={};
    for(int32 Level=0;Level<3;++Level){
        UMaterialExpression* Damage=nullptr;UMaterialExpression* DamageSI=nullptr;
        UMaterialExpression* RoughMix=nullptr;int32 DamageAlphaOutput=4,DamageSIOutput=0;
        if(ProjectionMode==0){
        Damage=DamageSample(*FString::Printf(TEXT("DamageTexture%d"),Level));
        auto* Rough=Expression<UMaterialExpressionTextureSampleParameter2D>(SourceLit);
        Rough->ParameterName=*FString::Printf(TEXT("DamageRoughnessTexture%d"),Level);Rough->Texture=White;Rough->SamplerType=SAMPLERTYPE_LinearColor;Rough->Coordinates.Connect(0,DamageCoord);
        auto* BaselineRoughMix=Expression<UMaterialExpressionLinearInterpolate>(SourceLit);BaselineRoughMix->ConstA=.9f;BaselineRoughMix->B.Connect(1,Rough);BaselineRoughMix->Alpha.Connect(0,Scalar(*FString::Printf(TEXT("UseDamageRoughness%d"),Level),0));RoughMix=BaselineRoughMix;
        DamageSI=DamageSample(*FString::Printf(TEXT("DamageEmissionTexture%d"),Level));
        }else{
            auto* Tier=sfc_damage_projection_material::Tier(SourceLit,ProjectionCoord,ProjectionMode==2,ProjectionMode==3,ProjectionMode==4,Level,LitWhite,White);
            Damage=Tier;DamageAlphaOutput=1;DamageSI=Tier;DamageSIOutput=2;
            auto* ProjectedRoughMix=Expression<UMaterialExpressionLinearInterpolate>(SourceLit);ProjectedRoughMix->ConstA=.9f;ProjectedRoughMix->B.Connect(3,Tier);ProjectedRoughMix->Alpha.Connect(0,Scalar(*FString::Printf(TEXT("UseDamageRoughness%d"),Level),0));RoughMix=ProjectedRoughMix;
        }
        auto* Weight=Expression<UMaterialExpressionMultiply>(SourceLit);Weight->B.Connect(0,UseDamage);
        if(ProjectionMode==4){
            // Shift the existing fade weights for later hits, including during repair.
            auto* Age=Expression<UMaterialExpressionCustom>(SourceLit);Age->OutputType=CMOT_Float1;
            sfc_damage_projection_material::Input(Age,TEXT("Blend"),DamageWeights);
            sfc_damage_projection_material::Input(Age,TEXT("Chart"),ProjectionCoord,3);
            Age->Code=FString::Printf(TEXT("float k=Chart.y+%d;return k<.5?Blend.x:k<1.5?Blend.y:k<2.5?Blend.z:0;"),Level);
            Age->RebuildOutputs();Weight->A.Connect(0,Age);
        }else Weight->A.Connect(Level+1,DamageWeights);
        auto* Mask=Expression<UMaterialExpressionMultiply>(SourceLit);Mask->A.Connect(DamageAlphaOutput,Damage);Mask->B.Connect(0,Weight);Masks[Level]=Mask;
        if(ProjectionMode==4){
            auto* Delta=Expression<UMaterialExpressionMultiply>(SourceLit);
            Delta->A.Connect(4,Damage);Delta->B.Connect(0,Mask);Relief[Level]=Delta;
        }
        auto* R=Expression<UMaterialExpressionMultiply>(SourceLit);R->A.Connect(0,RoughMix);R->B.Connect(0,Mask);DamageRoughness[Level]=R;
        auto* Color=Expression<UMaterialExpressionMultiply>(SourceLit);Color->A.Connect(0,Damage);Color->B.Connect(0,Mask);DamageColors[Level]=Color;
        auto* SI=Expression<UMaterialExpressionMultiply>(SourceLit);SI->A.Connect(DamageSIOutput,DamageSI);SI->B.Connect(0,Scalar(*FString::Printf(TEXT("UseDamageEmission%d"),Level),0));
        auto* Boosted=Expression<UMaterialExpressionMultiply>(SourceLit);Boosted->A.Connect(0,SI);Boosted->B.Connect(0,DamageStrength);
        auto* Emission=Expression<UMaterialExpressionMultiply>(SourceLit);Emission->A.Connect(0,Boosted);Emission->B.Connect(0,Mask);DamageEmissions[Level]=Emission;
    }
    auto Sum=[&](UMaterialExpression** Values){auto* A=Expression<UMaterialExpressionAdd>(SourceLit);A->A.Connect(0,Values[0]);A->B.Connect(0,Values[1]);auto* B=Expression<UMaterialExpressionAdd>(SourceLit);B->A.Connect(0,A);B->B.Connect(0,Values[2]);return B;};
    if(ProjectionMode==4){
        auto* N=Expression<UMaterialExpressionCustom>(SourceLit);N->OutputType=CMOT_Float3;
        sfc_damage_projection_material::Input(N,TEXT("DeltaN"),Sum(Relief));
        N->Code=TEXT("return normalize(float3(0,0,1)+DeltaN);");
        N->RebuildOutputs();SourceLit->GetEditorOnlyData()->Normal.Connect(0,N);
    }
    auto* DamageMask=Expression<UMaterialExpressionSaturate>(SourceLit);DamageMask->Input.Connect(0,Sum(Masks));
    auto* BaseWeight=Expression<UMaterialExpressionSubtract>(SourceLit);BaseWeight->ConstA=1;BaseWeight->B.Connect(0,DamageMask);
    auto* Original=Expression<UMaterialExpressionMultiply>(SourceLit);Original->A.Connect(0,LitSample);Original->B.Connect(0,BaseWeight);
    auto* Diffuse=Expression<UMaterialExpressionAdd>(SourceLit);Diffuse->A.Connect(0,Original);Diffuse->B.Connect(0,Sum(DamageColors));
    auto* Tint=NewObject<UMaterialExpressionVectorParameter>(SourceLit);Tint->ParameterName=TEXT("DiffuseTint");Tint->DefaultValue=FLinearColor::White;SourceLit->GetExpressionCollection().AddExpression(Tint);
    auto* TintMultiply=NewObject<UMaterialExpressionMultiply>(SourceLit);TintMultiply->A.Connect(0,Diffuse);TintMultiply->B.Connect(0,Tint);SourceLit->GetExpressionCollection().AddExpression(TintMultiply);
    auto* Strength=NewObject<UMaterialExpressionMultiply>(SourceLit);Strength->A.Connect(0,TintMultiply);Strength->B.Connect(0,Scalar(TEXT("base_multiplier"),1));SourceLit->GetExpressionCollection().AddExpression(Strength);
    SourceLit->GetEditorOnlyData()->BaseColor.Connect(0,Strength);
    auto* RoughSample=NewObject<UMaterialExpressionTextureSampleParameter2D>(SourceLit);
    RoughSample->ParameterName=TEXT("RoughnessTexture");RoughSample->SamplerType=SAMPLERTYPE_LinearColor;RoughSample->Texture=White;
    SourceLit->GetExpressionCollection().AddExpression(RoughSample);
    auto* RoughLerp=NewObject<UMaterialExpressionLinearInterpolate>(SourceLit);
    RoughLerp->A.Connect(0,Scalar(TEXT("roughness"),.6f));RoughLerp->B.Connect(1,RoughSample);
    RoughLerp->Alpha.Connect(0,Scalar(TEXT("UseRoughnessMap"),0));SourceLit->GetExpressionCollection().AddExpression(RoughLerp);
    auto* HullRough=Expression<UMaterialExpressionMultiply>(SourceLit);HullRough->A.Connect(0,RoughLerp);HullRough->B.Connect(0,BaseWeight);
    auto* RoughOutput=Expression<UMaterialExpressionAdd>(SourceLit);RoughOutput->A.Connect(0,HullRough);RoughOutput->B.Connect(0,Sum(DamageRoughness));
    SourceLit->GetEditorOnlyData()->Roughness.Connect(0,RoughOutput);
    SourceLit->GetEditorOnlyData()->Specular.Connect(0,Scalar(TEXT("specular"),.5f));
    SourceLit->GetEditorOnlyData()->Metallic.Connect(0,Scalar(TEXT("metallic"),0));
    auto* Emission=Expression<UMaterialExpressionTextureSampleParameter2D>(SourceLit);
    Emission->ParameterName=TEXT("EmissionTexture");Emission->SamplerType=SAMPLERTYPE_Color;Emission->Texture=LitWhite;
    auto* BaseEmission=Expression<UMaterialExpressionMultiply>(SourceLit);BaseEmission->A.Connect(0,Emission);BaseEmission->B.Connect(0,Scalar(TEXT("UseEmissionMap"),0));
    auto* OriginalEmission=Expression<UMaterialExpressionMultiply>(SourceLit);OriginalEmission->A.Connect(0,BaseEmission);OriginalEmission->B.Connect(0,BaseWeight);
    // Hull levels, gamma, diffuse modulation and tint apply only to the ship illumination map.
    auto* Black=Scalar(TEXT("emissive_black"),0);
    auto* Width=Expression<UMaterialExpressionSubtract>(SourceLit);Width->A.Connect(0,Scalar(TEXT("emissive_white"),1));Width->B.Connect(0,Black);
    auto* SafeWidth=Expression<UMaterialExpressionMax>(SourceLit);SafeWidth->A.Connect(0,Width);SafeWidth->ConstB=.0001f;
    auto* Lift=Expression<UMaterialExpressionSubtract>(SourceLit);Lift->A.Connect(0,OriginalEmission);Lift->B.Connect(0,Black);
    auto* Levels=Expression<UMaterialExpressionDivide>(SourceLit);Levels->A.Connect(0,Lift);Levels->B.Connect(0,SafeWidth);
    auto* Clamped=Expression<UMaterialExpressionSaturate>(SourceLit);Clamped->Input.Connect(0,Levels);
    auto* InverseGamma=Expression<UMaterialExpressionDivide>(SourceLit);InverseGamma->ConstA=1;InverseGamma->B.Connect(0,Scalar(TEXT("emissive_gamma"),1));
    auto* Gamma=Expression<UMaterialExpressionPower>(SourceLit);Gamma->Base.Connect(0,Clamped);Gamma->Exponent.Connect(0,InverseGamma);
    auto* Desaturation=Expression<UMaterialExpressionDesaturation>(SourceLit);Desaturation->Input.Connect(0,Gamma);Desaturation->Fraction.Connect(0,Scalar(TEXT("emissive_desaturation"),0));
    auto* Modulated=Expression<UMaterialExpressionMultiply>(SourceLit);Modulated->A.Connect(0,Desaturation);Modulated->B.Connect(0,Diffuse);
    auto* Modulation=Expression<UMaterialExpressionLinearInterpolate>(SourceLit);Modulation->A.Connect(0,Desaturation);Modulation->B.Connect(0,Modulated);Modulation->Alpha.Connect(0,Scalar(TEXT("emissive_diffuse_modulation"),0));
    auto* EmissiveTint=Expression<UMaterialExpressionVectorParameter>(SourceLit);EmissiveTint->ParameterName=TEXT("EmissiveTint");EmissiveTint->DefaultValue=FLinearColor::White;
    auto* Tinted=Expression<UMaterialExpressionMultiply>(SourceLit);Tinted->A.Connect(0,Modulation);Tinted->B.Connect(0,EmissiveTint);
    // Damage already carries its own gain and coverage. Only master emission controls are shared.
    auto* LitArt=Expression<UMaterialExpressionAdd>(SourceLit);LitArt->A.Connect(0,Tinted);LitArt->B.Connect(0,Sum(DamageEmissions));
    UMaterialExpression* EmissiveResult=LitArt;
    for(const auto& Entry:{TPair<const TCHAR*,float>(TEXT("emissive_strength"),1),TPair<const TCHAR*,float>(TEXT("emissive_enabled"),1)}){
        auto* Multiply=Expression<UMaterialExpressionMultiply>(SourceLit);Multiply->A.Connect(0,EmissiveResult);Multiply->B.Connect(0,Scalar(Entry.Key,Entry.Value));EmissiveResult=Multiply;
    }
    // Preserve directly viewed emission; scale only native ray-traced evaluation.
    // This includes Lumen reflections, not exclusively diffuse GI.
    auto* RayEmission=Expression<UMaterialExpressionMultiply>(SourceLit);
    RayEmission->A.Connect(0,EmissiveResult);
    RayEmission->B.Connect(0,Scalar(TEXT("emissive_raytraced_multiplier"),1));
    auto* EmissionSwitch=Expression<UMaterialExpressionRayTracingQualitySwitch>(SourceLit);
    EmissionSwitch->Normal.Connect(0,EmissiveResult);
    EmissionSwitch->RayTraced.Connect(0,RayEmission);
    SourceLit->GetEditorOnlyData()->EmissiveColor.Connect(0,EmissionSwitch);
    SourceLit->PostEditChange();
    const FString SourceLitFile=FPackageName::LongPackageNameToFilename(SourceLitPath,FPackageName::GetAssetPackageExtension());
    if(!UPackage::SavePackage(SourceLitPackage,SourceLit,*SourceLitFile,SaveArgs))return 5;
    }
    UPackage* LitPackage = CreatePackage(TEXT("/Game/Bridge/FixtureLit"));
    LitPackage->FullyLoad();
    UMaterial* Lit = NewObject<UMaterial>(LitPackage, TEXT("FixtureLit"), RF_Public | RF_Standalone);
    Lit->SetShadingModel(MSM_DefaultLit);
    Lit->TwoSided = true;
    auto* Grey = NewObject<UMaterialExpressionConstant3Vector>(Lit);
    Grey->Constant = FLinearColor(.5f,.5f,.5f);
    Lit->GetExpressionCollection().AddExpression(Grey);
    Lit->GetEditorOnlyData()->BaseColor.Connect(0,Grey);
    Lit->PostEditChange();
    const FString LitFile = FPackageName::LongPackageNameToFilename(TEXT("/Game/Bridge/FixtureLit"),FPackageName::GetAssetPackageExtension());
    if(!UPackage::SavePackage(LitPackage,Lit,*LitFile,SaveArgs)) return 3;
    UPackage* OwnerPackage=CreatePackage(TEXT("/Game/Bridge/OwnerIndex"));OwnerPackage->FullyLoad();
    UMaterial* OwnerMaterial=NewObject<UMaterial>(OwnerPackage,TEXT("OwnerIndex"),RF_Public|RF_Standalone);
    OwnerMaterial->MaterialDomain=MD_PostProcess;OwnerMaterial->BlendableLocation=BL_SceneColorAfterTonemapping;
    OwnerMaterial->bDisablePreExposureScale=true;
    auto* Stencil=NewObject<UMaterialExpressionSceneTexture>(OwnerMaterial);Stencil->SceneTextureId=PPI_CustomStencil;
    OwnerMaterial->GetExpressionCollection().AddExpression(Stencil);
    OwnerMaterial->GetEditorOnlyData()->EmissiveColor.Connect(0,Stencil);OwnerMaterial->PostEditChange();
    const FString OwnerFile=FPackageName::LongPackageNameToFilename(TEXT("/Game/Bridge/OwnerIndex"),FPackageName::GetAssetPackageExtension());
    if(!UPackage::SavePackage(OwnerPackage,OwnerMaterial,*OwnerFile,SaveArgs))return 4;
    UPackage* MapPackage = CreatePackage(TEXT("/Game/BridgeMap"));
    MapPackage->FullyLoad();
    UWorld* World = FindObject<UWorld>(MapPackage, TEXT("BridgeMap"));
    if (!World) World = UWorld::CreateWorld(EWorldType::Editor, false, TEXT("BridgeMap"), MapPackage);
    World->SetFlags(RF_Public | RF_Standalone);
    FString MapFile = FPackageName::LongPackageNameToFilename(TEXT("/Game/BridgeMap"), FPackageName::GetMapPackageExtension());
    const bool Saved = UPackage::SavePackage(MapPackage, World, *MapFile, SaveArgs);
    if (World->IsInitialized()) World->DestroyWorld(false);
    return Saved ? 0 : 2;
#else
    return 1;
#endif
}

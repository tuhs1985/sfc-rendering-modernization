#include "SFCSessionSubsystem.h"
#include "SFCAssetBudget.h"
#include "SFCAppearance.h"
#include "SFCSourceMath.h"
#include "damage_projection_math.h"
#include "ue_texture_origin.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "ImageCore.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "MeshDescription.h"
#include "StaticMeshAttributes.h"
#include "StaticMeshResources.h"
#include "Dom/JsonObject.h"
#include "TextureResource.h"
#include "RHICommandList.h"
#include "RHI.h"
#include "Misc/SecureHash.h"

namespace {
void ApplyMaterialAppearance(UMaterialInstanceDynamic* Material,const FSFCAppearance& A){
    for(const auto* Key:{TEXT("roughness"),TEXT("specular"),TEXT("metallic"),TEXT("base_multiplier"),
                        TEXT("emissive_strength"),TEXT("emissive_raytraced_multiplier"),TEXT("emissive_desaturation"),TEXT("emissive_gamma"),TEXT("emissive_black"),TEXT("emissive_white"),TEXT("damage_emissive_strength")})
        Material->SetScalarParameterValue(Key,A.Number(Key));
    for(const auto* Key:{TEXT("emissive_enabled"),TEXT("emissive_diffuse_modulation")})Material->SetScalarParameterValue(Key,A.Bool(Key)?1:0);
    Material->SetVectorParameterValue(TEXT("DiffuseTint"),FLinearColor(A.Number(TEXT("tint_r")),A.Number(TEXT("tint_g")),A.Number(TEXT("tint_b"))));
    Material->SetVectorParameterValue(TEXT("EmissiveTint"),FLinearColor(A.Number(TEXT("emissive_tint_r")),A.Number(TEXT("emissive_tint_g")),A.Number(TEXT("emissive_tint_b"))));
}
UStaticMesh* BuildGeometry(USFCSessionSubsystem* Outer,const FSFCSceneData& Candidate,const TArray<TObjectPtr<UMaterialInstanceDynamic>>& Materials,bool Diagnostics,bool& ArraysChecked,FString& Error){
    FMeshDescription D; FStaticMeshAttributes A(D); A.Register();
    auto Positions=A.GetVertexPositions(); auto Normals=A.GetVertexInstanceNormals();
    auto Tangents=A.GetVertexInstanceTangents(); auto Signs=A.GetVertexInstanceBinormalSigns();
    const bool Projection=SFCAppearance().Lit()&&SFCAppearance().Choice(TEXT("damage_projection_mode"))!=TEXT("SFC-derived")&&!Candidate.DamageUV.IsEmpty();
    const bool Surface=Projection&&SFCAppearance().Choice(TEXT("damage_projection_mode"))==TEXT("Surface stamps");
    auto Colours=A.GetVertexInstanceColors(); auto UV=A.GetVertexInstanceUVs(); UV.SetNumChannels(Projection?6:Candidate.DamageUV.IsEmpty()?1:2);
    TArray<FVertexInstanceID> Corners;FVector3f ProjectionNormal(0,0,1);
    for(const auto& C:Candidate.Corners) {
        const auto& P=Candidate.Positions[C.Position];
        const FVertexID V=D.CreateVertex(); Positions[V]=FVector3f(sfc_ue_units::Length(-P.Z),sfc_ue_units::Length(P.X),sfc_ue_units::Length(P.Y));
        const auto VI=D.CreateVertexInstance(V); Corners.Add(VI);
        const FVector3f N(-C.Normal.Z,C.Normal.X,C.Normal.Y);
        Normals[VI]=N;
        // No source tangent/normal map is supplied. Deterministic orthogonal basis only.
        Tangents[VI]=FVector3f::CrossProduct(FMath::Abs(N.Z)<.9f?FVector3f(0,0,1):FVector3f(0,1,0),N).GetSafeNormal();
        Signs[VI]=1; Colours[VI]=FVector4f(1,1,1,1); UV.Set(VI,0,C.UV);
        if(!Candidate.DamageUV.IsEmpty())UV.Set(VI,1,Candidate.DamageUV[Corners.Num()-1]);
        if(Surface){
            // Stable source addresses, independent of section sorting or late map arrival.
            const int32 Index=Corners.Num()-1;
            UV.Set(VI,2,FVector2f(float(Index/3),0));
            UV.Set(VI,3,FVector2f(Index%3==0?1.f:0.f,Index%3==1?1.f:0.f));
            UV.Set(VI,4,FVector2f::ZeroVector);UV.Set(VI,5,FVector2f::ZeroVector);
        }
        else if(Projection){
            // Source-rest coordinates and flat geometric normal, independent of
            // smoothed lighting normals, camera and material group boundaries.
            const int32 Index=Corners.Num()-1;
            if(Index%3==0){
                const auto& P0=Candidate.Positions[Candidate.Corners[Index].Position];
                const auto& P1=Candidate.Positions[Candidate.Corners[Index+1].Position];
                const auto& P2=Candidate.Positions[Candidate.Corners[Index+2].Position];
                const auto Face=sfc_ue_damage_projection::normal({P0.X,P0.Y,P0.Z},{P1.X,P1.Y,P1.Z},{P2.X,P2.Y,P2.Z});
                ProjectionNormal=Face.valid?FVector3f(Face.value[0],Face.value[1],Face.value[2]):FVector3f(0,0,1);
            }
            UV.Set(VI,2,FVector2f(P.X,P.Y));UV.Set(VI,3,FVector2f(P.Z,0));
            UV.Set(VI,4,FVector2f(ProjectionNormal.X,ProjectionNormal.Y));UV.Set(VI,5,FVector2f(ProjectionNormal.Z,0));
        }
    }
    UStaticMesh* Mesh=NewObject<UStaticMesh>(Outer);
    Mesh->bSupportRayTracing=true;
    Mesh->bAllowCPUAccess=Diagnostics;
    for(int32 g=0;g<Candidate.Groups.Num();++g) {
        const auto PG=D.CreatePolygonGroup();
        const FName Slot(*FString::Printf(TEXT("SourceGroup%d"),g));
        A.GetPolygonGroupMaterialSlotNames()[PG]=Slot;
        FStaticMaterial MaterialSlot(Materials[g],Slot);
        // Required by UE's streaming metadata query even for resident transient images.
        // Zero density is deliberate: these images have no streamed mips.
        MaterialSlot.UVChannelData=FMeshUVChannelInfo(0.0f);
        Mesh->GetStaticMaterials().Add(MaterialSlot);
        const auto& G=Candidate.Groups[g];
        for(int32 i=G.First;i<G.First+G.Count;i+=3) {
            TArray<FVertexInstanceID,TInlineAllocator<3>> Tri;
            for(int k=0;k<3;++k) Tri.Add(Corners[Candidate.Indices[i+SFCSource::TriangleIndexOffset(k)]]);
            D.CreateTriangle(PG,Tri);
        }
    }
    UStaticMesh::FBuildMeshDescriptionsParams Params;
    Params.bFastBuild=true; Params.bBuildSimpleCollision=false; Params.bCommitMeshDescription=false;
    Params.bMarkPackageDirty=false; Params.bAllowCpuAccess=Diagnostics;
    UStaticMesh::FBuildMeshDescriptionsLODParams LOD;
    LOD.bUseFullPrecisionUVs=true; LOD.bUseHighPrecisionTangentBasis=true; Params.PerLODOverrides.Add(LOD);
    if(!Mesh->BuildFromMeshDescriptions({&D},Params)||!Mesh->GetRenderData()||Mesh->GetBounds().BoxExtent.ContainsNaN()) {
        Error=TEXT("Runtime StaticMesh build failed"); return nullptr;
    }
    if(Diagnostics) {
        const auto& R=Mesh->GetRenderData()->LODResources[0];
        bool OK=R.Sections.Num()==Candidate.Groups.Num();
        for(int g=0;OK&&g<R.Sections.Num();++g) {
            const auto& Section=R.Sections[g]; const auto& G=Candidate.Groups[g];
            OK=Section.NumTriangles*3==static_cast<uint32>(G.Count)&&Section.MaterialIndex==g;
            for(int i=0;OK&&i<G.Count;++i) {
                const uint32 V=R.IndexBuffer.GetIndex(Section.FirstIndex+i);
                const int32 Index=Candidate.Indices[G.First+SFCSource::TriangleIndexOffset(i)];
                const auto& C=Candidate.Corners[Index];
                const auto& Buffer=R.VertexBuffers.StaticMeshVertexBuffer;
                // UE 5.8's build-vertex Init retains the backing UV array's
                // extra channels. Require our six channels, not an exact count.
                if(Surface&&(Buffer.GetNumTexCoords()<6||
                   !Buffer.GetVertexUV(V,2).Equals(FVector2f(float(Index/3),0),1e-6f)||
                   !Buffer.GetVertexUV(V,3).Equals(FVector2f(Index%3==0?1.f:0.f,Index%3==1?1.f:0.f),1e-6f))){
                    Error=FString::Printf(TEXT("Surface address mismatch group=%d source=%d vertex=%u channels=%u uv2=%s uv3=%s"),
                        g,Index,V,Buffer.GetNumTexCoords(),*Buffer.GetVertexUV(V,2).ToString(),*Buffer.GetVertexUV(V,3).ToString());
                    OK=false;break;
                }
                const auto& P=Candidate.Positions[C.Position];
                OK=R.VertexBuffers.PositionVertexBuffer.VertexPosition(V).Equals(FVector3f(sfc_ue_units::Length(-P.Z),sfc_ue_units::Length(P.X),sfc_ue_units::Length(P.Y)),1e-3f)&&
                    R.VertexBuffers.StaticMeshVertexBuffer.GetVertexUV(V,0).Equals(C.UV,1e-6f)&&
                    FVector3f(R.VertexBuffers.StaticMeshVertexBuffer.VertexTangentZ(V)).Equals(FVector3f(-C.Normal.Z,C.Normal.X,C.Normal.Y),.001f);
            }
        }
        if(!OK) { if(Error.IsEmpty())Error=TEXT("Constructed StaticMesh differs from original corner/group data"); return nullptr; }
        ArraysChecked=true;
    }
    return Mesh;
}
}

const FSFCSceneData& USFCSessionSubsystem::Data()const{const auto* A=Assets.Find(PrimaryContent);return A?A->Data:EmptyData;}
UStaticMesh* USFCSessionSubsystem::Mesh()const{const auto* A=Assets.Find(PrimaryContent);return A?A->Mesh.Get():nullptr;}
const TArray<TObjectPtr<UMaterialInstanceDynamic>>& USFCSessionSubsystem::Materials()const{
    const auto* A=Assets.Find(PrimaryContent);return A?A->Materials:Pending.Materials;
}
bool USFCSessionSubsystem::Load(const FString& Filename,bool Diagnostics,FString& Error){
    if(!PrimaryContent.IsEmpty()){Error=TEXT("Primary source already admitted");return false;}
    FSFCSceneData Candidate;if(!LoadSFCScene(Filename,Candidate,Error))return false;
    return Admit(MoveTemp(Candidate),Diagnostics,Error);
}
bool USFCSessionSubsystem::Admit(FSFCSceneData Candidate,bool Diagnostics,FString& Error,bool* RetryImages,bool WarmOnly){
    if(RetryImages)*RetryImages=false;
    const double Start=FPlatformTime::Seconds();
    if((!Session.IsEmpty()&&Candidate.Session!=Session)||Retired.Contains(Candidate.OwnerEpoch)){
        Error=TEXT("Asset belongs to another or retired source session/owner");return false;
    }
    const FSFCRevisionKey Key{Candidate.OwnerEpoch,Candidate.Revision};
    auto RegisterOptionalSurface=[&](){
        if(Candidate.SurfaceLayoutKey.IsEmpty())return;
        FString Reason;
        if(!AdmitSurface(Candidate,Diagnostics,Reason)&&Diagnostics){
            UE_LOG(LogTemp,Warning,TEXT("SFC retaining base material: %s"),*Reason);
        }
    };
    if(WarmOnly){
        // A cache entry never publishes an owner, pose, layout or draw request.
        const auto* Parent=Bindings.Find(Key);
        if(!Parent||Parent->Pid!=Candidate.SourcePid||Parent->Source!=Candidate.SourceIdentity||
            Parent->Model!=Candidate.ModelIdentity||Parent->Fragment.IsValid()||Candidate.FragmentRelationship.IsValid())return false;
    }
    if(const auto* Existing=Bindings.Find(Key);Existing&&!WarmOnly){
        if(Existing->Content!=Candidate.Content||Existing->Pid!=Candidate.SourcePid||Existing->Model!=Candidate.ModelIdentity||Existing->Source!=Candidate.SourceIdentity){
            Error=TEXT("Immutable source binding changed");return false;
        }
        RegisterOptionalSurface();
        return true;
    }
    const auto* ExistingAsset=Assets.Find(Candidate.Content);
    uint64 Added=0;
    if(!ExistingAsset){
        auto RetainedTexture=[&](const FString& ImageKey)->UTexture2D*{
            const auto* Existing=Textures.Find(ImageKey);
            auto* Texture=Existing?Existing->Get():nullptr;
            return IsValid(Texture)&&Texture->GetResource()?Texture:nullptr;
        };
        // A snapshot only authorizes omitting the read. Recheck the exact
        // admitted descriptor and its live resource here on the game thread.
        auto Available=[&](const auto& Images,bool Roughness){
            for(const auto& Pair:Images){
                const auto& Image=Pair.Value;
                if(Image.Pixels.IsEmpty()&&(!Image.CanonicalFile||!TextureDescriptors||
                   !TextureDescriptors->Contains(Image.DescriptorIdentity(Roughness))||
                   !RetainedTexture(Image.TextureIdentity(Roughness))))return false;
            }
            return true;
        };
        if(!Available(Candidate.Images,false)||!Available(Candidate.RoughnessImages,true)||!Available(Candidate.EmissionImages,false)){
            if(RetryImages)*RetryImages=true;
            Error=TEXT("Retained image no longer available");return false;
        }
        Added=Candidate.Positions.GetAllocatedSize()+Candidate.Corners.GetAllocatedSize()+Candidate.Indices.GetAllocatedSize()+Candidate.Groups.GetAllocatedSize()+Candidate.DamageUV.GetAllocatedSize();
        for(const auto& Pair:Candidate.Images)if(!RetainedTexture(Pair.Value.TextureIdentity()))Added+=Pair.Value.Pixels.Num();
        for(const auto& Pair:Candidate.RoughnessImages)if(!RetainedTexture(Pair.Value.TextureIdentity(true)))Added+=Pair.Value.Pixels.Num();
        const auto& Budget=SFCAssetBudget();
        if(!Budget.Valid||(Budget.source_session_bytes&&(Added>Budget.source_session_bytes||RetainedBytes>Budget.source_session_bytes-Added))){Error=TEXT("Retained source asset byte budget");return false;}
        UMaterialInterface* Base=LoadObject<UMaterialInterface>(nullptr,SFCAppearance().Lit()?TEXT("/Game/Bridge/SourceLit.SourceLit"):TEXT("/Game/Bridge/SourceColour.SourceColour"));
        if(!Base){Error=TEXT("Missing cooked source material");return false;}
        TArray<int64> GroupKeys;
        for(int32 Index=0;Index<Candidate.Groups.Num();++Index){
            double Tag=Index;
            if(Candidate.Groups[Index].OriginalAssociation.IsValid())Candidate.Groups[Index].OriginalAssociation->TryGetNumberField(TEXT("group"),Tag);
            if(!FMath::IsFinite(Tag)||Tag<0||Tag>UINT32_MAX||Tag!=FMath::FloorToDouble(Tag)||GroupKeys.Contains(int64(Tag))){Error=TEXT("Invalid original material group identity");return false;}
            GroupKeys.Add(int64(Tag));
        }
        const auto* CachedSlots=GeometryGroups.Find(Candidate.GeometryContent);
        if(CachedSlots){
            if(CachedSlots->Num()!=GroupKeys.Num()){Error=TEXT("Geometry group layout changed without new geometry");return false;}
            for(int64 Tag:GroupKeys)if(!CachedSlots->Contains(Tag)){Error=TEXT("Geometry group identity changed without new geometry");return false;}
        }
        Pending=FSFCRetainedAsset();
        TMap<FString,UTexture2D*> Images,Maps,EmissionImages,NewTextures;
        const FString Sampling=SFCAppearance().Lit()?SFCAppearance().Choice(TEXT("quality_sampling")):TEXT("Original");
        const int32 Anisotropy=Sampling==TEXT("Anisotropic 16x")?16:Sampling==TEXT("Anisotropic 8x")?8:Sampling==TEXT("Anisotropic 4x")?4:1;
        auto Upload=[&](const FSFCSceneData::FImage& I,bool Roughness)->UTexture2D*{
            const FString ImageKey=I.TextureIdentity(Roughness);
            if(auto* Cached=RetainedTexture(ImageKey))return Cached;
            if(I.Pixels.IsEmpty()){Error=TEXT("Missing image pixels");return nullptr;}
            UTexture2D* T=nullptr;
            if(auto* New=NewTextures.Find(ImageKey))T=*New;
            else{
                T=UTexture2D::CreateTransient(I.Width,I.Height,PF_B8G8R8A8);
                if(!T||!T->GetPlatformData()){Error=TEXT("Texture allocation failed");return nullptr;}
                Pending.Images.Add(T);
                T->SRGB=!Roughness&&SFCAppearance().Lit();T->NeverStream=true;T->Filter=(SFCAppearance().Lit()&&SFCAppearance().Choice(TEXT("filter"))==TEXT("Bilinear"))?TF_Bilinear:TF_Nearest;T->AddressX=TA_Wrap;T->AddressY=TA_Wrap;
                auto& Mip=T->GetPlatformData()->Mips[0];void* Dest=Mip.BulkData.Lock(LOCK_READ_WRITE);
                const bool Uploaded=sfc_ue_texture::upload_rows(I.Pixels.GetData(),I.Pixels.Num(),I.Width,I.Height,
                    Dest,size_t(I.Width)*I.Height*4,size_t(I.Width)*4);
                Mip.BulkData.Unlock();
                if(!Uploaded){Error=TEXT("Invalid UE texture upload extent");return nullptr;}
                // Work on the oriented upload copy. Numeric lookup tables never enter this path.
                const bool Filtered=Sampling!=TEXT("Original")&&(I.Width>1||I.Height>1);
                if(Filtered){
                    auto& Levels=T->GetPlatformData()->Mips;
                    const auto Gamma=T->SRGB?EGammaSpace::sRGB:EGammaSpace::Linear;
                    int32 W=I.Width,H=I.Height;
                    while(W>1||H>1){
                        const int32 NextW=FMath::Max(1,W/2),NextH=FMath::Max(1,H/2);
                        auto& Prev=Levels.Last();
                        auto* Next=new FTexture2DMipMap(NextW,NextH,1);
                        Levels.Add(Next);
                        void* From=Prev.BulkData.Lock(LOCK_READ_ONLY);
                        Next->BulkData.Lock(LOCK_READ_WRITE);
                        void* To=Next->BulkData.Realloc(int64(NextW)*NextH*4);
                        FImageCore::ResizeImage(FImageView(From,W,H,1,ERawImageFormat::BGRA8,Gamma),
                            FImageView(To,NextW,NextH,1,ERawImageFormat::BGRA8,Gamma));
                        Next->BulkData.Unlock();Prev.BulkData.Unlock();
                        W=NextW;H=NextH;
                    }
                    T->Filter=TF_Trilinear;
                }
                T->UpdateResource();
                if(Filtered&&T->GetResource()){
                    auto* Resource=T->GetResource();
                    ENQUEUE_RENDER_COMMAND(SFCMipSampler)([Resource,Anisotropy](FRHICommandListImmediate&){
                        const auto Mode=Anisotropy>1?SF_AnisotropicLinear:SF_Trilinear;
                        Resource->SamplerStateRHI=RHICreateSamplerState(FSamplerStateInitializerRHI(Mode,AM_Wrap,AM_Wrap,AM_Wrap,0,Anisotropy));
                        Resource->DeferredPassSamplerStateRHI=Resource->SamplerStateRHI;
                    });
                }
                NewTextures.Add(ImageKey,T);
            }
            return T;
        };
        for(const auto& Pair:Candidate.Images){auto* T=Upload(Pair.Value,false);if(!T){Pending=FSFCRetainedAsset();return false;}Images.Add(Pair.Key,T);}
        for(const auto& Pair:Candidate.RoughnessImages){auto* T=Upload(Pair.Value,true);if(!T){Pending=FSFCRetainedAsset();return false;}Maps.Add(Pair.Key,T);}
        if(SFCAppearance().Lit())for(const auto& Pair:Candidate.EmissionImages){
            const auto ImageKey=Pair.Value.TextureIdentity();
            const uint64 Extra=RetainedTexture(ImageKey)||NewTextures.Contains(ImageKey)?0:uint64(Pair.Value.Pixels.Num());
            if(Budget.source_session_bytes&&(Extra>Budget.source_session_bytes-Added||RetainedBytes>Budget.source_session_bytes-Added-Extra))continue;
            const FString PreviousError=Error;
            if(auto* T=Upload(Pair.Value,false)){EmissionImages.Add(Pair.Key,T);Added+=Extra;}
            else Error=PreviousError; // Optional map cannot remove the base ship.
        }
        Pending.Materials.SetNum(Candidate.Groups.Num());
        Pending.IlluminationKeys.SetNumZeroed(Candidate.Groups.Num());
        for(int32 Index=0;Index<Candidate.Groups.Num();++Index){
            const auto& G=Candidate.Groups[Index];
            auto* Material=UMaterialInstanceDynamic::Create(Base,this);
            if(!Material){Error=TEXT("Material allocation failed");Pending=FSFCRetainedAsset();return false;}
            Material->SetTextureParameterValue(TEXT("SourceTexture"),Images.FindChecked(G.Image));
            const auto& Appearance=SFCAppearance();
            if(Appearance.Lit()){
                if(Appearance.Bool(TEXT("roughness_map_enabled"))){
                    if(auto* Map=Maps.Find(G.Image)){Material->SetTextureParameterValue(TEXT("RoughnessTexture"),*Map);Material->SetScalarParameterValue(TEXT("UseRoughnessMap"),1);}
                }
                ApplyMaterialAppearance(Material,Appearance);
                const auto* Emission=EmissionImages.Find(G.EmissionImage);
                Material->SetScalarParameterValue(TEXT("UseEmissionMap"),Emission?1:0);
                if(Emission)Material->SetTextureParameterValue(TEXT("EmissionTexture"),*Emission);
            }
            // A retained mesh keeps its original section slots. Material-only
            // revisions may enumerate groups differently; bind by source ID.
            const int32 Slot=CachedSlots?CachedSlots->Find(GroupKeys[Index]):Index;
            Pending.Materials[Slot]=Material;
            if(EmissionImages.Contains(G.EmissionImage))
                Pending.IlluminationKeys[Slot]=GetTypeHash(G.EmissionImage)|1u;
        }
        const auto* CachedGeometry=Geometry.Find(Candidate.GeometryContent);
        UStaticMesh* Built=CachedGeometry?CachedGeometry->Get():BuildGeometry(this,Candidate,Pending.Materials,Diagnostics,ArraysChecked,Error);
        if(!Built){Pending=FSFCRetainedAsset();return false;}
        Pending.Mesh=Built;
        if(!CachedGeometry){Geometry.Add(Candidate.GeometryContent,Built);GeometryGroups.Add(Candidate.GeometryContent,MoveTemp(GroupKeys));++AssetBuilds;}
        for(const auto& Pair:NewTextures){Textures.Add(Pair.Key,Pair.Value);++ImageBuilds;}
        // Copy only when another worker still holds the prior immutable view.
        auto Publish=[&](auto& Descriptors,const auto& Uploaded,bool Roughness){
            for(auto& Pair:Descriptors){
                auto& Image=Pair.Value;
                Image.Pixels.Empty();
                if(!Image.CanonicalFile||!Uploaded.Contains(Pair.Key))continue;
                const FString Identity=Image.DescriptorIdentity(Roughness);
                if(TextureDescriptors&&TextureDescriptors->Contains(Identity))continue;
                if(!TextureDescriptors)TextureDescriptors=MakeShared<TSet<FString>,ESPMode::ThreadSafe>();
                else if(!TextureDescriptors.IsUnique())TextureDescriptors=MakeShared<TSet<FString>,ESPMode::ThreadSafe>(*TextureDescriptors);
                TextureDescriptors->Add(Identity);
            }
        };
        Publish(Candidate.Images,Images,false);
        Publish(Candidate.RoughnessImages,Maps,true);
        Publish(Candidate.EmissionImages,EmissionImages,false);
        // Layout data belongs to the revision binding, never the first asset sharing this content.
        auto UVs=MoveTemp(Candidate.SurfaceUV);
        auto Regions=MoveTemp(Candidate.SurfaceRegions);
        Pending.Data=Candidate;Pending.Data.SurfaceLayoutKey.Empty();
        Candidate.SurfaceUV=MoveTemp(UVs);Candidate.SurfaceRegions=MoveTemp(Regions);
        Assets.Add(Candidate.Content,MoveTemp(Pending));Pending=FSFCRetainedAsset();
        ++MaterialBuilds;RetainedBytes+=Added;
    }
    if(WarmOnly)return true;
    FSFCAssetBinding Binding;Binding.Content=Candidate.Content;Binding.PacketHash=Candidate.PacketHash;
    Binding.Owner=Candidate.OwnerEpoch;Binding.Revision=Candidate.Revision;Binding.Pid=Candidate.SourcePid;
    Binding.Model=Candidate.ModelIdentity;Binding.Source=Candidate.SourceIdentity;Binding.InitialFrame=Candidate.Frames[0];Binding.Fragment=Candidate.FragmentRelationship;
    Binding.FixedBreakDamageFamily=Candidate.FixedBreakDamageFamily;Binding.DamageProjection=Candidate.DamageProjection;
    Bindings.Add(Key,MoveTemp(Binding));
    if(Session.IsEmpty())Session=Candidate.Session;if(PrimaryContent.IsEmpty())PrimaryContent=Candidate.Content;
    RegisterOptionalSurface();
    ++AssetAdmissions;PreparationSeconds=FPlatformTime::Seconds()-Start;TotalPreparationSeconds+=PreparationSeconds;return true;
}
UTexture2D* USFCSessionSubsystem::SurfaceMap(const FString& LayoutKey)const{
    const auto* Found=SurfaceMaps.Find(LayoutKey);
    return Found?Found->Get():nullptr;
}

UTexture2D* USFCSessionSubsystem::DamageLookup(const FString& Key,int32 Plane)const{
    const auto* ID=Plane<0?LookupKeys.Find(Key):CardKeys.Find(Key);
    if(!ID)return nullptr;
    const auto* Texture=LookupTextures.Find(*ID+FString::FromInt(Plane));
    return Texture?Texture->Get():nullptr;
}

bool USFCSessionSubsystem::AdmitSurface(const FSFCSceneData& Candidate,bool Diagnostics,FString& Error,bool* Deferred){
    if(Deferred)*Deferred=false;
    auto Reject=[&](const TCHAR* Reason){Error=Reason;return false;};
    auto* Bound=Bindings.Find(FSFCRevisionKey{Candidate.OwnerEpoch,Candidate.Revision});
    const auto* Base=Bound?Assets.Find(Bound->Content):nullptr;
    if(!Base||Session!=Candidate.Session||Retired.Contains(Candidate.OwnerEpoch)||
       Bound->Pid!=Candidate.SourcePid||Bound->Model!=Candidate.ModelIdentity||Bound->Source!=Candidate.SourceIdentity||
       Bound->Content!=Candidate.Content||Bound->PacketHash!=Candidate.PacketHash||Base->Data.GeometryContent!=Candidate.GeometryContent)
        return Reject(TEXT("Surface update does not match retained source binding"));

    const auto& Key=Candidate.SurfaceLayoutKey;
    const int32 Count=Base->Data.Corners.Num();
    if(!SFCAppearance().Lit()||SFCAppearance().Choice(TEXT("damage_projection_mode"))!=TEXT("Surface stamps")||
       !Candidate.DamageProjection.Qualified||Key.Len()!=64||Count<=0||Count%3||Base->Data.DamageUV.Num()!=Count||
       Candidate.SurfaceUV.Num()!=Count||Candidate.SurfaceRegions.Num()!=Count)
        return Reject(TEXT("Unqualified surface layout or corner count"));
    for(TCHAR C:Key)if(!FChar::IsHexDigit(C))return Reject(TEXT("Invalid surface layout key"));
    int64 Root=Bound->Owner;
    if((Bound->Fragment.IsValid()&&!Bound->Fragment->TryGetNumberField(TEXT("parent_owner_epoch"),Root))||
       Root!=Candidate.DamageProjection.RootOwner)
        return Reject(TEXT("Surface update belongs to a different damage root"));
    // Group sorting may change triangle order, but each face must still index
    // the same three source corners used for its address and barycentrics.
    const auto& Indices=Base->Data.Indices;
    if(Indices.Num()%3)return Reject(TEXT("Incomplete surface triangle"));
    for(int32 I=0;I<Indices.Num();I+=3){
        const int32 First=Indices[I];
        if(First%3||Indices[I+1]!=First+1||Indices[I+2]!=First+2)
            return Reject(TEXT("Incompatible surface corner order"));
    }
    for(int32 I=0;I<Count;++I){
        const int32 Region=Candidate.SurfaceRegions[I];
        // Projected corners can lie outside the atlas. The pixel mask clips
        // those regions after interpolation, so do not clamp valid UVs here.
        if(Candidate.SurfaceUV[I].ContainsNaN()||Region< -1||Region>2||Region!=Candidate.SurfaceRegions[I-I%3])
            return Reject(TEXT("Invalid surface UV or inconsistent face region"));
    }
    // A reused layout key must describe the same raw geometry and texels.
    const FString Signature=Candidate.GeometryContent+
        FSHA1::HashBuffer(Candidate.SurfaceUV.GetData(),uint64(Count)*sizeof(FVector2f)).ToString()+
        FSHA1::HashBuffer(Candidate.SurfaceRegions.GetData(),uint64(Count)*sizeof(int32)).ToString();
    if(!Candidate.LookupHash.IsEmpty()){
        // All file reads and SHA validation have completed on the worker.
        bool Uploaded=false;
        auto Upload=[&](const FString& ID,int32 Plane,int32 W,int32 H,const TArray<uint8>& Blob){
            const FString CacheKey=ID+FString::FromInt(Plane);
            if(const auto* Cached=LookupTextures.Find(CacheKey))
                return (*Cached)->GetSizeX()==W&&(*Cached)->GetSizeY()==H;
            if(Deferred&&Uploaded){*Deferred=true;return false;}
            const bool Table=Plane<0;
            const int64 Bytes=int64(W)*H*(Table?8:4);
            const int64 Offset=Table?0:Bytes*Plane;
            const auto& Budget=SFCAssetBudget();
            if(!Budget.Valid||W<=0||H<=0||W>1024||H>4096||Offset+Bytes>Blob.Num()||
               uint64(Bytes)>Budget.decoded_image_bytes||(Budget.source_session_bytes&&
               (uint64(Bytes)>Budget.source_session_bytes||RetainedBytes>Budget.source_session_bytes-uint64(Bytes))))return false;
            auto* Tex=UTexture2D::CreateTransient(W,H,Table?PF_A16B16G16R16:PF_B8G8R8A8);
            if(!Tex||!Tex->GetPlatformData()||Tex->GetPlatformData()->Mips.Num()!=1)return false;
            Tex->SRGB=!Table&&Plane%3!=2;Tex->NeverStream=true;Tex->Filter=Table?TF_Nearest:TF_Bilinear;
            Tex->AddressX=TA_Clamp;Tex->AddressY=TA_Clamp;
            auto& Data=Tex->GetPlatformData()->Mips[0].BulkData;
            if(Data.GetBulkDataSize()!=Bytes)return false;
            void* Ptr=Data.Lock(LOCK_READ_WRITE);
            if(Ptr)FMemory::Memcpy(Ptr,Blob.GetData()+Offset,Bytes);
            Data.Unlock();
            if(!Ptr)return false;
            Tex->UpdateResource();
            if(!Tex->GetResource())return false;
            LookupTextures.Add(CacheKey,Tex);RetainedBytes+=Bytes;Uploaded=true;
            return true;
        };
        if(!Upload(Candidate.LookupHash,-1,Candidate.LookupWidth,Candidate.LookupHeight,Candidate.LookupBytes))
            return Reject(TEXT("Damage lookup upload failed"));
        if(!Candidate.CardHash.IsEmpty())for(int32 Plane=0;Plane<9;++Plane)
            if(!Upload(Candidate.CardHash,Plane,1024,1024,Candidate.CardBytes)){
                if(Deferred&&*Deferred)return false;
                return Reject(TEXT("Damage artwork upload failed"));
            }
    }
    if(SurfaceMap(Key)){
        if(SurfaceSignatures.FindRef(Key)!=Signature)return Reject(TEXT("Conflicting surface layout key"));
    }else{
        constexpr uint32 Width=256;
        const uint32 Height=(uint32(Count)+Width-1)/Width;
        const uint64 Bytes=uint64(Width)*Height*sizeof(FVector4f);
        const uint32 MaxDimension=GetMax2DTextureDimension();
        const auto& Budget=SFCAssetBudget();
        if(!Budget.Valid||Width>MaxDimension||Height>MaxDimension||Bytes>Budget.decoded_image_bytes||
           (Budget.source_session_bytes&&(Bytes>Budget.source_session_bytes||RetainedBytes>Budget.source_session_bytes-Bytes)))
            return Reject(TEXT("Surface map exceeds texture extent or asset budget"));

        auto* Texture=UTexture2D::CreateTransient(Width,Height,PF_A32B32G32R32F);
        if(!Texture||!Texture->GetPlatformData()||Texture->GetPlatformData()->Mips.Num()!=1)
            return Reject(TEXT("Surface map allocation failed"));
        Texture->SRGB=false;Texture->NeverStream=true;Texture->Filter=TF_Nearest;
        Texture->AddressX=TA_Clamp;Texture->AddressY=TA_Clamp;
        auto& Bulk=Texture->GetPlatformData()->Mips[0].BulkData;
        if(Bulk.GetBulkDataSize()!=int64(Bytes))return Reject(TEXT("Invalid surface map allocation extent"));
        auto* Pixels=static_cast<FVector4f*>(Bulk.Lock(LOCK_READ_WRITE));
        if(Pixels){
            for(int32 I=0;I<Count;++I){
                const auto& UV=Candidate.SurfaceUV[I];
                Pixels[I]=FVector4f(UV.X,UV.Y,float(Candidate.SurfaceRegions[I]),1);
            }
            for(uint32 I=uint32(Count);I<Width*Height;++I)Pixels[I]=FVector4f(0,0,-1,1);
        }
        Bulk.Unlock();
        if(!Pixels)return Reject(TEXT("Surface map upload failed"));
        Texture->UpdateResource();
        if(!Texture->GetResource())return Reject(TEXT("No surface map rendering resource"));
        SurfaceMaps.Add(Key,Texture);SurfaceSignatures.Add(Key,Signature);RetainedBytes+=Bytes;
    }
    Bound->DamageProjection=Candidate.DamageProjection;
    if(!Candidate.LookupHash.IsEmpty())LookupKeys.Add(Key,Candidate.LookupHash);
    if(!Candidate.CardHash.IsEmpty())CardKeys.Add(Key,Candidate.CardHash);
    // Only descriptors of successfully uploaded immutable surfaces may skip disk reads.
    for(const FString& Hash:{Candidate.LookupHash,Candidate.CardHash}){
        if(Hash.IsEmpty())continue;
        const FString ID=TEXT("surface:")+Hash;
        if(TextureDescriptors&&TextureDescriptors->Contains(ID))continue;
        if(!TextureDescriptors)TextureDescriptors=MakeShared<TSet<FString>,ESPMode::ThreadSafe>();
        else if(!TextureDescriptors.IsUnique())TextureDescriptors=MakeShared<TSet<FString>,ESPMode::ThreadSafe>(*TextureDescriptors);
        TextureDescriptors->Add(ID);
    }
    Bound->SurfaceLayoutKey=Key;
    if(Diagnostics)UE_LOG(LogTemp,Display,TEXT("SFC surface bound owner=%lld revision=%lld corners=%d maps=%d"),
        Bound->Owner,Bound->Revision,Count,SurfaceMaps.Num());
    return true;
}

const FSFCAssetBinding* USFCSessionSubsystem::Binding(int64 Owner,int64 Revision,int64 Model,int64 Source)const{
    if(Retired.Contains(Owner))return nullptr;
    const auto* Result=Bindings.Find(FSFCRevisionKey{Owner,Revision});
    return Result&&Result->Model==Model&&Result->Source==Source?Result:nullptr;
}
void USFCSessionSubsystem::Retire(int64 Owner){
    Retired.Add(Owner);
    for(auto It=Bindings.CreateIterator();It;++It)if(It.Key().Owner==Owner)It.RemoveCurrent();
}
void USFCSessionSubsystem::Deinitialize(){
    SurfaceMaps.Empty();SurfaceSignatures.Empty();LookupTextures.Empty();LookupKeys.Empty();CardKeys.Empty();
    DamagePrimary.Empty();DamageCompanion.Empty();DamageRoughness.Empty();DamageGeneration=0;DamagePreparationSeconds=0;
    PreparedDamageChannels=GeneratedDamageChannels=0;DamageHashes.Empty();
    LiveReader.Reset();Bindings.Empty();Retired.Empty();Assets.Empty();Geometry.Empty();GeometryGroups.Empty();TextureDescriptors.Reset();Textures.Empty();Pending=FSFCRetainedAsset();
    Session.Empty();PrimaryContent.Empty();RetainedBytes=0;ArraysChecked=false;Super::Deinitialize();
}

void USFCSessionSubsystem::ApplyLiveAppearance(uint32 Changes){
    const auto& A=SFCAppearance();if(!A.Lit())return;
    if(Changes&2)for(auto& Pair:Assets)for(const auto& Entry:Pair.Value.Materials){
        auto* Material=Entry.Get();if(!Material)continue;
        ApplyMaterialAppearance(Material,A);
    }
    if(Changes&8){
        const bool Bilinear=A.Choice(TEXT("filter"))==TEXT("Bilinear");
        for(auto& Pair:Textures){auto* T=Pair.Value.Get();if(!T)continue;
            if(T->GetPlatformData()&&T->GetPlatformData()->Mips.Num()>1)continue;
            T->Filter=Bilinear?TF_Bilinear:TF_Nearest;
            if(auto* Resource=T->GetResource()){
                // UE's RefreshSamplerStates reuses its construction-time filter.
                // These resident single-mip textures use wrap/zero bias; update
                // only their public RHI samplers, never upload image bytes again.
                ENQUEUE_RENDER_COMMAND(SFCUpdateAppearanceSampler)([Resource,Bilinear](FRHICommandListImmediate&){
                    Resource->SamplerStateRHI=RHICreateSamplerState(FSamplerStateInitializerRHI(Bilinear?SF_Bilinear:SF_Point,AM_Wrap,AM_Wrap,AM_Wrap,0,1));
                    Resource->DeferredPassSamplerStateRHI=Resource->SamplerStateRHI;
                });
            }
        }
        // Sampler contents changed, not uniform layout: preserve existing buffers
        // and cached draw commands, as required by the UE material API contract.
        for(auto& Pair:Assets)for(const auto& Entry:Pair.Value.Materials)if(Entry)Entry->RecacheUniformExpressions(false);
    }
}

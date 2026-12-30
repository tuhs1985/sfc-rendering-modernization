#include "SFCSceneData.h"
#include "SFCAssetBudget.h"
#include "RHIGlobals.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "Serialization/Archive.h"
#include "Windows/WindowsHWrapper.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include <bcrypt.h>
#include "Windows/HideWindowsPlatformTypes.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
namespace {
using Values=TArray<TSharedPtr<FJsonValue>>;
bool Numbers(const TSharedPtr<FJsonValue>& V, int32 Count, TArray<double>& Out) {
    const Values* A=nullptr; Out.Reset();
    if(!V.IsValid() || !V->TryGetArray(A) || A->Num()!=Count) return false;
    for(const auto& E:*A) { double N; if(!E->TryGetNumber(N)||!FMath::IsFinite(N)) return false; Out.Add(N); }
    return true;
}
bool Matrix(const TSharedPtr<FJsonObject>& O,const TCHAR* Key,SFCSource::Matrix& M,bool Affine) {
    const Values* A=nullptr; if(!O->TryGetArrayField(Key,A)||A->Num()!=4) return false;
    for(int r=0;r<4;++r) { TArray<double> V; if(!Numbers((*A)[r],4,V)) return false; for(int c=0;c<4;++c) M[r][c]=V[c]; }
    return !Affine||SFCSource::ValidAffine(M);
}
bool Integer(const TSharedPtr<FJsonObject>& O,const TCHAR* Key,int64& N) {
    double V; if(!O->TryGetNumberField(Key,V)||!FMath::IsFinite(V)||V<0||V>9007199254740991.0||V!=FMath::FloorToDouble(V)) return false;
    N=static_cast<int64>(V); return true;
}
bool Index(double N,int32 Limit) { return N>=0&&N<Limit&&N==FMath::FloorToDouble(N); }
}
bool LoadSFCScene(const FString& Filename,FSFCSceneData& Out,FString& Error,bool MetadataOnly) {
    FSFCImageReadStats Stats;
    return LoadSFCPreparedScene(Filename,Out,Error,MetadataOnly,{},Stats);
}
FString FSFCSceneData::FImage::TextureIdentity(bool Roughness)const{
    // Equal decoded bytes do not imply the same 2D view (e.g. 2x2 vs 1x4).
    return FString::Printf(TEXT("%s:%dx%d:BGRA8:%s"),*DecodedHash,Width,Height,Roughness?TEXT("roughness-linear"):TEXT("source"));
}
FString FSFCSceneData::FImage::DescriptorIdentity(bool Roughness)const{
    return TextureIdentity(Roughness)+TEXT(":")+OriginalHash;
}
bool LoadSFCPreparedScene(const FString& Filename,FSFCSceneData& Out,FString& Error,bool MetadataOnly,
                          const FSFCTextureSnapshot& Retained,FSFCImageReadStats& Stats,const FString* Resident){
    // Fresh temporary means a failed admission never mutates a retained asset.
    FSFCSceneData S;
    auto Fail=[&](const TCHAR* Why) { Error=Why; return false; };
    const auto& Budget=SFCAssetBudget();if(!Budget.Valid)return Fail(TEXT("Invalid source preparation budget"));
    if(Resident&&!MetadataOnly)return false;
    const int64 Size=Resident?Resident->Len():IFileManager::Get().FileSize(*Filename);
    if(Size<=0||uint64(Size)>Budget.definition_bytes) return Fail(TEXT("Missing or oversized source scene"));
    const double JsonStart=FPlatformTime::Seconds();
    FString Text; TSharedPtr<FJsonObject> O;
    if(Resident)Text=*Resident;
    if((!Resident&&!FFileHelper::LoadFileToString(Text,*Filename))||!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),O)||!O.IsValid()) return Fail(TEXT("Invalid source JSON"));
    if(O->HasField(TEXT("asset_reference"))){
        FString Reference;
        if(!O->TryGetStringField(TEXT("asset_reference"),Reference)||Reference.IsEmpty()||Reference!=FPaths::GetCleanFilename(Reference)||
           Reference.Contains(TEXT(":"))||Reference==TEXT("..")||Reference==TEXT("."))return Fail(TEXT("Invalid local asset reference"));
        if(!MetadataOnly){
            const FString Path=FPaths::GetPath(Filename)/Reference;TSharedPtr<FJsonObject> Base;
            const int64 BaseSize=IFileManager::Get().FileSize(*Path);
            if(BaseSize<=0||uint64(BaseSize)>Budget.definition_bytes||!FFileHelper::LoadFileToString(Text,*Path)||
               !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Base)||!Base.IsValid()||Base->HasField(TEXT("asset_reference")))return Fail(TEXT("Missing or nested local asset definition"));
            const TSharedPtr<FJsonObject> *BaseAsset=nullptr,*CurrentAsset=nullptr;FString BaseSession,CurrentSession,BaseContent,CurrentContent;
            if(!Base->TryGetObjectField(TEXT("asset"),BaseAsset)||!O->TryGetObjectField(TEXT("asset"),CurrentAsset)||
               !(*BaseAsset)->TryGetStringField(TEXT("content"),BaseContent)||!(*CurrentAsset)->TryGetStringField(TEXT("content"),CurrentContent)||BaseContent!=CurrentContent||
               !Base->TryGetStringField(TEXT("session"),BaseSession)||!O->TryGetStringField(TEXT("session"),CurrentSession)||BaseSession!=CurrentSession)return Fail(TEXT("Cross-associated local asset reference"));
            for(const TCHAR* Field:{TEXT("positions"),TEXT("corners"),TEXT("indices"),TEXT("groups"),TEXT("images")}){
                const auto Value=Base->TryGetField(Field);if(!Value.IsValid())return Fail(TEXT("Incomplete referenced geometry"));O->SetField(Field,Value);
            }
            if(auto Rough=Base->TryGetField(TEXT("ue_roughness"));Rough.IsValid())O->SetField(TEXT("ue_roughness"),Rough);
            for(const TCHAR* Field:{TEXT("damage_uv"),TEXT("damage_mapping_policy"),TEXT("ue_surface_damage")})if(auto V=Base->TryGetField(Field);V.IsValid())O->SetField(Field,V);
            for(const TCHAR* Field:{TEXT("ue_emission"),TEXT("ue_emission_policy"),TEXT("ue_image_pack")})
                if(auto Value=Base->TryGetField(Field);Value.IsValid())O->SetField(Field,Value);
        }
    }
    Stats.JsonSeconds+=FPlatformTime::Seconds()-JsonStart;
    FString Schema; const TSharedPtr<FJsonObject>* Asset=nullptr;
    if(!O->TryGetStringField(TEXT("proof_schema"),Schema)||Schema!=TEXT("sfc.ue5.offline-proof.v1")||
       !O->TryGetStringField(TEXT("session"),S.Session)||S.Session.IsEmpty()||
       !O->TryGetStringField(TEXT("source_packet_sha256"),S.PacketHash)||S.PacketHash.Len()!=64||
       !Integer(O,TEXT("owner_epoch"),S.OwnerEpoch)||!S.OwnerEpoch||!O->TryGetObjectField(TEXT("asset"),Asset)||
       !(*Asset)->TryGetStringField(TEXT("content"),S.Content)||S.Content.Len()!=64||
       !(*Asset)->TryGetStringField(TEXT("model"),S.ModelName)||!Integer(*Asset,TEXT("revision"),S.Revision)||!S.Revision) return Fail(TEXT("Incomplete source identity"));
    S.GeometryContent=S.Content;
    if((*Asset)->HasField(TEXT("geometry_content"))&&(!(*Asset)->TryGetStringField(TEXT("geometry_content"),S.GeometryContent)||S.GeometryContent.Len()!=64))return Fail(TEXT("Invalid geometry content identity"));
    const TSharedPtr<FJsonObject>* Binding=nullptr;
    if(O->TryGetObjectField(TEXT("source_binding"),Binding)){
        if(!Integer(*Binding,TEXT("pid"),S.SourcePid)||!Integer(*Binding,TEXT("model"),S.ModelIdentity)||
           !Integer(*Binding,TEXT("source"),S.SourceIdentity)||!S.SourcePid||S.SourcePid>UINT32_MAX||
           !S.ModelIdentity||S.ModelIdentity>UINT32_MAX||!S.SourceIdentity||S.SourceIdentity>UINT32_MAX)return Fail(TEXT("Invalid source definition binding"));
    }
    const Values* Preloads=nullptr;
    if(O->TryGetArrayField(TEXT("ue_break_preload"),Preloads)){
        for(const auto& Item:*Preloads){
            FString Hash;
            if(!Item->TryGetString(Hash)||Hash.Len()!=64)continue;
            bool Hex=true;
            for(TCHAR Ch:Hash)if(!FChar::IsHexDigit(Ch)){Hex=false;break;}
            if(Hex)S.BreakPreloads.AddUnique(Hash);
        }
    }
    const Values* Frames=nullptr;
    if(!O->TryGetArrayField(TEXT("frames"),Frames)||Frames->IsEmpty())return Fail(TEXT("Missing source frame"));
    const TSharedPtr<FJsonObject>* Fragment=nullptr;
    if(O->TryGetObjectField(TEXT("fragment"),Fragment)){
        S.FragmentRelationship=*Fragment;const TSharedPtr<FJsonObject>* Damage=nullptr;FString DamageSchema;
        int64 Owner=0,Family=0,Level=0;
        if(S.OwnerEpoch<=UINT32_MAX&&(uint32(S.OwnerEpoch)&0x80000000u)&&
           (*Fragment)->TryGetObjectField(TEXT("damage"),Damage)&&
           (*Damage)->TryGetStringField(TEXT("schema"),DamageSchema)&&DamageSchema==TEXT("sfc.break.damage.v1")&&
           Integer(*Damage,TEXT("owner_epoch"),Owner)&&Owner==S.OwnerEpoch&&
           Integer(*Damage,TEXT("family"),Family)&&Family<3&&
           Integer(*Damage,TEXT("level"),Level)&&Level==2)S.FixedBreakDamageFamily=int32(Family);
    }
    // Optional backend interpretation cannot reject an otherwise valid source.
    const TSharedPtr<FJsonObject>* DamageProjection=nullptr;
    if(O->TryGetObjectField(TEXT("ue_damage_projection"),DamageProjection)){
        const auto& P=*DamageProjection;FString Policy,Session;bool Qualified=false;
        int64 Owner=0,Revision=0,Root=0,Seed=0;double Scale=0;const Values* Offset=nullptr;
        int64 ExpectedRoot=S.OwnerEpoch;
        if(S.FragmentRelationship.IsValid()){
            if(!Integer(S.FragmentRelationship,TEXT("parent_owner_epoch"),ExpectedRoot))ExpectedRoot=0;
        }
        if(P->TryGetStringField(TEXT("schema"),Policy)&&Policy==TEXT("sfc.ue.damage-rest.v1")&&
           P->TryGetStringField(TEXT("session"),Session)&&Session==S.Session&&
           Integer(P,TEXT("owner_epoch"),Owner)&&Owner==S.OwnerEpoch&&
           Integer(P,TEXT("revision"),Revision)&&Revision==S.Revision&&
           Integer(P,TEXT("root_owner_epoch"),Root)&&Root==ExpectedRoot&&Root>0&&
           Integer(P,TEXT("seed"),Seed)&&Seed<=UINT32_MAX&&
           P->TryGetBoolField(TEXT("qualified"),Qualified)&&Qualified&&
           P->TryGetNumberField(TEXT("scale"),Scale)&&FMath::IsFinite(Scale)&&Scale>0&&
           P->TryGetArrayField(TEXT("offset"),Offset)&&Offset->Num()==3){
            FVector3f V;bool OK=true;
            for(int32 I=0;I<3;++I){double N=0;OK&=(*Offset)[I]->TryGetNumber(N)&&FMath::IsFinite(N);V[I]=float(N);}
            if(OK&&!V.ContainsNaN()&&FMath::IsFinite(float(Scale)))
                S.DamageProjection={true,float(Scale),V,uint32(Seed),Root};
        }
    }
    if(!MetadataOnly){
    const Values *Points=nullptr,*Corners=nullptr,*Indices=nullptr,*Groups=nullptr;
    if(!O->TryGetArrayField(TEXT("positions"),Points)||Points->IsEmpty()||Points->Num()>65536||
       !O->TryGetArrayField(TEXT("corners"),Corners)||Corners->IsEmpty()||uint64(Corners->Num())>Budget.mesh_bytes/28||
       !O->TryGetArrayField(TEXT("indices"),Indices)||Indices->IsEmpty()||uint64(Indices->Num())>Budget.mesh_bytes/4||Indices->Num()%3||
       !O->TryGetArrayField(TEXT("groups"),Groups)||Groups->IsEmpty()||Groups->Num()>256) return Fail(TEXT("Unsupported source counts"));
    if(256ull+uint64(Points->Num())*12+uint64(Corners->Num())*28+uint64(Indices->Num()/3)*36+uint64(Groups->Num())*40>Budget.mesh_bytes)
        return Fail(TEXT("Source geometry byte budget"));
    for(const auto& P:*Points) {
        TArray<double> V; if(!Numbers(P,3,V)) return Fail(TEXT("Invalid position"));
        const FVector3f Position(V[0],V[1],V[2]);
        if(Position.ContainsNaN()) return Fail(TEXT("Position cannot be represented"));
        S.Positions.Add(Position);
    }
    for(const auto& C:*Corners) {
        const Values* A=nullptr; double P; TArray<double> N,UV;
        if(!C->TryGetArray(A)||A->Num()!=3||!(*A)[0]->TryGetNumber(P)||!Index(P,S.Positions.Num())||!Numbers((*A)[1],3,N)||!Numbers((*A)[2],2,UV)) return Fail(TEXT("Invalid corner"));
        S.Corners.Add({static_cast<int32>(P),FVector3f(N[0],N[1],N[2]),FVector2f(UV[0],UV[1])});
    }
    const Values* DamageUV=nullptr;FString DamagePolicy;
    if(O->TryGetStringField(TEXT("damage_mapping_policy"),DamagePolicy)&&DamagePolicy==TEXT("sfc.polygon-normal-projection.v1")&&
       O->TryGetArrayField(TEXT("damage_uv"),DamageUV)&&DamageUV->Num()==S.Corners.Num()){
        for(const auto& V:*DamageUV){TArray<double> UV;if(!Numbers(V,2,UV)){S.DamageUV.Empty();break;}
            const FVector2f Converted(UV[0],UV[1]);if(Converted.ContainsNaN()){S.DamageUV.Empty();break;}S.DamageUV.Add(Converted);}
    }
    for(const auto& I:*Indices) { double N; if(!I->TryGetNumber(N)||!Index(N,S.Corners.Num())) return Fail(TEXT("Invalid index")); S.Indices.Add(static_cast<int32>(N)); }
    int64 Next=0;
    for(const auto& G:*Groups) {
        const auto P=G->AsObject(); int64 First,Count; const TSharedPtr<FJsonObject>* Image=nullptr; FString Name;
        if(!P.IsValid()||!Integer(P,TEXT("first_index"),First)||!Integer(P,TEXT("index_count"),Count)||First!=Next||Count<=0||Count%3||Count>S.Indices.Num()-First||
           !P->TryGetObjectField(TEXT("primary"),Image)||!(*Image)->TryGetStringField(TEXT("filename"),Name)||Name.IsEmpty()) return Fail(TEXT("Invalid group association"));
        S.Groups.Add({static_cast<int32>(First),static_cast<int32>(Count),Name,P}); Next+=Count;
    }
    if(Next!=S.Indices.Num()) return Fail(TEXT("Incomplete group coverage"));
    }
    // Optional maps may arrive after geometry; metadata-only parsing performs
    // no base-file or image reads and does not change raw geometry identity.
    const TSharedPtr<FJsonObject>* Surface=nullptr;
    if(O->TryGetObjectField(TEXT("ue_surface_damage"),Surface)){
        const Values *UVs=nullptr,*Regions=nullptr;FString Policy,Key,SourceGeometry;
        if((*Surface)->TryGetStringField(TEXT("schema"),Policy)&&Policy==TEXT("sfc.ue.surface-damage.v1")&&
           (*Surface)->TryGetStringField(TEXT("source_geometry"),SourceGeometry)&&SourceGeometry==S.GeometryContent&&
           (*Surface)->TryGetStringField(TEXT("geometry_key"),Key)&&Key.Len()==64&&
           (*Surface)->TryGetArrayField(TEXT("uv"),UVs)&&!UVs->IsEmpty()&&UVs->Num()%3==0&&
           uint64(UVs->Num())<=Budget.mesh_bytes/28&&
           (MetadataOnly||UVs->Num()==S.Corners.Num())&&
           (*Surface)->TryGetArrayField(TEXT("regions"),Regions)&&Regions->Num()==UVs->Num()){
            bool Valid=true;
            for(int32 I=0;I<UVs->Num();++I){
                TArray<double> UV;double Region;
                if(!Numbers((*UVs)[I],2,UV)||!(*Regions)[I]->TryGetNumber(Region)||
                   Region<-1||Region>2||Region!=FMath::FloorToDouble(Region)){Valid=false;break;}
                const FVector2f P(UV[0],UV[1]);
                if(P.ContainsNaN()||(I%3&&int32(Region)!=S.SurfaceRegions[I-I%3])){Valid=false;break;}
                S.SurfaceUV.Add(P);S.SurfaceRegions.Add(int32(Region));
            }
            if(Valid&&(*Surface)->HasField(TEXT("lookup"))){
                auto Blob=[&](const TCHAR* Field,int64 Bytes,FString& Hash,TArray<uint8>& Out){
                    if(!(*Surface)->TryGetStringField(Field,Hash)||Hash.Len()!=64)return false;
                    for(TCHAR Ch:Hash)if(!FChar::IsHexDigit(Ch))return false;
                    if(Retained&&Retained->Contains(TEXT("surface:")+Hash))return true;
                    if(Resident)return false; // Never perform file I/O on the inline path.
                    const FString File=FPaths::GetPath(Filename)/(Hash+TEXT(".surfacebin"));
                    TUniquePtr<FArchive> Stream(IFileManager::Get().CreateFileReader(*File));
                    if(!Stream||Stream->TotalSize()!=Bytes||Bytes<=0||Bytes>MAX_int32)return false;
                    Out.SetNumUninitialized(int32(Bytes));Stream->Serialize(Out.GetData(),Bytes);
                    uint8 Digest[32];
                    return !Stream->IsError()&&BCryptHash(BCRYPT_SHA256_ALG_HANDLE,nullptr,0,Out.GetData(),
                        ULONG(Bytes),Digest,32)==0&&BytesToHex(Digest,32).Equals(Hash,ESearchCase::IgnoreCase);
                };
                Valid=(*Surface)->TryGetNumberField(TEXT("width"),S.LookupWidth)&&
                    (*Surface)->TryGetNumberField(TEXT("height"),S.LookupHeight)&&
                    S.LookupWidth>0&&S.LookupWidth<=1024&&S.LookupHeight>0&&S.LookupHeight<=4096&&
                    Blob(TEXT("lookup"),int64(S.LookupWidth)*S.LookupHeight*8,S.LookupHash,S.LookupBytes);
                if(Valid&&(*Surface)->HasField(TEXT("cards")))
                    Valid=Blob(TEXT("cards"),9*1024*1024*4,S.CardHash,S.CardBytes);
            }
            if(Valid)S.SurfaceLayoutKey=Key;
            else{S.SurfaceUV.Empty();S.SurfaceRegions.Empty();}
        }
    }
    for(const auto& F:*Frames) {
        FSFCFrame Frame; Frame.Original=F->AsObject(); const Values* V=nullptr;
        int64 Owner,Revision;
        if(!Frame.Original.IsValid()||!Integer(Frame.Original,TEXT("owner"),Owner)||Owner!=S.OwnerEpoch||
           !Integer(Frame.Original,TEXT("revision"),Revision)||Revision!=S.Revision) return Fail(TEXT("Frame owner/revision does not match its asset"));
        if(!Frame.Original.IsValid()||!Matrix(Frame.Original,TEXT("model"),Frame.Model,true)||!Matrix(Frame.Original,TEXT("view"),Frame.View,true)||!Matrix(Frame.Original,TEXT("projection"),Frame.Projection,false)||
           !Frame.Original->TryGetArrayField(TEXT("viewport"),V)||V->Num()!=4) return Fail(TEXT("Invalid frame transform"));
        for(int i=0;i<4;++i) if(!(*V)[i]->TryGetNumber(Frame.Viewport[i])||!FMath::IsFinite(Frame.Viewport[i])) return Fail(TEXT("Invalid viewport"));
        if(Frame.Viewport[0]<0||Frame.Viewport[1]<0||Frame.Viewport[2]<=0||Frame.Viewport[3]<=0||Frame.Viewport[0]+Frame.Viewport[2]>4096||Frame.Viewport[1]+Frame.Viewport[3]>4096) return Fail(TEXT("Unsupported viewport"));
        S.Frames.Add(MoveTemp(Frame));
    }
    if(!MetadataOnly){
    const double ImageStart=FPlatformTime::Seconds();
    const TSharedPtr<FJsonObject>* Images=nullptr; int64 Bytes=0;
    if(!O->TryGetObjectField(TEXT("images"),Images)) return Fail(TEXT("Missing images"));
    TUniquePtr<FArchive> Pack;
    const TSharedPtr<FJsonObject>* Offsets=nullptr;
    int64 PackBytes=0;
    if(O->HasField(TEXT("ue_image_pack"))){
        const TSharedPtr<FJsonObject>* IndexObject=nullptr;
        int64 Version=0;
        if(!O->TryGetObjectField(TEXT("ue_image_pack"),IndexObject)||
           !Integer(*IndexObject,TEXT("version"),Version)||Version!=1||
           !Integer(*IndexObject,TEXT("bytes"),PackBytes)||PackBytes<=0||
           !(*IndexObject)->TryGetObjectField(TEXT("offsets"),Offsets))
            return Fail(TEXT("Invalid image pack index"));
        for(TCHAR C:S.Content)if(!FChar::IsHexDigit(C))return Fail(TEXT("Invalid pack identity"));
        FString PackID=S.Content;
        (*IndexObject)->TryGetStringField(TEXT("parent_content"),PackID);
        if(PackID.Len()!=64)return Fail(TEXT("Invalid parent pack"));
        for(TCHAR C:PackID)if(!FChar::IsHexDigit(C))return Fail(TEXT("Invalid parent pack"));
        const FString PackPath=FPaths::GetPath(Filename)/(PackID+TEXT(".sfcimg"));
        Pack.Reset(IFileManager::Get().CreateFileReader(*PackPath));
        if(!Pack||Pack->TotalSize()!=PackBytes)return Fail(TEXT("Missing or truncated image pack"));
    }
    auto ReadImage=[&](const TSharedPtr<FJsonObject>& R,FSFCSceneData::FImage& Image,bool Roughness=false){
        int64 W,H;FString File;
        if(!Integer(R,TEXT("width"),W)||!Integer(R,TEXT("height"),H)||W<=0||H<=0||W>MAX_int32||H>MAX_int32||
           (GMaxTextureDimensions&&(uint64(W)>GMaxTextureDimensions||uint64(H)>GMaxTextureDimensions))||
           !R->TryGetStringField(TEXT("file"),File)||File.IsEmpty()||File!=FPaths::GetCleanFilename(File)||File.Contains(TEXT(":"))||File==TEXT(".."))return Fail(TEXT("Invalid image descriptor or hardware extent"));
        const uint64 Count=uint64(W)*uint64(H)*4;
        if(Count>Budget.decoded_image_bytes||Count>MAX_int32)return Fail(TEXT("Decoded image byte budget"));
        Bytes+=int64(Count);if(Budget.image_session_bytes&&uint64(Bytes)>Budget.image_session_bytes)return Fail(TEXT("Image budget exceeded"));
        Image.Width=W;Image.Height=H;
        if(!R->TryGetStringField(TEXT("original_sha256"),Image.OriginalHash)||Image.OriginalHash.Len()!=64||
           !R->TryGetStringField(TEXT("sha256"),Image.DecodedHash)||Image.DecodedHash.Len()!=64)return Fail(TEXT("Missing image identity"));
        const FString ImagePath=FPaths::GetPath(Filename)/File;
        int64 Offset=0;
        if(Pack){
            if(!Integer(*Offsets,*File,Offset)||Offset>PackBytes||int64(Count)>PackBytes-Offset)
                return Fail(TEXT("Invalid image pack range"));
        }else if(IFileManager::Get().FileSize(*ImagePath)!=int64(Count))return Fail(TEXT("Missing or invalid image"));
        // Live files are named by decoded digest and role. Other offline names
        // still work, but never authorize a skipped read. FString keys fold case.
        auto CanonicalHash=[](const FString& Hash){
            for(int32 Index=0;Index<Hash.Len();++Index){
                const TCHAR C=Hash[Index];
                if(!((C>='0'&&C<='9')||(C>='a'&&C<='f')))return false;
            }
            return true;
        };
        Image.CanonicalFile=CanonicalHash(Image.DecodedHash)&&CanonicalHash(Image.OriginalHash)&&
            File.Equals((Roughness?FString(TEXT("roughness-")):FString())+Image.DecodedHash+TEXT(".bgra"),ESearchCase::CaseSensitive);
        if(Image.CanonicalFile&&Retained&&Retained->Contains(Image.DescriptorIdentity(Roughness))){
            ++Stats.Reuses;Stats.ReusedBytes+=Count;return true;
        }
        ++Stats.Reads;
        if(Pack){
            Image.Pixels.SetNumUninitialized(int32(Count));
            if(Pack->Tell()!=Offset)Pack->Seek(Offset);
            Pack->Serialize(Image.Pixels.GetData(),int64(Count));
            uint8 Digest[32];
            if(Pack->IsError()||BCryptHash(BCRYPT_SHA256_ALG_HANDLE,nullptr,0,Image.Pixels.GetData(),
                uint32(Count),Digest,sizeof(Digest))!=0||
                !BytesToHex(Digest,32).Equals(Image.DecodedHash,ESearchCase::IgnoreCase))
                return Fail(TEXT("Invalid image pack payload"));
        }else if(!FFileHelper::LoadFileToArray(Image.Pixels,*ImagePath)||uint64(Image.Pixels.Num())!=Count)return Fail(TEXT("Missing or invalid image"));
        return true;
    };
    const TSharedPtr<FJsonObject>* Rough=nullptr;
    if(O->HasField(TEXT("ue_roughness"))&&!O->TryGetObjectField(TEXT("ue_roughness"),Rough))return Fail(TEXT("Invalid generated roughness associations"));
    for(const auto& G:S.Groups) {
        if(S.Images.Contains(G.Image))continue;
        const TSharedPtr<FJsonObject>* R=nullptr;FSFCSceneData::FImage Image;
        if(!(*Images)->TryGetObjectField(G.Image,R))return Fail(TEXT("Missing original image association"));
        if(!ReadImage(*R,Image))return false;
        S.Images.Add(G.Image,MoveTemp(Image));
        if(Rough&&(*Rough)->HasField(G.Image)){
            FSFCSceneData::FImage Map;
            if(!(*Rough)->TryGetObjectField(G.Image,R)||!ReadImage(*R,Map,true))return Fail(TEXT("Invalid generated roughness image"));
            const auto& SourceImage=S.Images.FindChecked(G.Image);
            if(Map.Width!=SourceImage.Width||Map.Height!=SourceImage.Height||Map.OriginalHash!=SourceImage.OriginalHash)return Fail(TEXT("Cross-associated roughness image"));
            S.RoughnessImages.Add(G.Image,MoveTemp(Map));
        }
    }
    // This is an explicit UE material policy, not a claim that captured native
    // multitexture state proves physical emission. Never reject the base ship
    // for an unavailable optional contribution.
    FString EmissionPolicy;const TSharedPtr<FJsonObject>* Emission=nullptr;
    if(O->TryGetStringField(TEXT("ue_emission_policy"),EmissionPolicy)&&EmissionPolicy==TEXT("active-secondary-original.v1")&&
       O->TryGetObjectField(TEXT("ue_emission"),Emission))for(auto& G:S.Groups){
        FString Name,SourceName,SourceHash;int64 Flags=0;const auto& Association=G.OriginalAssociation;
        if(!Integer(Association,TEXT("flags"),Flags)||!(Flags&0x20)||
           !Association->TryGetStringField(TEXT("ue_emission_image"),Name)||Name.IsEmpty()||
           !Association->TryGetStringField(TEXT("secondary_filename"),SourceName)||Name!=SourceName||
           !Association->TryGetStringField(TEXT("secondary_sha256"),SourceHash)||SourceHash.Len()!=64)continue;
        if(const auto* Loaded=S.EmissionImages.Find(Name)){
            if(Loaded->OriginalHash==SourceHash)G.EmissionImage=Name;
            continue;
        }
        const TSharedPtr<FJsonObject>* Descriptor=nullptr;FSFCSceneData::FImage Image;
        if(!(*Emission)->TryGetObjectField(Name,Descriptor))continue;
        const int64 PreviousBytes=Bytes;const FString PreviousError=Error;
        if(!ReadImage(*Descriptor,Image)||Image.OriginalHash!=SourceHash){Bytes=PreviousBytes;Error=PreviousError;continue;}
        S.EmissionImages.Add(Name,MoveTemp(Image));G.EmissionImage=Name;
    }
    Stats.ImageSeconds+=FPlatformTime::Seconds()-ImageStart;
    }
    Out=MoveTemp(S); return true;
}

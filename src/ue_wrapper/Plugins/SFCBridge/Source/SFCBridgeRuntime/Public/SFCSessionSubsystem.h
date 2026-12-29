#pragma once
#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "SFCSceneData.h"
#include "SFCSessionSubsystem.generated.h"
struct FSFCRevisionKey {
    int64 Owner=0,Revision=0;
    bool operator==(const FSFCRevisionKey& Other)const{return Owner==Other.Owner&&Revision==Other.Revision;}
    friend uint32 GetTypeHash(const FSFCRevisionKey& Key){return HashCombine(GetTypeHash(Key.Owner),GetTypeHash(Key.Revision));}
};
struct FSFCAssetBinding {
    FString Content,PacketHash,SurfaceLayoutKey;
    int64 Owner=0,Revision=0,Pid=0,Model=0,Source=0;
    FSFCFrame InitialFrame;
    TSharedPtr<class FJsonObject> Fragment;
    FSFCDamageProjection DamageProjection;
    int32 FixedBreakDamageFamily=INDEX_NONE;
};
USTRUCT()
struct FSFCRetainedAsset {
    GENERATED_BODY()
    FSFCSceneData Data;
    UPROPERTY() TObjectPtr<class UStaticMesh> Mesh;
    UPROPERTY() TArray<TObjectPtr<class UTexture2D>> Images;
    TArray<uint32> IlluminationKeys;
    UPROPERTY() TArray<TObjectPtr<class UMaterialInstanceDynamic>> Materials;
};
UCLASS()
class SFCBRIDGERUNTIME_API USFCSessionSubsystem : public UGameInstanceSubsystem {
    GENERATED_BODY()
public:
    bool Load(const FString& Filename,bool Diagnostics,FString& Error);
    bool Admit(FSFCSceneData Candidate,bool Diagnostics,FString& Error,bool* RetryImages=nullptr,bool WarmOnly=false);
    FSFCTextureSnapshot TextureSnapshot()const{return TextureDescriptors;}
    // Live updates supply Deferred to allow one uncached lookup/art plane
    // per call. False with Deferred set means retry, never a rejection.
    bool AdmitSurface(const FSFCSceneData& Candidate,bool Diagnostics,FString& Error,bool* Deferred=nullptr);
    class UTexture2D* SurfaceMap(const FString& LayoutKey)const;
    class UTexture2D* DamageLookup(const FString& Key,int32 Plane=-1)const;
    void ApplyLiveAppearance(uint32 Changes);
    void AdmitDamageLibrary(const struct FSFCDamageLibrary& Library);
    class UTexture2D* DamageTexture(int32 Index,bool Companion=false)const;
    class UTexture2D* DamageRoughnessTexture(int32 Index)const;
    uint32 DamageGeneration=0;
    double DamagePreparationSeconds=0;
    int32 PreparedDamageChannels=0,GeneratedDamageChannels=0;
    TArray<FString> DamageHashes;
    const FSFCAssetBinding* Binding(int64 Owner,int64 Revision,int64 Model,int64 Source)const;
    const FSFCRetainedAsset* Asset(const FString& Content)const{return Assets.Find(Content);}
    void Retire(int64 Owner);
    bool IsRetired(int64 Owner)const{return Retired.Contains(Owner);}
    const FString& SessionName()const{return Session;}
    uint64 RetainedSourceBytes()const{return RetainedBytes;}
    int32 BindingCount()const{return Bindings.Num();}
    int32 TextureCount()const{return Textures.Num();}
    virtual void Deinitialize() override;
    const FSFCSceneData& Data()const;
    class UStaticMesh* Mesh()const;
    const TArray<TObjectPtr<class UMaterialInstanceDynamic>>& Materials()const;
    TSharedPtr<class FSFCLiveSource> LiveReader;
    bool ArraysChecked=false;
    double PreparationSeconds=0;
    int32 AssetBuilds=0,MaterialBuilds=0,ImageBuilds=0,AssetAdmissions=0,WorldActivations=0;
    double TotalPreparationSeconds=0;
    int32 RegistryCheckStep=0,RegistryAssetRejected=0,RegistryLateDiscards=0;
private:
    FString Session,PrimaryContent;
    FSFCSceneData EmptyData;
    TMap<FSFCRevisionKey,FSFCAssetBinding> Bindings;
    TSet<int64> Retired;
    TMap<FString,TArray<int64>> GeometryGroups;
    uint64 RetainedBytes=0;
    UPROPERTY() TMap<FString,FSFCRetainedAsset> Assets;
    UPROPERTY() TMap<FString,TObjectPtr<class UStaticMesh>> Geometry;
    TSharedPtr<TSet<FString>,ESPMode::ThreadSafe> TextureDescriptors;
    UPROPERTY() TMap<FString,TObjectPtr<class UTexture2D>> Textures;
    UPROPERTY() TMap<FString,TObjectPtr<class UTexture2D>> SurfaceMaps;
    UPROPERTY() TMap<FString,TObjectPtr<class UTexture2D>> LookupTextures;
    TMap<FString,FString> LookupKeys,CardKeys;
    TMap<FString,FString> SurfaceSignatures;
    UPROPERTY() FSFCRetainedAsset Pending;
    UPROPERTY() TArray<TObjectPtr<class UTexture2D>> DamagePrimary;
    UPROPERTY() TArray<TObjectPtr<class UTexture2D>> DamageCompanion;
    UPROPERTY() TArray<TObjectPtr<class UTexture2D>> DamageRoughness;
};

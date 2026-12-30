#pragma once
#include "CoreMinimal.h"
#include "SFCSourceMath.h"
struct FSFCOwnerKey {
    FString Session;
    int64 Epoch=0, VisualEpoch=0;
    int32 FragmentIndex=INDEX_NONE;
    bool operator==(const FSFCOwnerKey& Other) const {
        return Session==Other.Session&&Epoch==Other.Epoch&&VisualEpoch==Other.VisualEpoch&&FragmentIndex==Other.FragmentIndex;
    }
    friend uint32 GetTypeHash(const FSFCOwnerKey& K) {
        return HashCombine(HashCombine(GetTypeHash(K.Session),GetTypeHash(K.Epoch)),HashCombine(GetTypeHash(K.VisualEpoch),GetTypeHash(K.FragmentIndex)));
    }
};
struct FSFCCorner { int32 Position; FVector3f Normal; FVector2f UV; };
struct FSFCGroup {
    int32 First, Count;
    FString Image;
    TSharedPtr<class FJsonObject> OriginalAssociation;
    FString EmissionImage; // Optional UE interpretation; original association stays intact.
};
struct FSFCFrame {
    SFCSource::Matrix Model, View, Projection;
    SFCSource::Point Viewport;
    TSharedPtr<class FJsonObject> Original;
};
// UE-only artistic rest frame, validated against this definition binding.
// Missing/unqualified metadata selects the unchanged native-style material.
struct FSFCDamageProjection {
    bool Qualified=false;float Scale=1;FVector3f Offset=FVector3f::ZeroVector;
    uint32 Seed=0;int64 RootOwner=0;
};
struct FSFCSceneData {
    FString Session, Content, GeometryContent, PacketHash, ModelName,SurfaceLayoutKey;
    // Optional worker-loaded v2 resources. Retained by content only after admission.
    TArray<uint8> LookupBytes,CardBytes;
    FString LookupHash,CardHash;
    TArray<FString> BreakPreloads;
    int32 LookupWidth=0,LookupHeight=0;
    TSharedPtr<class FJsonObject> FragmentRelationship;
    FSFCDamageProjection DamageProjection;
    int32 FixedBreakDamageFamily=INDEX_NONE; // Native indexed fixed-heavy selection, not health.
    int64 OwnerEpoch=0, Revision=0;
    int64 SourcePid=0,ModelIdentity=0,SourceIdentity=0; // Optional local-definition binding; opaque, never dereferenced.
    TArray<FVector3f> Positions;
    TArray<FSFCCorner> Corners;
    TArray<FVector2f> DamageUV; // Separate native-equivalent projection, never replaces source UV0.
    TArray<FVector2f> SurfaceUV;
    TArray<int32> SurfaceRegions;
    TArray<int32> Indices;
    TArray<FSFCGroup> Groups;
    TArray<FSFCFrame> Frames;
    struct FImage {
        int32 Width, Height;
        FString OriginalHash, DecodedHash;
        TArray<uint8> Pixels;
        bool CanonicalFile=false;
        FString TextureIdentity(bool Roughness=false)const;
        FString DescriptorIdentity(bool Roughness=false)const;
    };
    TMap<FString,FImage> Images;
    TMap<FString,FImage> RoughnessImages; // UE-generated data maps keyed by original primary image.
    TMap<FString,FImage> EmissionImages; // Original active secondary RGB, keyed by its own filename.
};
using FSFCTextureSnapshot=TSharedPtr<const TSet<FString>,ESPMode::ThreadSafe>;
struct FSFCImageReadStats {
    uint64 Reads=0,Reuses=0,ReusedBytes=0;
    double JsonSeconds=0,ImageSeconds=0;
};
bool LoadSFCPreparedScene(const FString& Filename,FSFCSceneData& Out,FString& Error,bool MetadataOnly,
                          const FSFCTextureSnapshot& Retained,FSFCImageReadStats& Stats,const FString* Resident=nullptr);
// Offline proof input facade, not a new source wire. No UObject work here.
bool LoadSFCScene(const FString& Filename, FSFCSceneData& Out, FString& Error,bool MetadataOnly=false);

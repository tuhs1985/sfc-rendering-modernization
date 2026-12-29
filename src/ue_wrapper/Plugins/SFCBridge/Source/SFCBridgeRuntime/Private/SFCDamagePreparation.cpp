#include "SFCDamagePreparation.h"
#include "SFCAssetBudget.h"
#include "ImageUtils.h"
#include "ImageCore.h"
#include "Modules/ModuleManager.h"
#include "IImageWrapperModule.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "Hash/Blake3.h"
#include "HAL/FileManager.h"
#include "damage_alpha.h"
#include "SFCAppearance.h"
#include "Windows/WindowsHWrapper.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include <bcrypt.h>
#include "Windows/HideWindowsPlatformTypes.h"
#ifdef LoadImage
#undef LoadImage // winuser.h aliases the UE image decoder name.
#endif

namespace {
// Asset keys come from the pinned generation. The game copy remains the
// authority for the input bytes. A miss affects only this one channel.
class FPreparedDamage {
    FString Root;
    TSharedPtr<FJsonObject> Channels;
    static bool Regular(const FString& Path,bool Directory) {
        const DWORD A=GetFileAttributesW(*Path);
        return A!=INVALID_FILE_ATTRIBUTES && !(A&FILE_ATTRIBUTE_REPARSE_POINT) &&
               bool(A&FILE_ATTRIBUTE_DIRECTORY)==Directory;
    }
    static FString Hash(TArray<uint8>& Data) {
        uint8 Digest[32];
        return BCryptHash(BCRYPT_SHA256_ALG_HANDLE,nullptr,0,Data.GetData(),ULONG(Data.Num()),Digest,32)==0
            ? BytesToHex(Digest,32).ToLower() : FString();
    }
    static bool Bytes(const FString& Name,int64 Expected,TArray<uint8>& Data) {
        if (Expected<=0 || Expected>MAX_int32 || !Regular(Name,false)) return false;
        TUniquePtr<FArchive> File(IFileManager::Get().CreateFileReader(*Name));
        if (!File || File->TotalSize()!=Expected) return false;
        Data.SetNumUninitialized(int32(Expected));
        File->Serialize(Data.GetData(),Expected);
        return !File->IsError();
    }
public:
    explicit FPreparedDamage(const FJsonObject& Manifest) {
        const TSharedPtr<FJsonObject> *Object=nullptr,*Items=nullptr;
        FString Schema;
        if (!Manifest.TryGetObjectField(TEXT("prepared"),Object) ||
            !(*Object)->TryGetStringField(TEXT("schema"),Schema) || Schema!=TEXT("sfc.damage-prepared.v1") ||
            !(*Object)->TryGetObjectField(TEXT("channels"),Items) ||
            !(*Object)->TryGetStringField(TEXT("root"),Root)) return;
        Root.ReplaceInline(TEXT("\\"),TEXT("/"));
        if (Root.Len()<4 || !FChar::IsAlpha(Root[0]) || Root[1]!=':' || Root[2]!='/' ||
            Root.Mid(2).Contains(TEXT(":")) || Root.Contains(TEXT("/../")) || Root.Contains(TEXT("/./")) ||
            !Root.EndsWith(TEXT("/data/enhancements/objects"))) return;
        for (FString Dir=Root;Dir.Len()>3;Dir=FPaths::GetPath(Dir))
            if (!Regular(Dir,true)) return;
        Channels=*Items;
    }
    FString Source(const FString& Path,int64 Length) const {
        TArray<uint8> Raw;
        return Channels && Bytes(Path,Length,Raw) ? Hash(Raw) : FString();
    }
    bool Load(int32 Index,const TCHAR* Channel,const FString& SourceHash,FSFCSceneData::FImage& Image,
              uint64 Used,double Feather,double Start,const sfc_ue_damage::Roughness& R,
              int32 MatchW=0,int32 MatchH=0) const {
        if (!Channels || SourceHash.Len()!=64) return false;
        const TSharedPtr<FJsonObject> *Item=nullptr,*Options=nullptr;
        FString SourceKey,Key;
        int32 W=0,H=0;
        if (!Channels->TryGetObjectField(FString::Printf(TEXT("%d.%s"),Index,Channel),Item) ||
            !(*Item)->TryGetStringField(TEXT("source"),SourceKey) || SourceKey!=SourceHash ||
            !(*Item)->TryGetStringField(TEXT("sha"),Key) || Key.Len()!=64 ||
            !(*Item)->TryGetNumberField(TEXT("width"),W) || !(*Item)->TryGetNumberField(TEXT("height"),H) ||
            W<=0 || H<=0 || (MatchW && (W!=MatchW || H!=MatchH)) ||
            !(*Item)->TryGetObjectField(TEXT("options"),Options)) return false;
        for (TCHAR C:Key) if (!FChar::IsHexDigit(C)) return false;
        auto Matches=[&](const TCHAR* Name,double Value) {
            double Actual;
            return (*Options)->TryGetNumberField(Name,Actual) && FMath::IsNearlyEqual(Actual,Value,1.e-9);
        };
        if (FCString::Strcmp(Channel,TEXT("primary"))==0 &&
            (!Matches(TEXT("damage_feather_percent"),100*Feather) ||
             !Matches(TEXT("damage_feather_start_percent"),100*Start))) return false;
        if (MatchW && (!Matches(TEXT("damage_roughness_dark"),R.dark) ||
            !Matches(TEXT("damage_roughness_bright"),R.bright) || !Matches(TEXT("damage_roughness_red"),R.red) ||
            !Matches(TEXT("damage_roughness_green"),R.green) || !Matches(TEXT("damage_roughness_blue"),R.blue))) return false;
        const auto& Budget=SFCAssetBudget();
        const uint64 Size=uint64(W)*H*4;
        if (Size>MAX_int32 || Size>Budget.decoded_image_bytes ||
            (Budget.image_session_bytes && (Size>Budget.image_session_bytes || Used>Budget.image_session_bytes-Size))) return false;
        TArray<uint8> Raw;
        if (!Bytes(Root/Key,int64(Size),Raw) || Hash(Raw)!=Key) return false;
        Image.Pixels=MoveTemp(Raw);
        Image.Width=W;Image.Height=H;
        Image.OriginalHash=TEXT("sha256:")+SourceHash;
        Image.DecodedHash=TEXT("blake3:")+LexToString(FBlake3::HashBuffer(Image.Pixels.GetData(),Image.Pixels.Num()));
        return true;
    }
};
}

FSFCDamagePreparation::FSFCDamagePreparation(const FString& Filename){
    // Preload the standard decoder on the game thread. Workers own values only.
    FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));
    const double Feather=SFCAppearance().Present?SFCAppearance().Number(TEXT("damage_feather_percent"))/100.0:.05;
    const double Start=SFCAppearance().Present?SFCAppearance().Number(TEXT("damage_feather_start_percent"))/100.0:0;
    sfc_ue_damage::Roughness Roughness;
    if(SFCAppearance().Present){auto& P=SFCAppearance();Roughness={P.Number(TEXT("damage_roughness_dark")),P.Number(TEXT("damage_roughness_bright")),P.Number(TEXT("damage_roughness_red")),P.Number(TEXT("damage_roughness_green")),P.Number(TEXT("damage_roughness_blue"))};}
    Job=Async(EAsyncExecution::ThreadPool,[Filename,Feather,Start,Roughness]{return Load(Filename,Feather,Start,Roughness);});
}
FSFCDamageLibrary FSFCDamagePreparation::Load(const FString& Filename,double Feather,double Start,sfc_ue_damage::Roughness Roughness){
    FSFCDamageLibrary Out;const double Started=FPlatformTime::Seconds();FString Text;
    TSharedPtr<FJsonObject> Manifest;FString Schema,Root;const TArray<TSharedPtr<FJsonValue>>* Rows=nullptr;
    if(!FFileHelper::LoadFileToString(Text,*Filename)||Text.Len()>65536||
       !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Manifest)||!Manifest.IsValid()||
       !Manifest->TryGetStringField(TEXT("schema"),Schema)||Schema!=TEXT("sfc.damage-originals.v1")||
       !Manifest->TryGetStringField(TEXT("root"),Root)||FPaths::IsRelative(Root)||
       !Manifest->TryGetArrayField(TEXT("pairs"),Rows)||Rows->Num()!=9){Out.Unavailable.Add(TEXT("Invalid optional source damage manifest"));return Out;}
    const auto Budget=SFCAssetBudget();uint64 Bytes=0;
    const FPreparedDamage Prepared(*Manifest);
    FString PrimarySource;
    auto Read=[&](int32 Index,const FString& Name,FSFCSceneData::FImage& Target,bool Key){
        if(Name.IsEmpty()||Name!=FPaths::GetCleanFilename(Name)||Name.Contains(TEXT(":"))||!Name.EndsWith(TEXT(".bmp"),ESearchCase::IgnoreCase))return false;
        const FString Path=Root/Name;const int64 Encoded=IFileManager::Get().FileSize(*Path);
        if(Encoded<=0||uint64(Encoded)>Budget.encoded_image_bytes)return false;
        const FString SourceHash=Prepared.Source(Path,Encoded);
        if(Key)PrimarySource=SourceHash;
        if(Prepared.Load(Index,Key?TEXT("primary"):TEXT("companion"),SourceHash,Target,Bytes,Feather,Start,Roughness)){
            Bytes+=Target.Pixels.Num();++Out.Prepared;return true;
        }
        FImage Image;if(!FImageUtils::LoadImage(*Path,Image)||Image.NumSlices!=1||Image.SizeX<=0||Image.SizeY<=0)return false;
        const uint64 Count=uint64(Image.SizeX)*Image.SizeY*4;
        if(Count>Budget.decoded_image_bytes||Count>MAX_int32||(Budget.image_session_bytes&&(Count>Budget.image_session_bytes||Bytes>Budget.image_session_bytes-Count)))return false;
        Image.ChangeFormat(ERawImageFormat::BGRA8,EGammaSpace::sRGB);
        if(uint64(Image.RawData.Num())!=Count)return false;
        Target.Width=Image.SizeX;Target.Height=Image.SizeY;
        Target.OriginalHash=TEXT("blake3:")+LexToString(FBlake3::HashBuffer(Image.RawData.GetData(),Image.RawData.Num()));
        Target.Pixels.Append(Image.RawData.GetData(),int32(Count));
        if(Key)for(int32 I=0;I<Target.Pixels.Num();I+=4)Target.Pixels[I+3]=sfc_ue_damage::alpha(Target.Pixels[I+2],Target.Pixels[I+1],Target.Pixels[I],Feather,Start);
        Target.DecodedHash=TEXT("blake3:")+LexToString(FBlake3::HashBuffer(Target.Pixels.GetData(),Target.Pixels.Num()));
        Bytes+=Count;++Out.Generated;return true;
    };
    TSet<int32> Seen;
    for(const auto& Value:*Rows){
        const auto Row=Value->AsObject();double Family=-1,Tier=-1;FSFCDamagePair Pair;
        if(!Row.IsValid()||!Row->TryGetNumberField(TEXT("family"),Family)||!Row->TryGetNumberField(TEXT("severity"),Tier)||
           Family<0||Family>2||Tier<0||Tier>2||Family!=FMath::FloorToDouble(Family)||Tier!=FMath::FloorToDouble(Tier)||
           !Row->TryGetStringField(TEXT("primary"),Pair.PrimaryName)||!Row->TryGetStringField(TEXT("companion"),Pair.CompanionName))continue;
        Pair.Index=int32(Family)*3+int32(Tier);if(Seen.Contains(Pair.Index))continue;Seen.Add(Pair.Index);
        if(!Read(Pair.Index,Pair.PrimaryName,Pair.Primary,true)){Out.Unavailable.Add(Pair.PrimaryName);continue;}
        if(!Read(Pair.Index,Pair.CompanionName,Pair.Companion,false)){Pair.Companion={};Out.Unavailable.Add(Pair.CompanionName);}
        const uint64 MapBytes=Pair.Primary.Pixels.Num();
        if(Prepared.Load(Pair.Index,TEXT("roughness"),PrimarySource,Pair.Roughness,Bytes,Feather,Start,Roughness,
                         Pair.Primary.Width,Pair.Primary.Height)){
            Bytes+=MapBytes;++Out.Prepared;
        }else if(!Budget.image_session_bytes||(MapBytes<=Budget.image_session_bytes&&Bytes<=Budget.image_session_bytes-MapBytes)){
            ++Out.Generated;
            Pair.Roughness.Width=Pair.Primary.Width;Pair.Roughness.Height=Pair.Primary.Height;
            Pair.Roughness.Pixels.SetNumUninitialized(Pair.Primary.Pixels.Num());
            for(int32 I=0;I<Pair.Primary.Pixels.Num();I+=4){
                const uint8 V=sfc_ue_damage::roughness(Pair.Primary.Pixels[I+2],Pair.Primary.Pixels[I+1],Pair.Primary.Pixels[I],Roughness);
                Pair.Roughness.Pixels[I]=Pair.Roughness.Pixels[I+1]=Pair.Roughness.Pixels[I+2]=V;Pair.Roughness.Pixels[I+3]=255;
            }
            Pair.Roughness.DecodedHash=TEXT("blake3:")+LexToString(FBlake3::HashBuffer(Pair.Roughness.Pixels.GetData(),Pair.Roughness.Pixels.Num()));Bytes+=MapBytes;
        }else Out.Unavailable.Add(Pair.PrimaryName+TEXT(": optional roughness budget"));
        Out.Pairs.Add(MoveTemp(Pair));
    }
    Out.Seconds=FPlatformTime::Seconds()-Started;return Out;
}

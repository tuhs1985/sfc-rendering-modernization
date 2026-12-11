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
    auto Read=[&](const FString& Name,FSFCSceneData::FImage& Target,bool Key){
        if(Name.IsEmpty()||Name!=FPaths::GetCleanFilename(Name)||Name.Contains(TEXT(":"))||!Name.EndsWith(TEXT(".bmp"),ESearchCase::IgnoreCase))return false;
        const FString Path=Root/Name;const int64 Encoded=IFileManager::Get().FileSize(*Path);
        if(Encoded<=0||uint64(Encoded)>Budget.encoded_image_bytes)return false;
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
        Bytes+=Count;return true;
    };
    TSet<int32> Seen;
    for(const auto& Value:*Rows){
        const auto Row=Value->AsObject();double Family=-1,Tier=-1;FSFCDamagePair Pair;
        if(!Row.IsValid()||!Row->TryGetNumberField(TEXT("family"),Family)||!Row->TryGetNumberField(TEXT("severity"),Tier)||
           Family<0||Family>2||Tier<0||Tier>2||Family!=FMath::FloorToDouble(Family)||Tier!=FMath::FloorToDouble(Tier)||
           !Row->TryGetStringField(TEXT("primary"),Pair.PrimaryName)||!Row->TryGetStringField(TEXT("companion"),Pair.CompanionName))continue;
        Pair.Index=int32(Family)*3+int32(Tier);if(Seen.Contains(Pair.Index))continue;Seen.Add(Pair.Index);
        if(!Read(Pair.PrimaryName,Pair.Primary,true)){Out.Unavailable.Add(Pair.PrimaryName);continue;}
        if(!Read(Pair.CompanionName,Pair.Companion,false)){Pair.Companion={};Out.Unavailable.Add(Pair.CompanionName);}
        const uint64 MapBytes=Pair.Primary.Pixels.Num();
        if(!Budget.image_session_bytes||(MapBytes<=Budget.image_session_bytes&&Bytes<=Budget.image_session_bytes-MapBytes)){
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

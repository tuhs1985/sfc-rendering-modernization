#include "SFCSessionSubsystem.h"
#include "SFCDamagePreparation.h"
#include "SFCAppearance.h"
#include "Engine/Texture2D.h"
#include "ue_texture_origin.h"
#include "SFCAssetBudget.h"
#include "RHI.h"

void USFCSessionSubsystem::AdmitDamageLibrary(const FSFCDamageLibrary& Library){
    DamagePrimary.SetNum(9);DamageCompanion.SetNum(9);DamageRoughness.SetNum(9);
    auto Upload=[&](const FSFCSceneData::FImage& I,bool Linear=false)->UTexture2D*{
        if(I.Width<=0||I.Height<=0||I.Pixels.IsEmpty()||(GMaxTextureDimensions&&(I.Width>GMaxTextureDimensions||I.Height>GMaxTextureDimensions)))return nullptr;
        const FString Key=FString::Printf(TEXT("damage:%s:%dx%d:%d"),*I.DecodedHash,I.Width,I.Height,Linear?1:0);
        if(const auto* T=Textures.Find(Key))return T->Get();
        const auto& Budget=SFCAssetBudget();const uint64 Bytes=I.Pixels.Num();
        if(Budget.source_session_bytes&&(Bytes>Budget.source_session_bytes||RetainedBytes>Budget.source_session_bytes-Bytes))return nullptr;
        auto* T=UTexture2D::CreateTransient(I.Width,I.Height,PF_B8G8R8A8);if(!T||!T->GetPlatformData())return nullptr;
        T->SRGB=!Linear;T->NeverStream=true;T->Filter=SFCAppearance().Present&&SFCAppearance().Choice(TEXT("filter"))==TEXT("Bilinear")?TF_Bilinear:TF_Nearest;
        T->AddressX=TA_Wrap;T->AddressY=TA_Wrap;auto& Mip=T->GetPlatformData()->Mips[0];void* Dest=Mip.BulkData.Lock(LOCK_READ_WRITE);
        const bool OK=sfc_ue_texture::upload_rows(I.Pixels.GetData(),I.Pixels.Num(),I.Width,I.Height,Dest,size_t(I.Width)*I.Height*4,size_t(I.Width)*4);
        Mip.BulkData.Unlock();if(!OK)return nullptr;T->UpdateResource();Textures.Add(Key,T);++ImageBuilds;RetainedBytes+=I.Pixels.Num();return T;
    };
    PreparedDamageChannels=Library.Prepared;GeneratedDamageChannels=Library.Generated;
    DamageHashes.Reset();
    for(const auto& Pair:Library.Pairs)if(Pair.Index>=0&&Pair.Index<9){
        DamageHashes.Add(Pair.Primary.DecodedHash);
        DamageHashes.Add(Pair.Companion.DecodedHash);
        DamageHashes.Add(Pair.Roughness.DecodedHash);
        DamageRoughness[Pair.Index]=Upload(Pair.Roughness,true);
        DamagePrimary[Pair.Index]=Upload(Pair.Primary);if(DamagePrimary[Pair.Index])DamageCompanion[Pair.Index]=Upload(Pair.Companion);
    }
    DamagePreparationSeconds=Library.Seconds;++DamageGeneration;
}
UTexture2D* USFCSessionSubsystem::DamageTexture(int32 Index,bool Companion)const{
    const auto& Items=Companion?DamageCompanion:DamagePrimary;return Items.IsValidIndex(Index)?Items[Index].Get():nullptr;
}

UTexture2D* USFCSessionSubsystem::DamageRoughnessTexture(int32 Index)const{return DamageRoughness.IsValidIndex(Index)?DamageRoughness[Index].Get():nullptr;}

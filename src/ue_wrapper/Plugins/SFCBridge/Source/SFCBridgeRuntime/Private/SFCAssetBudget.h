#pragma once
#include "CoreMinimal.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
// Immutable command-line values supplied by the source-session supervisor.
struct FSFCAssetBudget {
    uint64 mesh_bytes=16ull*1024*1024,encoded_image_bytes=128ull*1024*1024;
    uint64 decoded_image_bytes=128ull*1024*1024,image_session_bytes=0;
    uint64 source_session_bytes=0,preparation_bytes=512ull*1024*1024,definition_bytes=128ull*1024*1024;
    bool Valid=true;
};
inline const FSFCAssetBudget& SFCAssetBudget(){
    static const FSFCAssetBudget Value=[](){
        FSFCAssetBudget B;
        auto Read=[&](const TCHAR* Key,uint64& Out){
            const FString Prefix=FString(TEXT("SFCAsset_"))+Key+TEXT("=");FString Raw;
            if(FParse::Value(FCommandLine::Get(),*Prefix,Raw)){
                if(Raw.IsEmpty()){B.Valid=false;return;}
                for(TCHAR C:Raw)if(!FChar::IsDigit(C)){B.Valid=false;return;}
                Out=FCString::Strtoui64(*Raw,nullptr,10);
            }
        };
        Read(TEXT("mesh_bytes"),B.mesh_bytes);Read(TEXT("encoded_image_bytes"),B.encoded_image_bytes);
        Read(TEXT("decoded_image_bytes"),B.decoded_image_bytes);Read(TEXT("image_session_bytes"),B.image_session_bytes);
        Read(TEXT("source_session_bytes"),B.source_session_bytes);Read(TEXT("preparation_bytes"),B.preparation_bytes);
        Read(TEXT("definition_bytes"),B.definition_bytes);
        B.Valid&=B.mesh_bytes>=2ull*1024*1024&&B.mesh_bytes<=128ull*1024*1024&&
            B.encoded_image_bytes>0&&B.encoded_image_bytes<=MAX_int32&&B.decoded_image_bytes>0&&B.decoded_image_bytes<=MAX_int32&&
            (B.image_session_bytes==0||B.image_session_bytes>=B.decoded_image_bytes)&&B.image_session_bytes<=MAX_uint32&&
            (B.source_session_bytes==0||B.image_session_bytes==0||B.source_session_bytes>=B.image_session_bytes)&&
            B.source_session_bytes<=4ull*1024*1024*1024&&(B.source_session_bytes==0||B.source_session_bytes>=4*B.mesh_bytes)&&
            B.preparation_bytes>=B.encoded_image_bytes+3*B.decoded_image_bytes&&B.preparation_bytes<=4ull*1024*1024*1024&&
            B.definition_bytes>0&&B.definition_bytes<=MAX_int32;
        return B;
    }();
    return Value;
}

#include "SFCAppearance.h"
#include "ue_appearance_live.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Windows/WindowsHWrapper.h"
#include <array>
namespace {
namespace Wire=sfc_appearance_live;
uint32 Receipt=0;
struct LiveChannel {
    HANDLE Mapping=nullptr;
    unsigned char* Data=nullptr;
    bool Initialized=false;
    uint32 Last=0;
    std::array<unsigned char,Wire::SlotBytes> Copy{};
    void Close(){if(Data){UnmapViewOfFile(Data);Data=nullptr;}if(Mapping){CloseHandle(Mapping);Mapping=nullptr;}}
    ~LiveChannel(){Close();}
    void Set(uint32 Offset,uint32 Value){FPlatformAtomics::InterlockedExchange(reinterpret_cast<volatile int32*>(Data+Offset),int32(Value));}
    uint32 Get(uint32 Offset){return uint32(FPlatformAtomics::InterlockedCompareExchange(reinterpret_cast<volatile int32*>(Data+Offset),0,0));}
    bool Initialize(){
        if(Initialized)return Data!=nullptr;Initialized=true;
        FString Name;const FString Prefix=TEXT("Local\\SFCUEAppearance-");
        if(!FParse::Value(FCommandLine::Get(),TEXT("SFCAppearanceLive="),Name)||!Name.StartsWith(Prefix)||Name.Len()!=Prefix.Len()+32||!SFCAppearance().Present)return false;
        uint32 Nonce[4]{};
        const FString Hex=Name.Mid(Prefix.Len());
        for(int I=0;I<32;++I){const TCHAR C=Hex[I];if(!((C>='0'&&C<='9')||(C>='a'&&C<='f')))return false;
            Nonce[I/8]=(Nonce[I/8]<<4)|uint32(C<='9'?C-'0':C-'a'+10);}
        Mapping=OpenFileMappingW(FILE_MAP_READ|FILE_MAP_WRITE,0,*Name);
        if(!Mapping)return false;
        Data=static_cast<unsigned char*>(MapViewOfFile(Mapping,FILE_MAP_READ|FILE_MAP_WRITE,0,0,Wire::Bytes));
        if(!Data){Close();return false;}
        if(Wire::word(Data)!=Wire::Magic||Wire::word(Data+4)!=Wire::Version||Wire::word(Data+8)!=Wire::Bytes||!Wire::word(Data+12)||std::memcmp(Data+16,Nonce,16)) {Close();return false;}
        Set(44,GetCurrentProcessId());Set(40,1);return true;
    }
    bool Poll(){
        if(!Initialize())return false;
        if(Get(48)){Set(40,3);Close();return false;}
        const uint32 Revision=Get(32);if(!Revision||Revision<=Last)return false;
        if(Revision>=0x40000000u){Set(40,2);return false;}
        auto* Slot=Data+Wire::Header+(Revision%2)*Wire::SlotBytes;
        const uint32 Guard=uint32(FPlatformAtomics::InterlockedCompareExchange(reinterpret_cast<volatile int32*>(Slot),0,0));
        if(Guard!=Revision*2)return false;
        std::memcpy(Copy.data(),Slot,Wire::SlotBytes);FPlatformMisc::MemoryBarrier();
        if(Wire::word(Slot)!=Guard||Get(32)!=Revision)return false;
        bool Accepted=false;
        if(Wire::valid_slot(Copy.data(),Revision)){
            FUTF8ToTCHAR Text(reinterpret_cast<const ANSICHAR*>(Copy.data()+Wire::Payload),Wire::word(Copy.data()+4));
            Accepted=SFCAcceptLiveAppearance(FString(Text.Length(),Text.Get()));
        }
        Last=Revision;Receipt=Revision;Set(36,Revision);Set(40,Accepted?1:2);return Accepted;
    }
};
}
bool SFCPollAppearanceLive(){static LiveChannel Channel;return Channel.Poll();}
uint32 SFCAppearanceLiveReceipt(){return Receipt;}

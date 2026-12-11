#pragma once
#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
struct FSFCAppearance {
    bool Present=false,Valid=true;
    FString Error;
    TSharedPtr<FJsonObject> Values;
    bool Lit()const;
    bool RayTracedShadows()const;
    double Number(const FString& Key)const;
    bool Bool(const FString& Key)const;
    FString Choice(const FString& Key)const;
};
FVector SFCAppearanceDirection(double Azimuth,double Elevation);
FSFCAppearance SFCParseAppearance(const FString& Text);
const FSFCAppearance& SFCAppearance();
bool SFCAcceptLiveAppearance(const FString& Text);
bool SFCPollAppearanceLive();
uint32 SFCAppearanceChanges(); // lights=1, materials=2, image=4, filtering=8, comparison=16, ray bias=32, damage duration=64.
uint32 SFCAppearanceLiveReceipt();
void SFCApplyAppearance(class USceneCaptureComponent2D* Camera);
void SFCCreateAppearanceLights(class UWorld* World,TArray<TObjectPtr<class AActor>>& Actors);

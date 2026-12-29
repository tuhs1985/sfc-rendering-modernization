#pragma once
#include "CoreMinimal.h"
#include "Async/Async.h"
#include "SFCSceneData.h"
#include "damage_roughness.h"

struct FSFCDamagePair {
    int32 Index=INDEX_NONE;
    FSFCSceneData::FImage Primary{},Companion{},Roughness{};
    FString PrimaryName,CompanionName;
};
struct FSFCDamageLibrary {
    TArray<FSFCDamagePair> Pairs;
    TArray<FString> Unavailable;
    int32 Prepared=0,Generated=0;
    double Seconds=0;
};
class FSFCDamagePreparation {
public:
    explicit FSFCDamagePreparation(const FString& Filename);
    ~FSFCDamagePreparation(){if(Job.IsValid())Job.Wait();}
    bool Ready()const{return Job.IsValid()&&Job.IsReady();}
    FSFCDamageLibrary Take(){return Job.Consume();}
    static FSFCDamageLibrary Load(const FString& Filename,double Feather=.05,double Start=0,sfc_ue_damage::Roughness Roughness={});
private:
    TFuture<FSFCDamageLibrary> Job;
};

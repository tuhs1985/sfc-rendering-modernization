#pragma once

#include "Commandlets/Commandlet.h"
#include "DamageAtlasCommandlet.generated.h"

UCLASS()
class UDamageAtlasCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UDamageAtlasCommandlet();
    virtual int32 Main(const FString& Params) override;
};

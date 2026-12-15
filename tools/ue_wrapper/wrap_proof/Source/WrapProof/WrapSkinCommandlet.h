#pragma once

#include "Commandlets/Commandlet.h"
#include "WrapSkinCommandlet.generated.h"

UCLASS()
class UWrapSkinCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UWrapSkinCommandlet();
    virtual int32 Main(const FString& Params) override;
};

#pragma once
#include "CoreMinimal.h"
#include "Modules/ModuleInterface.h"
class FSceneViewStateInterface;
class FJsonObject;
class ISFCLightingHistoryReader : public IModuleInterface {
public:
    virtual bool Read(FSceneViewStateInterface* ViewState,TArray<uint8>& Packed,FIntPoint& Extent,TSharedPtr<FJsonObject>& Receipt,FString& Error)=0;
};

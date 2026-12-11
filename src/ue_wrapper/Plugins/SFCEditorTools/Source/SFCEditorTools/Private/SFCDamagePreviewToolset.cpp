#include "SFCDamagePreviewToolset.h"
#include "SFCWorldSubsystem.h"
#include "Editor.h"
#include "Engine/World.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "Modules/ModuleManager.h"
#include "ToolsetRegistry/UToolsetRegistry.h"
#include "SFCPreviewOrbit.h"

class FSFCEditorToolsModule : public IModuleInterface {
    FDelegateHandle EndPIE;
public:
    virtual void StartupModule() override {
        UToolsetRegistry::RegisterToolsetClass(USFCDamagePreviewToolset::StaticClass());
        EndPIE=FEditorDelegates::EndPIE.AddLambda([](bool){SFCDisablePreviewOrbit();});
    }
    virtual void ShutdownModule() override {
        SFCDisablePreviewOrbit();FEditorDelegates::EndPIE.Remove(EndPIE);
        if(UObjectInitialized())UToolsetRegistry::UnregisterToolsetClass(USFCDamagePreviewToolset::StaticClass());
    }
};
IMPLEMENT_MODULE(FSFCEditorToolsModule, SFCEditorTools)

FString USFCDamagePreviewToolset::EnableCameraOrbit(bool Enabled){return SFCEnablePreviewOrbit(Enabled);}

FString USFCDamagePreviewToolset::SetDamageLevel(int32 Tier, const FString& Manifest) {
    TSharedPtr<FJsonObject> Result=MakeShared<FJsonObject>();FString Error;
    auto* World=GEditor?GEditor->PlayWorld.Get():nullptr;
    auto* Scene=World&&World->WorldType==EWorldType::PIE?World->GetSubsystem<USFCWorldSubsystem>():nullptr;
    bool Applied=false;
    if(!Scene||Scene->IdentityCount()!=1)Error=TEXT("Start a disposable PIE preview with one captured SFC ship.");
    else if(Tier< -1||Tier>2||Manifest.IsEmpty()||FPaths::IsRelative(Manifest))Error=TEXT("Use tier -1..2 and an absolute original-damage manifest path.");
    else {
        Applied=Scene->SetDamageFixture(Tier,Manifest,Error);
        if(Applied){Scene->Capture();Result=Scene->DamageReceipt();}
        else if(Error.IsEmpty())Error=TEXT("Captured preview requires retained damage UVs and available original maps.");
    }
    Result->SetBoolField(TEXT("success"),Applied);Result->SetStringField(TEXT("error"),Error);
    FString Text;FJsonSerializer::Serialize(Result.ToSharedRef(),TJsonWriterFactory<TCHAR,TCondensedJsonPrintPolicy<TCHAR>>::Create(&Text));return Text;
}

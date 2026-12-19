#include "SFCDamagePreviewToolset.h"
#include "SFCWorldSubsystem.h"
#include "SFCSessionSubsystem.h"
#include "Engine/GameInstance.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Editor.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "Modules/ModuleManager.h"
#include "ToolsetRegistry/UToolsetRegistry.h"
#include "SFCPreviewOrbit.h"

namespace {
// SetDamageFixture loads the library only once. Check the requested source on
// every call, including after warm-up when the renderer won't reread it.
TWeakObjectPtr<USFCWorldSubsystem> PreviewScene;
FString LoadedOriginals;

void ClearPreview() {
    SFCDisablePreviewOrbit();
    PreviewScene.Reset();
    LoadedOriginals.Reset();
}

bool ReadOriginals(const FString& Path, FString& Text) {
    const int64 Bytes = IFileManager::Get().FileSize(*Path);
    if (Bytes <= 0 || Bytes > 4 * 65536 || !FFileHelper::LoadFileToString(Text, *Path)
        || Text.Len() > 65536) return false;
    TSharedPtr<FJsonObject> Doc;
    FString Schema, Root;
    const TArray<TSharedPtr<FJsonValue>>* Pairs = nullptr;
    return FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Doc)
        && Doc.IsValid() && Doc->TryGetStringField(TEXT("schema"), Schema)
        && Schema == TEXT("sfc.damage-originals.v1")
        && Doc->TryGetStringField(TEXT("root"), Root) && !FPaths::IsRelative(Root)
        && Doc->TryGetArrayField(TEXT("pairs"), Pairs) && Pairs->Num() == 9;
}
}

class FSFCEditorToolsModule : public IModuleInterface {
    FDelegateHandle EndPIE;
public:
    virtual void StartupModule() override {
        UToolsetRegistry::RegisterToolsetClass(USFCDamagePreviewToolset::StaticClass());
        EndPIE=FEditorDelegates::EndPIE.AddLambda([](bool){ClearPreview();});
    }
    virtual void ShutdownModule() override {
        ClearPreview();FEditorDelegates::EndPIE.Remove(EndPIE);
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
    FString Originals, Path=Manifest;
    if (Path == TEXT("auto")) {
        Path.Reset();
        FParse::Value(FCommandLine::Get(),TEXT("SFCPreviewOriginals="),Path);
    }
    if (Path.IsEmpty() || FPaths::IsRelative(Path) || !ReadOriginals(Path, Originals)) {
        Error = TEXT("Use auto or an absolute sfc.damage-originals.v1 fallback manifest. "
                     "Select the layout at editor launch or in the Model Inspector.");
    } else if (Tier < -1 || Tier > 2) {
        Error = TEXT("Use damage tiers -1 through 2 (intact, light, medium, heavy).");
    } else if (!Scene || Scene->IdentityCount() != 1) {
        Error = TEXT("Start a disposable PIE preview with one captured SFC ship.");
    } else if (PreviewScene.Get() == Scene && !LoadedOriginals.Equals(Originals, ESearchCase::CaseSensitive)) {
        Error = TEXT("Original damage manifest changed. Restart PIE before switching originals.");
    } else {
        PreviewScene = Scene;
        LoadedOriginals = MoveTemp(Originals);
        Applied=Scene->SetDamageFixture(Tier,Path,Error);
        if (Applied) {
            Result = Scene->DamageReceipt();
            const auto& Instances = Result->GetArrayField(TEXT("instances"));
            Applied = Instances.Num() == 1 && Instances[0]->AsObject()->GetNumberField(TEXT("tier")) == Tier;
            if (Applied) {
                // The launch request is only a hint. Check the admitted owner and every plane.
                const auto& Row = Instances[0]->AsObject();
                const auto Key = Row->GetStringField(TEXT("surface_layout_key"));
                const auto* Game = World->GetGameInstance();
                const auto* Session = Game ? Game->GetSubsystem<USFCSessionSubsystem>() : nullptr;
                FString Expected;
                FParse::Value(FCommandLine::Get(), TEXT("SFCPreviewLayout="), Expected);
                const bool Bound = Row->GetBoolField(TEXT("surface_bound"));
                bool Complete = Bound && Session && Session->SurfaceMap(Key) && Session->DamageLookup(Key);
                for (int32 Plane=0; Complete && Plane<9; ++Plane)
                    Complete = Session->DamageLookup(Key, Plane) != nullptr;
                if (Bound && (!Complete || Expected.IsEmpty() || Key != Expected)) {
                    Applied=false;
                    Error=TEXT("Unrecognised or incomplete surface binding. Restart the preview with a verified layout.");
                } else {
                    Result->SetStringField(TEXT("damage_source"), Complete ? TEXT("sfc.ue.damage-selection.v2") : TEXT("sfc.damage-originals.v1"));
                    Result->SetNumberField(TEXT("atlas_stage"), Tier+1);
                    Result->SetBoolField(TEXT("prepared"), Complete);
                    if (!Complete && !Expected.IsEmpty())
                        Result->SetStringField(TEXT("fallback"), TEXT("Prepared surface was unavailable at admission."));
                    Scene->Capture();
                }
            } else {
                Error = TEXT("The ship could not apply the requested damage tier. Check its maps and restart PIE.");
            }
        }
        else if(Error.IsEmpty())Error=TEXT("Captured preview requires retained damage UVs and available original maps.");
    }
    Result->SetBoolField(TEXT("success"),Applied);Result->SetStringField(TEXT("error"),Error);
    FString Text;FJsonSerializer::Serialize(Result.ToSharedRef(),TJsonWriterFactory<TCHAR,TCondensedJsonPrintPolicy<TCHAR>>::Create(&Text));return Text;
}

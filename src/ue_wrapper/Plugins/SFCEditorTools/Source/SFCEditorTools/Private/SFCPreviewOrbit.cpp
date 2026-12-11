#include "SFCPreviewOrbit.h"
#include "Editor.h"
#include "Engine/World.h"
#include "Engine/GameViewportClient.h"
#include "EngineUtils.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/StaticMeshComponent.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/SViewport.h"
#include "Widgets/SWindow.h"
#include "Layout/WidgetPath.h"
#include "InputCoreTypes.h"

namespace {
class FPreviewOrbit final : public IInputProcessor {
public:
    TWeakObjectPtr<AActor> Camera;
    FVector Pivot=FVector::ZeroVector;
    double Radius=1;
    bool Dragging=false;
    FKey DragButton;
    FVector2D Last;
    virtual void Tick(float,FSlateApplication&,TSharedRef<ICursor>) override {}
    bool OverPreview(FSlateApplication& App,const FPointerEvent& Event) const {
        if(!Camera.IsValid()||!GEditor||Camera->GetWorld()!=GEditor->PlayWorld)return false;
        const auto* Viewport=Camera->GetWorld()->GetGameViewport();
        const auto Widget=Viewport?Viewport->GetGameViewportWidget():nullptr;
        return Widget.IsValid()&&Viewport->GetWindow()==App.GetActiveTopLevelWindow()&&
            Widget->GetCachedGeometry().IsUnderLocation(Event.GetScreenSpacePosition());
    }
    virtual bool HandleMouseButtonDownEvent(FSlateApplication& App,const FPointerEvent& Event) override {
        const FKey Button=Event.GetEffectingButton();
        if((Button!=EKeys::RightMouseButton&&Button!=EKeys::LeftMouseButton)||!OverPreview(App,Event))return false;
        // Preserve the preview's Exit button and other native Slate controls.
        const FWidgetPath Path=App.LocateWindowUnderMouse(Event.GetScreenSpacePosition(),App.GetInteractiveTopLevelWindows());
        for(int32 I=0;I<Path.Widgets.Num();++I)if(Path.Widgets[I].Widget->GetType()==FName(TEXT("SButton")))return false;
        Last=Event.GetScreenSpacePosition();Dragging=true;DragButton=Button;return true;
    }
    virtual bool HandleMouseButtonUpEvent(FSlateApplication&,const FPointerEvent& Event) override {
        if(Event.GetEffectingButton()!=DragButton||!Dragging)return false;
        Dragging=false;return true;
    }
    void Apply(const FVector& Offset) {
        // Native SFC world +Z maps to UE -X; do not assume UE +Z is the ship plane's up.
        const FVector Up(-1,0,0);
        Camera->SetActorLocationAndRotation(Pivot+Offset,FRotationMatrix::MakeFromXZ(-Offset,Up).Rotator());
    }
    virtual bool HandleMouseMoveEvent(FSlateApplication& App,const FPointerEvent& Event) override {
        if(!Dragging)return false;
        if(!Event.IsMouseButtonDown(DragButton)){Dragging=false;return false;}
        const FVector2D Delta=Event.GetScreenSpacePosition()-Last;Last=Event.GetScreenSpacePosition();
        if(!OverPreview(App,Event))return false;
        const FVector Up(-1,0,0);
        FVector Offset=Camera->GetActorLocation()-Pivot;
        Offset=FQuat(Up,FMath::DegreesToRadians(Delta.X*.25)).RotateVector(Offset);
        const FVector Right=FVector::CrossProduct(Up,Offset).GetSafeNormal();
        const FVector Pitched=FQuat(Right,FMath::DegreesToRadians(-Delta.Y*.25)).RotateVector(Offset);
        if(FMath::Abs(FVector::DotProduct(Pitched.GetSafeNormal(),Up))<.985)Offset=Pitched;
        Apply(Offset);return true;
    }
    virtual bool HandleMouseWheelOrGestureEvent(FSlateApplication& App,const FPointerEvent& Event,const FPointerEvent*) override {
        if(!OverPreview(App,Event))return false;
        const FVector Offset=Camera->GetActorLocation()-Pivot;
        const double Distance=FMath::Clamp(Offset.Size()*FMath::Pow(.85,Event.GetWheelDelta()),Radius*1.2,Radius*200);
        Apply(Offset.GetSafeNormal()*Distance);return true;
    }
};
TSharedPtr<FPreviewOrbit> Orbit;
}

void SFCDisablePreviewOrbit(){
    if(Orbit&&FSlateApplication::IsInitialized())FSlateApplication::Get().UnregisterInputPreProcessor(Orbit);
    Orbit.Reset();
}
FString SFCEnablePreviewOrbit(bool Enabled){
    SFCDisablePreviewOrbit();if(!Enabled)return TEXT("Preview orbit disabled.");
    UWorld* World=GEditor?GEditor->PlayWorld.Get():nullptr;
    if(!World||World->WorldType!=EWorldType::PIE)return TEXT("Start the captured-ship PIE preview first.");
    AActor* Camera=nullptr;AActor* Ship=nullptr;int Ships=0;
    for(TActorIterator<AActor> It(World);It;++It){
        if(Cast<USceneCaptureComponent2D>(It->GetRootComponent()))Camera=*It;
        if(Cast<UStaticMeshComponent>(It->GetRootComponent())){Ship=*It;++Ships;}
    }
    if(!Camera||Ships!=1||!FSlateApplication::IsInitialized())return TEXT("Orbit requires one captured ship and its source camera.");
    Orbit=MakeShared<FPreviewOrbit>();Orbit->Camera=Camera;
    FVector Extent;Ship->GetActorBounds(false,Orbit->Pivot,Extent);Orbit->Radius=FMath::Max(1.0,Extent.Size());
    FSlateApplication::Get().RegisterInputPreProcessor(Orbit);
    return TEXT("Left- or right-drag over the preview to orbit; mouse wheel zooms. Temporary editor controls only.");
}

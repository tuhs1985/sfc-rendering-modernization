// Development GPU observer. Loaded only by the explicit bounded still-history probe.
#include "SFCLightingHistoryReader.h"
#include "SceneViewState.h"
#include "PooledRenderTarget.h"
#include "RenderingThread.h"
#include "RHICommandList.h"
#include "Dom/JsonObject.h"
#include "Modules/ModuleManager.h"
class FSFCLightingHistoryReader final : public ISFCLightingHistoryReader {
public:
    bool Read(FSceneViewStateInterface* ViewState,TArray<uint8>& Packed,FIntPoint& Extent,TSharedPtr<FJsonObject>& Receipt,FString& Error) override {
        check(IsInGameThread());
        if(!ViewState){Error=TEXT("History probe has no color view state");return false;}
        Receipt=MakeShared<FJsonObject>();
        ENQUEUE_RENDER_COMMAND(SFCReadLumenHistory)([ViewState,&Packed,&Extent,&Receipt,&Error](FRHICommandListImmediate& Cmd){
            auto* State=ViewState->GetConcreteViewState();
            if(!State){Error=TEXT("Missing concrete diagnostic view state");return;}
            const auto& Gather=State->Lumen.ScreenProbeGatherState;
            const auto Rect=State->StochasticLighting.HistoryViewRect;
            Receipt->SetNumberField(TEXT("view_x"),Rect.Min.X);Receipt->SetNumberField(TEXT("view_y"),Rect.Min.Y);
            Receipt->SetNumberField(TEXT("view_width"),Rect.Width());Receipt->SetNumberField(TEXT("view_height"),Rect.Height());

            Receipt->SetBoolField(TEXT("depth_history"),State->StochasticLighting.SceneDepthHistory.IsValid());
            Receipt->SetBoolField(TEXT("normal_history"),State->StochasticLighting.SceneNormalHistory.IsValid());
            Receipt->SetBoolField(TEXT("diffuse_history"),Gather.DiffuseIndirectHistoryRT.IsValid());
            auto History=Gather.FastUpdateMode_NumFramesAccumulatedHistoryRT;
            Receipt->SetBoolField(TEXT("available"),History.IsValid());
            if(!History)return; // Correct observable outcome with temporal accumulation disabled.
            auto* Texture=History->GetRHI();const auto& Desc=Texture->GetDesc();
            Extent=Desc.Extent;
            if(Desc.Format!=PF_R8||Extent.X<=0||Extent.Y<=0||int64(Extent.X)*Extent.Y>16777216){Error=TEXT("Unexpected bounded history layout");return;}
            TArray<FColor> Pixels;FReadSurfaceDataFlags Flags(RCM_UNorm);Flags.SetLinearToGamma(false);Flags.SetArrayIndex(0);
            Cmd.ReadSurfaceData(Texture,FIntRect(0,0,Extent.X,Extent.Y),Pixels,Flags);
            if(Pixels.Num()!=Extent.X*Extent.Y){Error=TEXT("Incomplete packed-history GPU readback");return;}
            Packed.Reserve(Pixels.Num());for(const auto& Pixel:Pixels)Packed.Add(Pixel.R);
            Receipt->SetNumberField(TEXT("width"),Extent.X);Receipt->SetNumberField(TEXT("height"),Extent.Y);
            Receipt->SetNumberField(TEXT("effective_width"),Gather.HistoryEffectiveResolution.X);
            Receipt->SetNumberField(TEXT("effective_height"),Gather.HistoryEffectiveResolution.Y);
        });
        FlushRenderingCommands(); // Probe only; keeps references alive and drains this read before teardown.
        return Error.IsEmpty();
    }
};
IMPLEMENT_MODULE(FSFCLightingHistoryReader,SFCBridgeDiagnostics)

// Built only into the isolated Shipping presenter. No editor or renderer changes.
#include "CoreMinimal.h"
#include "Engine/Engine.h"
#include "Engine/GameEngine.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/PlayerController.h"
#include "Windows/WindowsApplication.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Text/STextBlock.h"
#include "Slate/SlateViewportProvider.h"
#include "RenderingThread.h"
#include "GlobalShader.h"
#include "RenderGraphBuilder.h"
#include "RenderGraphUtils.h"
#include "RHICommandList.h"
#include "ID3D12DynamicRHI.h"
#include "Misc/CoreDelegates.h"
#include "Misc/FileHelper.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include <wrl/client.h>
#include "paired_link.h"
#include "paired_input.h"
#include "Windows/HideWindowsPlatformTypes.h"
#include "PairedPointer.h"
#include "PairedTiming.h"

namespace {
using namespace sfc_pair;
using Microsoft::WRL::ComPtr;

class FPairedDisplay final : public IWindowsMessageHandler {
    Link Bus;
    InputRoute Route;
    TUniquePtr<FPointerAudit> PointerAudit;
    FWindowsApplication* Application=nullptr;
    HANDLE Supervisor=nullptr;
    bool Bound=false;
    bool Returning=false;
    bool LoadingRaised=false;
    bool LoadingCheck=false;
    bool BriefFocus=false;
    bool TransitionCheck=false;
    // Diagnostic only. Save the first window message that actually requested
    // a stop, after the session has ended. Never record an outside HWND or PID.
    struct FWindowStop {
        uint32 Magic=0x31545350,Message=0;
        uint64 SessionA=0,SessionB=0,Time=0;
        uint32 Producer=0,Consumer=0,Phase=0,Source=0,Foreground=0,Held=0;
    } StopEvent;
    static_assert(sizeof(FWindowStop)==56);
    std::atomic<uint64_t> LastSelection{0};
    std::atomic<bool> PreparePanel{false};
    // Only the rendering thread advances the pause clock.
    TransitionWatch Gap;
    uint64 SelectionAtOutput=0;
    uint64 FocusStart=0;
    uint64 NoOwnerSince=0;
    TSharedPtr<SWidget> Loading;
    bool IsRaised() const {
        return Route.sender && (GetWindowLongPtrW(Route.sender,GWL_EXSTYLE)&WS_EX_TOPMOST)!=0;
    }
    bool LoadingOrder(bool Raise){
        // Change only the verified UE window, never focus. The native app's
        // first ShowWindow can cover an active borderless window without
        // taking input. Restore ordinary order before forwarding anything.
        if(Raise==LoadingRaised)return true;
        if(Raise&&(!Loading.IsValid()||GetForegroundWindow()!=Route.sender||IsRaised()))
            return Bus.fail(BadBackbuffer);
        LoadingRaised=Raise;
        if(!SetWindowPos(Route.sender,Raise?HWND_TOPMOST:HWND_NOTOPMOST,0,0,0,0,
                         SWP_NOMOVE|SWP_NOSIZE|SWP_NOOWNERZORDER|SWP_NOACTIVATE)||IsRaised()!=Raise)
            return Bus.fail(BadBackbuffer,HRESULT_FROM_WIN32(GetLastError()));
        return true;
    }
    void StartLoading(bool Waiting=false){
        Loading=SNew(SBorder)
            .Visibility(EVisibility::HitTestInvisible)
            .BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
            .BorderBackgroundColor(FLinearColor(.004f,.012f,.022f,1.f))
            .HAlign(HAlign_Center).VAlign(VAlign_Center)
            [
                SNew(STextBlock)
                .Text(FText::FromString(Waiting?
                    TEXT("Waiting for Starfleet Command...   Alt+F4 returns to SFC."):
                    TEXT("Starting Starfleet Command...")))
                .Font(FCoreStyle::GetDefaultFontStyle("Regular",24))
                .ColorAndOpacity(FLinearColor(.44f,.8f,.95f,1.f))
            ];
        GEngine->GameViewport->AddViewportWidgetContent(Loading.ToSharedRef(),100);
    }
    void EndLoading(){
        if(Loading.IsValid()&&GEngine&&GEngine->GameViewport)
            GEngine->GameViewport->RemoveViewportWidgetContent(Loading.ToSharedRef());
        Loading.Reset();
    }
    TOptional<float> PreviousMax;
    void RecordInput(){
        auto& C=Bus.page->control;
        word(C.inputEvents).store(int32(Route.sent));
        word(C.inputReleases).store(int32(Route.released));
        word(C.inputError).store(int32(Route.errors));
        word(C.held).store(int32(Route.down));
    }
    bool Waiting() const {
        return TransitionCheck&&word(Bus.timed->transition.phase).load()!=Playing;
    }
    void StopForWindow(uint32 Msg,uint32 Phase){
        auto& C=Bus.page->control;
        if(word(C.stop).exchange(1)||!TransitionCheck||word(C.command).load()!=1||
           word(C.error).load()||StopEvent.Message)return;
        StopEvent.Time=ticks();
        StopEvent.Message=Msg;
        StopEvent.SessionA=Bus.peer.session[0];
        StopEvent.SessionB=Bus.peer.session[1];
        StopEvent.Producer=Bus.peer.producer;
        StopEvent.Consumer=Bus.peer.consumer;
        StopEvent.Phase=Phase;
        StopEvent.Source=uint32(word(C.latestShown).load());
        StopEvent.Held=uint32(word(C.held).load());
        HWND Active=GetForegroundWindow();
        StopEvent.Foreground=!Active?0u:Active==Route.sender?1u:Active==Route.destination?2u:3u;
    }
    bool ProcessMessage(HWND Hwnd,uint32 Msg,WPARAM W,LPARAM L,int32& Out) override {
        if(Hwnd!=Route.sender||!Bound||!(Bus.flags&PresentGame))return false;
        auto& C=Bus.page->control;
        if(TransitionCheck&&(Msg==WM_KILLFOCUS||(Msg==WM_ACTIVATEAPP&&!W)||
                            (Msg==WM_ACTIVATE&&LOWORD(W)==WA_INACTIVE))){
            LastSelection.store(0);
            const int32 Phase=word(Bus.timed->transition.phase).load();
            if(Phase!=Playing)StopForWindow(Msg,uint32(Phase));
        }
        if(LoadingRaised&&((Msg==WM_ACTIVATEAPP&&!W)||(Msg==WM_ACTIVATE&&LOWORD(W)==WA_INACTIVE))){
            const HWND Other=GetForegroundWindow();
            // An intentional transition is restricted to our exact pair.
            if(BriefFocus&&focusPending(word(C.switchRequest).load())&&Route.owns()&&
               (!Other||Other==Route.sender||Other==Route.destination)&&
               (!L||(Msg==WM_ACTIVATE?reinterpret_cast<HWND>(L)==Route.destination:
                    DWORD(L)==GetWindowThreadProcessId(Route.destination,nullptr))))return false;
            if(!word(C.startPermit).load()||(Other&&Other!=Route.sender)){
                word(C.stop).store(1);
                LoadingOrder(false);
                return false;
            }
        }
        if(Msg==WM_CLOSE){
            StopForWindow(Msg,TransitionCheck?uint32(word(Bus.timed->transition.phase).load()):0u);
            ReturnControl();
            return false;
        }
        if(Bus.stopping()||Waiting()||!word(C.controlReady).load()||word(C.command).load()!=1){
            Route.release();RecordInput();return false;
        }
        // SFC has already drawn its cursor into the presented pixels. Limit
        // the Windows cursor response to this client's active window.
        if(Msg==WM_SETCURSOR&&reinterpret_cast<HWND>(W)==Hwnd&&LOWORD(L)==HTCLIENT&&
           GetForegroundWindow()==Hwnd&&Route.owns()){
            ::SetCursor(nullptr);
            Out=1;
            return true;
        }
        // Alt+F4 and all system shortcuts stay with Windows. Closing this
        // presenter leaves the original client running.
        const uint64 ReleaseStart=Bus.delivery&&Msg==WM_LBUTTONUP?ticks():0;
        const uint32 PriorSent=Route.sent;
        bool Handled=Route.accept(Hwnd,GetForegroundWindow(),Msg,W,L);
        if(ReleaseStart&&Handled&&Route.sent!=PriorSent){
            if(auto* A=Bus.releaseEvent(true)){
                A->start=ReleaseStart;
                A->end=ticks();
            }
        }
        if(TransitionCheck&&Handled&&(Msg==WM_LBUTTONUP||(Msg==WM_KEYUP&&W==VK_RETURN)))
            LastSelection.store(ticks());
        if(Handled&&PointerAudit)PointerAudit->Input(Route,C,Msg,L);
        RecordInput();
        if(Handled)Out=0;
        return Handled;
    }
    void ReturnControl(){
        if(LoadingRaised)LoadingOrder(false);
        if(Returning)return;
        Returning=true;
        auto& C=Bus.page->control;
        word(C.controlReady).store(0);
        Route.release();
        RecordInput();
        if(Route.owns()&&GetForegroundWindow()==Route.sender&&Bus.alive()){
            if(IsIconic(Route.destination))ShowWindowAsync(Route.destination,SW_RESTORE);
            SetForegroundWindow(Route.destination);
        }
    }
    // A rejected SetActiveWindow can leave Windows with no foreground HWND.
    // The native UI thread can complete a one-shot handoff at first draw.
    // Never request activation from UE, or wait over another application.
    bool AwaitForeground(){
        auto& C=Bus.page->control;
        if(!word(C.startPermit).load()||word(C.command).load()||word(C.nativeActive).load()||
           !Loading.IsValid()||!IsRaised()||IsIconic(Route.sender)||!IsWindowVisible(Route.sender))return false;
        const uint64 Now=ticks();
        if(!NoOwnerSince)NoOwnerSince=Now;
        if(Now-NoOwnerSince>=frequency()*2)return false;
        if(!word(C.interaction).load())return Now-NoOwnerSince<frequency()/60;
        const int32 Request=word(C.switchRequest).load();
        return Request==0||Request==3;
    }
    void CancelFocus(int32 Reason){
        auto& C=Bus.page->control;
        word(C.stop).store(1);
        word(C.switchRequest).store(Reason);
        LoadingOrder(false);
    }
    // The host can offer focus once, only after it was already showing the
    // loading panel for a stalled first frame. Only the native app can return it.
    bool CheckBriefFocus(HWND Foreground){
        auto& C=Bus.page->control;
        const int32 Request=word(C.switchRequest).load();
        const bool Pending=focusPending(Request);
        if(!Pending&&((Request!=0&&Request!=3)||word(C.skipped).load()<2||
            word(C.nativeEvents).load()!=1||word(C.shown).load()!=1))return false;
        const HWND Native=Route.destination;
        RECT Client{},HostArea{};
        POINT Origin{},HostOrigin{};
        if(Bus.stopping()||!Loading.IsValid()||word(C.command).load()||Route.down||Route.sent||
           !Route.owns()||!IsWindowVisible(Native)||IsIconic(Native)||IsIconic(Route.sender)||
           !IsWindowVisible(Route.sender)||(GetWindowLongPtrW(Native,GWL_EXSTYLE)&WS_EX_TOPMOST)||
           Native!=reinterpret_cast<HWND>(UPTRINT(uint32(word(C.nativeWindow).load())))||
           !GetClientRect(Route.sender,&HostArea)||HostArea.right!=1920||HostArea.bottom!=1080||
           !ClientToScreen(Route.sender,&HostOrigin)||HostOrigin.x||HostOrigin.y){
            CancelFocus(FocusInterrupted);
            return true;
        }
        if(!Pending){
            if(FocusStart||Foreground!=Route.sender||word(C.nativeActive).load()||
               word(C.windowGuard).load()<2||word(C.interaction).load()<1||
               !GetClientRect(Native,&Client)||Client.right!=1920||Client.bottom!=1080||
               !ClientToScreen(Native,&Origin)||Origin.x||Origin.y||
               GetDpiForWindow(Native)!=GetDpiForWindow(Route.sender)||!LoadingOrder(true)){
                CancelFocus(FocusInterrupted);
                return true;
            }
            // A naturally arriving second source takes precedence over the test.
            if(word(C.nativeEvents).load()!=1){LoadingOrder(false);return false;}
            word(C.controlReady).store(0);
            FocusStart=ticks();
            int32 Expected=Request;
            if(GetForegroundWindow()!=Route.sender||Bus.stopping()||!IsRaised()||!Route.owns()||
               !word(C.switchRequest).compare_exchange_strong(Expected,FocusOffered)||
               !SetForegroundWindow(Native))CancelFocus(FocusDenied);
            return true;
        }
        const uint64 Elapsed=ticks()-FocusStart;
        if(!FocusStart||!LoadingRaised||!IsRaised()||
           !focusWindow(Request,Foreground==Route.sender,Foreground==Native,!Foreground,Elapsed,frequency())){
            CancelFocus(Elapsed>=frequency()?FocusTimeout:FocusInterrupted);
        }else if(Request==FocusReturning&&Foreground==Route.sender){
            if(LoadingOrder(false))word(C.switchRequest).store(FocusBack);
        }
        return true;
    }
    void CheckWindow(){
        auto& C=Bus.page->control;
        if(!Route.sender||!IsWindow(Route.sender)){Bus.fail(BadBackbuffer);return;}
        const HWND Foreground=GetForegroundWindow();
        const bool Active=Foreground==Route.sender;
        word(C.hostActive).store(Active);
        if(TransitionCheck&&!Active)LastSelection.store(0);
        if(!Active&&Route.down){ Route.release();RecordInput(); }
        if(Bus.flags==StartupFlags){
            if(BriefFocus&&CheckBriefFocus(Foreground))return;
            if(!Active&&LoadingRaised){
                if(!Foreground&&AwaitForeground())return;
                word(C.stop).store(1);
                LoadingOrder(false);
                return;
            }
            NoOwnerSince=0;
            if(LoadingCheck&&!Active&&word(C.shown).load()==1&&!word(C.command).load()){
                word(C.stop).store(1);
                return;
            }
            if(Active&&!word(C.startPermit).load()&&!LoadingRaised&&!LoadingOrder(true))return;
            if(word(C.hostReady).load()&&LoadingRaised&&!LoadingOrder(false))return;
        }
        if(!(Bus.flags&PresentGame)||!word(C.hostReady).load())return;
        // The optional test can return to the Slate loading panel between
        // the first two source images. Keep the native recovery route live.
        if(TransitionCheck&&PreparePanel.load()){
            if(!Loading.IsValid())StartLoading(true);
        }else if(Loading.IsValid()&&(!LoadingCheck||word(C.shown).load()>=2))EndLoading();
        Route.destination=reinterpret_cast<HWND>(UPTRINT(uint32(word(C.nativeWindow).load())));
        Route.pid=Bus.peer.producer;
        RECT Area{};
        auto Width=word(C.width).load(),Height=word(C.height).load();
        auto CW=word(C.nativeClientW).load(),CH=word(C.nativeClientH).load();
        if(!IsWindow(Route.destination)){Bus.fail(PeerGone);return;}
        if(!Route.owns()||!GetClientRect(Route.sender,&Area)||Area.right!=Width||Area.bottom!=Height||
           CW<=0||CH<=0||CW>32767||CH>32767||!Application||Route.errors){
            Bus.fail(BadSource);return;
        }
        if(Bus.flags==StartupFlags){
            POINT A{},B{};
            if(!Active||CW!=Width||CH!=Height||!IsWindowVisible(Route.destination)||IsIconic(Route.destination)||
               !ClientToScreen(Route.sender,&A)||!ClientToScreen(Route.destination,&B)||A.x!=B.x||A.y!=B.y||
               GetDpiForWindow(Route.sender)!=GetDpiForWindow(Route.destination)){
                word(C.controlReady).store(0);
                if(Route.down){Route.release();RecordInput();}
                if(Waiting())Bus.fail(BadSource);
                return;
            }
        }
        if(Waiting()){
            auto& T=Bus.timed->transition;
            word(C.controlReady).store(0);
            if(Route.down){Route.release();RecordInput();}
            RECT Native{};
            if(Route.errors||!IsWindowVisible(Route.sender)||IsIconic(Route.sender)||
               !GetClientRect(Route.destination,&Native)||Native.right!=Width||Native.bottom!=Height||
               GetForegroundWindow()!=Route.sender){
                Bus.fail(BadSource);
                return;
            }
            if(word(T.phase).load()==SuspendInput){
                LastSelection.store(0);
                word(T.blockedAt).store(int32(Route.sent));
                word(T.phase).store(AwaitImage);
            }
            return;
        }
        Route.image={0,0,uint32(Width),uint32(Height)};
        Route.size={uint32(CW),uint32(CH)};
        word(C.controlReady).store(1);
        if(PointerAudit)PointerAudit->Rest(Route,C,Active);
    }
    struct FSurface {
        FTextureRHIRef Image;
        uint64 Handle=0,Epoch=0;
    } Slots[2];
    FTextureRHIRef Current;
    ComPtr<ID3D12Fence> Ready, Release;
    uint64 ReadyHandle=0, ReleaseHandle=0, LastSequence=0, LastSource=0;
    uint64 Start=ticks(),LastNew=0;
    FDelegateHandle Callback, Update;
    SWindow* Window=nullptr;
    FString Capture;
    int32 LastCapture=0;

    template<typename T>
    bool Import(uint64 Value, ComPtr<T>& Result){
        HANDLE Local=nullptr;
        if(!handle32(Value) || !DuplicateHandle(Bus.other,reinterpret_cast<HANDLE>(UPTRINT(Value)),
            GetCurrentProcess(),&Local,0,false,DUPLICATE_SAME_ACCESS))
            return Bus.fail(BadImport,HRESULT_FROM_WIN32(GetLastError()));
        HRESULT Hr=GetID3D12DynamicRHI()->RHIGetDevice(0)->OpenSharedHandle(Local,IID_PPV_ARGS(&Result));
        CloseHandle(Local);
        return SUCCEEDED(Hr)||Bus.fail(BadImport,Hr);
    }
    bool Bind(const Frame& P){
        if(!Ready){
            if(!Import(P.readyFence,Ready)||!Import(P.releaseFence,Release))return false;
            ReadyHandle=P.readyFence;
            ReleaseHandle=P.releaseFence;
        }
        if(ReadyHandle!=P.readyFence||ReleaseHandle!=P.releaseFence)return Bus.fail(BadDescriptor);
        FSurface& Surface=Slots[P.slot];
        if(!Surface.Image){
            ComPtr<ID3D12Resource> Resource;
            if(!Import(P.image,Resource))return false;
            const auto D=Resource->GetDesc();
            if(D.Dimension!=D3D12_RESOURCE_DIMENSION_TEXTURE2D||D.Format!=DXGI_FORMAT(P.format)||
               D.SampleDesc.Count!=1||D.DepthOrArraySize!=1||D.MipLevels!=1||
               D.Width!=P.width||D.Height!=P.height||(D.Flags&D3D12_RESOURCE_FLAG_DENY_SHADER_RESOURCE))
                return Bus.fail(BadDescriptor);
            auto Format=P.format==RGBA8?PF_R8G8B8A8:PF_B8G8R8A8;
            Surface.Image=GetID3D12DynamicRHI()->RHICreateTexture2DFromResource(
                Format,ETextureCreateFlags::Shared|ETextureCreateFlags::ShaderResource,
                FClearValueBinding::None,Resource.Get());
            if(!Surface.Image)return Bus.fail(BadImport);
            Surface.Handle=P.image;
            if(!Current){
                const auto Desc=FRHITextureCreateDesc::Create2D(TEXT("Pairing.Current"),P.width,P.height,Format)
                    .SetFlags(ETextureCreateFlags::ShaderResource).SetInitialState(ERHIAccess::CopyDest);
                Current=FRHICommandListExecutor::GetImmediateCommandList().CreateTexture(Desc);
            }
        }
        if(Surface.Handle!=P.image||Surface.Image->GetSizeX()!=P.width||Surface.Image->GetSizeY()!=P.height||
           Surface.Image->GetFormat()!=Current->GetFormat()||Current->GetSizeXYZ()!=Surface.Image->GetSizeXYZ())
            return Bus.fail(ResizeNeeded);
        return true;
    }
    bool Take(FRHICommandListImmediate& Cmd){
        auto& C=Bus.page->control;
        int Index=-1;
        for(int I=0; I<2; ++I){
            Slot& Item=Bus.page->slots[I];
            if(word(Item.phase).load()==Published &&
               (Index<0 || Item.packet.sequence<Bus.page->slots[Index].packet.sequence))Index=I;
        }
        if(Index<0)return false;
        Slot& Item=Bus.page->slots[Index];
        const Frame P=Item.packet;
        if(!valid(P,Bus.peer,Bus.generation,Index,LastSequence,Slots[Index].Epoch)||P.source<=LastSource){
            word(C.invalid).fetch_add(1);
            return Bus.fail(BadDescriptor);
        }
        if(!Bind(P)) return false;
        const uint64 Value=Ready->GetCompletedValue();
        if(Value==UINT64_MAX)return Bus.fail(LostFence);
        if(!completed(Value,P.readyValue))return false;
        word(Item.phase).store(Reading);
        Item.observed=ticks();
        auto& Imported=Slots[Index].Image;
        Cmd.Transition(FRHITransitionInfo(Imported,ERHIAccess::Unknown,ERHIAccess::CopySrc));
        Cmd.Transition(FRHITransitionInfo(Current,ERHIAccess::Unknown,ERHIAccess::CopyDest));
        Cmd.CopyTexture(Imported,Current,FRHICopyTextureInfo());
        Cmd.Transition(FRHITransitionInfo(Imported,ERHIAccess::CopySrc,ERHIAccess::SRVMask));
        Cmd.Transition(FRHITransitionInfo(Current,ERHIAccess::CopyDest,ERHIAccess::SRVMask));
        Item.copied=ticks();
        if(auto* Record=Bus.row(P.source)){
            Record->observed=Item.observed;
            Record->imported=Item.copied;
        }
        Slots[Index].Epoch=P.epoch;
        LastSequence=P.sequence;
        LastSource=P.source;
        LastNew=ticks();
        Cmd.EnqueueLambda([this,Index,Signal=P.releaseValue](FRHICommandListImmediate& Executing){
            GetID3D12DynamicRHI()->RHISignalManualFence(Executing,Release.Get(),Signal);
            Slot& Done=Bus.page->slots[Index];
            Done.submitted=ticks();
            if(auto* Record=Bus.row(Done.packet.source))Record->submitted=Done.submitted;
            word(Done.phase).store(Releasing);
        });
        return true;
    }
    bool BeginTransition(uint64 Now,uint64 Hz){
        auto& C=Bus.page->control;
        // A pending image or a GPU/transport stall must take normal recovery.
        if(Bus.stopping()||word(C.command).load()!=1||!word(C.hostActive).load()||
           word(C.nativeActive).load()||word(C.nativeOccluded).load()||!word(C.controlReady).load()||
           word(C.inputError).load()||word(C.invalid).load()||word(C.shown).load()<2||
           word(C.nativeEvents).load()!=int32(LastSource)||word(C.latestShown).load()!=int32(LastSource)||
           word(C.published).load()!=word(C.shown).load()||!LastSelection.load()||
           !Gap.begin(LastNew,SelectionAtOutput,Now,Hz))return false;
        auto& T=Bus.timed->transition;
        word(T.lastSource).store(int32(LastSource));
        word(T.firstBack).store(0);
        word(T.secondBack).store(0);
        word(T.gapMs).store(0);
        word(T.startMs).store(int32((Now-LastNew)*1000/Hz));
        word(T.selectionMs).store(int32((LastNew-SelectionAtOutput)*1000/Hz));
        word(T.blockedAt).store(0);
        word(T.resumedAt).store(0);
        word(T.count).fetch_add(1);
        word(T.phase).store(SuspendInput);
        word(C.controlReady).store(0);
        return true;
    }
    void Render(SWindow& Which, ISlateViewportProvider& Viewport){
        if(&Which!=Window||Bus.stopping())return;
        auto& C=Bus.page->control;
        auto* Back=Viewport.GetBackBufferResource();
        if(!Back)return;
        word(C.outputs).fetch_add(1);
        if(Bus.flags==StartupFlags&&!word(C.startPermit).load()){
            if(Back->GetSizeX()!=1920||Back->GetSizeY()!=1080){Bus.fail(BadBackbuffer);return;}
            // The Slate loading panel is in this backbuffer. Never count it as a game image.
            word(C.ack).fetch_add(1);
            return;
        }
        if((Bus.flags&Proof) && word(C.command).load()==-1)return; // delay test only
        if(BriefFocus&&focusPending(word(C.switchRequest).load())){
            // Leave the Slate panel visible. Do not consume or count a queued
            // game image while Windows input belongs to the native child.
            word(C.skipped).fetch_add(1);
            return;
        }
        if(TransitionCheck&&Gap.anchor){
            auto& T=Bus.timed->transition;
            if(Gap.step(ticks(),frequency(),false)==GapExpired){Bus.fail(Stalled);return;}
            if(word(T.phase).load()==SuspendInput){
                word(T.panels).fetch_add(1);
                return;
            }
        }
        auto& Cmd=FRHICommandListExecutor::GetImmediateCommandList();
        if(PointerAudit)PointerAudit->Render(Cmd,Current.GetReference(),LastSource,C);
        bool Fresh=Take(Cmd);
        if(!LastSequence||Bus.stopping())return;
        if(Back->GetSizeXYZ()!=Current->GetSizeXYZ() ||
           (Back->GetFormat()!=PF_B8G8R8A8 && Back->GetFormat()!=PF_R8G8B8A8 &&
            Back->GetFormat()!=PF_A2B10G10R10)){
            word(C.width).store(Back->GetSizeX());
            word(C.height).store(Back->GetSizeY());
            word(C.format).store(int32(Back->GetFormat()));
            Bus.fail(BadBackbuffer);return;
        }
        const uint64 Now=ticks(),Hz=frequency();
        const bool Stale=!Fresh && Now-LastNew>=Hz*2 && !(Bus.flags&Proof);
        // Diagnostic only. Leave the loading panel in the backbuffer after
        // exactly one game image. The startup clocks are never reset here.
        if(Stale&&LoadingCheck&&LastSource==1&&LastSequence==1&&!word(C.command).load()){
            word(C.skipped).fetch_add(1);
            return;
        }
        bool Resume=false;
        if(TransitionCheck&&word(C.command).load()==1){
            auto& T=Bus.timed->transition;
            if(Fresh)SelectionAtOutput=LastSelection.load();
            // Prepare Slate behind the game before the cutoff, without a
            // persistent fullscreen layer or any change to live game pixels.
            if(!Fresh&&Now-LastNew>=Hz*3/2)PreparePanel.store(true);
            if(Gap.anchor){
                const auto Step=Gap.step(Now,Hz,Fresh);
                if(Step==GapExpired){Bus.fail(Stalled);return;}
                if(Step==GapPanel){
                    word(T.panels).fetch_add(1);
                    return;
                }
                if(Step==GapFirst&&Fresh){
                    word(T.gapMs).store(int32((LastNew-Gap.anchor)*1000/Hz));
                    word(T.firstBack).store(int32(LastSource));
                    word(T.phase).store(AwaitPair);
                }
                Resume=Step==GapResume;
            }else if(Stale&&BeginTransition(Now,Hz)){
                word(T.panels).fetch_add(1);
                return;
            }
            if(Fresh)PreparePanel.store(false);
        }
        // Display-referred UNORM. One texel per pixel, no post processing.
        {
            FRDGBuilder Graph(Cmd);
            auto* Input=Graph.RegisterExternalTexture(CreateRenderTarget(Current,TEXT("Pairing.SDR")));
            auto* Output=Graph.RegisterExternalTexture(CreateRenderTarget(Back,TEXT("Pairing.Screen")));
            AddDrawTexturePass(Graph,GetGlobalShaderMap(GMaxRHIFeatureLevel),Input,Output,FRDGDrawTextureInfo{});
            Graph.Execute();
        }
        if(Fresh){
            if(auto* Record=Bus.row(LastSource))Record->queued=ticks();
            if(auto* D=Bus.detail(LastSource)){
                FPairedTiming::Instance().Tag(*D,LastSource);
                // Read a single known fixture pixel only. The real SFC HWND
                // can never qualify, even if the fixture flag is set.
                if(Bus.delivery->header.fixture){
                    wchar_t Name[64]{};
                    HWND SourceWindow=reinterpret_cast<HWND>(UPTRINT(uint32(word(C.nativeWindow).load())));
                    DWORD Pid=0;
                    if(GetWindowThreadProcessId(SourceWindow,&Pid)&&Pid==Bus.peer.producer&&
                       ::GetClassNameW(SourceWindow,Name,64)&&!wcscmp(Name,L"SfcPairFixture")&&
                       Back->GetSizeX()>17&&Back->GetSizeY()>205){
                        TArray<FColor> Pixels;
                        FReadSurfaceDataFlags ReadFlags(RCM_UNorm);
                        ReadFlags.SetLinearToGamma(false);
                        Cmd.ReadSurfaceData(Back,FIntRect(17,205,18,206),Pixels,ReadFlags);
                        if(Pixels.Num()==1){
                            const FColor Pixel=Pixels[0];
                            D->marker=uint32(Pixel.R)|(uint32(Pixel.G)<<8)|(uint32(Pixel.B)<<16)|(uint32(Pixel.A)<<24);
                        }
                    }
                }
            }
            word(C.latestShown).store(int32(LastSource));
            word(C.shown).fetch_add(1);
            word(C.hostReady).store(1);
            if(Resume){
                auto& T=Bus.timed->transition;
                word(T.secondBack).store(int32(LastSource));
                word(T.resumedAt).store(word(C.inputEvents).load());
                word(T.resumed).fetch_add(1);
                word(T.phase).store(Playing); // CheckWindow must still revalidate both clients.
            }
        } else {
            word(C.repeats).fetch_add(1);
            if(Stale)Bus.fail(Stalled);
        }
        // A standalone fixture can request four independent backbuffer readbacks.
        // None of these CPU reads is available in the game path.
        if((Bus.flags&Proof)&&!Capture.IsEmpty()&&Fresh&&LastCapture<4){
            TArray<FColor> Pixels;
            FReadSurfaceDataFlags ReadFlags(RCM_UNorm);
            ReadFlags.SetLinearToGamma(false);
            Cmd.ReadSurfaceData(Back,FIntRect(0,0,Back->GetSizeX(),Back->GetSizeY()),Pixels,ReadFlags);
            FString Name=Capture/FString::Printf(TEXT("frame-%llu.bgra"),LastSource);
            if(!FFileHelper::SaveArrayToFile(TArrayView<const uint8>(reinterpret_cast<const uint8*>(Pixels.GetData()),
                 Pixels.Num()*sizeof(FColor)),*Name))Bus.fail(BadBackbuffer);
            word(C.ack).store(++LastCapture);
        }
    }
    void Tick(){
        auto& C=Bus.page->control;
        if(!Window&&!Bus.stopping()){
            if(auto* Engine=Cast<UGameEngine>(GEngine))Window=Engine->GameViewportWindow.Pin().Get();
            if(!Window&&GEngine->GameViewport)Window=GEngine->GameViewport->GetWindow().Get();
            if(Window&&Window->GetNativeWindow().IsValid()){
                Route.sender=static_cast<HWND>(Window->GetNativeWindow()->GetOSWindowHandle());
                word(C.hostWindow).store(int32(UPTRINT(Route.sender)));
                word(C.hostPlaced).store(Window->GetWindowMode()==EWindowMode::WindowedFullscreen?2:
                    Window->GetWindowMode()==EWindowMode::Fullscreen?3:1);
            }else Window=nullptr;
        }
        if(Window&&!Bound&&!Bus.stopping()&&word(C.phase).load()==1){
            if(!Bus.bind(false)){ Bus.fail(BadSession);return; }
            if(LoadingCheck&&(Bus.flags!=StartupFlags||!Loading.IsValid())){Bus.fail(BadSession);return;}
            Bus.peer.luid=adapter(GetID3D12DynamicRHI()->RHIGetDevice(0)->GetAdapterLuid());
            Supervisor=OpenProcess(SYNCHRONIZE,false,DWORD(word(C.controlPid).load()));
            if(!Supervisor){ Bus.fail(BadSession);return; }
            if(Bus.flags&Proof)Capture=FPlatformMisc::GetEnvironmentVariable(TEXT("SFC_PAIR_CAPTURE"));
            else{
                // Same 360 Hz upper bound as the timed offscreen control. This
                // caps redundant idle work, never the game or its deadline.
                const float Prior=GEngine->GetMaxFPS();
                if(Prior<=0.f||Prior>360.f){
                    PreviousMax=Prior;
                    GEngine->SetMaxFPS(360.f);
                }
                word(C.hostHz).store(int32(GEngine->GetMaxFPS()));
                Application=static_cast<FWindowsApplication*>(FSlateApplication::Get().GetPlatformApplication().Get());
                if(!Application){ Bus.fail(BadSession);return; }
                Application->AddMessageHandler(*this);
                if((Bus.flags&Trace)&&FParse::Param(FCommandLine::Get(),TEXT("SFCPointerCheck")))
                    PointerAudit=MakeUnique<FPointerAudit>();
                GEngine->GameViewport->SetMouseCaptureMode(EMouseCaptureMode::NoCapture);
                GEngine->GameViewport->SetMouseLockMode(EMouseLockMode::DoNotLock);
                if(UWorld* World=GEngine->GameViewport->GetWorld()){
                    if(auto* Player=World->GetFirstPlayerController()){
                        // Retain absolute GameAndUI input. Suppress only UE's
                        // duplicate shape, never change the OS visibility count.
                        Player->SetShowMouseCursor(true);
                        Player->DefaultMouseCursor=EMouseCursor::None;
                        Player->CurrentMouseCursor=EMouseCursor::None;
                        Player->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false)
                            .SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
                    }
                }
            }
            if(Bus.delivery)FPairedTiming::Instance().Attach(Bus.delivery);
            Bound=true;
            Callback=FSlateApplication::Get().GetRenderer()->OnBackBufferReadyToPresent().AddRaw(
                this,&FPairedDisplay::Render);
        }
        if(Bound&&!Bus.stopping()){
            if(!Bus.alive()||WaitForSingleObject(Supervisor,0)!=WAIT_TIMEOUT) Bus.fail(PeerGone);
            else CheckWindow();
        }
        if((!word(Bus.page->control.hostReady).load()||
            (LoadingCheck&&word(Bus.page->control.shown).load()<2))&&ticks()-Start>frequency()*20)
            Bus.fail(Window?Stalled:BadBackbuffer);
        if(Bus.stopping()){
            ReturnControl();
            word(Bus.page->control.consumerAlive).store(-1);
            FPlatformMisc::RequestExit(false);
        }
        else word(Bus.page->control.consumerAlive).fetch_add(1);
    }
    void Shutdown(){
        ReturnControl();
        EndLoading();
        if(PreviousMax.IsSet()&&GEngine&&GEngine->GetMaxFPS()==360.f)
            GEngine->SetMaxFPS(PreviousMax.GetValue());
        if(Application)Application->RemoveMessageHandler(*this);
        if(Supervisor)CloseHandle(Supervisor);
        word(Bus.page->control.consumerAlive).store(-2);
        FCoreDelegates::OnBeginFrame.Remove(Update);
        if(FSlateApplication::IsInitialized())
            FSlateApplication::Get().GetRenderer()->OnBackBufferReadyToPresent().Remove(Callback);
        FlushRenderingCommands();
        if(Bound&&Bus.delivery)FPairedTiming::Instance().Detach();
        if(PointerAudit)PointerAudit->Save();
        if(StopEvent.Message){
            FFileHelper::SaveArrayToFile(TArrayView<const uint8>(reinterpret_cast<const uint8*>(&StopEvent),
                sizeof(StopEvent)),*(FPaths::ProjectSavedDir()/TEXT("paired-window-stop.bin")));
        }
        word(Bus.page->control.consumerAlive).store(-3);
        delete this;
    }
public:
    bool Init(){
        Bus.open(false); // A verified game PID may arrive after the host window.
        if(!Bus.page||!IsRHID3D12()||!GEngine||!GEngine->GameViewport||!FSlateApplication::IsInitialized())
            return Bus.fail(BadSession);
        GEngine->GameViewport->bDisableWorldRendering=true;
        LoadingCheck=FParse::Param(FCommandLine::Get(),TEXT("SFCPairLoadingCheck"));
        BriefFocus=FParse::Param(FCommandLine::Get(),TEXT("SFCPairBriefFocus"));
        TransitionCheck=FParse::Param(FCommandLine::Get(),TEXT("SFCPairTransition"));
        if((BriefFocus&&!LoadingCheck)||(TransitionCheck&&!BriefFocus))return Bus.fail(BadSession);
        if(FParse::Param(FCommandLine::Get(),TEXT("SFCPresentFirst")))StartLoading();
        Update=FCoreDelegates::OnBeginFrame.AddRaw(this,&FPairedDisplay::Tick);
        FCoreDelegates::OnEnginePreExit.AddRaw(this,&FPairedDisplay::Shutdown);
        return true;
    }
};
}
bool StartPairedDisplay(){
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("SFC_PAIR_LINK")).IsEmpty())return false;
    auto* Display=new FPairedDisplay();
    if(!Display->Init()){delete Display;FPlatformMisc::RequestExitWithStatus(false,2);}
    return true;
}

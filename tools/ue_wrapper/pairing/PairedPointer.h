#pragma once
// Optional C laboratory only. No desktop pixels, typed contents or device input.
// Compare the last image containing the game's drawn cursor with its corresponding
// client position. Do not correct clicks from this measurement on the fly.
#include "RHIGPUReadback.h"
#include "Containers/Queue.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"

namespace sfc_pair {
struct FPointerSample {
    uint32 MagicValue=0x31525053,VersionValue=1,Format=0,Kind=0;
    uint64 Clock=0,Source=0,Seen=0,Still=0;
    int32 X=0,Y=0,EventX=0,EventY=0,SentX=0,SentY=0,NativeX=0,NativeY=0;
    int32 OffsetX=0,OffsetY=0,Width=0,Height=0,ClientW=0,ClientH=0,Dpi=0,TargetDpi=0;
};
static_assert(sizeof(FPointerSample)==112);

class FPointerAudit {
    static constexpr int32 Side=192;
    static constexpr int32 Limit=24;
    TQueue<FPointerSample,EQueueMode::Spsc> Queue;
    // Only the game thread posts events. Suppress jitter around a resting point.
    int32 Count=0,HoverCount=0;
    uint64 Moved=0;
    int32 HereX=-1,HereY=-1;
    bool Recorded=false;
    // Only the render thread touches the pending copy and Samples until shutdown.
    FPointerSample Pending;
    TUniquePtr<FRHIGPUTextureReadback> Reader;
    TArray<uint8> Samples;

    void Submit(const InputRoute& Route,Control& C,uint32 Kind,int32 X,int32 Y,uint64 Now){
        if(Count>=Limit||!Route.owns()||Route.sender!=GetForegroundWindow()||
           !word(C.controlReady).load()||word(C.command).load()!=1||
           X<0||Y<0||X>=int32(Route.image.width)||Y>=int32(Route.image.height))return;
        POINT Position{X,Y},Base{};
        if(!ClientToScreen(Route.sender,&Position)||!ScreenToClient(Route.destination,&Position)||
           !ClientToScreen(Route.sender,&Base)||!ScreenToClient(Route.destination,&Base))return;
        FPointerSample Hit;
        Hit.Kind=Kind;Hit.Clock=Now;Hit.Seen=uint32(word(C.latestShown).load());
        Hit.Still=Moved&&Now>Moved?Now-Moved:0;
        Hit.Width=Route.image.width;Hit.Height=Route.image.height;
        if(!Hit.Seen||Hit.Width<Side||Hit.Height<Side)return;
        Hit.X=FMath::Clamp(X-Side/2,0,Hit.Width-Side);
        Hit.Y=FMath::Clamp(Y-Side/2,0,Hit.Height-Side);
        Hit.EventX=X;Hit.EventY=Y;
        Hit.SentX=int16(LOWORD(Route.point));Hit.SentY=int16(HIWORD(Route.point));
        Hit.NativeX=Position.x;Hit.NativeY=Position.y;
        Hit.OffsetX=Base.x;Hit.OffsetY=Base.y;
        Hit.ClientW=Route.size.width;Hit.ClientH=Route.size.height;
        Hit.Dpi=GetDpiForWindow(Route.sender);Hit.TargetDpi=GetDpiForWindow(Route.destination);
        Queue.Enqueue(Hit);
        ++Count;
    }
public:
    void Input(const InputRoute& Route,Control& C,UINT Msg,LPARAM L){
        if(Msg!=WM_MOUSEMOVE&&Msg!=WM_LBUTTONDOWN&&Msg!=WM_RBUTTONDOWN)return;
        const int32 X=int16(LOWORD(L)),Y=int16(HIWORD(L));
        const uint64 Now=ticks();
        if(!Moved||X!=HereX||Y!=HereY){
            Moved=Now;HereX=X;HereY=Y;Recorded=false;
        }
        if(Msg!=WM_MOUSEMOVE)Submit(Route,C,Msg==WM_LBUTTONDOWN?1:2,X,Y,Now);
    }
    void Rest(const InputRoute& Route,Control& C,bool Active){
        if(!Active){Moved=0;Recorded=false;return;}
        if(!Moved||Recorded||HoverCount>=12||Route.down)return;
        const uint64 Now=ticks();
        if(Now-Moved<frequency()*2/5)return;
        Recorded=true;
        ++HoverCount;
        Submit(Route,C,3,HereX,HereY,Now);
    }
    void Render(FRHICommandListImmediate& Cmd,FRHITexture* Previous,uint64 SourceID,Control& C){
        if(!Previous||!SourceID)return;
        if(Pending.Source){
            if(!Reader->IsReady())return;
            int32 Pitch=0,Height=0;
            const auto* Data=static_cast<const uint8*>(Reader->Lock(Pitch,&Height));
            if(Data){
                if(Pitch>=Side&&Height>=Side){
                    Samples.Append(reinterpret_cast<const uint8*>(&Pending),sizeof(Pending));
                    for(int32 Y=0;Y<Side;++Y)Samples.Append(Data+Y*Pitch*4,Side*4);
                    word(C.pointer).fetch_add(1);
                }
                Reader->Unlock();
            }
            Pending.Source=0;
        }
        FPointerSample Hit;
        if(!Queue.Dequeue(Hit)||Hit.Width!=Previous->GetSizeX()||Hit.Height!=Previous->GetSizeY())return;
        if(!Reader)Reader=MakeUnique<FRHIGPUTextureReadback>(TEXT("SFC.PointerAudit"));
        Pending=Hit;
        Pending.Source=SourceID;
        Pending.Format=Previous->GetFormat()==PF_R8G8B8A8?RGBA8:BGRA8;
        Cmd.Transition(FRHITransitionInfo(Previous,ERHIAccess::SRVMask,ERHIAccess::CopySrc));
        Reader->EnqueueCopy(Cmd,Previous,FIntVector(Pending.X,Pending.Y,0),0,FIntVector(Side,Side,1));
        Cmd.Transition(FRHITransitionInfo(Previous,ERHIAccess::CopySrc,ERHIAccess::SRVMask));
    }
    void Save()const{
        // The diagnostic host has a private -UserDir beside its own session.
        if(!Samples.IsEmpty())FFileHelper::SaveArrayToFile(Samples,*(FPaths::ProjectSavedDir()/TEXT("pointer.bin")));
    }
};
}

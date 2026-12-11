#pragma once
#include "gate_contract.h"

// Opt-in development metadata in already-reserved bytes. Never an admission proof.
namespace native_gate_diagnostics {
constexpr DWORD Magic=0x3144474e;
enum Stage:DWORD {Hook=1,Unselected,Unqualified,Qualified,Dispatch,Receiver,
    Invalid,NoPeer,Disabled,SourceMismatch,AlreadyAttempted};
struct Data {
    volatile LONG guard=0;DWORD magic=0,hooks=0,qualified=0,dispatches=0,receiverCalls=0;
    DWORD precheckRejected=0,peerRejected=0,sourceRejected=0,lastStage=0,frame=0,owner=0,detail=0,rejectMask=0;
};
static_assert(sizeof(Data)==sizeof(native_gate::Recovery::reserved));
inline bool requested(){wchar_t flag[2]{};return GetEnvironmentVariableW(L"SFC_NATIVE_GATE_DIAGNOSTICS",flag,2)==1&&flag[0]==L'1';}
inline void record(native_gate::Store& store,Stage stage,DWORD frame,DWORD owner,DWORD detail=0){
    auto& d=*reinterpret_cast<Data*>(store.header.recovery.reserved);
    const LONG before=InterlockedCompareExchange(&d.guard,0,0);
    if((before&1)||InterlockedCompareExchange(&d.guard,before+1,before)!=before)return;
    if(d.magic!=Magic){memset(reinterpret_cast<BYTE*>(&d)+4,0,sizeof(d)-4);d.magic=Magic;}
    if(stage==Hook)++d.hooks;
    if(stage==Qualified)++d.qualified;
    if(stage==Dispatch)++d.dispatches;
    if(stage==Receiver)++d.receiverCalls;
    if(stage==Invalid||stage==Disabled)++d.precheckRejected;
    if(stage==NoPeer)++d.peerRejected;
    if(stage==SourceMismatch)++d.sourceRejected;
    if(stage==Unselected||stage==Unqualified||stage>=Invalid){
        d.rejectMask|=1u<<stage;
        // Incidental unselected wrappers must not erase the receiver's actual
        // refusal. Preserve the latest receiver failure once one is observed.
        if(stage>=Invalid||d.lastStage<Invalid){d.lastStage=stage;d.frame=frame;d.owner=owner;d.detail=detail;}
    }
    MemoryBarrier();InterlockedExchange(&d.guard,before+2);
}
}

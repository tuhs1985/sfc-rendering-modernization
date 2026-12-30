"""Prepare an isolated, clock-only UE Shipping probe for the KCL replay."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT/'artifacts/bridge-simulator/activation'
PRIVATE = LAB/'src/ue_wrapper/Plugins/SFCBridge/Source/SFCBridgeRuntime/Private'


def inject(name, replacements):
    path = PRIVATE/name
    source = path.read_text(encoding='utf8')
    for key, replacement in replacements:
        if source.count(key)!=1:
            raise ValueError(f'Review probe anchor {key}')
        source=source.replace(key,replacement)
    path.write_text(source,encoding='utf8')


def prepare():
    from experiment_storage import preflight
    preflight(4*1024**3)
    LAB.mkdir(exist_ok=False)
    shutil.copytree(ROOT/'src/ue_wrapper',LAB/'src/ue_wrapper',
        ignore=shutil.ignore_patterns('Binaries','Intermediate','DerivedDataCache','Saved','*.pdb','*.log'))
    for group in ['src/rendering/ue','src/transport','tools']:
        for path in (ROOT/group).rglob('*.h'):
            dst=LAB/path.relative_to(ROOT)
            dst.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(path,dst)
    inject('SFCRegistryMode.cpp',[
        ('bool ASFCInspectionMode::TickRegistry(){', r'''namespace {
struct FActivationSample {
    uint64 Frame=0,Sequence=0,Hash=0,Offer=0,Poll=0,First=0,Events=0,Assets=0,Bound=0,Sync=0,Prepared=0,Colour=0,Done=0;
};
FActivationSample Entries[4096];
int SampleCount=0;
void SaveActivation(const FString& Directory){
    FString Text=TEXT("frame,sequence,hash,offer,poll,first,ticks,assets,bound,sync,prepared,colour,done\n");
    for(int I=0;I<SampleCount;++I){
        const auto& S=Entries[I];
        Text+=FString::Printf(TEXT("%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n"),
            S.Frame,S.Sequence,S.Hash,S.Offer,S.Poll,S.First,S.Events,S.Assets,S.Bound,S.Sync,S.Prepared,S.Colour,S.Done);
    }
    FFileHelper::SaveStringToFile(Text,*(Directory/TEXT("activation.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}
}
bool ASFCInspectionMode::TickRegistry(){'''),
        ('if(Stopped){FPlatformMisc','if(Stopped){SaveActivation(OutputDirectory);FPlatformMisc'),
        ('    if(!AssetPreparation)AssetPreparation=',r'''    static FActivationSample Current;
    if(Snapshot.Sequence!=Current.Sequence){
        Current={};Current.Frame=Snapshot.Frame;Current.Sequence=Snapshot.Sequence;Current.Hash=Snapshot.FrameHash;
        Current.Offer=Snapshot.Offered;Current.Poll=TickStarted;Current.First=FPlatformTime::Cycles64();
    }
    ++Current.Events;
    if(!AssetPreparation)AssetPreparation='''),
        ('    bool Admitted=false;', '    if(Completed.Num())Current.Assets=FPlatformTime::Cycles64();\n    bool Admitted=false;'),
        ('    AssetPreparation->Dispatch(', '    if(Admitted)Current.Bound=FPlatformTime::Cycles64();\n    AssetPreparation->Dispatch('),
        ('        bool Capture=false;', '        Current.Sync=FPlatformTime::Cycles64();\n        bool Capture=false;'),
        ('            SceneWorld->Capture();','            Current.Prepared=FPlatformTime::Cycles64();SceneWorld->Capture();Current.Colour=FPlatformTime::Cycles64();'),
        ('if(!GameOutput->AfterCapture(SceneWorld,Error)){Fail(Error);return false;}','''if(!GameOutput->AfterCapture(SceneWorld,Error)){Fail(Error);return false;}
            Current.Done=FPlatformTime::Cycles64();
            if(SampleCount<4096)Entries[SampleCount++]=Current;''')])
    inject('SFCOutputProducer.cpp',[
        ('#include "SFCOutputProducer.h"',r'''#include "SFCOutputProducer.h"
#include "Misc/FileHelper.h"
namespace {
struct FCopySample {uint64 Frame=0,Sequence=0,Hash=0,Reserve=0,Render=0,Rhi=0,Publish=0;};
FCopySample Copies[4096];
void SaveCopies(){
    const auto Dir=FPlatformMisc::GetEnvironmentVariable(TEXT("SFC_UE_STAGE_TRACE"));
    if(Dir.IsEmpty())return;
    FString Text=TEXT("frame,sequence,hash,reserve,render,rhi,publish\n");
    for(const auto& S:Copies)if(S.Frame)
        Text+=FString::Printf(TEXT("%llu,%llu,%llu,%llu,%llu,%llu,%llu\n"),S.Frame,S.Sequence,S.Hash,S.Reserve,S.Render,S.Rhi,S.Publish);
    FFileHelper::SaveStringToFile(Text,*(Dir/TEXT("submission.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}
}'''),
        ('    ENQUEUE_RENDER_COMMAND(SFCExportPair)([Shared,Packet,Planes,','''    FCopySample* Sample=Packet.identity.output<4096?&Copies[Packet.identity.output]:nullptr;
    if(Sample)*Sample={Packet.identity.frame,Packet.identity.sequence,Packet.identity.cohort,FPlatformTime::Cycles64()};
    ENQUEUE_RENDER_COMMAND(SFCExportPair)([Shared,Packet,Sample,Planes,'''),
        ('        FTextureRHIRef Input[]{A,B,C};','        if(Sample)Sample->Render=FPlatformTime::Cycles64();\n        FTextureRHIRef Input[]{A,B,C};'),
        ('Cmd.EnqueueLambda([Shared,Packet](FRHICommandListImmediate& Executing){','Cmd.EnqueueLambda([Shared,Packet,Sample](FRHICommandListImmediate& Executing){\n            if(Sample)Sample->Rhi=FPlatformTime::Cycles64();'),
        ('Shared->Channel->publish_reserved(Packet);','Shared->Channel->publish_reserved(Packet);\n            if(Sample)Sample->Publish=FPlatformTime::Cycles64();'),
        ('    FlushRenderingCommands();','    FlushRenderingCommands();SaveCopies();')])

def package():
    # Same cooked content and receiver, with only the offline instrumented
    # binary substituted. Never install this build or emit a player receipt.
    exe='SFCUEWrapper-Win64-Shipping.exe'
    binary=LAB/'src/ue_wrapper/Binaries/Win64'/exe
    if not binary.is_file():raise FileNotFoundError(binary)
    target=LAB/'package/Windows'
    shutil.copytree(ROOT/'artifacts/ue-foundation/Shipping/package/Windows',target,
                    ignore=shutil.ignore_patterns('Saved','*.pdb',exe))
    shutil.copyfile(binary,target/'SFCUEWrapper/Binaries/Win64'/exe)
    shutil.copyfile(ROOT/'artifacts/ue-foundation/gpu-exchange/ue_output_receiver.exe',LAB/'ue_output_receiver.exe')


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--package']:package()
    elif not sys.argv[1:]:prepare()
    else:raise SystemExit('Expected no arguments or --package')

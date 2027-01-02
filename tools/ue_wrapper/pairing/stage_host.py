"""Stage just the qualified source and cook for a separate UE Shipping presenter."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from pin_baseline import OUT, ROOT, SHIPPING, inventory, freeze
sys.path.insert(0, str(ROOT/'tools/remix_runtime'))
sys.path.insert(0, str(ROOT/'tools/ue_wrapper'))
from engine_location import engine_root
from evidence_budget import require_artifact_space

LAB = OUT/'stage'
PROJECT = LAB/'src/ue_wrapper'
PACKAGE = OUT/'package/Windows'
APP = Path('SFCUEWrapper/Binaries/Win64/SFCUEWrapper-Win64-Shipping.exe')
HOST = PACKAGE/APP
DUPLEX = OUT/'duplex'
PRIVATE = Path('Plugins/SFCBridge/Source/SFCBridgeRuntime/Private')
HERE = Path(__file__).resolve().parent


def copy_if_changed(source, dest):
    if not dest.exists() or source.read_bytes() != dest.read_bytes():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)


def once(text,old,new):
    if text.count(old)!=1:
        raise ValueError('Review changed isolated entry point: '+old)
    return text.replace(old,new)


def entry(code,duplex):
    # Leave the ordinary standalone and C binaries independent. In D, keep
    # the same world tick and disable the redundant main scene as in A.
    startup='if (StartPairedDisplay()) { SetActorTickEnabled(false); return; }'
    if duplex:
        startup='''const bool Duplex=FParse::Param(FCommandLine::Get(),TEXT("SFCDuplexProof"));
    if (Duplex && (!FParse::Param(FCommandLine::Get(),TEXT("SFCDiagnostics")) ||
                   !FParse::Param(FCommandLine::Get(),TEXT("SFCNativeCohort")) ||
                   !FParse::Param(FCommandLine::Get(),TEXT("SFCNativeReplacement")) ||
                   !FParse::Param(FCommandLine::Get(),TEXT("SFCNoMainView")) ||
                   !StartPairedDisplay())) {
        FPlatformMisc::RequestExitWithStatus(false,2);return;
    }'''
        pace='FParse::Param(FCommandLine::Get(),TEXT("RenderOffscreen"))&&'
        code=once(code,pace,'(Duplex||'+pace[:-2]+')&&')
        code=once(code,'if(Prior<=0.f||Prior>NativeProbeHz){',
                  'const float Rate=Duplex?SFCPairProbe::Limit():NativeProbeHz;\n                    if(Prior<=0.f||Prior>Rate){')
        code=once(code,'GEngine->SetMaxFPS(NativeProbeHz);','GEngine->SetMaxFPS(Rate);')
        code=once(code,'GEngine->GetMaxFPS()==NativeProbeHz','GEngine->GetMaxFPS()==SFCPairProbe::Limit()')
        code=once(code,'    if(GameOutput){GameOutput->Stop();GameOutput.Reset();}',
                  '    SFCPairProbe::CancelPost();\n    if(GameOutput){GameOutput->Stop();GameOutput.Reset();}')
        point='FFileHelper::SaveStringToFile(FString::Printf(TEXT("previous=%g effective=%g")'
        code=once(code,point,'if(!RecordPairSchedule(OutputDirectory)){Fail(TEXT("Invalid timing probe"));return;}\n                    '+point)
        code=once(code,'#include "SFCInspectionMode.h"',
                  '#include "SFCInspectionMode.h"\n#include "PairedProbeSchedule.h"')
    point='Super::BeginPlay();'
    code=once(code,point,point+'\n    '+startup+'\n')
    return once(code,'#include "SFCInspectionMode.h"',
                '#include "SFCInspectionMode.h"\nextern bool StartPairedDisplay();')


def duplex_link(source):
    # No game-mode links, HWND handoff or input in the simulator. Same
    # validated process pair and fences with the full presentation trace.
    return once(source,'''!(mode==Proof||mode==PresentGame||mode==(PresentGame|Trace)||mode==StartupFlags||
             (producer&&mode==(ObserveGame|Trace)))''','ctl.flags!=(Proof|Trace|Delivery)')


def stage_markers(name,source):
    def mark(text,stage,key):
        return once(text,key,f'SFCPairProbe::Mark({stage});\n            '+key)
    if name=='SFCRegistryMode.cpp':
        source=once(source,'#include "SFCInspectionView.h"','#include "SFCInspectionView.h"\n#include "PairedProbeSchedule.h"')
        source=once(source,'if(GEngine&&GEngine->GameViewport)GEngine->GameViewport->AddViewportWidgetContent(',
                    'if(GEngine&&GEngine->GameViewport&&SFCPairProbe::DrawPreview())GEngine->GameViewport->AddViewportWidgetContent(')
        source=mark(source,'2,Snapshot.Frame','if((Changed||Admitted)&&!SceneWorld->Synchronize(')
        return once(source,'''        if(Capture){
            SceneWorld->Capture();
            if(!GameOutput->AfterCapture(SceneWorld,Error)){Fail(Error);return false;}
        }''','''        if(Capture){
            ++SFCPairProbe::Requests;
            const uint64 Id=Snapshot.Frame;
            SFCPairProbe::Mark(3,Id);
            const auto Work=[this,Id](){
                FString ProbeError;
                SFCPairProbe::Mark(11,Id);
                SceneWorld->Capture();
                SFCPairProbe::Mark(4,Id);
                if(!GameOutput->AfterCapture(SceneWorld,ProbeError)){Fail(ProbeError);return false;}
                SFCPairProbe::Mark(5,Id);
                return true;
            };
            if(!SFCPairProbe::PresentFirst)return Work();
            if(SFCPairProbe::Queued||!FSlateApplication::IsInitialized()){
                Fail(TEXT("Overlapping diagnostic request"));return false;
            }
            SFCPairProbe::QueuedFrame=GFrameCounter;
            SFCPairProbe::Queued=Work;
            // UE unbinds the invocation even when the list is locked for broadcast.
            // Keep one weak listener for the session. Only EndPlay removes it.
            if(!SFCPairProbe::Post.IsValid())
            SFCPairProbe::Post=FSlateApplication::Get().OnPostTick().AddWeakLambda(this,[this](float){
                if(!SFCPairProbe::Queued)return;
                const uint64 Issued=SFCPairProbe::QueuedFrame;
                TFunction<bool()> RunCapture=MoveTemp(SFCPairProbe::Queued);
                SFCPairProbe::Queued=nullptr;
                if(GFrameCounter!=Issued||!SceneWorld||!GameOutput){
                    Fail(TEXT("Late diagnostic request"));return;
                }
                if(RunCapture())++SFCPairProbe::PostTicks;
            });
        }''')
    if name=='SFCOutputProducer.cpp':
        source=once(source,'#include "SFCOutputProducer.h"','#include "SFCOutputProducer.h"\n#include "PairedProbeSchedule.h"')
        source=mark(source,'6,Packet.identity.frame','FTextureRHIRef Input[]{A,B,C};')
        return mark(source,'7,Packet.identity.frame','Shared->Channel->publish_reserved(Packet);')
    if name=='PairedTiming.h':
        source=once(source,'#include "Misc/ScopeLock.h"','#include "Misc/ScopeLock.h"\n#include "PairedProbeSchedule.h"')
        return mark(source,'Begin?9:10,Frame','const uint64 Time=ticks();')
    raise ValueError('Unexpected timing source')


def duplex_display(source):
    source=once(source,'#include "PairedTiming.h"','#include "PairedTiming.h"\n#include "PairedProbeSchedule.h"')
    source=once(source,'    Link Bus;','    Link Bus;\n    SFCPairProbe::FPump Pump;')
    source=once(source,'    void Tick(){','    void Tick(){\n        SFCPairProbe::Mark(1,GFrameCounter);')
    source=once(source,'        bool Fresh=Take(Cmd);',
                '        SFCPairProbe::Mark(8,GFrameCounterRenderThread);\n        Pump.Record(ticks(),uint64(word(C.latestSource).load()),LastSequence);\n        bool Fresh=Take(Cmd);')
    source=once(source,'        if(PointerAudit)PointerAudit->Save();',
                '        Pump.Save();\n        if(PointerAudit)PointerAudit->Save();')
    # Ignore a completed image only when this instrumented simulator has
    # actually advanced. Still signal its release in the original queue order.
    source=once(source,'        auto& Imported=Slots[Index].Image;',
        '''        static const bool CurrentOnly=FParse::Param(FCommandLine::Get(),TEXT("SFCPairCurrent"));
        const bool Superseded=CurrentOnly&&uint64(word(C.latestSource).load())>P.source;
        if(!Superseded){
        auto& Imported=Slots[Index].Image;''')
    source=once(source,'        Slots[Index].Epoch=P.epoch;',
        '''        }else{
            if(auto* Record=Bus.row(P.source))Record->observed=Item.observed;
            word(C.skipped).fetch_add(1);
        }
        Slots[Index].Epoch=P.epoch;''')
    source=once(source,'        LastSource=P.source;\n        LastNew=ticks();',
                '        if(!Superseded){LastSource=P.source;LastNew=ticks();}')
    source=once(source,'        return true;\n    }\n    bool BeginTransition(',
                '        return !Superseded;\n    }\n    bool BeginTransition(')
    return once(source,'if(!LastSequence||Bus.stopping())return;', 'if(!LastSource||Bus.stopping())return;')


def stage(duplex=False):
    receipt = json.loads((SHIPPING/'build-receipt.json').read_text(encoding='utf-8-sig'))
    for key, expected in receipt['source_hashes'].items():
        if key.startswith('external/'):
            local = key.removeprefix('external/')
            src = ROOT/local if local.startswith(('src/', 'tools/')) else ROOT/'src'/local
        else:
            src = ROOT/'src/ue_wrapper'/key
        if hashlib.sha256(src.read_bytes()).hexdigest() != expected:
            raise ValueError(f'Stale control source {src.name}')
        if src.name == 'SFCBridgeRuntime.Build.cs':
            text = src.read_text().replace('PrivateDependencyModuleNames.Add("D3D12RHI");',
                'PrivateDependencyModuleNames.AddRange(new[]{ "D3D12RHI", "ApplicationCore" });')
            dest = LAB/src.relative_to(ROOT)
            dest.parent.mkdir(parents=True,exist_ok=True)
            if not dest.exists() or dest.read_text() != text:
                dest.write_text(text)
        elif src.name in ('SFCUEWrapper.Build.cs','SFCBridgeDiagnostics.Build.cs'):
            # Keep the runtime's normal Engine PCH. The two single-TU modules
            # don't need a second multi-gigabyte cache in the lab.
            text = src.read_text().replace('PCHUsageMode.UseExplicitOrSharedPCHs', 'PCHUsageMode.NoPCHs')
            dest = LAB/src.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists() or dest.read_text() != text:
                dest.write_text(text)
        elif duplex and src.name in ('SFCRegistryMode.cpp','SFCOutputProducer.cpp'):
            dest=LAB/src.relative_to(ROOT)
            text=stage_markers(src.name,src.read_text(encoding='utf-8'))
            if not dest.exists() or dest.read_text(encoding='utf-8')!=text:
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_text(text,encoding='utf-8')
        elif src.name != 'SFCInspectionMode.cpp':
            copy_if_changed(src, LAB/src.relative_to(ROOT))
    mode = PRIVATE/'SFCInspectionMode.cpp'
    code = (ROOT/'src/ue_wrapper'/mode).read_text(encoding='utf8')
    code=entry(code,duplex)
    dest = PROJECT/mode
    if not dest.is_file() or dest.read_text(encoding='utf8') != code:
        dest.write_text(code, encoding='utf8')
    for name in ('PairedDisplay.cpp','PairedPointer.h','PairedTiming.h','paired_frame.h','paired_link.h','paired_input.h'):
        if duplex and name in ('paired_link.h','PairedDisplay.cpp','PairedTiming.h'):
            original=(HERE/name).read_text()
            adapt={'paired_link.h':duplex_link,'PairedDisplay.cpp':duplex_display}.get(name)
            text=adapt(original) if adapt else stage_markers(name,original)
            path=PROJECT/PRIVATE/name
            if not path.exists() or path.read_text()!=text:
                path.write_text(text)
        else:
            copy_if_changed(HERE/name, PROJECT/PRIVATE/name)
    header=PROJECT/PRIVATE/'PairedProbeSchedule.h'
    if duplex:
        copy_if_changed(HERE/header.name,header)
    elif header.exists() and header.read_bytes()==(HERE/header.name).read_bytes():
        header.unlink()
    return inventory([p for p in LAB.rglob('*') if p.is_file() and
                      not {'Intermediate','Binaries','Saved'}.intersection(p.relative_to(LAB).parts)], LAB)


def preserve_presenter(image,folder):
    """Keep the completed test executable before replacing the isolated package."""
    data=image.read_bytes()
    folder.mkdir(parents=True,exist_ok=True)
    saved=folder/('host-'+hashlib.sha256(data).hexdigest()+'.zip')
    if not saved.exists():
        with zipfile.ZipFile(saved,'x',zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(image.name,data)
    try:
        with zipfile.ZipFile(saved) as archive:
            if archive.namelist()!=[image.name] or archive.read(image.name)!=data:
                raise ValueError('Previous host mismatch')
    except zipfile.BadZipFile as exc:
        raise ValueError('Invalid host rollback') from exc
    return saved


def package(destination=PACKAGE):
    project_exe = PROJECT/'Binaries/Win64'/APP.name
    base = SHIPPING/'package/Windows'
    for file in base.rglob('*'):
        if file.is_file() and file.relative_to(base)!=APP and file.suffix.lower() not in ('.pdb', '.log') and 'Saved' not in file.parts:
            copy_if_changed(file, destination/file.relative_to(base))
    copy_if_changed(project_exe, destination/APP)
    return inventory([p for p in destination.rglob('*') if p.is_file() and 'Saved' not in p.parts], destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine', type=Path)
    parser.add_argument('--duplex-proof',action='store_true',help='Standalone enhanced A/D simulator only')
    args = parser.parse_args()
    engine = engine_root(args.engine)
    version = json.loads((engine/'Engine/Build/Build.version').read_text(encoding='utf-8-sig'))
    require_artifact_space(ROOT/'artifacts', (850 if HOST.exists() else 3300)*1024**2)
    out = DUPLEX if args.duplex_proof else OUT
    out.mkdir(parents=True,exist_ok=True)
    current=out/'package/Windows'/APP
    if current.is_file():
        print('Verified previous image',preserve_presenter(current,out/'rollback'),flush=True)
    source = stage(args.duplex_proof)
    cmd = [str(engine/'Engine/Build/BatchFiles/Build.bat'), 'SFCUEWrapper','Win64','Shipping',
           f'-Project={PROJECT / "SFCUEWrapper.uproject"}','-WaitMutex','-NoUBA','-MaxParallelActions=2',
           '-NoDebugInfo','-NoPDB']
    log = out/'build.log'
    with log.open('w') as output:
        result = subprocess.run(cmd, cwd=OUT, stdout=output, stderr=subprocess.STDOUT)
    if result.returncode:
        print(log.read_text(errors='replace')[-2400:])
        raise SystemExit(result.returncode)
    if source != stage(args.duplex_proof):
        raise ValueError('Staged input changed during build')
    files = package(out/'package/Windows')
    receipt = {'base':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
               'source':source,'package':files,'engine':version['Changelist']}
    key = hashlib.sha256(json.dumps(receipt, sort_keys=True).encode()).hexdigest()
    path = out/'receipts'/(key+'.json')
    if not path.exists():
        freeze(path,receipt)
    if args.duplex_proof:
        # Required for the qualified packed-asset fast path, independent
        # of the live receiver's ordinary qualification receipt.
        tmp=out/'build-receipt.tmp'
        tmp.write_text(json.dumps(dict(configuration='Shipping',image_pack_version=1,
                                       renderer_sha256=files[APP.as_posix()],duplex_proof=key)))
        tmp.replace(out/'build-receipt.json')
    print('Isolated host', files[APP.as_posix()], 'receipt', key)
    require_artifact_space(ROOT/'artifacts')


if __name__ == '__main__':
    main()

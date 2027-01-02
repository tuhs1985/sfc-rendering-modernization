"""Build the offline world proof from the frozen Shipping/reader inputs.
Only the isolated project contains the extra tick and image readback.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import stage_replay as base
from stage_host import APP, PRIVATE, copy_if_changed, inventory, once, freeze

LAB=base.LAB/'world'
STAGE=LAB/'stage'
PROJECT=STAGE/'src/ue_wrapper'
PACKAGE=LAB/'package/Windows'
HOST=PACKAGE/APP
HOOK = '''    if(FParse::Param(FCommandLine::Get(),TEXT("SFCWorldReplay"))){
        if(!Diagnostics||!FParse::Param(FCommandLine::Get(),TEXT("RenderOffscreen"))||
           FParse::Param(FCommandLine::Get(),TEXT("NullRHI"))||DefinitionDirectory.IsEmpty()||
           !GEngine||!GEngine->GameViewport||sfc_spatial::percent()!=200||
           SFCAppearance().Lit()==FParse::Param(FCommandLine::Get(),TEXT("SFCWorldBackdrop"))){
            Fail(TEXT("Independent replay requires offscreen GPU diagnostics and the correct lit or unlit pass"));return;
        }
        DisabledWorldViewport=GEngine->GameViewport;
        PreviousWorldRenderingDisabled=GEngine->GameViewport->bDisableWorldRendering;
        GEngine->GameViewport->bDisableWorldRendering=true;
        SceneWorld=GetWorld()->GetSubsystem<USFCWorldSubsystem>();
        auto* RecordedSession=GetGameInstance()->GetSubsystem<USFCSessionSubsystem>();
        if(!RecordedWorld.Start(RecordedSession,DefinitionDirectory,Error)||
           !SceneWorld->StartRegistry(RecordedSession,RecordedWorld.First(),Error)){
            Fail(Error.IsEmpty()?TEXT("Invalid recorded scene"):Error);
        }
        return;
    }
'''
TICK = '''    if(RecordedWorld.Active){
        FString ReplayError;
        if(!RecordedWorld.Next(SceneWorld,OutputDirectory,ReplayError)){
            RecordedWorld.Active=false;
            Fail(ReplayError.IsEmpty()?TEXT("Incomplete UE world capture"):ReplayError);
        }
        return;
    }
'''

def mode(text):
    text=once(text,'#include "SFCInspectionView.h"','#include "SFCInspectionView.h"\n#include "WorldReplay.inl"')
    for anchor,code in [('    FParse::Value(FCommandLine::Get(),TEXT("SFCDefinitionDirectory="),DefinitionDirectory);',HOOK),
                        ('    Super::Tick(DeltaSeconds);',TICK)]:
        text=once(text,anchor,anchor+'\n'+code)
    return '#include "EngineSharedPCH.h"\n'+text

def stage():
    receipt=json.loads((base.LAB/'reader.json').read_bytes())
    if receipt['engine']!=58902052 or inventory(base.paths(base.STAGE),base.STAGE)!=receipt['source']:
        raise ValueError('Recheck the isolated UE reader inputs')
    expected=set()
    for name in receipt['source']:
        target=STAGE/name
        if target.name=='PassiveReplay.cpp':
            continue
        expected.add(target)
        if target.name=='SFCInspectionMode.cpp':
            src=base.ROOT/name
            build=json.loads((base.SHIPPING/'build-receipt.json').read_text(encoding='utf-8-sig'))
            if hashlib.sha256(src.read_bytes()).hexdigest()!=build['source_hashes'][src.relative_to(base.ROOT/'src/ue_wrapper').as_posix()]:
                raise ValueError('Shipping inspection entry changed')
            text=mode(src.read_text(encoding='utf-8-sig'))
            if not target.exists() or target.read_text(encoding='utf8')!=text:
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_text(text,encoding='utf8')
        else:
            copy_if_changed(base.STAGE/name,target)
    extra=PROJECT/PRIVATE/'WorldReplay.inl'
    copy_if_changed(HERE/extra.name,extra)
    expected.add(extra)
    if set(base.paths(STAGE))!=expected:
        raise ValueError('Unexpected project inputs')
    return inventory(expected,STAGE)

def package():
    return inventory([p for p in PACKAGE.rglob('*') if p.is_file() and 'Saved' not in p.parts],PACKAGE)

def verify():
    data=json.loads((LAB/'world-build.json').read_bytes())
    if data['source']!=inventory(base.paths(STAGE),STAGE) or data['package']!=package() or not HOST.is_file():
        raise ValueError('Offline world package changed')
    return data['package'][APP.as_posix()]

def build():
    base.preflight((420 if HOST.exists() else 980)*1024**2)
    before=stage()
    engine=base.engine_root()
    args=[str(engine/'Engine/Build/BatchFiles/Build.bat'),'SFCUEWrapper','Win64','Shipping',
          f'-Project={PROJECT/"SFCUEWrapper.uproject"}','-WaitMutex','-NoUBA',
          '-MaxParallelActions=3','-NoDebugInfo','-NoPDB']
    log=LAB/'build.log'
    with log.open('w') as f:
        proc=subprocess.run(args,cwd=LAB,stdout=f,stderr=subprocess.STDOUT,
            env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')})
    if proc.returncode:
        print(log.read_text(errors='replace')[-2300:])
        raise SystemExit(proc.returncode)
    if before!=stage():
        raise ValueError('Changed world source during build')
    if base.package_files()!=json.loads((base.LAB/'reader.json').read_bytes())['package']:
        raise ValueError('Reader content changed')
    for name in base.package_files():
        if name!=APP.as_posix():
            copy_if_changed(base.PACKAGE/name,PACKAGE/name)
    copy_if_changed(PROJECT/'Binaries/Win64'/APP.name,HOST)
    receipt=dict(source=before,package=package(),engine=58902052)
    key=hashlib.sha256(json.dumps(receipt,sort_keys=True).encode()).hexdigest()
    record=LAB/'receipts'/(key+'.json')
    if not record.exists():
        freeze(record,receipt)
    if json.loads(record.read_bytes())!=receipt:
        raise ValueError('Changed world receipt')
    copy_if_changed(record,LAB/'world-build.json')
    print('World GPU replay',key,verify())
    base.preflight()

if __name__=='__main__':
    build()

"""Build a private packaged scene reader. No receipt or code changes to the player."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'pairing'), str(HERE.parent)]
from stage_host import APP, PRIVATE, ROOT, SHIPPING, copy_if_changed, once
from pin_baseline import freeze, inventory
from engine_location import engine_root
from experiment_storage import preflight

LAB = ROOT/'artifacts/ue-exclusive'
STAGE = LAB/'stage'
PROJECT = STAGE/'src/ue_wrapper'
PACKAGE = LAB/'package/Windows'
HOST = PACKAGE/APP
INPUT = HOST.parent/'exclusive-input.bin'
REPORT = HOST.parent/'exclusive-report.txt'


def paths(root):
    return [p for p in root.rglob('*') if p.is_file() and
            not {'Intermediate', 'Binaries', 'Saved'}.intersection(p.relative_to(root).parts)]


def stage():
    receipt = json.loads((SHIPPING/'build-receipt.json').read_text(encoding='utf-8-sig'))
    if receipt['configuration'] != 'Shipping' or receipt['engine']['Changelist'] != 58902052:
        raise ValueError('Expected the UE 5.8.4 Shipping control')
    expected = set()
    for key, digest in receipt['source_hashes'].items():
        if key.startswith('external/'):
            local = key.removeprefix('external/')
            source = ROOT/local if local.startswith(('src/', 'tools/')) else ROOT/'src'/local
        else:
            source = ROOT/'src/ue_wrapper'/key
        if hashlib.sha256(source.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Control input changed: {source.name}')
        dest = STAGE/source.relative_to(ROOT)
        expected.add(dest)
        if source.name == 'SFCInspectionMode.cpp':
            text = once(source.read_text(encoding='utf8'), '#include "SFCInspectionMode.h"',
                        '#include "SFCInspectionMode.h"\nextern bool RunPassiveReplay();')
            text = once(text, 'Super::BeginPlay();', '''Super::BeginPlay();
    if (FParse::Param(FCommandLine::Get(),TEXT("SFCExclusiveReplay"))) {
        SetActorTickEnabled(false);
        const bool Ok=FParse::Param(FCommandLine::Get(),TEXT("SFCDiagnostics")) &&
            FParse::Param(FCommandLine::Get(),TEXT("RenderOffscreen")) && RunPassiveReplay();
        FPlatformMisc::RequestExitWithStatus(false,Ok?0:2);
        return;
    }
''')
        elif source.name in ('SFCUEWrapper.Build.cs','SFCBridgeRuntime.Build.cs','SFCBridgeDiagnostics.Build.cs'):
            text = once(source.read_text(), 'PCHUsageMode.UseExplicitOrSharedPCHs','PCHUsageMode.NoPCHs')
        elif source.suffix == '.cpp' and 'SFCBridgeRuntime' in source.parts:
            text = source.read_text(encoding='utf-8-sig')
        else:
            copy_if_changed(source,dest)
            continue
        if source.suffix == '.cpp':
            # Use the same headers normally precompiled by UE without another
            # multi-GB compiler cache for this temporary diagnostic.
            text = '#include "EngineSharedPCH.h"\n' + text
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists() or dest.read_text(encoding='utf8') != text:
            dest.write_text(text,encoding='utf8')
    for name in ('passive_scene.h','passive_scene_view.h','passive_instances.h'):
        dest = STAGE/'src/transport'/name
        expected.add(dest)
        copy_if_changed(ROOT/'src/transport'/name,dest)
    dest = PROJECT/PRIVATE/'PassiveReplay.cpp'
    expected.add(dest)
    copy_if_changed(HERE/dest.name,dest)
    unexpected = set(paths(STAGE))-expected
    if unexpected:
        raise ValueError(f'Unexpected staging inputs: {sorted(unexpected)[:3]}')
    return inventory(expected,STAGE)


def package_files():
    return inventory([p for p in PACKAGE.rglob('*') if p.is_file()
                      and p not in (INPUT,REPORT) and 'Saved' not in p.parts], PACKAGE)


def verify():
    receipt = json.loads((LAB/'reader.json').read_bytes())
    if stage()!=receipt['source'] or package_files()!=receipt['package']:
        raise ValueError('Stage or Shipping replay build has changed')
    return receipt


def main():
    engine = engine_root()
    preflight((1024 if HOST.exists() else 2050)*1024**2)
    before = stage()
    cmd = [str(engine/'Engine/Build/BatchFiles/Build.bat'), 'SFCUEWrapper', 'Win64', 'Shipping',
           f'-Project={PROJECT/"SFCUEWrapper.uproject"}', '-WaitMutex','-NoUBA',
           '-MaxParallelActions=2','-NoDebugInfo','-NoPDB']
    log = LAB/'build.log'
    with log.open('w') as stream:
        process = subprocess.run(cmd,cwd=LAB,stdout=stream,stderr=subprocess.STDOUT)
    if process.returncode:
        print(log.read_text(errors='replace')[-2100:])
        raise SystemExit(process.returncode)
    if before!=stage():
        raise ValueError('Input changed during build')
    base = SHIPPING/'package/Windows'
    for p in base.rglob('*'):
        if p.is_file() and p.relative_to(base)!=APP and p.suffix.lower() not in ('.pdb','.log') and 'Saved' not in p.parts:
            copy_if_changed(p,PACKAGE/p.relative_to(base))
    copy_if_changed(PROJECT/'Binaries/Win64'/APP.name,HOST)
    receipt = dict(engine=58902052,source=before,package=package_files())
    key = hashlib.sha256(json.dumps(receipt,sort_keys=True).encode()).hexdigest()
    path = LAB/'receipts'/(key+'.json')
    if not path.exists():
        freeze(path,receipt)
    if json.loads(path.read_bytes()) != receipt:
        raise ValueError('Receipt changed')
    copy_if_changed(path,LAB/'reader.json')
    print('Isolated replay reader',key,verify()['package'][APP.as_posix()])
    preflight()


if __name__ == '__main__':
    main()

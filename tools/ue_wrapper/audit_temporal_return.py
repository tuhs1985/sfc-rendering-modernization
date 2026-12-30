"""Private UE 5.8 FCA temporal replay. Never stage or edit the application."""
from pathlib import Path
import argparse
import json
import shutil
import subprocess
import tempfile

import numpy as np
from qualify_ship_surfaces import BASE, LAB
from check_smaa import read_input as read_capture


def read_input(lab, scale, tick):
    # Feed the original qualified parser an unmodified frame, even on repeat runs.
    path = lab/f'scale{scale}'/f'frame-{tick}.bin'
    if path.is_file() or not (path.parent/'frames.zip').is_file():
        return read_capture(lab, scale, tick)
    from experiment_storage import frame_bytes
    with tempfile.TemporaryDirectory(dir=lab) as tmp:
        dst = Path(tmp)/path.parent.name
        dst.mkdir()
        (dst/path.name).write_bytes(frame_bytes(path))
        return read_capture(Path(tmp), scale, tick)

ROOT = LAB.parent/'ue-taa-audit'
PROJECT = ROOT/'src/ue_wrapper/SFCUEWrapper.uproject'
SHIPS = LAB.parent/'ue-interior-lab'


def replace(file, changes):
    s = file.read_text(encoding='utf8')
    for before, after in changes:
        if s.count(before)!=1:
            raise ValueError(before)
        s = s.replace(before,after)
    file.write_text(s,encoding='utf8')


def prepare():
    ignore = shutil.ignore_patterns('Binaries','DerivedDataCache','Intermediate','Saved','*.pdb','*.log')
    for name in ('src','tools'):
        shutil.copytree(LAB/name,ROOT/name,ignore=ignore)
    source = PROJECT.parent/'Plugins/SFCBridge/Source'
    replace(source/'SFCBridgeDiagnostics/Private/SFCLightingHistoryReader.cpp', [
        ('int32 Format=0;', 'int32 Format=0; FIntPoint Size{};'),
        ('Format=int32(Texture->Desc.Format);','Size=Texture->Desc.Extent; Format=int32(Texture->Desc.Format);'),
        ('if(Ptr && Pitch>=512 && H>=288 && Bytes>=4 && Bytes<=16){',
         '''const auto Size=Observer->Size;
                Receipt->SetNumberField(TEXT("vx_width"),Size.X);
                Receipt->SetNumberField(TEXT("vx_height"),Size.Y);
                if(Ptr && Pitch>=Size.X && H>=Size.Y && Bytes==8 && Observations>=7){'''),
        ('for(int32 Y=0;Y<288;Y++)Raw.Append(Ptr+Y*Pitch*Bytes,512*Bytes);',
         '''for(int32 Y=0;Y<Size.Y;Y+=8)for(int32 X=0;X<Size.X;X+=8)
                        Raw.Append(Ptr+(Y*Pitch+X)*Bytes,4);''')])
    replace(source/'SFCBridgeRuntime/Private/SFCWorldSubsystem.cpp', [
        ('Camera->bCameraCutThisFrame=K==5||K==10||K==12||K==14;', '''
    Camera->bCameraCutThisFrame=K==5||K==10||K==12||K==14;
    if(FParse::Param(FCommandLine::Get(),TEXT("SFCAuditCuts")) && K==4)Camera->bCameraCutThisFrame=true;
    if(FParse::Param(FCommandLine::Get(),TEXT("SFCAuditCross"))){
        static const FVector Initial=CameraOwner->GetActorLocation();
        CameraOwner->SetActorLocation(Initial+Right*(Pitch*.375*K));
        for(int I=0;I<Owners.Num();++I){
            const double D=I==0?1.65:2.;
            const double X=I==0?(-310.+40*K):(I==1?100.:6000.);
            Owners[I]->SetActorLocation(Hull+Forward*(Z*(D-1))+Right*(X*Pitch*D),false,nullptr,ETeleportType::TeleportPhysics);
        }
        Camera->bCameraCutThisFrame=K==10;
    }''')])


def clean_experiment_cache(project):
    """Release compiler caches after the editor has exited."""
    script = Path(__file__).resolve().with_name('clear_experiment_pch.ps1')
    try:
        subprocess.run(
            ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass',
             '-File', str(script), '-ExperimentProject', str(project.resolve()), '-Apply'],
            check=True,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        print(f'Experiment cache cleanup skipped for {project}: {error}', flush=True)


def capture(engine, name, scale):
    source = SHIPS/'bow' if name.startswith('bow') else BASE
    folder = ROOT/name/f'scale{scale}'
    from experiment_storage import preflight
    preflight(1024**3)
    folder.mkdir(parents=True)
    scene, profile = source/'fca/scene.json', source/'sample16.json'
    flags = ['-game','-unattended','-NoSplash','-nosound','-RenderOffscreen','-NoP4',
             '-NoCrashDialog','-NoSaveConfig','-NoLiveCoding','-ResX=640','-ResY=360',
             f'-UserDir={ROOT/"user"}',f'-abslog={folder/"capture.log"}','-SFCDiagnostics',
             '-SFCStillLightingProbe','-SFCStillLightingPasses=both','-SFCStillLightingTiming',
             '-SFCStillLightingSamples=16',f'-SFCAppearance={profile}',f'-SFCOutput={folder}',
             '-SFCPanProof','-SFCSharedOwner',f'-SFCProofScale={scale}','-SFCLabQuarterMip=0']
    if not name.endswith('off'):
        flags.extend(['-SFCTemporalProof','-SFCStillLightingHistory'])
    if 'cross' in name:
        flags.append('-SFCAuditCross')
    if 'reset' in name:
        flags.append('-SFCAuditCuts')
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        model = Path(tmp)/'fca'
        shutil.copytree(BASE/'fca',model)
        shutil.copyfile(scene,model/'scene.json')
        subprocess.run([engine/'Binaries/Win64/UnrealEditor.exe',PROJECT,*flags,f'-SFCScene={model/"scene.json"}'],
                       stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT,timeout=180,check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    from qualify_ship_surfaces import verify_log
    verify_log((folder/'capture.log').read_text(encoding='utf8',errors='replace'),0,-1)
    result = json.loads((folder/'still-lighting.json').read_text(encoding='utf-8-sig'))
    if result['temporal_aa'] == name.endswith('off') or result['samples'] != 16:
        raise ValueError('Capture mode mismatch')
    print(name,scale,flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('engine',type=Path)
    parser.add_argument('cases',nargs='+',help='name:scale')
    args = parser.parse_args()
    try:
        for case in args.cases:
            name,scale = case.split(':')
            capture(args.engine,name,int(scale))
    finally:
        clean_experiment_cache(PROJECT)

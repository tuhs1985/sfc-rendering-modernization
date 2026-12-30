"""Private, offline UE 5.8 probes using the motion checkout and captured FCA.
No files in the shipping project, settings, prepared assets or player are edited.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess
import time
import tempfile
import zlib

import numpy as np
from sample_ue_vram import measure

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT/'artifacts/ue-motion-lab'
LAB = ROOT/'artifacts/ue-surface-lab'
PROJECT = LAB/'src/ue_wrapper/SFCUEWrapper.uproject'
PRIVATE = PROJECT.parent/'Plugins/SFCBridge/Source/SFCBridgeRuntime/Private'
SAMPLES = 'r.RayTracing.Shadows.SamplesPerPixel'
# 0 = control, 1/2/4 = ray sample count, quarter-step bias encoded as signed integer.
SETTINGS = {'neutral': (0, -1), 'finer': (-2, -1), 'finest': (-4, -1),
            'softer': (2, -1), 'softest': (4, -1),
            'shadow1': (0, 1), 'shadow2': (0, 2), 'shadow4': (0, 4),
            'combined': (-2, 4)}


def substitute(name, replacements):
    file = PRIVATE/name
    source = file.read_text(encoding='utf-8')
    for old, new in replacements:
        if source.count(old) != 1:
            raise ValueError(f'Unknown motion fixture {file}: {old}')
        source = source.replace(old, new)
    file.write_text(source, encoding='utf-8')


def prepare():
    if (LAB/'src').exists():
        raise FileExistsError('Keep the existing scratch checkout or use its build.')
    excluded = shutil.ignore_patterns('Binaries','DerivedDataCache','Intermediate','Saved','*.pdb','*.log')
    shutil.copytree(BASE/'src',LAB/'src',ignore=excluded)
    for name in ('tools','src/rendering','src/transport'):
        if not (LAB/name).exists():
            shutil.copytree(BASE/name,LAB/name,ignore=excluded)
    # The sampler assignment below is confined to filtered texture uploads.
    # No changes to numeric lookups, masks, reference materials or engine settings.
    substitute('SFCSessionSubsystem.cpp', [
        ('ENQUEUE_RENDER_COMMAND(SFCMipSampler)([Resource,Anisotropy]',
         '''int32 Steps=0;
                    FParse::Value(FCommandLine::Get(),TEXT("SFCLabQuarterMip="),Steps);
                    const float MipOffset=FMath::Clamp(Steps,-4,4)*0.25f;
                    UE_LOG(LogTemp,Display,TEXT("SFCLabMip %.2f Aniso %d"),MipOffset,Anisotropy);
                    ENQUEUE_RENDER_COMMAND(SFCMipSampler)([Resource,Anisotropy,MipOffset]'''),
        ('AM_Wrap,AM_Wrap,AM_Wrap,0,Anisotropy','AM_Wrap,AM_Wrap,AM_Wrap,MipOffset,Anisotropy')])
    substitute('SFCWorldSubsystem.cpp', [
        ('void USFCWorldSubsystem::ProbePan(int32 Tick) {',
         '''void USFCWorldSubsystem::ProbePan(int32 Tick) {
    if(Tick==64){
        const auto* Shadows=IConsoleManager::Get().FindConsoleVariable(TEXT("r.RayTracing.Shadows.SamplesPerPixel"));
        UE_LOG(LogTemp,Display,TEXT("SFCLabShadow %d"),Shadows?Shadows->GetInt():-99);
    }''')])
    print('Staged private probes', PROJECT)


def verify_log(log, bias, samples):
    if f'SFCLabShadow {samples}\n' not in log or f'SFCLabMip {bias/4:.2f} Aniso 16' not in log:
        raise ValueError('The requested sampler or ray count was not observed on the active path.')


def frame(folder, tick):
    path=folder/f'frame-{tick}.bin'
    if path.is_file():
        return np.fromfile(path, '<u4').reshape(-1,3)
    base=frame(LAB/'neutral-1',tick)
    diff=np.frombuffer(zlib.decompress(path.with_suffix('.delta').read_bytes()), '<u4')
    base[:,1]^=diff
    return base


def pack(raw, output):
    # The comparison needs bitwise ownership and depth parity anyway. Keep
    # one complete baseline and an exact, lossless colour delta per frame.
    for tick in range(64,80):
        current=frame(raw,tick)
        if output.name=='neutral-1':
            shutil.copyfile(raw/f'frame-{tick}.bin',output/f'frame-{tick}.bin')
            continue
        ref=frame(LAB/'neutral-1',tick)
        if not np.array_equal(current[:,::2],ref[:,::2]):
            raise ValueError(f'Owner, pixel or depth changed in {output.name} frame {tick}')
        packed=zlib.compress((current[:,1]^ref[:,1]).tobytes(),3)
        (output/f'frame-{tick}.delta').write_bytes(packed)
        if not np.array_equal(current, frame(output,tick)):
            raise ValueError('Lossless round trip failed')


def capture(engine, name, repeat):
    with tempfile.TemporaryDirectory(dir=LAB) as scratch:
        capture_raw(engine,name,repeat,Path(scratch))


def capture_raw(engine, name, repeat, scratch):
    bias, samples = SETTINGS[name]
    output = LAB/f'{name}-{repeat}'
    from experiment_storage import preflight
    preflight()
    output.mkdir(exist_ok=False)
    exe = engine/'Binaries/Win64/UnrealEditor.exe'
    scene, profile = BASE/'fca/scene.json', BASE/'sample16.json'
    digests = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (scene, profile)}
    args = [exe, PROJECT, '-game', '-unattended', '-NoSplash', '-nosound', '-RenderOffscreen',
            '-NoP4','-NoCrashDialog','-NoSaveConfig','-NoLiveCoding','-ResX=640','-ResY=360',
            f'-UserDir={LAB/"user"}',f'-abslog={output/"engine.log"}','-SFCDiagnostics',
            '-SFCStillLightingProbe','-SFCStillLightingPasses=both','-SFCStillLightingTiming',
            '-SFCStillLightingSamples=16',f'-SFCScene={scene}', f'-SFCAppearance={profile}',
            f'-SFCOutput={scratch}','-SFCPanProof','-SFCSharedOwner','-SFCProofScale=150',
            f'-SFCLabQuarterMip={bias}']
    if samples != -1:
        args.append(f'-ExecCmds={SAMPLES} {samples}')
    start = time.monotonic()
    with (output/'console.log').open('wb') as stream:
        with subprocess.Popen(args, stdout=stream, stderr=subprocess.STDOUT,
                              creationflags=subprocess.CREATE_NO_WINDOW) as child:
            vram = measure(child, 180)
    log = (output/'engine.log').read_text(encoding='utf-8',errors='replace')
    verify_log(log,bias,samples)
    shutil.copyfile(scratch/'still-lighting.json',output/'still-lighting.json')
    timings = json.loads((output/'still-lighting.json').read_text())['capture_gpu_ms']
    if len(timings) != 80 or any(x<0 for x in timings) or len(list(scratch.glob('frame-*.bin'))) != 16:
        raise ValueError(f'Incomplete GPU evidence for {name}')
    pack(scratch,output)
    result = dict(inputs=digests, vram=vram, name=name, repeat=repeat, bias=bias/4, shadow=samples,
                  seconds=round(time.monotonic()-start,2), median=float(np.median(timings[16:])),
                  p95=float(np.percentile(timings[16:],95)))
    (output/'case.json').write_text(json.dumps(result,indent=2))
    print(name, repeat, result['seconds'], round(result['median'],3), round(result['p95'],3), flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare',action='store_true')
    parser.add_argument('--engine',type=Path)
    parser.add_argument('--cases',nargs='+',choices=SETTINGS)
    parser.add_argument('--repeat',type=int,default=1)
    args=parser.parse_args()
    if args.prepare:
        prepare()
    for name in args.cases or ():
        if args.engine is None:
            from engine_location import engine_root
            args.engine = engine_root()/'Engine'
        capture(args.engine,name,args.repeat)

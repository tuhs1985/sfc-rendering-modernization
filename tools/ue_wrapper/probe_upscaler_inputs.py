"""Offline UE 5.8 interface-only proof. No vendor DLL or image processing."""
import argparse
import json
import numpy as np
from pathlib import Path
import shutil
import audit_temporal_return as lab

ROOT = lab.BASE.parent/'ue-upscaler-proof'
PROJECT = ROOT/'src/ue_wrapper/SFCUEWrapper.uproject'
PROBE = r'''
#include "TemporalUpscaler.h"
static const TCHAR* const SFCProbeName=TEXT("SFCInputAudit");
class FSFCInputAudit final : public UE::Renderer::Private::ITemporalUpscaler {
    class FMarker final : public IHistory, public FRefCountedObject {
    public:
        void AddRef() const override { FRefCountedObject::AddRef(); }
        FReturnedRefCountValue Release() const override { return FRefCountedObject::Release(); }
        FReturnedRefCountValue GetRefCount() const override { return FRefCountedObject::GetRefCount(); }
        const TCHAR* GetDebugName() const override { return SFCProbeName; }
        uint64 GetGPUSizeBytes() const override { return 0; }
    };
public:
    const TCHAR* GetDebugName() const override { return SFCProbeName; }
    float GetMinUpsampleResolutionFraction() const override { return 1.f; }
    float GetMaxUpsampleResolutionFraction() const override { return 1.f; }
    ITemporalUpscaler* Fork_GameThread(const FSceneViewFamily&) const override { return new FSFCInputAudit(); }
    FOutputs AddPasses(FRDGBuilder&,const FSceneView& V,const FInputs& I) const override {
        check(I.SceneColor.ViewRect==I.OutputViewRect);
        UE_LOG(LogTemp,Display,TEXT("SFCThirdParty size=%dx%d depth=%d velocity=%d exposure=%d pre=%f jitter=%f,%f cut=%d prev=%d capture=%d"),
            I.OutputViewRect.Width(),I.OutputViewRect.Height(),int32(I.SceneDepth.IsValid()),
            int32(I.SceneVelocity.IsValid()),int32(I.EyeAdaptationTexture!=nullptr),I.PreExposure,
            I.TemporalJitterPixels.X,I.TemporalJitterPixels.Y,int32(V.bCameraCut),int32(I.PrevHistory.IsValid()),int32(V.bIsSceneCapture));
        FOutputs Out;
        Out.FullRes=I.SceneColor;
        Out.NewHistory=new FMarker();
        return Out;
    }
};
'''
HOOK = r'''
    void SetupViewFamily(FSceneViewFamily& Family) override {
        if(!Desired || Family.Views.Num()!=1 || Family.Views[0]->State!=Desired ||
           !Family.Views[0]->bIsSceneCapture || Family.GetTemporalUpscalerInterface())return;
        if(Family.Views[0]->UnscaledViewRect.Min!=FIntPoint::ZeroValue)return;
        Family.SetTemporalUpscalerInterface(new FSFCInputAudit());
    }
'''


def prepare():
    ignore = shutil.ignore_patterns('Binaries','DerivedDataCache','Intermediate','Saved','*.pdb','*.log')
    for name in ('src','tools'):
        shutil.copytree(lab.ROOT/name,ROOT/name,ignore=ignore)
    file = PROJECT.parent/'Plugins/SFCBridge/Source/SFCBridgeDiagnostics/Private/SFCLightingHistoryReader.cpp'
    marker='class FSFCMotionProbe final:public FSceneViewExtensionBase{'
    lab.replace(file, [(marker, PROBE+marker+HOOK)])


def verify():
    folder = ROOT/'aft'/'scale150'
    lines = (folder/'capture.log').read_text(encoding='utf8',errors='replace').splitlines()
    marker = 'SFCThirdParty '
    calls = [dict(field.split('=',1) for field in line.split(marker,1)[1].split())
             for line in lines if marker in line]
    if len(calls)!=79 or calls[0]['prev']!='0':
        raise ValueError('Unexpected capture count or initial history')
    cuts = []
    samples = 0
    for tick in range(64,80):
        h = json.loads((folder/f'history-{tick}.json').read_text(encoding='utf-8-sig'))
        if h['velocity_calls']!=tick-1 or not h['taa_rt']:
            raise ValueError(f'Unexpected capture order at {tick}')
        row = calls[h['velocity_calls']-1]
        if row['size']!='2880x1620' or float(row['pre'])!=1 or any(
                row[k]!='1' for k in ('capture','depth','velocity','exposure')):
            raise ValueError(f'Incomplete interface inputs at {tick}')
        if int(row['cut'])!=h['actual_cut'] or int(row['prev'])!=int(not h['actual_cut']):
            raise ValueError(f'Unexpected history at {tick}')
        if h['actual_cut']:
            cuts.append(tick)
        np.testing.assert_allclose(list(map(float,row['jitter'].split(','))),
                                   [1440*h['jx'],-810*h['jy']],atol=1e-6)
        base = lab.read_input(lab.BASE,150,tick)
        trial = lab.read_input(ROOT/'aft',150,tick)
        np.testing.assert_array_equal(base[:,::2],trial[:,::2])
        samples += len(trial)
    if cuts!=[69,74,76,78]:
        raise ValueError(f'Unexpected cuts {cuts}')
    print(f'{len(calls)} calls, 16 matched frames, {samples} exact owner/depth samples, cuts {cuts}')
    for name in ('repeat-off','aft-off'):
        log = (ROOT/name/'scale150/capture.log').read_text(encoding='utf8',errors='replace')
        if marker in log:
            raise ValueError(f'Unexpected temporal pass in {name}')
        total = peak = 0
        for tick in range(64,80):
            a,b = (lab.read_input(ROOT/case,150,tick) for case in ('baseline-off',name))
            np.testing.assert_array_equal(a[:,::2],b[:,::2])
            def rgb(records):
                return records[:,1].copy().view('u1').reshape(-1,4)[:,:3].astype('i2')
            delta = np.abs(rgb(a)-rgb(b))
            total += int(delta.sum())
            peak = max(peak,int(delta.max()))
        print(f'{name} vs baseline-off RGB mean absolute error {total/(3*samples):.6f}, max {peak}')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare',action='store_true')
    parser.add_argument('--engine',type=Path)
    parser.add_argument('--verify',action='store_true')
    parser.add_argument('--control',action='store_true',help='Replay with temporal processing disabled')
    parser.add_argument('--baseline',choices=['baseline-off','repeat-off'],help='Replay original 3D.3 build')
    args=parser.parse_args()
    if args.verify:
        verify()
        from experiment_storage import retire
        for case in ('baseline-off','repeat-off','aft','aft-off'):
            retire(ROOT/case/'scale150')
    elif args.prepare:
        prepare()
    elif args.engine:
        lab.ROOT=ROOT
        if not args.baseline:
            lab.PROJECT=PROJECT
        try:
            lab.capture(args.engine,args.baseline or ('aft-off' if args.control else 'aft'),150)
        finally:
            lab.clean_experiment_cache(lab.PROJECT)
    else:
        parser.error('Specify --prepare, --engine or --verify')

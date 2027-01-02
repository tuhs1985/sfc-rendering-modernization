"""Match both hidden proofs with the current native parent and the isolated observer."""
import gzip
import json
from translated_review import review
from pathlib import Path
import re

import stage_layers as build
from stage_present import receipt, sha, FULL_SHA, STAGED
from pin_baseline import ROOT, freeze, inventory
from layer_survey import ROW, Packet, analyze, paired

RUNS=ROOT/'artifacts/remix-runtime/runs'
RECEIPT=build.BUILD/'qualification.json'


def require_translated(route,reference):
    expected=dict(cases=27,renders=324,ambiguous_histories=3,pre_hud_mirror=27,
                  pre_hud_removal=27,original_unchanged=270,mirror_matches=27,removal_matches=27,
                  restored=108,bad_reuse_cases=24,ordered_pairs=3,glyph_collisions=3,
                  batch_mirrors=27,batch_removals=54,batch_restored=54)
    if (route['records']!=324 or route['paired_route']!=324 or route['complete_to_buffer'] or
            any(reference.get(key)!=value for key,value in expected.items())):
        raise ValueError('Translated test incomplete')


def recorded(folder,name,*,offscreen):
    report=json.loads((folder/name).read_bytes())
    route=report['callbacks' if offscreen else 'route']
    raw=(folder/'layer-route.bin').read_bytes()
    if not route.get('fixture') or route['discarded'] or route['other_thread_events']:
        raise ValueError('Incomplete route fixture')
    # JSON turns integer histogram keys into strings. Compare both records in
    # their persisted representation, including the packet digest.
    actual=json.loads(json.dumps(analyze(raw,[],route['hz'])))
    if any(route[k]!=v for k,v in actual.items()):
        raise ValueError('Route receipt changed')
    if offscreen:
        require_translated(route,report['comparison'])
    else:
        p=report['presentation']
        packets=[Packet(*r) for r in ROW.iter_unpack(raw)]
        if ([paired(p) for p in packets]!=[True,True,False,True,True,True] or
                [p.scene_flags for p in packets]!=[0,4,0,0,2,0] or
                route['scene_to_buffer']!=3 or route['complete_to_buffer']!=5 or
                p['nativeEvents']!=7 or p['inputEvents'] or p['shown'] or p['error']):
            raise ValueError('Hidden presentation test incomplete')
    return report


def content(offscreen,hidden):
    if (not re.fullmatch(r'translated-\d{8}-\d{6}-\d{6}',offscreen) or
            not re.fullmatch(r'\d{8}-\d{6}-\d{6}-layer-fixture',hidden)):
        raise ValueError('Unknown proof location')
    first=build.LAB/offscreen
    last=RUNS/hidden
    parent,_=receipt()
    if build.SOURCE.read_text(encoding='utf8')!=build.observe(STAGED.read_text(encoding='utf8')):
        raise ValueError('Rebuild the private layer observer')
    result=recorded(first,'result.json',offscreen=True)
    recorded(last,'observation.json',offscreen=False)
    with gzip.open(first/'scenes.bin.gz','rb') as src:
        if review(src)!=result['comparison']:
            raise ValueError('Different per-sample validation')
    inputs=result['inputs']
    checks=[ROOT/'tests'/name for name in ('paired_translated.cpp','paired_translated.h',
            'paired_translated_observer.cpp','paired_sample_readback.h','paired_hud_replay.h')]
    checks.extend(build.HERE/name for name in ('verify_translated.ps1','layer_survey.h','stage_layers.py',
                                             'layer_survey.py','translated_review.py'))
    pins=json.loads((build.OUT/'native-control.json').read_bytes())['test']
    for f in checks:
        if sha(f)!=inputs[f.name].lower():
            raise ValueError(f'Changed input for translated GPU proof: {f.name}')
    for name in ('DDraw.dll','dgVoodoo.conf','D3DImm.dll'):
        if inputs[name].lower()!=pins[name].lower():
            raise ValueError('Different test dependency '+name)
    if inputs['dxgi.dll'].lower()!=FULL_SHA or sha(last/'dxgi.dll')!=FULL_SHA:
        raise ValueError('Different runtime')
    if any(sha(x)!=sha(last/x.name) for x in (build.ADDON,build.EXE)):
        raise ValueError('Tested launch files differ')
    if 'SFC_LAYER_FIXTURE_PASS' not in (last/'launcher.log').read_text(errors='replace'):
        raise ValueError('Missing native fixture evidence')
    compiled=[]
    for name in ('route','present'):
        deps=build.BUILD/f'{name}.deps.json'
        compiled.append(deps)
        for path in json.loads(deps.read_text('utf-8-sig'))['Data']['Includes']:
            if Path(path).is_relative_to(ROOT):
                compiled.append(Path(path))
    checks.extend([build.ROOT/'artifacts/remix-runtime/return-bin'/n
                   for n in ('return_host.exe','return_launcher.exe')])
    if build.HEADER not in compiled:
        raise ValueError('Missing observer dependency')
    checks.extend(compiled)
    checks.extend([Path(__file__),build.SOURCE,build.EXE,ROOT/'tests/paired_layer_present.cpp',
                   first/'result.json',first/'layer-route.bin',first/'scenes.bin.gz',
                   last/'observation.json',last/'layer-route.bin',last/'launcher.log',
                   ROOT/'src/transport/live_bridge.py',ROOT/'src/session/ue_play.py'])
    checks.extend(build.HERE/n for n in ('check_layers.cmd','observe_layers.py','verify_layer_route.ps1',
                                        'prove_route.py','paired_game.py','native_control.py','proof.py'))
    return dict(parent=parent,addon=sha(build.ADDON),offscreen=offscreen,hidden=hidden,
                inputs=inventory(checks,ROOT),replacement=False)


def record(offscreen,hidden):
    data=content(offscreen,hidden)
    # Retain the dated proof. Only the isolated build's pointer is refreshed.
    freeze(RUNS/hidden/'layer-qualification.json',data)
    tmp=RECEIPT.with_suffix('.new')
    freeze(tmp,data)
    tmp.replace(RECEIPT)


def verify():
    data=json.loads(RECEIPT.read_bytes())
    if (data!=content(data['offscreen'],data['hidden']) or
            data!=json.loads((RUNS/data['hidden']/'layer-qualification.json').read_bytes())):
        raise ValueError('Layer build or evidence changed. Repeat the hidden layer checks.')
    return {k:data[k] for k in ('parent','addon','offscreen','hidden','replacement')}

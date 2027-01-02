"""Stage only the B-ink lab. Keep original layer and B-pause builds independent."""
from datetime import datetime,timezone
import json
import re
import sys
from pathlib import Path
import ink_survey as ink
import pause_survey as pause
import stage_pause as base
from pin_baseline import ROOT,freeze,inventory
from stage_present import sha,FULL_SHA

BUILD=base.route.LAB/'ink'
SOURCE=BUILD/'observed.cpp'
ADDON=BUILD/'SFCRemixReturn.dll'
EXE=BUILD/'d3d11_return_fixture.exe'
HERE=base.HERE
RUNS=base.RUNS
RECEIPT=BUILD/'qualification.json'
SHADERS=('ink_vs.inc','ink_compare.inc','ink_sum.inc','ink_finish.inc',
         'pause_vertex.inc','pause_reduce.inc')


def source():
    template=base.source()
    if template.count('#include "pause_observer.h"')!=1 or template.count('sfc_pause::events(')!=2:
        raise ValueError('Check private event registration')
    return template.replace('#include "pause_observer.h"','#include "ink_observer.h"').replace(
        'sfc_pause::events(','sfc_ink::registerEvents(')


def controls(items):
    if len(items)!=32:
        raise ValueError('Incomplete 1080p trial')
    for i,row in enumerate(items):
        kind=i//4
        state=('no_candidate','exact','exact','rejected','exact','unavailable','mismatch','exact')[kind]
        if row['ordinal']!=1+7*i or row['state']!=state:
            raise ValueError(f'Control {i}: expected {state}, got {row}')
        if kind==3 and row['errors']!=16:
            raise ValueError('Unrecognized late draw')
        if kind==6 and row['mismatch']!=(ink.PIXELS-577)*8:
            raise ValueError('Whole-frame mismatch not detected')
        if state!='exact':
            continue
        target=list(ink.VIEWS)[i%4]
        expected={1:(0,96,96,576),2:(96,96,96,0),4:(0,0,0,0),7:(0,96,96,576)}[kind]
        positives=[k for k in ink.VIEWS if ink.localized(row,k)]
        if (row['counts'][target]!=expected or row['changed']!=expected[3]
                or row['lit']!=(0 if kind==4 else 576)
                or positives!=([target] if kind in (1,7) else [])):
            raise ValueError(f'Wrong active position or contribution {i}: {row}')


def content(name):
    parent=base.verify()
    if not re.fullmatch(r'\d{8}-\d{6}-\d{6}-ink-fixture',name):
        raise ValueError('Unknown mirror fixture')
    case=RUNS/name
    if (SOURCE.read_text('utf8')!=source() or sha(ADDON)!=sha(case/ADDON.name)
            or sha(EXE)!=sha(case/EXE.name) or sha(case/'dxgi.dll')!=FULL_SHA):
        raise ValueError('Incorrect private mirror binary')
    obs=json.loads((case/'observation.json').read_bytes())
    route=obs['route']
    state=obs['presentation']
    raw=(case/'layer-route.bin').read_bytes()
    checked=json.loads(json.dumps(pause.layers.analyze(raw,[],route['hz'])))
    pid,thread=route['pid'],route['thread']
    samples=ink.originals(case)
    rows=[pause.layers.Packet(*r) for r in pause.layers.ROW.iter_unpack(raw)]
    counts=(case/'ink-counts.bin').read_bytes()
    transcript=(case/'launcher.log').read_text(errors='replace')
    if (not route['fixture'] or route['discarded'] or route['other_thread_events']
            or not pid or not thread or any(route[k]!=v for k,v in checked.items())
            or checked['records']!=224 or checked['complete_to_buffer']!=196 or checked['paired_route']!=196
            or state['error'] or state['shown'] or state['inputEvents'] or state['nativeEvents']!=225
            or route['pause']!=pause.report((case/'pause-counts.bin').read_bytes(),rows,pid,thread)
            or route['ink']!=ink.report(counts,samples,pid,thread)
            or 'SFC_INK_CONTROL_PASS frames=32 pixels=66355200 queries=4' not in transcript
            or 'SFC_LAYER_FIXTURE_PASS' not in transcript or 'CHILD_EXIT code=0' not in transcript):
        raise ValueError('Invalid hidden mirror proof')
    controls(ink.decode(counts,samples))
    files=[SOURCE,EXE,ADDON,ROOT/'tests/paired_layer_present.cpp',base.RECEIPT]
    for stem in ('route','present'):
        deps=BUILD/(stem+'.deps.json')
        files.append(deps)
        files.extend(p for p in map(Path,json.loads(deps.read_text('utf-8-sig'))['Data']['Includes'])
                     if p.is_relative_to(ROOT))
    if not all(p in files for p in (HERE/'ink_observer.h',HERE/'ink_mirror.h',
                   ROOT/'tests/paired_ink_control.h',*(BUILD/s for s in SHADERS))):
        raise ValueError('Missing compiled dependencies')
    files.extend(HERE/f for f in ('ink_reduce.hlsl','stage_ink.py','ink_survey.py','review_terminal.py',
                 'review_ink.py','review_ink_device3.py','observe_ink.py','check_ink.cmd'))
    files.extend(case/f for f in ('layer-route.bin','pause-counts.bin','ink-counts.bin','observation.json',
                                  'launcher.log','ReShade.ini'))
    return dict(hidden=name,base=parent['hidden'],addon=sha(ADDON),parent=parent['parent'],
                inputs=inventory(files,ROOT),replacement=False,scope='B-ink experimental native observation only')


def verify():
    data=json.loads(RECEIPT.read_bytes())
    current=content(data['hidden'])
    if data!=current or data!=json.loads((RUNS/data['hidden']/'ink-qualification.json').read_bytes()):
        raise ValueError('Rebuild the isolated ink proof')
    return {k:v for k,v in data.items() if k!='inputs'}


def prove():
    from prove_route import check
    base.verify()
    folder=RUNS/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f-ink-fixture')
    folder.mkdir()
    print(folder,flush=True)
    result=check(folder,files=sys.modules[__name__],monitor_type=ink.Survey,frames=224,accepted=196)
    proof=content(folder.name)
    freeze(folder/'ink-qualification.json',proof)
    tmp=RECEIPT.with_suffix('.new')
    freeze(tmp,proof)
    tmp.replace(RECEIPT)
    verify()
    print('Hidden foreground and failure controls passed',result['ink']['states'])


if __name__=='__main__':
    if sys.argv[1:]==['source']:
        base.verify()
        BUILD.mkdir(exist_ok=True)
        SOURCE.write_text(source(),encoding='utf8')
    elif sys.argv[1:]==['prove']:
        prove()
    else:
        raise SystemExit('Use verify_layer_route.ps1 -InkTrial')

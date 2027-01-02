"""Only the private pause experiment. A qualified route is a prerequisite."""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

import layer_receipt
import layer_survey as layers
import pause_survey as pause
import stage_layers as route
from pin_baseline import ROOT, freeze, inventory
from stage_present import sha,FULL_SHA

BUILD=route.LAB/'pause'
SOURCE=BUILD/'observed.cpp'
ADDON=BUILD/'SFCRemixReturn.dll'
EXE=BUILD/'d3d11_return_fixture.exe'
RECEIPT=BUILD/'qualification.json'
RUNS=ROOT/'artifacts/remix-runtime/runs'
HERE=route.HERE


def source():
    original=route.SOURCE.read_text(encoding='utf8')
    if (original.count('#include "layer_survey.h"')!=1 or
            original.count('sfc_layers::events(')!=2):
        raise ValueError('Unexpected native observation registration')
    return original.replace('#include "layer_survey.h"','#include "pause_observer.h"').replace(
        'sfc_layers::events(','sfc_pause::events(')


def validate_fixture(items,route_report,log):
    if (len(items)!=12 or 'SFC_PAUSE_CONTROL_PASS frames=12 pixels=24883200' not in log
            or 'SFC_LAYER_FIXTURE_PASS' not in log or route_report.get('records')!=84
            or route_report.get('complete_to_buffer')!=70 or route_report.get('paired_route')!=70):
        raise ValueError('Missing 1080p image or route controls')
    for k,item in enumerate(items):
        if item['ordinal']!=1+7*k or item['overflow']:
            raise ValueError('Incomplete fixture sample')
        if k>=10:
            if item['state']!='route_rejected':
                raise ValueError('Failed to reject a wrong source')
            continue
        which=k%2
        expected=('no_signal','scene','cpu_interval','later','scene')[k//2]
        counts=((0,0,0,0,0),(96,96,96,96,0),(0,0,96,96,96),(0,0,0,96,0),(96,96,96,96,0))[k//2]
        if (item['state']!='ready' or item['positions'][which]!=expected or
                item['positions'][1-which]!='no_signal' or tuple(item['scores'][5*which:5*which+5])!=counts):
            raise ValueError(f'Unexpected stage or anchor in control {k}: {item}')
    if items[2]['scores']!=items[8]['scores'] or items[3]['scores']!=items[9]['scores']:
        raise ValueError('Same-value write control changed')


def content(name):
    parent=layer_receipt.verify()
    if not re.fullmatch(r'\d{8}-\d{6}-\d{6}-pause-fixture',name):
        raise ValueError('Unknown pause proof path')
    case=RUNS/name
    if (SOURCE.read_text(encoding='utf8')!=source() or sha(ADDON)!=sha(case/ADDON.name)
            or sha(EXE)!=sha(case/EXE.name) or sha(case/'dxgi.dll')!=FULL_SHA):
        raise ValueError('Hidden proof and stage disagree')
    observed=json.loads((case/'observation.json').read_bytes())
    route_report=observed['route']
    state=observed['presentation']
    if (not route_report['fixture'] or route_report['other_thread_events'] or route_report['discarded']
            or state['nativeEvents']!=85 or state['error'] or state['shown'] or state['inputEvents']):
        raise ValueError('Wrong fixture presentation')
    data=(case/'layer-route.bin').read_bytes()
    recomputed=json.loads(json.dumps(layers.analyze(data,[],route_report['hz'])))
    if any(route_report[k]!=v for k,v in recomputed.items()):
        raise ValueError('Changed original recording')
    rows=[layers.Packet(*r) for r in layers.ROW.iter_unpack(data)]
    counts=case/'pause-counts.bin'
    items=pause.decode(counts.read_bytes(),rows)
    proof=route_report['pause']
    if proof!=pause.report(counts.read_bytes(),rows,route_report['pid'],route_report['thread']):
        raise ValueError('Changed contrast report')
    validate_fixture(items,route_report,(case/'launcher.log').read_text(errors='replace'))
    files=[SOURCE,ADDON,EXE,counts,BUILD/'pause_reduce.inc',route.BUILD/'qualification.json',
           ROOT/'tests/paired_layer_present.cpp',ROOT/'tests/paired_pause_control.h']
    for stem in ('route','present'):
        deps=BUILD/(stem+'.deps.json')
        files.append(deps)
        files.extend(p for p in map(Path,json.loads(deps.read_text('utf-8-sig'))['Data']['Includes'])
                     if p.is_relative_to(ROOT))
    if HERE/'pause_observer.h' not in files or BUILD/'pause_reduce.inc' not in files or BUILD/'pause_vertex.inc' not in files:
        raise ValueError('Private observer was not compiled')
    files.extend(HERE/f for f in ('stage_pause.py','pause_reduce.hlsl','pause_survey.py',
                                 'observe_pause.py','check_pause.cmd','layer_receipt.py','review_counter.py',
                                 'review_pause.py','review_layers.py'))
    files.extend(case/f for f in ('layer-route.bin','observation.json','launcher.log','ReShade.ini'))
    return dict(parent=parent['parent'],base=parent['hidden'],hidden=name,addon=sha(ADDON),
                inputs=inventory(files,ROOT),replacement=False,scope='Native B diagnostic only')


def verify():
    proof=json.loads(RECEIPT.read_bytes())
    current=content(proof['hidden'])
    if (current!=proof or current!=json.loads((RUNS/current['hidden']/'pause-qualification.json').read_bytes())):
        raise ValueError('Rebuild and recheck the private pause diagnostic')
    return {k:v for k,v in proof.items() if k!='inputs'}


def prove():
    from prove_route import check
    layer_receipt.verify()
    folder=RUNS/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f-pause-fixture')
    folder.mkdir()
    print(folder,flush=True)
    report=check(folder,files=sys.modules[__name__],monitor_type=pause.Survey,frames=84,accepted=70)
    proof=content(folder.name)
    freeze(folder/'pause-qualification.json',proof)
    tmp=RECEIPT.with_suffix('.new')
    freeze(tmp,proof)
    tmp.replace(RECEIPT)
    verify()
    print('Hidden image controls passed',report['pause'])


if __name__=='__main__':
    if sys.argv[1:]==['source']:
        layer_receipt.verify()
        BUILD.mkdir(exist_ok=True)
        SOURCE.write_text(source(),encoding='utf8')
    elif sys.argv[1:]==['prove']:
        prove()
    else:
        raise SystemExit('Use verify_layer_route.ps1 -PauseTrial')

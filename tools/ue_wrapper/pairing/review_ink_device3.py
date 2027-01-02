"""Qualify a private terminal draw replay against independent Device3 RGB565 locks."""
import argparse
import configparser
import hashlib
import json
from pathlib import Path
import re
import struct

import ink_survey as ink
import pause_survey as pause
import review_counter
from review_terminal import anchor
import stage_ink as stage

IMAGE=struct.Struct('<'+str(248*68)+'H')


def compare(raw):
    stride=2*IMAGE.size+ink.RECORD.size
    if len(raw)!=stride*24:
        raise ValueError('Missing translated controls')
    fingerprint=hashlib.sha256()
    cases=[]
    for i in range(12):
        ref=i*stride
        off=ref+12*stride
        rgb=raw[off:off+2*IMAGE.size]
        if (rgb!=raw[ref:ref+2*IMAGE.size] or rgb[:IMAGE.size]!=rgb[IMAGE.size:]
                or ink.RECORD.unpack_from(raw,ref+2*IMAGE.size)!=(i+1,)+(0,)*24):
            raise ValueError('A native lock region changed or the reference was instrumented')
        fingerprint.update(rgb)
        words=IMAGE.unpack_from(rgb)
        values=ink.RECORD.unpack_from(raw,off+2*IMAGE.size)
        if values[:7]!=(i+13,2,4,7,0,ink.SAMPLES,0):
            raise ValueError(f'Missing, late or unequal mirror in translated case {i}')
        counts={key:values[9+4*k:13+4*k] for k,key in enumerate(ink.VIEWS)}
        target=list(ink.VIEWS)[i%4]
        for k,(name,view) in enumerate(ink.VIEWS.items()):
            x0,y0=anchor(view)
            cpu=pause.score(lambda x,y:((words[(y+y0-496)*248+x+x0-876]>>5)&63)*4)
            if cpu!=counts[name][1]:
                raise ValueError(f'Independent RGB565 probe differs in case {i}, {name}')
        item=dict(state='exact',counts=counts,changed=values[7],lit=values[8])
        found=[k for k in counts if ink.localized(item,k)]
        expected=[target] if i<4 or i in (6,7) else []
        pre,post,black,changed=counts[target]
        if (pre or post!=(96 if i<8 else 0) or black!=96 or not values[8] or
                not (0<=changed<=min(values[7],6144)) or bool(changed)!=(i<8)
                or (i>=8 and values[7]) or found!=expected):
            raise ValueError(f'Unexpected translated mark {i}, {found}, {values}')
        cases.append(dict(view=target,changed=values[7],lit=values[8],localized=bool(found)))
    return dict(controls=12,equal_samples=12*ink.SAMPLES,paired_regions=24,
                unchanged_lock_sha256=fingerprint.hexdigest(),cases=cases,can_replace=False)


def evidence(name,proof):
    if not re.fullmatch(r'inkcheck-\d{8}-\d{6}-\d{6}',name):
        raise ValueError('Unknown translated proof')
    f=stage.BUILD.parent/name
    inputs=json.loads((f/'inputs.json').read_bytes())
    deps=json.loads((stage.base.route.OUT/'native-control.json').read_bytes())['test']
    common=['dxgi.dll','DDraw.dll','D3DImm.dll','dgVoodoo.conf']
    if (any(inputs[n].lower()!=deps[n].lower() for n in common[1:])
            or inputs['dxgi.dll'].lower()!=stage.FULL_SHA):
        raise ValueError('Incorrect test dependencies')
    files=[f/n for n in common+['counter.exe','Counter.addon32','ReShade.before.ini']]
    files.extend(stage.ROOT/'tests'/n for n in ('paired_ink_device3.inl','paired_pause_device3.cpp'))
    files.extend(stage.BUILD/n for n in stage.SHADERS)
    files.extend(stage.HERE/n for n in ('pause_reduce.h','pause_reduce.hlsl','pause_observer.h',
                 'ink_observer.h','ink_mirror.h','ink_reduce.hlsl','layer_survey.h','review_counter.py',
                 'pause_survey.py','verify_pause_device3.ps1'))
    if {p.name:stage.sha(p).upper() for p in files}!=inputs:
        raise ValueError('Translated control inputs changed')
    for config in ('ReShade.before.ini','ReShade.ini'):
        cfg=configparser.ConfigParser(interpolation=None)
        cfg.read(f/config,encoding='utf-8-sig')
        if (cfg.get('ADDON','AddonPath')!='.\\' or cfg.get('GENERAL','NoDebugInfo')!='1'
                or cfg.get('GENERAL','NoReloadOnInit')!='1'):
            raise ValueError('Unexpected runtime configuration')
    if ('Using feature level a100.' not in (f/'ReShade.log').read_text(errors='replace')
            or (f/'errors.txt').stat().st_size):
        raise ValueError('Device3 error or feature level mismatch')
    trial=compare((f/'control.bin').read_bytes())
    return dict(trial=name,hidden=proof['hidden'],addon=proof['addon'],report=trial,
                inputs=stage.sha(f/'inputs.json'),raw=stage.sha(f/'control.bin'),
                resolved=stage.sha(f/'ReShade.ini'),reader=stage.sha(Path(__file__)))


def verify():
    previous=review_counter.verify()
    parent=stage.verify()
    if parent['base']!=previous['hidden']:
        raise ValueError('Mismatched native and translated pause controls')
    stored=json.loads((stage.BUILD/'device3.json').read_bytes())
    current=evidence(stored['trial'],parent)
    if current!=stored or stored!=json.loads((stage.BUILD.parent/stored['trial']/'result.json').read_bytes()):
        raise ValueError('Unverified Device3 mirror')
    return dict(parent,device3=stored['trial'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    if args.record:
        if args.folder.resolve().parent!=stage.BUILD.parent.resolve():
            raise ValueError('Outside mirror lab')
        result=evidence(args.folder.name,stage.verify())
        stage.freeze(args.folder/'result.json',result)
        if result!=json.loads((args.folder/'result.json').read_bytes()):
            raise ValueError('Unable to verify mirror result')
        dst=stage.BUILD/'device3.json'
        tmp=dst.with_suffix('.new')
        stage.freeze(tmp,result)
        tmp.replace(dst)
        verify()
        print(json.dumps(result['report']))
    else:
        print(json.dumps(compare((args.folder/'control.bin').read_bytes())))

"""Check synthetic Device3 counts against independently locked RGB565 surfaces."""
import argparse
import configparser
import hashlib
import json
from pathlib import Path
import re
import struct

import pause_survey as pause

IMAGE=struct.Struct('<'+str(228*48)+'H')
COUNTS=struct.Struct('<10I')
CASES=('no_signal','scene','cpu_interval','scene','cpu_interval','ambiguous','no_signal')


def compare(data):
    stride=3*IMAGE.size+COUNTS.size
    if len(data)!=2*len(CASES)*stride:
        raise ValueError('Incomplete Device3 evidence')
    result=[]
    for n in range(2*len(CASES)):
        base=n*stride
        pre,post,final=(IMAGE.unpack_from(data,base+k*IMAGE.size) for k in range(3))
        values=COUNTS.unpack_from(data,base+3*IMAGE.size)
        expected=[]
        for origin in (0,100):
            def count(words):
                return pause.score(lambda x,y:((words[y*228+x+origin]>>5)&63)*4)
            changed=sum(any(pre[y*228+x+origin]!=post[y*228+x+origin] for x in pair)
                        for pair in pause.PAIRS for y in pause.LINES)
            expected.extend([count(pre),count(pre),count(post),count(final),changed])
        # The known high-contrast pattern has no pixels near the cutoff.
        # Scene and packed votes must match for these controls.
        if tuple(expected)!=values:
            raise ValueError(f'Control {n} CPU {expected} vs GPU {values}')
        active=5*(n%2)
        scores=list(values[active:active+5])
        if (pause.classify(*scores)!=CASES[n//2] or
                pause.classify(*values[5-active:10-active])!='no_signal'):
            raise ValueError(f'Wrong control or position {n} {values}')
        if (n//2 in (0,1,3))!=(pre==post):
            raise ValueError('Unexpected change in CPU control region')
        if n//2==3 and scores!=result[2+n%2]:
            raise ValueError('Unchanged write is not a collision')
        result.append(scores)
    return dict(controls=len(result),counts=len(result)*10,scores=result,can_replace=False,
                same_value_writes_distinguishable=False,
                control_sha256=hashlib.sha256(data).hexdigest())


def evidence(name,proof):
    import stage_pause as stage
    if not re.fullmatch(r'counter-\d{8}-\d{6}-\d{6}',name):
        raise ValueError('Invalid Device3 test name')
    folder=stage.route.LAB/name
    inputs=json.loads((folder/'inputs.json').read_bytes())
    common=['dxgi.dll','DDraw.dll','D3DImm.dll','dgVoodoo.conf']
    deps=json.loads((stage.route.OUT/'native-control.json').read_bytes())['test']
    if (any(inputs[f].lower()!=deps[f].lower() for f in common[1:]) or
            inputs['dxgi.dll'].lower()!=stage.FULL_SHA):
        raise ValueError('Translator and protected setup differ')
    files=[folder/f for f in common+['counter.exe','Counter.addon32','ReShade.before.ini']]
    files.extend(stage.HERE/f for f in ('pause_reduce.h','pause_reduce.hlsl','pause_observer.h',
                  'layer_survey.h','review_counter.py','pause_survey.py','verify_pause_device3.ps1'))
    files.extend((stage.BUILD/'pause_vertex.inc',stage.BUILD/'pause_reduce.inc',
                  stage.ROOT/'tests/paired_pause_device3.cpp'))
    if {f.name:stage.sha(f).upper() for f in files}!=inputs:
        raise ValueError('Device3 trial inputs changed')
    for filename in ('ReShade.before.ini','ReShade.ini'):
        cfg=configparser.ConfigParser(interpolation=None)
        cfg.read(folder/filename,encoding='utf-8-sig')
        if (cfg.get('ADDON','AddonPath')!='.\\' or cfg.get('GENERAL','NoDebugInfo')!='1'
                or cfg.get('GENERAL','NoReloadOnInit')!='1'):
            raise ValueError('Private fixture configuration changed')
    if ('Using feature level a100.' not in (folder/'ReShade.log').read_text(errors='replace')
            or (folder/'errors.txt').stat().st_size):
        raise ValueError('Check Device3 graphics level and errors')
    report=compare((folder/'control.bin').read_bytes())
    return dict(trial=name,hidden=proof['hidden'],inputs=stage.sha(folder/'inputs.json'),
                addon=proof['addon'],resolved=stage.sha(folder/'ReShade.ini'),report=report)


def verify():
    import stage_pause as stage
    parent=stage.verify()
    stored=json.loads((stage.BUILD/'device3.json').read_bytes())
    current=evidence(stored['trial'],parent)
    folder=stage.route.LAB/current['trial']
    if current!=stored or current!=json.loads((folder/'result.json').read_bytes()):
        raise ValueError('Recheck the Device3 observer')
    return dict(parent,device3=stored['trial'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    if args.record:
        import stage_pause as stage
        if args.folder.resolve().parent!=stage.route.LAB.resolve():
            raise ValueError('Not a private comparison')
        result=evidence(args.folder.name,stage.verify())
        stage.freeze(args.folder/'result.json',result)
        if json.loads((args.folder/'result.json').read_bytes())!=result:
            raise ValueError('Unstable Device3 record')
        output=stage.BUILD/'device3.json'
        new=output.with_suffix('.new')
        stage.freeze(new,result)
        new.replace(output)
        verify()
        print(json.dumps(result['report']))
    else:
        print(json.dumps(compare((args.folder/'control.bin').read_bytes())))

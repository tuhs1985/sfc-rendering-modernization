"""Compare simultaneous, same-input GPU draws in a hidden test process."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

import review_gate_pair as gp
from review_gate_order import read_rows


def matches(rows):
    if len(rows)!=96:
        raise ValueError('Incomplete fixed-draw test')
    result={name:[0,0,0] for name in ('mixed_full','mixed_absent','textured_full','textured_absent')}
    for i,row in enumerate(rows):
        if len(row)!=16 or row[:2]!=[i+1,i%2] or not 0<row[2]<row[3]:
            raise ValueError('Missing or misplaced draw')
        key=('mixed' if i<48 else 'textured')+('_absent' if i%2 else '_full')
        for k in range(3):
            c,z,rgb,a=row[4+k*4:8+k*4]
            if (not 0<=c<=gp.LIMIT or not 0<=z<=gp.LIMIT or min(rgb,a)<0 or
                    max(rgb,a)>255 or bool(c)!=bool(rgb or a)):
                raise ValueError('Bad difference')
            result[key][k]+=int(not (c or z))
    return result


def verify(folder,base,run,execute=False):
    parent=gp.review(base,run)
    if (parent['arrangement']!='recorded' or folder.parent!=gp.LAB or
            not re.fullmatch(r'fixed-draw-\d{8}-\d{6}-\d{6}',folder.name)):
        raise ValueError('Use the two-owner parent and a test folder')
    pins=json.loads((folder/'fixed-inputs.json').read_bytes())
    files=[gp.ROOT/'tests/paired_gate_same_draw.cpp',gp.ROOT/'tests/paired_gate_split.cpp',
           gp.HERE/'verify_gate_fixed.ps1',Path(__file__),folder/'GatePair.addon32']
    if pins!={f.name:gp.sha(f).upper() for f in files}:
        raise ValueError('Stale fixed-draw fixture')
    if {f.name for f in folder.glob('*.addon32')}!={'GatePair.addon32'}:
        raise ValueError('Unexpected observer')
    if execute and any(f.name not in ('fixed-inputs.json','GatePair.addon32','paired_gate_same_draw.obj',
                                       'paired_gate_same_draw.lib','paired_gate_same_draw.exp') for f in folder.iterdir()):
        raise ValueError('Use a fresh test folder')
    for name in ('gatepair.exe','DDraw.dll','D3DImm.dll','dgVoodoo.conf','dxgi.dll'):
        if execute:
            shutil.copyfile(base/name,folder/name)
        if gp.sha(base/name)!=gp.sha(folder/name):
            raise ValueError('Mismatched input '+name)
    frames,_,raw,tags=gp.ships.source(run)
    data=gp.arrange(raw,'recorded')
    if gp.sha256(data).hexdigest()!=parent['submitted']:
        raise ValueError('Changed ship inputs')
    counts={f:2*sum(n for frame,o,r,_,n in tags if (frame,o,r)==(f,2,2)) for f in frames}
    trace=folder/'trace.txt'
    if execute:
        shutil.copyfile(base/'ReShade.before.ini',folder/'ReShade.ini')
        env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
        env['SFC_OFFLINE_SAME_DRAW']='1'
        with trace.open('xb') as out,(folder/'samples.txt').open('xb') as err:
            p=subprocess.run([str(folder/'gatepair.exe')],input=data,cwd=folder,stdout=out,
                             stderr=err,env=env,creationflags=subprocess.CREATE_NO_WINDOW,timeout=80)
        if p.returncode:
            raise ValueError('Fixed draw exit '+str(p.returncode))
    rows=read_rows(folder/'same-draw.txt')
    report=dict(same=matches(rows),parent=base.name,compiled=pins,trace=gp.sha(trace),
                comparisons=gp.sha(folder/'same-draw.txt'),submitted=parent['submitted'],
                sweeps=gp.both_orders(read_rows(trace),counts,6,'recorded'))
    if execute:
        gp.freeze(folder/'result.json',report)
    if json.loads((folder/'result.json').read_bytes())!=report:
        raise ValueError('Changed evidence')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('folder','base','capture'):
        parser.add_argument(arg,type=Path)
    parser.add_argument('--run',action='store_true')
    args=parser.parse_args()
    print(verify(args.folder.resolve(),args.base.resolve(),args.capture.resolve(),args.run)['same'])

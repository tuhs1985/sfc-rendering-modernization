"""Offline replay controls. Only run the verified, hidden GatePair fixture."""
import argparse
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess

import review_gate_pair as gp

CONTROLS=('repeat','fca','kff','rhw','face','screen','clamp','small','unique','labels','equal','shrink')


def compare(records,sizes):
    # Reference complete, reference absent, complete repeat, absent repeat,
    # retained full, retained absent. Compare expanded bytes independently of cuts.
    if not sizes or len(records)!=len(sizes)*6:
        raise ValueError('No complete set of reference and replay draws')
    checked=changed=0
    for i,row in enumerate(records):
        frame,part=divmod(i,6)
        size=sizes[frame][part%2]
        cuts=row[13:]
        same=cuts==records[frame*6+part%2][13:]
        if (len(row)<14 or row[:5]!=[frame+1,part,size,0,int(same)] or
                any(row[5:13]) or any(x<=0 or x%3 for x in cuts) or sum(cuts)!=size):
            raise ValueError('Translated vertices or stream boundaries differ')
        if part>=2:
            changed+=int(not same)
            checked+=size
    return dict(checked=checked,different_partitions=changed,scenes=len(sizes))


def vary(original,key):
    if key not in (*CONTROLS,'audit'):
        raise ValueError('Unknown control')
    data=bytearray(original)
    pos=4
    while pos<len(data):
        _,owner,_,start,n=struct.unpack_from('<5I',data,pos)
        pos+=20
        if n%3 or n<3 or n>216 or pos+n*32>len(data):
            raise ValueError('Bad control input')
        for i in range(pos,pos+32*n,32):
            j=start+(i-pos)//32
            if owner!=2:
                if owner==1 and key=='kff':
                    struct.pack_into('<2f',data,i+24,.1875,.0625)
                continue
            x,y=struct.unpack_from('<2f',data,i)
            if key=='fca':
                struct.pack_into('<2f',data,i+24,.1875,.0625)
            if key=='rhw':
                struct.pack_into('<f',data,i+12,.03125)
            if key in ('face','labels','equal','shrink'):
                struct.pack_into('<2f',data,i+24,.1875 if (j//3)%2 else .0625,.0625)
            if key in ('unique','labels'):
                struct.pack_into('<f',data,i+8,.875+((j//3*5281)%8192)/131072)
            if key=='equal':
                struct.pack_into('<f',data,i+8,.91)
            if key=='screen':
                struct.pack_into('<2f',data,i+24,x/1200,y/1200)
            if key=='clamp':
                u,v=struct.unpack_from('<2f',data,i+24)
                struct.pack_into('<2f',data,i+24,max(0,min(u,1)),max(0,min(v,1)))
            if key=='small':
                struct.pack_into('<2f',data,i,960+(x-960)*.5,540+(y-540)*.5)
            if key=='shrink' and j%3==0:
                coords=[struct.unpack_from('<2f',data,i+k*32) for k in range(3)]
                a,b=(sum(p)/3 for p in zip(*coords))
                for k,(xx,yy) in enumerate(coords):
                    struct.pack_into('<2f',data,i+32*k,.6*xx+.4*a,.6*yy+.4*b)
        pos+=32*n
    return bytes(data)


def read_rows(path):
    return [list(map(int,s.split())) for s in path.read_text().splitlines()]


def trial(folder,base,counts,payload,key,execute):
    data=vary(payload,key)
    record=folder/(key+'.json')
    trace=folder/(key+'.trace')
    if execute:
        env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
        if key=='audit':
            env['SFC_OFFLINE_GATE_ORDER']='1'
        shutil.copyfile(base/'ReShade.before.ini',folder/'ReShade.ini')
        with trace.open('xb') as out,(folder/(key+'.txt')).open('xb') as err:
            process=subprocess.run([str(folder/'gatepair.exe')],input=data,cwd=folder,stdout=out,
                                   stderr=err,env=env,creationflags=subprocess.CREATE_NO_WINDOW,timeout=65)
        if process.returncode:
            raise ValueError('Offline control failed '+key)
    rows=read_rows(trace)
    proof=dict(parent=base.name,source=gp.sha256(payload).hexdigest(),
               submitted=gp.sha256(data).hexdigest(),trace=gp.sha(trace),
               result=gp.both_orders(rows,counts,6,'recorded'))
    if execute:
        gp.freeze(record,proof)
    if gp.json.loads(record.read_bytes())!=proof:
        raise ValueError('Control inputs or results changed')
    def exact(mode):
        return sum(r[1]==mode and r[-1]==1 and not any(r[2:6]) for r in rows)
    return dict(repeat=exact(7),pair=exact(16),trace=proof['trace'])


def review(folder,base,capture,execute=False):
    parent=gp.review(base,capture)
    if parent['arrangement']!='recorded' or folder.parent!=gp.LAB or not re.fullmatch(
            r'(gateorder|range-control)-[0-9]{8}-[0-9]{6}-[0-9]{6}',folder.name):
        raise ValueError('Use an isolated order or control directory with the two recorded owners')
    audit=folder.name.startswith('gateorder-')
    inputs=gp.json.loads((folder/'control-inputs.json').read_bytes())
    files=[Path(__file__),gp.HERE/'verify_gate_order.ps1']
    if audit:
        files.extend([gp.ROOT/'tests/paired_gate_order.cpp',folder/'Order.addon32'])
    if inputs!={f.name:gp.sha(f).upper() for f in files}:
        raise ValueError('Changed probe or control script')
    if execute and any(f.name not in ('Order.addon32','control-inputs.json','paired_gate_order.obj',
                                         'Order.lib','Order.exp') for f in folder.iterdir()):
        raise ValueError('Only use a new proof directory')
    for name in ('DDraw.dll','D3DImm.dll','dgVoodoo.conf','dxgi.dll','gatepair.exe','GatePair.addon32'):
        if execute:
            shutil.copyfile(base/name,folder/name)
        if gp.sha(folder/name)!=gp.sha(base/name):
            raise ValueError('Changed fixture '+name)
    expected={'GatePair.addon32','Order.addon32'} if audit else {'GatePair.addon32'}
    if {f.name for f in folder.glob('*.addon32')}!=expected:
        raise ValueError('Unexpected observer')
    frames,_,raw,tags=gp.ships.source(capture)
    payload=gp.arrange(raw,'recorded')
    counts={f:2*sum(n for frame,owner,rev,_,n in tags if (frame,owner,rev)==(f,2,2))
            for f in frames}
    keys=('audit',) if audit else CONTROLS
    report={key:trial(folder,base,counts,payload,key,execute) for key in keys}
    if audit:
        # Two passes and five six-index marker rectangles in both sweeps.
        sizes=[]
        for f in frames:
            total=30+2*sum(n for frame,o,_,_,n in tags if frame==f and o in (1,2))
            sizes.append((total,total-counts[f]))
        report['vertices']=compare(read_rows(folder/'ordered.txt'),sizes*12)
        report['vertex_trace']=gp.sha(folder/'ordered.txt')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('folder','base','capture'):
        p.add_argument(arg,type=Path)
    p.add_argument('--run',action='store_true')
    a=p.parse_args()
    report=review(a.folder.resolve(),a.base.resolve(),a.capture.resolve(),a.run)
    print(gp.json.dumps(report))

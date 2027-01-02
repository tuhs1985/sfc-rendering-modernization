"""Probe the mine-first HUD gap offline with the closed draw journal.

Use the actual local draw order, primary records and number of 565 events.
The model headers, calls and one-pixel ink are synthetic. This can assess a
selector, never restore glyphs, prove a native link or change the live probe.
"""
from collections import defaultdict, Counter
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from world_encounter import RUN, SOURCE, C, d, session, world, require


def compile_control(tmp):
    vc=Path(os.environ['ProgramFiles'])/'Microsoft Visual Studio/18/Community/VC/Auxiliary/Build/vcvars32.bat'
    file=world.ROOT/'tests/ue_exclusive_world_presence.cpp'
    args=f'"{vc}" && cl /nologo /std:c++20 /EHsc /MT /O2 /W4 /WX /I"{world.HERE}" "{file}" /Fe:presence.exe /link /Brepro'
    p=subprocess.run(f'"{os.environ["ComSpec"]}" /d /s /c "{args}"',cwd=tmp,
                     stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=80)
    require(p.returncode==0,'Presence fixture failed '+p.stdout.decode(errors='replace')[-1300:])
    return tmp/'presence.exe'


def inputs(rows,details):
    sequences=defaultdict(list)
    active={}
    for event in d.DETAIL.iter_unpack(details):
        t=d.Event(*event)
        if t.kind in (d.ROSTER,d.SEAL):
            continue
        if t.kind==d.PRIMARY:
            require(t.owner and t.revision and t.outcome==1 and not t.flags and d.model(t.pose),
                    'Invalid independent placement')
            require(active.setdefault(t.scene,t.frame)==t.frame,'Different tactical clocks')
        else:
            require(t.kind in (d.ALTERNATE,d.UNRESOLVED) and t.outcome==3,'Unknown dispatch')
        sequences[t.scene].append(t)
    def records(key):
        return rows[rows[:,1]==C.NAMES.index(key)]
    glyphs=Counter(records('glyph')[:,0].tolist())
    samples=set(records('world_start')[:,0].tolist())
    letters=Counter(records('world_letter')[:,0].tolist())
    primary=records('placed')
    primary=primary[primary[:,4]==d.PRIMARY]
    labelled=primary[:,5]>0
    absent=set(active)-set(primary[labelled,0].tolist())
    require(set(primary[:,0].tolist())==active.keys() and all(k in active for k in samples)
            and not any(letters[k] for k in absent),'Different native or sample evidence')
    wire=bytearray(struct.pack('<I',len(active)))
    for k in sorted(active):
        wire.extend(struct.pack('<III',k,len(sequences[k]),glyphs[k]))
        for t in sequences[k]:
            wire.extend(d.DETAIL.pack(*t))
    summary=(len(active),int(labelled.sum()),int((~labelled).sum()),len(absent))
    gaps={k:(0,glyphs[k]) for k in absent}
    missing=[dict(frame=active[k],scene=k,events=glyphs[k]) for k in sorted(samples & absent)]
    return bytes(wire),summary,gaps,missing


def trial(receipt):
    require(receipt['source']==RUN and receipt['inputs']['source-ops.z']==SOURCE and
            not receipt['original_pixels'] and not receipt['suppression'] and
            not receipt['sample']['unverified'],'Need verified CONTACT-003 inputs')
    path=world.RUN.parent/RUN
    pins=receipt['inputs']
    require(all(not Path(k).is_absolute() and '..' not in Path(k).parts for k in pins)
            and session.sealed(path,pins)==pins,'Changed recording')
    raw=C.decode((path/'source-ops.z').read_bytes(),json.loads((path/'source-ops.json').read_bytes()))
    rows=np.frombuffer(raw,'<u4').reshape(-1,10)
    packed,expected,gaps,missing=inputs(rows,C.storage.load(path,'owner-draws'))
    del rows,raw
    with TemporaryDirectory(dir=world.LAB,prefix='presence-') as work:
        exe=compile_control(Path(work))
        ret=subprocess.run([str(exe)],input=packed,cwd=work,capture_output=True,timeout=20)
    require(not ret.returncode,'Sampler negative control or local binding failed')
    lines=ret.stdout.decode('ascii').splitlines()
    require(lines.pop()=='SUMMARY '+' '.join(map(str,expected)),'Selector totals differ')
    seen={}
    for line in lines:
        scene,old,new=map(int,line.split())
        require(scene not in seen,'Duplicate reported gap')
        seen[scene]=(old,new)
    require(seen==gaps and session.sealed(path,pins)==pins,'Incorrect admissions or changed recording')
    return dict(source=RUN,scenes=expected[0],original_links=expected[1],unlinked_primaries=expected[2],
                without_primary_link=expected[3],events_in_unlinked_views=sum(t[1] for t in seen.values()),
                selected_missing=missing,fixture='Eligible control per scene, synthetic model storage and ink',
                negative_controls=22,observed_glyphs_recovered=0,native_link_restored=False,suppression=False)


def run(name,out):
    require(re.fullmatch(r'sample-[0-9]{3}',name) and re.fullmatch(r'presence-[0-9]{3}',out),
            'Expected receipt and new result folder')
    receipt=world.LAB/name/'results.json'
    target=world.LAB/out
    require(receipt.resolve()==receipt and receipt.stat().st_size<2**20 and target.resolve()==target
            and not target.exists(),'Use a verified receipt and a fresh output name')
    world.preflight(24*1024**2)
    result=trial(json.loads(receipt.read_bytes()))
    target.mkdir()
    with (target/'results.json').open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2)
    print(result)


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('Usage: world_presence.py sample-NNN presence-NNN')
    run(*sys.argv[1:])

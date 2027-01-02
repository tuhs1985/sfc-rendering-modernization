"""A controlled replay of original glyphs, independent of the native screen.

Use the locally verified OP bitmap writers for comparison only. Tests do not
import an observed label, menu or HUD position into this synthetic layout.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
import stage_source_ink as ink
import world_replay as world
import world_scenery as scenery
from world_replay import require, sha

FONTS='bf0df2c100558322012433a57ac636928876886303d7d57f1da6e25551844f62'
WIDTH,HEIGHT=1920,1080


def glyphs(data):
    require(12<=len(data)<=2**20,'Invalid bitmap font extent')
    height,baseline,count=struct.unpack_from('<3I',data)
    require(0<baseline<=height<=256 and 32<count<=(len(data)-12)//20,'Invalid font header')
    glyph=[]
    start=12
    for _ in range(count):
        require(start+20<=len(data),'Short glyph metrics')
        x,y,advance,w,h=struct.unpack_from('<5i',data,start)
        start+=20
        # Some zero-area entries have unused large bearings.
        require(((not w and not h) or (-256<=x<=256 and -256<=y<=256)) and 0<=advance<=256 and
                0<=w<=256 and 0<=h<=256 and start+w*h<=len(data),'Invalid coverage extent')
        glyph.append((x,y,advance,w,h,data[start:start+w*h]))
        start+=w*h
    require(start==len(data),'Appended font data')
    return glyph


def catalog():
    directory=scenery.MODELS.parent/'aafonts'
    files=sorted(directory.glob('*.bft'))
    require(len(files)==140 and all(p.resolve()==p and p.stat().st_size<=2**20 for p in files) and
            hashlib.sha256(''.join(p.name+' '+sha(p)+'\n' for p in files).encode()).hexdigest()==FONTS,
            'Changed local font set')
    faces={p.stem:glyphs(p.read_bytes()) for p in files}
    return faces


def writer(source,tmp,*,hardware=False):
    """Use the existing verified code range even if unrelated file sections changed."""
    ink.verify()
    require(source.is_file() and source.resolve()==source and source.stat().st_size<2**20,
            'Supply the local fn_00538000.cpp reference')
    data=source.read_bytes().replace(b'\r\n',b'\n')
    i=data.index(b'// FUNCTION: STARFLEETOP 0x00538621')
    j=data.index(b'\n}',data.index(b'// FUNCTION: STARFLEETOP 0x00538897'))+2
    block=data[i:j]+b'\n'
    require(hashlib.sha256(block).hexdigest()==ink.FRAGMENT,'Different private OP text writers')
    include=tmp/'renderer_private.inc'
    include.write_bytes(block)
    try:
        vc=Path(os.environ['ProgramFiles'])/'Microsoft Visual Studio/18/Community/VC/Auxiliary/Build/vcvars32.bat'
        app='ue_exclusive_paint_slot' if hardware else 'ue_exclusive_world_ink'
        libs='user32.lib dxguid.lib' if hardware else ''
        args=f'"{vc}" && cl /nologo /std:c++20 /EHsc /MT /O2 /W4 /WX /I. /I"{ink.stage.HERE}" /I"{world.ROOT}/tests" "{world.ROOT}/tests/{app}.cpp" /Fe:check.exe /link /Brepro {libs}'
        result=subprocess.run(f'"{os.environ["ComSpec"]}" /d /s /c "{args}"',cwd=tmp,
                              stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=80)
        require(result.returncode==0,'Reference build failed '+result.stdout.decode(errors='replace')[:1700])
    finally:
        include.unlink(missing_ok=True)
    return tmp/'check.exe'


def layout(faces,six):
    # Geometry and strings are fixture choices. Anchor over both lit and dark pixels.
    operations=[]
    full=(0,0,WIDTH,HEIGHT)
    def label(font,text,pen,y,ink_color,clip=full):
        for ch in text:
            x,dy,advance,w,h,mask=faces[font][ord(ch)]
            if w and h:
                operations.append((pen+x,y+dy,w,h,ink_color,clip,mask))
            pen+=advance
    white=65535 if six else 32767
    cyan=0x07ff if six else 0x03ff
    label('Federation14','HULL INTEGRITY',208,16,cyan)
    label('Federation24','PAUSED',872,521,0)
    label('Federation24','PAUSED',870,519,white)
    label('Federation16','FLEET',145,64,cyan,(167,72,244,102))
    label('Federation14','SPEED',250,1030,cyan)
    return operations

def backgrounds(trial):
    require(trial.parent==world.LAB and trial.resolve()==trial,'Use a local sky replay')
    receipt=trial/'scenery/combined.json'
    require(receipt.resolve()==receipt,'Invalid sky receipt')
    sky=json.loads(receipt.read_bytes())
    require(sky['source']==sha(trial/'verified.json'),'Changed foreground')
    items={entry['frame']:entry for entry in sky['results']}
    result={}
    for k in (1400,2800,2940,5536,6199):
        path=trial/f'scenery/resolved/frame-{k:04}.png'
        require(path.resolve()==path and sha(path)==items[k]['png'],'Changed sky evidence')
        with Image.open(path) as image:
            require(image.mode=='RGB' and image.size==(WIDTH,HEIGHT),'Unexpected output')
            result[k]=np.asarray(image,dtype=np.uint16)
    return result


def check(program,faces,six,inputs):
    pens=layout(faces,six)
    wire=bytearray(struct.pack('<3I',int(six),len(pens),len(inputs)+3))
    support=np.zeros((HEIGHT,WIDTH),bool)
    for x,y,w,h,color,clip,data in pens:
        wire+=struct.pack('<9i',x,y,w,h,color,*clip)+data
        l,t,r,b=clip
        x0,y0,x1,y1=max(x,l),max(y,t),min(x+w,r),min(y+h,b)
        if x0<x1 and y0<y1:
            support[y0:y1,x0:x1]|=np.frombuffer(data,np.uint8).reshape(h,w)[y0-y:y1-y,x0-x:x1-x]!=0
    levels=65535 if six else 32767
    label='565' if six else '555'
    shift=11 if six else 10
    full=np.full((HEIGHT,WIDTH),levels,dtype='<u2')
    frames={'dark':np.zeros_like(full),'bright':full,
            'pattern':(np.arange(WIDTH*HEIGHT,dtype='<u2')*1937&levels).reshape(full.shape)}
    for k,rgb in inputs.items():
        frames[str(k)]=((rgb[:,:,0]>>3)<<shift)|((rgb[:,:,1]>>(2 if six else 3))<<5)|(rgb[:,:,2]>>3)
    raw=bytes(wire)+b''.join(frame.tobytes() for frame in frames.values())
    result=subprocess.run([str(program)],input=raw,capture_output=True,timeout=40,cwd=program.parent)
    require(not result.returncode and len(result.stdout)==len(frames)*full.nbytes,
            f'OP reference mismatch {result.returncode} {result.stderr[:150]!r}')
    rendered=np.frombuffer(result.stdout,dtype='<u2').reshape(len(frames),HEIGHT,WIDTH)
    changed={}
    for (name,image),target in zip(frames.items(),rendered,strict=True):
        edited=target!=image
        require(edited.any() and not np.any(edited&~support),'Unexpected write outside glyph coverage')
        changed[name]=int(edited.sum())
    # A colour-difference mask alone loses operations whose original result
    # was identical to the destination, including solid white on white.
    equal=(rendered[1]==frames['bright']) & (rendered[0]!=frames['dark'])
    require(equal.any(),'Missing equal-word destination control')
    return dict(format=label,commands=len(pens),pixels_per_destination=full.size,
                nonzero_coverage=int(support.sum()),edits=changed,
                hidden_by_bright_difference=int(equal.sum()),
                output=hashlib.sha256(result.stdout).hexdigest())


def run(source,trial,out):
    import re
    require(re.fullmatch('trial-[0-9]{3}',trial) and re.fullmatch('ink-[0-9]{3}',out),
            'Use an existing trial and a fresh ink output number')
    folder=world.LAB/out
    require(folder.resolve()==folder and not folder.exists(),'Choose a new ink folder')
    world.preflight()
    faces=catalog()
    inputs=backgrounds(world.LAB/trial)
    with tempfile.TemporaryDirectory(dir=world.LAB) as tmp:
        program=writer(source,Path(tmp))
        rows=[check(program,faces,six,inputs) for six in (False,True)]
    world.preflight()
    folder.mkdir()
    report=dict(fonts=len(faces),glyphs=sum(map(len,faces.values())),drawing='controlled, not recorded HUD',
                reference=ink.FRAGMENT,font_source=FONTS,trial=trial,results=rows)
    with (folder/'results.json').open('x',encoding='utf8') as f:
        json.dump(report,f,indent=2)
    print(report)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('reference',type=Path)
    p.add_argument('trial')
    p.add_argument('output')
    a=p.parse_args()
    run(a.reference,a.trial,a.output)

"""Original x86 text on a prefilled, guarded 565 surface, with a local cursor.

The target belongs to a private hidden DirectDraw control. There is no SFC
process, suppression, input forwarding, deployment or visible presentation.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
import world_hud as hud
import hardware_operations as hal
from world_hud import ink,world,require,sha,session,layers
import world_paint_window as window

CURSOR='99d7bf5bcb0868e35d7931b010c6c3cc201eb2b18c38abc6d8ff704deecade2d'
KEY=0xf81f
W,H=1920,1080
SLOT=0x504e5431


def pointer():
    path=session.CONTEXT.game_root/'Assets/Mouse/federation.cur'
    require(path.resolve()==path and sha(path)==CURSOR,'Different cursor')
    data=path.read_bytes()
    require(len(data)==2238 and struct.unpack_from('<HHHBBBBHHII',data)==(0,2,1,32,32,0,0,0,0,2216,22)
            and struct.unpack_from('<IiiHHIIiiII',data,22)==(40,32,64,1,8,0,1152,0,0,256,0),
            'Unexpected pointer representation')
    pixels=np.frombuffer(data,np.uint8)
    rgb=pixels[62:1086].reshape(-1,4)[pixels[1086:2110].reshape(32,32)[::-1]][:,:,2::-1]
    clear=np.unpackbits(pixels[2110:].reshape(32,4)[::-1],axis=1).astype(bool)
    words=layers.packed(rgb,True)
    require(not (words==KEY).any() and clear.any() and not clear.all(),'Cursor key collision')
    words[clear]=KEY
    return words


def build(temp,reference):
    # Reuse the isolated Device3 setup, with the existing hidden 64x48 HWND
    # and a full-size offscreen 565 target. No observer plug-in or game hooks.
    setup=hal.includes()['hal_setup.inc']
    require(setup.count('=64;')==2 and setup.count('=48;')==2 and
            setup.count('    auto module=GetModuleHandleW(')==1,'Different HAL initializer')
    setup=setup.split('    auto module=GetModuleHandleW(')[0].replace('=64;','=W;').replace('=48;','=H;')
    (temp/'hal_setup.inc').write_text(setup,encoding='utf8')
    app=ink.writer(reference,temp,hardware=True)
    test=session.CONTEXT.game_root
    pins=json.loads((world.ROOT/'artifacts/engine-pairing/native-control.json').read_bytes())['test']
    files={'check.exe':sha(app)}
    for name in ('DDraw.dll','D3DImm.dll','dgVoodoo.conf','dxgi.dll'):
        src,expected=(hal.stage_present.FULL,hal.stage_present.FULL_SHA) if name=='dxgi.dll' else (
                      test/name,pins[name].lower())
        require(src.resolve()==src and sha(src)==expected,'Different control dependency '+name)
        shutil.copyfile(src,temp/name)
        require(sha(temp/name)==expected,'Incorrect control copy')
        files[name]=expected
    (temp/'ReShade.ini').write_text('[GENERAL]\nNoDebugInfo=1\nNoReloadOnInit=1\n',encoding='ascii')
    return app,files


def launch(app,input_bytes,count):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('SFC_')}
    ret=subprocess.run([str(app)],input=input_bytes,cwd=app.parent,capture_output=True,
                       timeout=80,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
    log=ret.stderr.decode(errors='replace')
    require(ret.returncode==0 and len(ret.stdout)==4*W*H*count,
            f'Incomplete isolated paint control {ret.returncode}, output {len(ret.stdout)} '+log[-550:])
    images=np.frombuffer(ret.stdout,dtype='<u2').reshape(count,2,H,W)
    times=[[int(k),float(a),float(b),float(c)] for k,a,b,c in re.findall(
           r'^paint (\d+) ([\d.]+) ([\d.]+) ([\d.]+)\s*$',log,re.MULTILINE)]
    require(len(times)==count and np.isfinite(times).all(),'Incomplete timings')
    return images,times


def preserve(rgb,visible,coverage,view):
    """The mask comes from complete *commands* in this test, never a colour diff.

    Caller must prove every operation on this exact view has been reproduced.
    A changed word outside a known writer disproves that, equality cannot prove it.
    """
    require(rgb.shape==(*visible.shape,3) and rgb.dtype==np.uint8 and
            visible.dtype==np.uint16 and coverage.dtype==np.bool_ and
            coverage.shape==visible.shape,'Invalid independent image inputs')
    x,y,w,h=view
    require(0<=x<x+w<=rgb.shape[1] and 0<=y<y+h<=rgb.shape[0],'Invalid colour viewport')
    area=np.s_[y:y+h,x:x+w]
    base=rgb[area]
    untouched=~coverage[area]
    before=layers.packed(base,True)
    require(not ((visible[area]!=before)&untouched).any(),'Unexplained write on UE image')
    result=layers.decoded(visible,True)
    changed=np.any(result[area]!=base,axis=2)
    result[area][untouched]=base[untouched]
    require(np.array_equal(layers.packed(result,True),visible) and
            not np.any(np.any(result[area]!=base,axis=2)&untouched),'Lost colour or UI')
    return result,dict(unchanged_rgb=int(untouched.sum()),
                       recovered_rgb=int((untouched&changed).sum()),
                       unchanged_word_writes=int((~untouched&(before==visible[area])).sum()),
                       hidden_rgb_writes=int((~untouched&changed&(before==visible[area])).sum()))


def compare(observed,words,view,pens,light,cursor,position,*,colour=None):
    """Blind oracle. The old back surface is always a controlled solid colour."""
    x,y,w,h=view
    expected=np.full((H,W),65535 if light else 0,'<u2')
    tactical=np.s_[y:y+h,x:x+w]
    expected[tactical]=words[tactical]
    touched=np.zeros((H,W),bool)
    for pen,mask in pens:
        layers.paint(expected,True,pen,mask,touched)
    painted,restored=observed
    delta=int((restored!=expected).sum())
    require(not delta,f'{delta} incorrect pixels after removing the pointer')
    cx,cy=position
    block=expected[cy:cy+32,cx:cx+32]
    clipped=cursor[:block.shape[0],:block.shape[1]]
    keyed=clipped!=KEY
    block[keyed]=clipped[keyed]
    delta=int((painted!=expected).sum())
    require(not delta,f'{delta} incorrect pixels with the pointer visible')
    stats=dict(text=int(touched.sum()),cursor_opaque=int(keyed.sum()),
                cursor_changed=int(np.count_nonzero(painted!=restored)),
                preserved_margin=int((W*H-w*h)-(touched.sum()-touched[tactical].sum())))
    if colour is None:
        return stats
    touched[cy:cy+32,cx:cx+32]|=keyed
    final,checks=preserve(colour,painted,touched,view)
    return {**stats,**checks},final


def inspect(folder,app,samples,views):
    lookup=hud.commands.lookup(ink.catalog())
    cursor=pointer()
    records=[]
    measures=[]
    demos={}
    for seq,view in sorted(views.items()):
        frame,vp=view['frame'],view['viewport']
        require(seq==frame+window.FIRST,'Wrong tactical frame')
        pic=folder/f'world-{frame:04}.png'
        require(pic.resolve()==pic and sha(pic)==view['files'][pic.name],'Changed UE view')
        with Image.open(pic) as im:
            require(im.mode=='RGB' and im.size==(W,H),'Different target extent')
            rgb=np.asarray(im)
        words=layers.packed(rgb,True)
        pens=hud.prepare(samples[seq]['operations'],lookup)
        # All words and original pens are resident before the guarded operation.
        # Multiple trials stay in one process. Include a clipped cursor and one
        # spanning the viewport edge to test restoration of retained content.
        x,y,w,h=vp
        require(0<=x<x+w<=W and 0<=y<y+h<=H,'Wrong recorded rectangle')
        positions=((x+w//2,y+h//2),(W-12,H-9),(max(0,x-16),y+8))
        packed=bytearray(struct.pack('<2I',SLOT,len(positions))+cursor.tobytes())
        for i,(cx,cy) in enumerate(positions):
            packed+=struct.pack('<10i',seq,1,x,y,x+w,y+h,cx,cy,len(pens),i%2)
            for op,mask in pens:
                packed+=struct.pack('<9i',op['x'],op['y'],op['w'],op['h'],op['colour'],*op['clip'])+mask
            packed+=words.tobytes()
        pictures,times=launch(app,bytes(packed),len(positions))
        for i,(position,planes,t) in enumerate(zip(positions,pictures,times,strict=True)):
            require(t[0]==seq,'Wrong handoff sequence')
            result,final=compare(planes,words,vp,pens,i%2,cursor,position,colour=rgb)
            measures.append(dict(scene=seq,frame=frame,viewport=vp,position=position,pens=len(pens),
                                 cold=i==0,lock_us=t[1],fill_us=t[2],paint_and_unlock_us=t[3],**result))
            if frame in (2880,4224) and i==0:
                demos[f'pointer-{frame}-full.png']=final
                demos[f'pointer-{frame}-565.png']=layers.decoded(planes[0],True)
        window_rgb=rgb[y:y+h,x:x+w]
        decoded=layers.decoded(words[y:y+h,x:x+w],True)
        error=np.abs(window_rgb.astype(np.int16)-decoded)
        records.append(dict(frame=frame,viewport=vp,source=sha(pic),pens=len(pens),
                            rgb_error_max=int(error.max()),rgb_rounded=int(np.any(error!=0,axis=2).sum()),
                            mean_rgb_abs_error=float(error.mean())))
    return records,measures,demos


def summary(times):
    return {k:[round(float(q),3) for q in np.percentile([t[k] for t in times],[50,95,100])]
            for k in ('lock_us','fill_us','paint_and_unlock_us')}


def run(name,reference):
    require(re.fullmatch('paint-[0-9]{3}',name),'Use paint-NNN')
    folder=world.LAB/'sample-007'
    output=world.LAB/name
    require(output.resolve()==output and not output.exists(),'Need a fresh output path')
    world.preflight()
    timing=window.recover()
    print('Guarded interval verified',timing['tactical'],flush=True)
    samples,views,_=hud.recovered(folder)
    require(len(views)==12 and all(v['frame']+window.FIRST==seq for seq,v in views.items()),
            'Incomplete UE views')
    print('Tactical frames and closed MCP reader verified',len(samples),flush=True)
    with TemporaryDirectory(dir=world.LAB,prefix='paint-hal-') as t:
        temp=Path(t)
        app,pins=build(temp,reference)
        records,times,demos=inspect(folder,app,samples,views)
        require(all(sha(temp/n)==value for n,value in pins.items()),'Control changed')
    require(sha(folder/'results.json')==window.RECEIPT,'World replay changed')
    report=dict(source=window.RUN,receipt=window.RECEIPT,ordering=timing,hardware=pins,cursor=CURSOR,
                positions='Controlled. Cursor art from the local Federation cursor file.',
                trials=times,views=records,words=2*len(times)*W*H,visible=False,
                original_world_pixels=False,suppression=False,complete_hud=False,
                first_of_process=summary([t for t in times if t['cold']]),
                later=summary([t for t in times if not t['cold']]),unit='microseconds p50,p95,max')
    output.mkdir()
    report['images']={}
    for file,arr in demos.items():
        with (output/file).open('xb') as fp:
            Image.fromarray(arr).save(fp,format='PNG')
        report['images'][file]=sha(output/file)
    with (output/'results.json').open('x',encoding='utf8') as fp:
        json.dump(report,fp,indent=2)
    world.preflight()
    print(output,report['words'],report['later'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    parser.add_argument('reference',type=Path)
    args=parser.parse_args()
    run(args.name,args.reference)

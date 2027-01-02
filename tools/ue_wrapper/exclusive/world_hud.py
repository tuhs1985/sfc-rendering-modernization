"""Compare recorded text to OP's original CPU writers on independent backgrounds.

Consumes a successful private world_session receipt. Never extracts strings,
saves masks, reads native framebuffer pixels or registers a session with MCP.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
import stage_source_ink
import world_session as session
from world_session import ink, layers, commands, world, sha, require, C

SIZE=ink.WIDTH*ink.HEIGHT


def prepare(ops,library):
    pens=[]
    key=None
    previous=0
    for op in ops:
        if op['kind']!='letter':
            continue
        identity=(op['image'],op['generation'])
        if key is None:
            key=identity
        x,y,w,h=(op[k] for k in ('x','y','w','h'))
        a,b,c,d=op['clip']
        mask=library.get((w,h,op['key']))
        require(op['role']==2 and op['mode']==28 and min(identity)>0 and identity==key
                and op['order']>previous and 0<=x<ink.WIDTH and 0<=y<ink.HEIGHT
                and 0<=a<=c<=ink.WIDTH and 0<=b<=d<=ink.HEIGHT and 0<=op['colour']<=65535
                and 0<w<=128 and 0<h<=128 and mask and len(mask)==w*h and len(pens)<512,
                'Unverified, reordered or unsupported text operation')
        previous=op['order']
        pens.append((op,mask))
    return pens


def compare(start,expected,pens):
    target=start.copy()
    support=np.zeros(start.shape,bool)
    painted=sum(layers.paint(target,True,pen,mask,support)>0 for pen,mask in pens)
    require(np.array_equal(target,expected),'Different bitmap result on original x86 writer')
    changed=start!=target
    require(not (changed&~support).any(),'Write outside glyph')
    return dict(coverage=int(support.sum()),changed=int(changed.sum()),painted=painted)


def original(program,pens,inputs):
    wire=bytearray(struct.pack('<3I',1,len(pens),len(inputs)))
    for op,mask in pens:
        wire+=struct.pack('<9i',op['x'],op['y'],op['w'],op['h'],op['colour'],*op['clip'])+mask
    raw=bytes(wire)+b''.join(buf.tobytes() for buf in inputs.values())
    ret=subprocess.run([str(program)],input=raw,capture_output=True,cwd=program.parent,timeout=35)
    require(not ret.returncode and len(ret.stdout)==2*SIZE*len(inputs),
            'Original packed writer failed '+str(ret.returncode))
    result=np.frombuffer(ret.stdout,dtype='<u2').reshape(len(inputs),ink.HEIGHT,ink.WIDTH)
    return dict(zip(inputs,result,strict=True))


def recovered(folder):
    receipt=folder/'results.json'
    require(receipt.resolve()==receipt and receipt.stat().st_size<2**20,'Invalid world receipt')
    prior=json.loads(receipt.read_bytes())
    require(prior['sample']['actual_commands'] and not prior['sample']['controlled']
            and not prior['original_pixels'] and not prior['suppression']
            and re.fullmatch(r'\d{8}-\d{6}-\d{6}-in-game',prior['source']),'Need a recorded replay')
    path=world.RUN.parent/prior['source']
    pins=prior['inputs']
    require(path.resolve()==path and all(not Path(k).is_absolute() and '..' not in Path(k).parts for k in pins)
            and session.sealed(path,pins)==pins,'Changed game evidence')
    scenes=commands.Samples()
    report=C.review(path,samples=scenes)
    require(not report['unverified'] and report['receipt']==prior['sample']['observer']
            and report['source']['commands']==prior['sample']['journal'],'Unverified recording')
    views={v['scene']:v for v in prior['views']}
    require(len(views)==len(prior['views']) and views.keys()<=scenes.items.keys(),'Unmatched samples')
    return scenes.items,views,report


def run(name,out,source):
    require(re.fullmatch('sample-[0-9]{3}',name) and re.fullmatch('hud-[0-9]{3}',out),
            'Use one sample and a new HUD output name')
    folder,output=world.LAB/name,world.LAB/out
    require(folder.resolve()==folder and output.resolve()==output and not output.exists(),
            'Choose a fresh output')
    world.preflight()
    receipt=sha(folder/'results.json')
    samples,views,report=recovered(folder)
    library=commands.lookup(ink.catalog())
    shape=(ink.HEIGHT,ink.WIDTH)
    controls=dict(dark=np.zeros(shape,'<u2'),bright=np.full(shape,65535,'<u2'),
                  pattern=(np.arange(SIZE,dtype='<u2')*1937).reshape(shape))
    results=[]
    totals=Counter()
    with TemporaryDirectory(dir=world.LAB,prefix='original-hud-') as temp:
        program=ink.writer(source,Path(temp))
        for seq,entry in samples.items():
            pens=prepare(entry['operations'],library)
            if not pens:
                continue
            inputs=controls.copy()
            if seq in views:
                v=views[seq]
                pic=folder/f"world-{v['frame']:04}.png"
                require(pic.resolve()==pic and sha(pic)==v['files'][pic.name],'Changed UE image')
                with Image.open(pic) as im:
                    require(im.mode=='RGB' and im.size==shape[::-1],'Invalid UE image')
                    inputs['ue']=layers.packed(np.asarray(im),True)
            targets=original(program,pens,inputs)
            stats={k:compare(start,targets[k],pens) for k,start in inputs.items()}
            lost=int(np.count_nonzero((targets['bright']==controls['bright']) &
                                      (targets['dark']!=controls['dark'])))
            totals.update(views=1,pens=len(pens),painted=stats['dark']['painted'],
                          words=SIZE*len(inputs),ue_views=int('ue' in inputs),
                          invisible_on_bright=lost)
            results.append(dict(scene=seq,stats=stats,hidden=lost))
    require(totals['pens']==report['source']['commands']['letters'] and totals['ue_views']
            and receipt==sha(folder/'results.json'),'Missing inputs or output')
    data=dict(input=name,receipt=receipt,reference=stage_source_ink.FRAGMENT,fonts=ink.FONTS,totals=totals,
              check='Sampled 565 glyphs only, no claim of complete UI or native display',
              source_text=report['source']['text'],replay=report['translated']['replay'],
              mcp=report['mcp'],results=results)
    output.mkdir()
    with (output/'results.json').open('x',encoding='utf8') as fp:
        json.dump(data,fp,indent=2)
    print(totals)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sample')
    parser.add_argument('output')
    parser.add_argument('reference',type=Path)
    a=parser.parse_args()
    run(a.sample,a.output,a.reference)

"""Optional offline check using five matched OP functions from the local reference.

Build only. No runtime dependency on WSL or any other checkout. The private
fragment is consumed by the compiler inside the experiment and never shipped.
"""
import argparse
import hashlib
import json
import subprocess

from source_records import ROW,START,ENTER,EXIT,SELECT,SELECTED,REQUEST,PIECE,RETURN,END,packet
import stage_source_order as order
from stage_source_order import lab,stage,once,demand,sha
import stage_observation as scene
import verify_observation as verified

BUILD=stage.LAB/'recovered'
PRIVATE=BUILD/'renderer_private.inc'
PIN=BUILD/'reference-inputs.json'
REV='5ca12364918b76fbac77cc978038cafd785b7026'
DIGEST='ab8ef7a3a1895a8808583c16e008ec645ce9b6dbb827571de45beb5d18c38f1e'
FRAGMENT='3a182c84f42b89f32ef04d1b8ffadcc1bb0f846c7c558907d9b8e026c76e6fb2'
FILES=['op/unsorted/fn_006A'+suffix+'.cpp' for suffix in ('C000','BEB0','B000','8000')]


def extract(block):
    demand(hashlib.sha256(block).hexdigest()==DIGEST,'Different OP reference')
    text=block.decode('utf8')

    def routine(key):
        start=text.index('// FUNCTION: STARFLEETOP 0x'+key)
        return text[start:text.index('\n}',start)+2]
    batch=text[text.index(routine('006ab380')):text.index(routine('006ab410'))]
    # Only rename definitions. Their calls therefore still pass through the
    # test facade. Do not edit fan order, branch conditions, returns or state.
    parts=[batch,routine('006ab410'),routine('006a8860'),routine('006abfc0'),routine('006ac5a0')]
    for i,name in enumerate(('mDrawPolygon','mSetCurrentTexture','mDrawPolygonListSelectTexture'),1):
        parts[i]=once(parts[i],'::'+name+'(','::original_'+name+'(')
    return ('\n'.join(parts)+'\n').encode()


def sources():
    parts=order.sources()
    app=once(parts['hardware.cpp'],'#include "exclusive_source_app.h"',
             '#include "exclusive_source_app.h"\n#include "exclusive_source_recovered.h"')
    app=once(app,'    unsigned epoch=0;','    recovered::controls();\n    recovered::Fixture reference;\n    unsigned epoch=0;')
    app=once(app,'        witness.begin(serial,reversed);',
             '        witness.begin(serial,reversed);\n        reference.begin(serial,dev.Get(),captureCorners);')
    app=once(app,'''                captureCorners(verts,j?4:8,ix+offset,count);
                const auto result=dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,verts,
                                                         j?4:8,ix+offset,count,0);''',
             '                const auto result=reference.issue(j,verts,offset,count,reversed);')
    app=once(app,'        witness.end();','        witness.end();\n        reference.end();')
    parts['hardware.cpp']=once(app,'    witness.log.save();','    witness.log.save();\n    reference.save();')
    return parts


def read_reference(files,repository,distribution=None,user=None):
    scene.client_proof(verified.b.TEST/'StarFleetOP.exe')
    demand(repository,'Supply the approved read-only reference path')
    git=['git','-C',repository,'show',*[REV+':'+p for p in files]]
    if distribution:
        account=['-u',user] if user else []
        git=['wsl.exe','-d',distribution,*account,'--exec',*git]
    return subprocess.check_output(git,timeout=40)


def prepare(repository,distribution=None,user=None):
    block=read_reference(FILES,repository,distribution,user)
    text=extract(block)
    demand(hashlib.sha256(text).hexdigest()==FRAGMENT,'Unexpected source extraction')
    order.prepare(BUILD,sources)
    with PRIVATE.open('xb') as f:
        f.write(text)


def inputs():
    files=['translated.exe','Split.addon32','watch.cpp','hardware.cpp']
    headers=['source_calls.h','source_intake.h','source_ranges.h']
    return dict(revision=REV,source=DIGEST,fragment=FRAGMENT,programs={n:sha(BUILD/n) for n in files},
                harness=sha(stage.ROOT/'tests/exclusive_source_recovered.h'),
                reader={n:sha(stage.HERE/n) for n in headers})


def close_fragment(private,pin,fragment,describe,ok):
    demand(private.resolve()==private and private.stat().st_nlink==1 and
           sha(private)==fragment,'Private input changed')
    private.unlink()
    if ok:
        demand(pin.resolve()==pin and (not pin.exists() or pin.stat().st_nlink==1),'Linked reference pin')
        pin.write_text(json.dumps(describe(),indent=2)+'\n',encoding='utf8')


def indices(scene,quad):
    if (scene-1)%10==7 and quad==1:
        return order.original_indices(scene,quad)
    return (0,1,2,0,2,3)


def fans(index):
    # The reference quad is a fan starting at the third corner of the
    # control. Keep its shared diagonal and winding. The deliberately
    # unclaimed clip is issued independently and must stay unmodified.
    groups=order.recipe(index)
    for j,group in enumerate(groups):
        if index%10==7 and j==1:
            continue
        for i in range(0,len(group),6):
            group[i:i+3]=[group[i+2],group[i],group[i+1]]
    return groups


def events(index):
    mode=index%10
    alternate=(index//30+index//10%3)%2
    batches=[[2,1] if alternate else [1,2],[3],[4],[5],[6],[7]]
    if mode in (1,2,3,7,8):
        batches=[[1 if mode==8 else 2],*batches[3:]]
    rows=[]
    def emit(k,*p):
        rows.append(packet(index+1,k,*p))
    emit(START,1,1,1)
    sent=lists=0
    for number,owners in enumerate(batches,1):
        for j,owner in enumerate(owners):
            lists+=1
            emit(ENTER,owner,1,1,1,sent,2*j,4*j,lists)
            emit(SELECT,0,lists,sent,2*j,4*j)
            emit(SELECTED,1,lists,sent,2*j+2,4*j+4,6)
            emit(EXIT,1,lists,sent,2*j+2,4*j+4,6,1)
        n=len(owners)
        emit(REQUEST,number,1,number,4,n*4,n*6,n,sent)
        for j,owner in enumerate(owners):
            emit(PIECE,owner,1,1,j*6,6,1,0,0)
        sent+=n*6
        emit(RETURN,number,0,sent,number,n*4)
    emit(END,sent,sent,len(batches),0,lists,0,0,lists)
    return rows


def inspect(raw):
    expected=[r for i in range(90) for r in events(i)]
    demand(len(raw)==ROW.size*len(expected),'Incomplete reference journal')
    for j,(a,b) in enumerate(zip(ROW.iter_unpack(raw),expected,strict=True)):
        demand(a==b,f'Unexpected OP row {j}: {a} vs {b}')
    return dict(lists=sum(e[1]==ENTER for e in expected),returned=sum(e[1]==RETURN for e in expected),
                rows=len(expected),sha256=hashlib.sha256(raw).hexdigest())


def verify():
    demand(not PRIVATE.exists() and json.loads(PIN.read_bytes())==inputs(),'Rebuild reference fixture')


def check(folder):
    verify()
    stats=order.check(folder,build=BUILD,generate=sources,expected=fans,indices=indices)
    actual=inspect((folder/'producer.bin').read_bytes())
    demand(stats['calls']==actual['returned']+9,'Lost a control failure')
    return dict(source=actual,order=stats,game=False,suppression_allowed=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','finish','discard','run'])
    p.add_argument('--repo')
    p.add_argument('--distribution')
    p.add_argument('--wsl-user')
    args=p.parse_args()
    if args.action=='prepare':
        prepare(args.repo,args.distribution,args.wsl_user)
    elif args.action=='run':
        verify()
        lab.run(BUILD,sources,check)
    else:
        close_fragment(PRIVATE,PIN,FRAGMENT,inputs,args.action=='finish')

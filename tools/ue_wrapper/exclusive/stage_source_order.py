"""Independent submission readback for known triangles. Never start the game."""
import argparse

import json
import struct
import zlib


import stage_source_hal as lab
from stage_source_hal import ROOT,stage,hal,op,once,demand,freeze,sha,preflight
from source_records import evaluate
from source_order import correspond

BUILD=stage.LAB/'order'


def sources():
    sources=lab.sources()
    addon=(ROOT/'tests/exclusive_hal_observer.cpp').read_text('utf8')
    addon=once(addon,'#include "operation_survey.h"',
               '#include "operation_survey.h"\n#include "exclusive_source_order.h"\nstatic order_test::Order orderLog;')
    addon=once(addon,'        mode=m;', '        mode=m;\n        orderLog.begin();')
    addon=once(addon,'        ++stats.submissions;',
               '        orderLog.capture(dx,n,start,base);\n        ++stats.submissions;')
    addon=once(addon,'void closeLab(){','void closeLab(){\n    orderLog.close();')
    sources['watch.cpp']=addon
    app=sources['hardware.cpp']
    app=once(app,'    unsigned epoch=0;',r'''    unsigned epoch=0;
    std::ofstream native("native.bin",std::ios::binary);
    auto captureCorners=[&](const D3DTLVERTEX* v,UINT vertices,const WORD* indices,UINT count){
        if(!epoch||epoch>90||!count||count>12||count%3)throw std::runtime_error("Synthetic bounds");
        static_assert(sizeof(D3DTLVERTEX)==32);
        native.write(reinterpret_cast<const char*>(&epoch),4);
        native.write(reinterpret_cast<const char*>(&count),4);
        for(UINT i=0;i<count;++i){
            if(indices[i]>=vertices)throw std::runtime_error("Index out of bounds");
            native.write(reinterpret_cast<const char*>(v+indices[i]),32);
        }
        if(!native)throw std::runtime_error("No geometry receipt");
    };''')
    app=once(app,'                const auto result=dev->DrawIndexedPrimitive(',
             '                captureCorners(verts,j?4:8,ix+offset,count);\n                const auto result=dev->DrawIndexedPrimitive(')
    app=once(app,'                check(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,verts,4,ix,6,0),"rogue");',
             '                captureCorners(verts,4,ix,6);\n                check(dev->DrawIndexedPrimitive(D3DPT_TRIANGLELIST,D3DFVF_TLVERTEX,verts,4,ix,6,0),"rogue");')
    sources['hardware.cpp']=app
    return sources


def prepare(build=BUILD,generate=sources):
    preflight(48*1024**2)
    lab.baseline()
    demand(build.resolve()==build,'Non-local synthetic lab')
    build.mkdir(parents=True,exist_ok=True)
    for name,source in generate().items():
        path=build/name
        demand(path.resolve()==path and (not path.exists() or path.stat().st_nlink==1),'Linked synthetic source')
        path.write_text(source,encoding='utf8',newline='\n')


def run():
    folder=hal.fixture(BUILD,sources())
    original=folder/'hal.bin'
    demand(original.stat().st_size==hal.EXTENT,'Synthetic sample extent')
    raw=original.read_bytes()
    with (folder/'hal.z').open('xb') as out:
        out.write(zlib.compress(raw,5))
    demand(hal.unpack_results((folder/'hal.z').read_bytes())==raw,'Changed measurement')
    evidence=check(folder)
    freeze(folder/'result.json',evidence)
    demand(json.loads((folder/'result.json').read_bytes())==check(folder),'Different order replay')
    demand(folder.parent==BUILD and original.resolve()==original and original.read_bytes()==raw,'Unexpected scratch')
    original.unlink()
    print(json.dumps(evidence))


NATIVE=struct.Struct('<II')
BOUND=struct.Struct('<7Ii')
VERTEX=struct.Struct('<4f2I2f')


def original_indices(scene,quad):
    return (0,1,2,2,1,3)


def batches(data,commands=None,*,indices=original_indices):
    """Decode this test's 32-byte TL vertices only. No inferred base or stride."""
    demand(0<len(data)<=2**20,'Unexpected triangle dump size')
    groups=[[] for _ in range(90)]
    ordinal=cursor=draws=0
    hardware=commands is not None
    head=BOUND if hardware else NATIVE
    while cursor<len(data):
        demand(cursor+head.size<=len(data) and draws<540,'Truncated submission')
        scene,count,*extra=head.unpack_from(data,cursor)
        cursor+=head.size
        demand(1<=scene<=90 and scene in (ordinal,ordinal+1) and
               count in ((6,12,18) if hardware else (6,12)),'Bad frame or triangle extent')
        ordinal=scene
        if hardware:
            stride,first,fmt,vo,io,base=extra
            demand(stride==VERTEX.size and fmt==42 and vo==io==0 and base>=0 and
                   draws<len(commands) and commands[draws]==(scene,count,first,base) and
                   cursor+4*count<=len(data),'Translated draw parameters changed')
            ids=struct.unpack_from(f'<{count}I',data,cursor)
            cursor+=4*count
            start=sum(len(group) for group in groups[scene-1])//6
            expected=tuple(base+4*j+k for j in range(count//6) for k in indices(scene,start+j))
            demand(ids==expected,
                   'Unexpected rebased index order')
        end=cursor+count*VERTEX.size
        demand(end<=len(data),'Truncated corner stream')
        groups[scene-1].append([data[i:i+VERTEX.size] for i in range(cursor,end,VERTEX.size)])
        draws+=1
        cursor=end
    demand(ordinal==90 and (not hardware or draws==len(commands)),'Missing frames or draws')
    return groups


def corners(x,y,w,h,z,colour):
    return [VERTEX.pack(x+(j&1)*w,y+(j>>1)*h,z,1,colour,0,0,0) for j in (0,1,2,2,1,3)]


def recipe(index):
    # Exact input to the synthetic API, including deliberate wrong calls.
    view,style,mode=index//30,index//10%3,index%10
    world=corners(1+view*4,4,49,36,.65,0xffa01808)
    hud=corners(8-2*view,11+view*2,8,16,.12,0xff80f030)
    clipped=corners(93,94,16,10,.1,0xfff04080)
    order=[hud,world] if (style+view)%2 else [world,hud]
    batches=[world if mode==8 else hud] if mode in (1,2,3,7,8) else [
        order[0]+order[1],corners(2,23,51,13,.36,0x904020c0)]
    if mode not in (1,2,3,8):
        batches.append(clipped)
    return batches+[corners(46,7,7,8,.08,0xff4858ff),corners(43,6,13,12,.10,0xff17c060),
                    corners(12,22+view*9,43,4,.04,0x90d04850)]


def check(folder,*,build=BUILD,generate=sources,expected=recipe,indices=original_indices):
    demand(folder.parent==build and folder.resolve()==folder and folder.name.startswith('test-'),
           'Unbound order run')
    for name,data in generate().items():
        demand((build/name).read_text('utf8')==data,'Different observer source')
    for name in ('translated.exe','Split.addon32'):
        demand(sha(build/name)==sha(folder/name),'Changed test program')
    ref=lab.baseline()
    hal.validate(folder)
    raw=hal.unpack_results((folder/'hal.z').read_bytes())
    base=hal.unpack_results((ref/'hal.z').read_bytes())
    meta=json.loads((folder/'graphics-ops.json').read_bytes())
    graphics=op.unpack((folder/'graphics-ops.z').read_bytes(),meta['bytes'])[:meta['closed']]
    source=evaluate(folder/'source.bin',raw,graphics,base)
    native=batches((folder/'native.bin').read_bytes())
    draws=[]
    for i,events in enumerate(op.frames(graphics),1):
        for j,e in enumerate(events):
            if op.OPS[e.op]!='indexed':
                continue
            p=events[j-1]
            demand(j and op.OPS[p.op]=='range' and not p.c and e.g==1,'Missing draw base')
            draws.append((i,e.f,p.a,p.b))
    gpu=batches((folder/'bound.bin').read_bytes(),draws,indices=indices)
    merged=cuts=elements=0
    for i,(a,b) in enumerate(zip(native,gpu,strict=True)):
        demand(a==expected(i),'Different native vertices at frame '+str(i+1))
        spans=correspond(a,b)
        merged+=len(spans)-len(b)
        cuts+=len(spans)-len(a)
        elements+=sum(size for _,_,_,size in spans)
    return dict(controls=source['controls'],deliberate_failures=source['failed_as_expected'],
                frames=len(native),calls=sum(map(len,native)),draws=len(draws),merged=merged,
                split=cuts,triangles=elements//3,vertex_bytes=elements*32,
                native_sha256=sha(folder/'native.bin'),bound_sha256=sha(folder/'bound.bin'),
                timing=False,game=False,suppression_allowed=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','run'])
    (run if p.parse_args().action=='run' else prepare)()

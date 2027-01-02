"""Supervised source and device witnesses for the hidden translator experiment."""
import argparse
import json
import shutil
import zlib

import stage_source as stage
import hardware_operations as hal
import verify_operations as old
import operation_trace as op
from stage_operations import ROOT,sha,freeze,preflight
from stage_host import once
from operation_trace import demand

BUILD=stage.LAB/'hal'
APP=ROOT/'tests/exclusive_hal.cpp'


def baseline():
    previous=json.loads(old.CURRENT.read_bytes())['inputs']
    folder=old.locate(previous['names'])[1]
    demand(folder.resolve()==folder and folder.parent==hal.BIN and
           sha(folder/'Split.addon32')==sha(hal.BIN/'Split.addon32'),'Wrong hardware witness')
    return folder


def sources():
    parts=hal.includes()
    label=once(parts['hal_helpers.inc'],'    auto emit=[&](bool shadow){',
               '    source_fixture::app.stroke(e);\n    auto emit=[&](bool shadow){')
    parts['hal_helpers.inc']=once(label,'        UINT source=shadow?0x0842:e.word;',
                                 '        UINT source=shadow?0x0842:e.word;\n        source_fixture::app.layer(source,shadow);')
    app=APP.read_text('utf8')
    app=once(app,'#include "hal_helpers.inc"',
             '#include "exclusive_source_app.h"\n#include "hal_helpers.inc"')
    app=once(app,'    unsigned epoch=0;', '    auto& witness=source_fixture::app;\n    unsigned epoch=0;')
    app=once(app,'        const UINT serial=++epoch;',
             '        const UINT serial=++epoch;\n        witness.begin(serial,reversed);')
    app=once(app,'                return SUCCEEDED(dev->DrawIndexedPrimitive(',
             '                const auto token=witness.request(j,offset,count,ix+offset);\n'
             '                const auto result=dev->DrawIndexedPrimitive(')
    app=once(app,'j?4:8,ix+offset,count,0));',
             'j?4:8,ix+offset,count,0);\n                witness.result(token,result);\n'
             '                return SUCCEEDED(result);')
    app=once(app,'        check(dev->EndScene(),"end");',
             '        check(dev->EndScene(),"end");\n        witness.end();')
    app=once(app,'        check(image->Lock(nullptr,&mapped,DDLOCK_WAIT,nullptr),"HUD lock");',
             '        const auto opened=image->Lock(nullptr,&mapped,DDLOCK_WAIT,nullptr);\n'
             '        witness.mapped(opened,mapped);check(opened,"HUD lock");')
    app=once(app,'        for(int y=32;y<36;++y)', '        witness.toggle();\n        for(int y=32;y<36;++y)')
    app=once(app,'        same[42]=same[42];', '        witness.equal();\n        same[42]=same[42];')
    app=once(app,'        check(image->Unlock(nullptr),"HUD unlock");',
             '        const auto closed=image->Unlock(nullptr);\n'
             '        witness.unmapped(closed);check(closed,"HUD unlock");')
    app=once(app,'    test.close();','    test.close();\n    witness.log.save();')
    return dict(parts,**{'hardware.cpp':app})


def prepare(build=BUILD,generate=sources,*,parent=None):
    preflight(64*1024**2)
    hal.layer_receipt.verify()
    demand(build.resolve()==build,'Unexpected experiment folder')
    build.mkdir(parents=True,exist_ok=True)
    for name,data in generate().items():
        dest=build/name
        demand(dest.resolve()==dest and (not dest.exists() or dest.stat().st_nlink==1),'Unsafe source')
        dest.write_text(data,encoding='utf8',newline='\n')
    addon=build/'Split.addon32'
    if parent is None:
        parent=baseline()/'Split.addon32'
    if not addon.exists():
        shutil.copyfile(parent,addon)
    demand(sha(parent)==sha(addon),'Different observer')


def check(folder):
    from source_records import evaluate
    ref=baseline()
    demand(folder.resolve()==folder and folder.parent==BUILD and folder.name.startswith('test-')
           and sha(folder/'Split.addon32')==sha(ref/'Split.addon32')
           and sha(folder/'translated.exe')==sha(BUILD/'translated.exe'),'Detached hardware proof')
    for name,data in sources().items():
        demand((BUILD/name).read_text('utf8')==data,'Stale source')
    report=hal.validate(folder)
    raw=hal.unpack_results((folder/'hal.z').read_bytes())
    base=hal.unpack_results((ref/'hal.z').read_bytes())
    meta=json.loads((folder/'graphics-ops.json').read_bytes())
    gfx=op.unpack((folder/'graphics-ops.z').read_bytes(),meta['bytes'])[:meta['closed']]
    report['source']=evaluate(folder/'source.bin',raw,gfx,base)
    return report


def run(build=BUILD,generate=sources,review=check):
    folder=hal.fixture(build,generate())
    original=folder/'hal.bin'
    demand(original.stat().st_size==hal.EXTENT,'Unexpected hardware readback extent')
    raw=original.read_bytes()
    packed=folder/'hal.z'
    with packed.open('xb') as f:
        f.write(zlib.compress(raw,level=5))
    demand(hal.unpack_results(packed.read_bytes())==raw,'Hardware archive changed')
    report=review(folder)
    freeze(folder/'result.json',report)
    demand(json.loads((folder/'result.json').read_bytes())==json.loads(json.dumps(review(folder))),
           'Hardware review changed')
    demand(folder.parent==build and folder.name.startswith('test-') and
           original.resolve()==original and original.read_bytes()==raw,'Wrong hardware scratch file')
    original.unlink()
    print(json.dumps(report['source']))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','run'])
    (run if p.parse_args().action=='run' else prepare)()

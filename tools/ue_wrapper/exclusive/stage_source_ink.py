"""Offline OP 555/565 glyph arithmetic in the original equal-word test."""
import argparse
import hashlib
import json

import stage_source_recovered as ref
import stage_source_equality as eq
from stage_source_recovered import stage,lab,demand,sha,once

BUILD=stage.LAB/'ink'
PRIVATE=BUILD/'renderer_private.inc'
PIN=BUILD/'reference-inputs.json'
FILES=['op/unsorted/fn_00538000.cpp']
DIGEST='eb1517e71b0b4da1cdcd2d171ffdb1b6caea84cd374a0244bf33b4fdae69e370'
FRAGMENT='d53439444e30d07e6bebf169cedf5beb6e7297ec0a02798d40adf1fd79d6fbab'


def extract(block):
    demand(hashlib.sha256(block).hexdigest()==DIGEST,'Different OP font reference')
    text=block.decode('utf8')
    start=text.index('// FUNCTION: STARFLEETOP 0x00538621')
    end=text.index('\n}',text.index('// FUNCTION: STARFLEETOP 0x00538897'))+2
    return (text[start:end]+'\n').encode()


def sources():
    parts=eq.sources()
    writer=(stage.ROOT/'tests/exclusive_source_equality.h').read_text('utf8')
    parts['ink_writer.h']=once(writer,'            if(alpha)v=sfc_cpu::tint(v,src,alpha,true);',
                               '            recovered_ink::draw(base+y*map.lPitch+x*2,map.lPitch,src,alpha);')
    app=once(parts['hardware.cpp'],'#include "exclusive_source_equality.h"',
             '#include "exclusive_source_ink.h"\n#include "ink_writer.h"')
    parts['hardware.cpp']=once(app,'    equality_test::Audit audit;audit.open();',
                               '    recovered_ink::controls();\n    equality_test::Audit audit;audit.open();')
    return parts


def prepare(repository,distribution=None,user=None):
    block=ref.read_reference(FILES,repository,distribution,user)
    text=extract(block)
    demand(hashlib.sha256(text).hexdigest()==FRAGMENT,'Unexpected font code')
    lab.prepare(BUILD,sources)
    with PRIVATE.open('xb') as f:
        f.write(text)


def inputs():
    return dict(revision=ref.REV,source=DIGEST,fragment=FRAGMENT,
                programs={n:sha(BUILD/n) for n in ('translated.exe','Split.addon32','ink_writer.h','hardware.cpp')},
                harness=sha(stage.ROOT/'tests/exclusive_source_ink.h'),
                reader=sha(stage.HERE/'source_surface.h'))


def reference():
    return bytes((level*alpha+127)//255 for length in (32,64)
                 for level in range(length) for alpha in range(256))


def check_tables(data):
    demand(data==reference(),'Different OP tables')


def verify():
    demand(not PRIVATE.exists() and json.loads(PIN.read_bytes())==inputs(),'Rebuild font control')


def check(folder):
    verify()
    report=eq.check(folder,build=BUILD,generate=sources)
    data=(folder/'tables.bin').read_bytes()
    check_tables(data)
    report['source'].update(table_values=len(data),clip_cases=24576)
    return report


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
        ref.close_fragment(PRIVATE,PIN,FRAGMENT,inputs,args.action=='finish')

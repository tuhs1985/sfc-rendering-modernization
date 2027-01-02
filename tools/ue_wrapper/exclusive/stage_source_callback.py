"""Bind the existing M1 callbacks to synthetic completions. Never install or launch SFC."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import stage_observation as base
import verify_observation as verified
import stage_source_load as transport
from stage_source import LAB,ROOT,HERE,preflight,freeze,sha,once,demand
from source_records import packet,ROW,START,ENTER,EXIT,SELECT,SELECTED,REQUEST,PIECE,RETURN,END
from source_delta import decode

BUILD=LAB/'callback'
EXE=BUILD/'consumer.exe'


def sources():
    # No changes to the original loader, recorder, scene clock or handoff.
    # Never alter the frozen sources in observer-origins.
    native=(HERE/'native_observation.h').read_text('utf8')
    native=once(native,'#include "native_origins.h"', '#include "native_origins.h"\n#include "source_link.h"')
    native=once(native,'public:', 'public:\n    sfc_source::op::Links bindings;')
    native=once(native,'        row={};scope={};candidate={};alternateModel=0;batchTick=0;',
                '        bindings.reset();\n        row={};scope={};candidate={};alternateModel=0;batchTick=0;')
    demand(native.count('        scope.boundary();')==3,'Unexpected visual scope')
    native=native.replace('        scope.boundary();','        bindings.reset();\n        scope.boundary();')
    native=once(native,'        if(d.kind==Unknown || d.kind==Alternate) {\n            ModelSample sample{};',
                '        ModelSample sample{};\n        if(d.kind==Unknown || d.kind==Alternate) {')
    at='        candidate={};\n        alternateModel=0;\n        scope.alternateCount=scope.alternateList=0;'
    native=once(native,at,'''        bindings.observe(d,e.ecx,manager,row.faults|scope.issues,e,
                         d.kind==Unknown?fragment.model:state?state->model0:0,sample,read);
'''+at)
    app=(ROOT/'tests/exclusive_component.cpp').read_text('utf8')
    app=once(app,'#include <cstdlib>','#include <cstdlib>\n#include "exclusive_source_callback.h"')
    app=once(app,'        RecordHook(kWrapper,saved);','        RecordHook(kWrapper,saved);\n'
             '        link_test::run(g_outer.bindings,args[0],snapshot_entry_esp(saved));')
    app=once(app,'        RecordHook(kind,saved);','        RecordHook(kind,saved);\n'
             '        if(kind==kWrapper)link_test::run(g_outer.bindings,args[0],snapshot_entry_esp(saved));')
    app=once(app,'    g_running=1;','    link_test::open();\n    g_running=1;')
    app=once(app,'        signal(kScene,0x4012f8);','        signal(kScene,0x4012f8);\n        link_test::begin(m,i>=3?2:1);')
    app=once(app,'        signal(kObservedEnd,0x401313);','        link_test::finish();\n        signal(kObservedEnd,0x401313);')
    app=once(app,'    g_outer.close();','    link_test::close(g_outer.bindings);\n    g_outer.close();')
    return {'native_observation.h':native,'consumer.cpp':app,'observed.cpp':base.source()}


def prepare():
    preflight(32*1024**2)
    base.client_proof(verified.b.TEST/'StarFleetOP.exe')
    demand(BUILD.resolve()==BUILD,'Unexpected callback scratch path')
    BUILD.mkdir(exist_ok=True,parents=True)
    for name,src in sources().items():
        p=BUILD/name
        demand(p.resolve()==p and (not p.exists() or p.stat().st_nlink==1),'Linked fixture input')
        p.write_text(src,encoding='utf8',newline='\n')


def expected(origins):
    result=[]
    for scene in range(1,9):
        def emit(kind,*words):
            result.append(packet(scene,kind,*words))
        emit(START,1,1,1 if scene<4 else 2)
        units={5:[(1,1,1),(2,1,2)],8:[(1,1,1)]}
        if origins:
            units[6]=[(1,3,1),(1,3,2)]
        group=units.get(scene,[])
        vertices=tris=ordinal=0
        for owner,role,token in group:
            for layer in (0,1):
                ordinal+=1
                emit(ENTER,owner,role+layer,token,2 if role==3 else 1,0,tris,vertices,ordinal)
                emit(SELECT,0,ordinal,0,tris,vertices)
                if not layer:
                    vertices+=4
                    tris+=2
                emit(SELECTED,1,ordinal,0,tris,vertices,0 if layer else 6)
                emit(EXIT,1,ordinal,0,tris,vertices,0 if layer else 6,1)
        if group:
            emit(REQUEST,1,1,1,4,vertices,3*tris,len(group),0)
            for i,(owner,role,token) in enumerate(group):
                emit(PIECE,owner,role,token,i*6,6,1,2,7)
            emit(RETURN,1,0,3*tris,1,vertices)
        emit(END,3*tris,3*tris,int(bool(group)),0,len(group),len(group),0,ordinal)
    return b''.join(ROW.pack(*row) for row in result)


def run(mode):
    for name,src in sources().items():
        demand((BUILD/name).read_text('utf8')==src,'Stale callback fixture')
    origins=mode=='origins'
    options=[str(EXE)]+(['--'+mode] if mode!='main' else [])
    image=verified.Observation()
    wire=transport.Packed()
    try:
        env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
        env['SFC_SCENE_OBS']=image.name
        with subprocess.Popen(options,env=env,cwd=BUILD,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW) as child:
            try:
                out=child.communicate(wire.key(),timeout=15)[0]
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
                raise
            demand(child.returncode==0,f'Native callback {child.returncode} {out!r}')
            scenes,meta=image.read_closed(child.pid)
            draws=image.read_draws(child.pid)
            models=image.read_models(child.pid)
            payload=decode(wire.sealed(child.pid,meta['thread'],meta['hz']))
    finally:
        wire.close()
        image.close()
    match=re.search(rb'Source dispatch (\d+) (\d+) (\d+) (\d+)',out)
    demand(match is not None and not any(meta[k] for k in ('dropped','abandoned','orphans')),
           'Lost source callbacks')
    count,bound,unknown,checks=map(int,match.groups())
    expected_counts={'main':(6,2),'models':(6,10),'origins':(10,10)}
    demand(count==8 and (bound,unknown)==expected_counts[mode],f'Wrong provenance {out!r}')
    ref=expected(origins)
    if ref!=payload:
        for i,(x,y) in enumerate(zip(ROW.iter_unpack(ref),ROW.iter_unpack(payload))):
            demand(x==y,f'Changed source row {mode} {i}: {x} {y}')
        raise ValueError('Truncated native callback sequence')
    other=verified.compare(scenes,draws,models)
    decoded=list(verified.rows(scenes))
    demand([f.frame for f,_,_ in decoded]==list(range(8)) and
           [ids for _,ids,_ in decoded]==[{}, {}, {}, {}, {1:15,2:15}, {1:1}, {1:1}, {1:15}] and
           [cams['end'][34] for _,_,cams in decoded]==[1720]*6+[1920]*2,
           'Different clock, owner or viewport')
    if origins:
        demand(other['origins']==verified.ORIGIN_CHECKS and other['calls']==14,'Wrong child observations')
    else:
        report=verified.reconcile(scenes,draws,[],[])
        demand(report['primary_pose_valid']==3 and report['alternate_calls']==1 and
               report['unknown_calls']==unknown-1 and not report['missing_revision'] and
               not report['revision_mismatch'],'Existing owner observer diverged')
    return dict(control=mode,scenes=count,linked=bound,unresolved=unknown,checks=checks,
                sha256=hashlib.sha256(payload).hexdigest(),records=len(payload)//ROW.size,
                real_game=False,synthetic_completions=True,suppression_allowed=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','run'])
    if p.parse_args().action=='prepare':
        prepare()
    else:
        for case in ('main','models','origins'):
            print(json.dumps(run(case)))

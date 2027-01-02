"""Read-only verification by default. Qualify only complete private fixtures."""
import json
from pathlib import Path
import re
import subprocess
import sys

import stage_operations as stage
from stage_operations import HERE,ROOT,freeze,inventory,sha
import verify_observation as scene
import operation_trace as op
from operation_trace import demand
import hardware_operations as hal
import recorded_operations as ships
import operation_cost as cost
import work_join
import verify_pipe

LAB=stage.BUILD.parent
CURRENT=LAB/'qualified.json'
CASES=('cost','hardware','link','operations','pipe','recorded','trace','work')


def locate(names):
    demand(len(names)==4 and all(isinstance(n,str) for n in names) and
           re.fullmatch(r'\d{8}-\d{6}-\d{6}-work-fixture',names[0]) and names[2]!=names[3]
           and all(re.fullmatch('test-[a-z_0-9]{8}',n) for n in names[1:]),
           'Unknown fixture identity')
    return tuple(d/n for d,n in zip((stage.RUNS,hal.BIN,ships.BIN,ships.BIN),names))


def deps(path,expected,required):
    data=json.loads(path.read_bytes())['Data']
    includes={Path(s).resolve() for s in data['Includes']}
    demand(Path(data['Source']).resolve()==expected and required in includes,
           'Stale build dependency for '+expected.name)
    return [path,expected,*(f for f in includes if f.is_relative_to(ROOT))]


def content(names):
    hidden,hardware,projected,timed=locate(names)
    for folder in (hidden,hardware,projected,timed,LAB):
        demand(folder.is_dir() and folder.resolve()==folder,'Unexpected evidence path')
    parent=stage.layer_receipt.verify()
    outer=scene.verify()
    demand(not parent['replacement'] and not outer['suppression'] and
           stage.SOURCE.read_text(encoding='utf8')==stage.source() and
           sha(hidden/stage.ADDON.name)==sha(stage.ADDON)!=parent['addon']
           and sha(hidden/stage.EXE.name)==sha(stage.EXE),'Stale source or wrong parent')
    files=[stage.ADDON,stage.EXE,stage.stage_present.STAGED,stage.stage_layers.SOURCE,
           stage.layer_receipt.RECEIPT,scene.POINTER,verify_pipe.BINARY,verify_pipe.RECEIPT]
    files+=deps(stage.BUILD/'route.deps.json',stage.SOURCE,stage.HEADER)
    files+=deps(verify_pipe.BINARY.with_suffix('.deps.json'),ROOT/'tests/exclusive_pipe.cpp',HERE/'work_pipe.h')
    files+=deps(LAB/'span-32.deps.json',ROOT/'tests/exclusive_span_test.cpp',ROOT/'tests/exclusive_span.h')
    files.append(LAB/'span-32.exe')
    for binary,source in [(hal,'exclusive_hal.cpp'),(ships,'exclusive_recorded.cpp')]:
        files+=deps(binary.BIN/'addon.deps.json',ROOT/'tests/exclusive_hal_observer.cpp',stage.HEADER)
        files+=deps(binary.BIN/'hal.deps.json',ROOT/'tests'/source,ROOT/'tests/exclusive_span.h')
        files.extend([binary.BIN/'Split.addon32',binary.BIN/'translated.exe'])
        for name,text in binary.includes().items():
            demand((binary.BIN/name).read_text(encoding='utf8')==text,'Restage private fixture')
            files.append(binary.BIN/name)
    control=ROOT/'artifacts/engine-pairing/native-control.json'
    pins=json.loads(control.read_bytes())['test']
    files.append(control)
    for folder in (hidden,hardware,projected,timed):
        demand(sha(folder/'dxgi.dll')==stage.stage_present.FULL_SHA,'Wrong graphics provider')
        if folder!=hidden:
            for k in ('DDraw.dll','D3DImm.dll','dgVoodoo.conf'):
                demand(sha(folder/k)==pins[k].lower(),'Wrong translation input')
            for k in ('Split.addon32','translated.exe'):
                demand(sha(folder/k)==sha(folder.parent/k),'Different proof binaries')
        files.extend(p for p in folder.iterdir() if p.is_file())
    files.extend(HERE/name for name in ('build_operations.ps1','stage_operations.py','verify_operations.py',
                 'observe_operations.py','review_work.py','check_operations.cmd','operation_trace.py',
                 'work_join.py','review_operations.py','hardware_operations.py','recorded_operations.py',
                 'operation_cost.py','verify_pipe.py','../pairing/paired_game.py','../pairing/layer_receipt.py',
                 '../pairing/paired_layers.py','../pairing/prove_route.py','../pairing/review_vertex_ships.py'))
    files.extend(ROOT/'tests'/name for name in ('paired_translated.cpp','paired_gate_split.cpp'))
    files.extend(ROOT/'tests'/f'test_exclusive_{name}.py' for name in CASES)
    files=[p.resolve() for p in files]
    demand(all(p.is_relative_to(ROOT) for p in files),'Unqualified external path')
    return dict(version=op.Work.version,parent=parent['parent'],layers=parent,scene=outer,
                addon=sha(stage.ADDON),replacement=False,suppression=False,
                files=inventory(files,ROOT),names=list(names))


def witnesses(names):
    hidden,hardware,projected,timed=locate(names)
    actual=stage.check_control(hidden)
    result=hal.validate(hardware)
    payload,views=ships.recorded()
    replay=ships.review(projected,payload,views)
    times=cost.verify(timed,payload,views)
    for f,check in [(hidden/'work-check.json',actual),(hardware/'result.json',result),
                    (projected/'result.json',replay),(timed/'cost.json',times)]:
        demand(json.loads(f.read_bytes())==json.loads(json.dumps(check)),'Different proof from '+str(f))
    links=[work_join.read(folder) for folder in (hidden,hardware,projected,timed)]
    demand([r['frames'] for r in links]==[6,90,40,336] and
           [r['conversions'] for r in links]==[5,90,40,336] and all(r['ranges']>0 for r in links),
           'Missing conversion or offset proof')
    pipe=json.loads(verify_pipe.RECEIPT.read_bytes())
    demand(pipe['binary']==sha(verify_pipe.BINARY) and pipe['version']==op.Work.version and
           pipe['wrap']['discarded']==0 and pipe['wrap']['sha256']==verify_pipe.expected(4096) and
           pipe['overflow']['discarded']==1024 and pipe['overflow']['sha256']==verify_pipe.expected_prefix(),
           'Missing production ring or stopped reader proof')
    return dict(ordered=links,pairs=times['pairs'],version=op.Work.version,wrap=pipe['wrap']['sha256'],
                overflow=pipe['overflow']['sha256'])


def record(receipt):
    demand(re.fullmatch('[0-9a-f]{64}',receipt),'Invalid work receipt')
    saved=json.loads((LAB/'receipts'/(receipt+'.json')).read_bytes())
    demand(scene.key(saved)==receipt and saved['inputs']['version']==op.Work.version and
           not saved['inputs']['suppression'] and not saved['inputs']['replacement'],
           'Invalid or inapplicable accounting proof')
    return saved


def identity(proof):
    return dict(receipt=scene.key(proof),**{k:v for k,v in proof['inputs'].items() if k!='files'})


def verify():
    scene.require_ue_space(ROOT/'artifacts',scene.storage.RESERVATION+op.RESERVATION)
    proof=json.loads(CURRENT.read_bytes())
    data=identity(proof)
    demand(proof==record(data['receipt']) and proof['inputs']==content(data['names']),
           'Recorder or referenced evidence changed. Repeat the hidden tests.')
    return data


def qualify(names):
    before=content(names)
    for name in CASES:
        subprocess.run([sys.executable,'-B',ROOT/f'tests/test_exclusive_{name}.py'],check=True,timeout=60)
    proof=dict(inputs=before,checks=witnesses(names))
    demand(before==content(names),'Proof changed during private qualification')
    path=LAB/'receipts'/(scene.key(proof)+'.json')
    if not path.exists():
        freeze(path,proof)
    demand(proof==record(scene.key(proof)),'Mismatched qualification')
    staged=CURRENT.with_suffix('.new')
    freeze(staged,proof)
    staged.replace(CURRENT)
    return verify()


if __name__=='__main__':
    if sys.argv[1:2]==['--qualify']:
        print(json.dumps(qualify(sys.argv[2:])))
    elif not sys.argv[1:]:
        print(json.dumps(verify()))
    else:
        raise SystemExit('Usage: verify_operations.py [--qualify hidden hardware projected timing]')

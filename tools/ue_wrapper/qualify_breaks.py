"""Replay retained indexed break packets through UE and actual native insertion.

No SFC launch. Original arrays/images are reused; the common fixture camera/poses
are synthetic. This does not establish live factory/destructor timing or gameplay.
"""
import contextlib,copy,hashlib,json,os,sys
from pathlib import Path
from types import SimpleNamespace as NS
ROOT=Path(__file__).resolve().parents[2]
for part in ('src/rendering/ue','src/transport','src/assets'):
    sys.path.insert(0,str(ROOT/part))
from source_reader import SourceReader
from scene_definition import DefinitionPublisher
from appearance_profile import load
from qualify_native_gate import run


def prepare(capture,camera,profile,game,output):
    output.mkdir(parents=True,exist_ok=False)
    reference=json.loads(camera.read_text(encoding='utf-8-sig'))['frames'][0]
    receiver=NS(retain_assets=False,break_models=True,name='Local\\SFCBridge_'+'c'*32)
    reader=SourceReader(receiver,game,os.getpid());publisher=DefinitionPublisher(output,appearance=load(profile))
    inputs=[];before={}
    for revision in range(4,12):
        packet=capture/f'LIVE-SCENE-001-asset-{revision}.bin'
        raw=packet.read_bytes();refs=packet.with_suffix('.json').read_bytes()
        owner=json.loads(refs)['owner_epoch']
        _,mesh,asset=reader._prepare_worker_transfer(owner,raw,refs)
        reader._admit_prepared(revision,mesh,asset)
        assert revision in reader.revisions
        before[str(packet)]=hashlib.sha256(raw).hexdigest()
        instance=dict(session=reader.session,owner_epoch=owner,revision=revision,
            asset=asset.content,model=copy.deepcopy(reference['model']))
        snapshot=dict(session=reader.session,source_pid=reader.source_pid,frame=1,sequence=1,
            camera=(reference['view'],reference['projection'],reference['viewport']),instances=[instance])
        path=publisher.publish(reader,snapshot,instance);definition=json.loads(path.read_text())
        definition.update(source_packet=str(packet.relative_to(ROOT)),
            source_scope='Captured original indexed piece; synthetic common archived FCA camera/model placement for native fixture, not a captured simultaneous frame')
        path.write_text(json.dumps(definition,separators=(',',':')),encoding='utf-8')
        inputs.append(dict(revision=revision,path=str(path),owner=owner,
            fragment=reader.origins[revision]['fragment'],content=asset.content))
    assert len(reader.assets)==4 and len(reader.revisions)==8
    assert {r['fragment']['parent_owner_epoch'] for r in inputs}=={1,2}
    # Transfer completion order differs between destructions. Piece identity,
    # not the asset revision ordinal, determines the cache correspondence.
    inputs.sort(key=lambda item:(item['fragment']['parent_owner_epoch'],item['fragment']['index']))
    for a,b in zip(inputs[:4],inputs[4:]):
        assert a['content']==b['content'] and a['owner']!=b['owner']
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in before.items())
    result=dict(inputs=inputs,unique_assets=len(reader.assets),bindings=len(reader.revisions),original_packet_hashes=before,
        provenance='Native v1 has no visual-lifetime epoch; visual_epoch remains null. Unique child owner epochs are authoritative.')
    (output/'prepared.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result


def qualify(exe,capture,camera,profile,game,output):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    saved=profile.read_bytes();prepared=prepare(capture,camera,profile,game,output/'input');results=[]
    for index,item in enumerate(prepared['inputs'][:4]):
        with (output/f'piece-{index}.log').open('w') as log,contextlib.redirect_stdout(log):
            run(exe,Path(item['path']),ROOT/'artifacts/ue-foundation/gpu-exchange/ue_output_receiver.exe',
                ROOT/'artifacts/ue-foundation/gpu-exchange/ue_native_gate_fixture.exe',output/f'piece-{index}',
                replacement=True,cohort=True,owners=2,appearance_profile=profile,break_models=True)
        report=json.loads((output/f'piece-{index}/qualified.json').read_text())
        assert report['commits']>0 and report['seen_owners']==2 and not report['invalid'] and not report['partial']
        assert report['service']['assets']==1 and report['service']['definitions']==2
        definitions=output/f'piece-{index}/service/definitions'
        relationships=[json.loads(p.read_text())['fragment'] for p in definitions.glob('*.json')]
        assert len({r['owner_epoch'] for r in relationships})==2
        assert all(r['index']==index and r['visual_epoch'] is None for r in relationships)
        results.append(dict(piece=index,commits=report['commits'],misses=report['misses_after_first'],
            first_commit_ms=report['first_commit_ms'],geometry_assets=report['service']['assets'],bindings=report['service']['definitions']))
        print('PASS captured break piece',index,flush=True)
    assert profile.read_bytes()==saved
    result=dict(result='UE_CAPTURED_BREAK_NATIVE_PASS',prepared=prepared,results=results,
        scope='Actual GPU/native composition with captured geometry; synthetic source lifetimes/poses, not gameplay destruction acceptance')
    (output/'qualified.json').write_text(json.dumps(result,indent=2),encoding='utf-8');return result


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--exe',type=Path,default=ROOT/'artifacts/ue-foundation/Shipping/package/Windows/SFCUEWrapper.exe')
    p.add_argument('--capture',type=Path,default=ROOT/'artifacts/remix-runtime/runs/20261108-054758-017705-in-game/gate')
    p.add_argument('--camera',type=Path,default=ROOT/'artifacts/ue-foundation/stream-resize-20261204-01/input/scene.json')
    p.add_argument('--profile',type=Path,default=ROOT/'artifacts/ue-foundation/appearance/profiles/calibration.json')
    p.add_argument('--game',type=Path,default=(Path(__file__).resolve().parents[3]/'SFC-Remix-Return-Test'))
    qualify(**vars(p.parse_args()))

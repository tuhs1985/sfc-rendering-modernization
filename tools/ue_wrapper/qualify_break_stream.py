"""Saved indexed debris through the actual native streaming worker and neutral decoder.
No game launch or source mutation. Small captured pieces use one v1 stream chunk;
generic multi-chunk transport is exercised separately by test_asset_stream.
"""
import hashlib,json,os,struct,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for part in ('src/assets','src/transport'):sys.path.insert(0,str(ROOT/part))
from asset_budget import DEFAULT_BUDGET
from live_scene import SceneChannel
from break_scene import decode_runtime_mesh

def native_fixture(refs,revision):
    def name(value):
        b=value.encode('ascii');assert 0<len(b)<256
        return b+bytes(256-len(b))
    words=[revision,refs['status'],len(refs['resources']),0,refs['packet_fnv1a'],
        refs.get('manager_secondary_path_word',0),refs.get('manager_fallback_validation_mask',0)]
    data=struct.pack('<7I3B',*words,refs['textures_enabled'],refs.get('manager_multitexture_flag',0),refs.get('manager_previous_alpha_test_flag',0))+name(refs['model_filename'])
    for r in refs['resources']:
        data+=struct.pack('<4I',r['id'],r['registry_object'],r['manager_entry'],r['surface_identity'])+name(r['filename'])+name(r['requested'])
    piece=refs['break_piece']
    return data+struct.pack('<8I',*(piece[k] for k in ('owner_epoch','parent_owner_epoch','index','piece_count','first','count','total','primary_base')))+(struct.pack('<I',refs['break_damage']['family']) if 'break_damage' in refs else b'')

def run(capture,output,binary):
    capture=capture.resolve();output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    received=output/'received';received.mkdir();entries=[];before={};total_bytes=0
    for revision in range(4,12):
        packet=capture/f'LIVE-SCENE-001-asset-{revision}.bin';ref=packet.with_suffix('.json')
        source=packet.read_bytes();original=json.loads(ref.read_text());raw=ref.read_bytes()
        before[str(packet)]=hashlib.sha256(source).hexdigest();before[str(ref)]=hashlib.sha256(raw).hexdigest()
        folder=output/('revision-'+str(revision));folder.mkdir()
        aux=folder/'native.fixture';aux.write_bytes(native_fixture(original,revision))
        channel=SceneChannel(create=True,asset_budget=DEFAULT_BUDGET);child=None
        try:
            env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
            with (folder/'process.log').open('wb') as log:
                child=subprocess.Popen([str(binary),channel.name,str(folder),str(packet),str(aux)],env=env,stdout=log,stderr=subprocess.STDOUT)
                # A slow consumer cannot release final payload storage prematurely.
                time.sleep(.05);deadline=time.monotonic()+8;transfer=None
                while transfer is None and time.monotonic()<deadline:
                    if child.poll() is not None:raise RuntimeError((folder/'process.log').read_text())
                    for slot in range(4):
                        item=channel.asset_transfer(slot)
                        if item is not None:transfer=(slot,item);break
                    if transfer is None:time.sleep(.001)
                assert transfer is not None,'No saved break transfer'
                slot,(generation,rev,owner,mesh,refs)=transfer
                assert child.poll() is None,'Sender released payload before final acknowledgement'
                assert rev==revision and owner==original['owner_epoch']
                assert mesh==source,'Streaming changed original indexed geometry bytes'
                actual=json.loads(refs);expected=dict(original,hooks_restored=False)
                assert actual==expected,'Original resource/piece associations changed'
                data=decode_runtime_mesh(mesh,refs,allow_break=True)
                assert data['source_kind']=='break_piece' and all(data['piece'][k]==v for k,v in original['break_piece'].items() if k!='schema')
                assert data['piece']['child']==data['header'][8]
                assert data['header'][4]==owner
                # Repeat the unacknowledged read: stable output and identity.
                assert channel.asset_transfer(slot)==(generation,rev,owner,mesh,refs)
                channel.acknowledge(slot,generation);child.wait(timeout=5)
                assert child.returncode==0,(folder/'process.log').read_text()
            worker=json.loads((folder/'LIVE-SCENE-001-worker.json').read_text())
            assert worker['stopped'] and not worker['io_failed']
            (received/packet.name).write_bytes(mesh);(received/ref.name).write_bytes(refs)
            total_bytes+=len(mesh)+len(refs)
            entries.append(dict(revision=rev,owner_epoch=owner,parent=data['piece']['parent_owner_epoch'],piece=data['piece']['index'],
                packet_sha256=hashlib.sha256(mesh).hexdigest(),bytes=len(mesh)+len(refs),stream_chunks=(len(mesh)+len(refs)+2097151)//2097152,
                exact_packet=True,exact_resources_and_piece=True,final_ack_held=True,normal_exit=True))
            print('PASS native saved stream',rev,'parent',data['piece']['parent_owner_epoch'],'piece',data['piece']['index'],flush=True)
        finally:
            if child and child.poll() is None:child.kill();child.wait(timeout=3)
            channel.close()
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==sha for p,sha in before.items())
    assert {e['parent'] for e in entries}=={1,2}
    for parent in (1,2):assert {e['piece'] for e in entries if e['parent']==parent}==set(range(4))
    report=dict(result='NATIVE_SAVED_BREAK_STREAM_PASS',entries=entries,received=str(received),total_bytes=total_bytes,
        original_hashes=before,originals_unchanged=True,scope='Real native sender/mapping/receiver; saved pieces fit one stream chunk each, synthetic capture/lifetime excluded')
    (output/'qualified.json').write_text(json.dumps(report,indent=2),encoding='utf-8');return report

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--capture',type=Path,default=ROOT/'artifacts/remix-runtime/runs/20261108-054758-017705-in-game/gate')
    p.add_argument('--binary',type=Path,default=ROOT/'artifacts/break-live/bin/m1_break_stream_saved_tests.exe')
    run(**vars(p.parse_args()))

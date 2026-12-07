"""Actual shared-slot rejection/reuse and saved FBCH base preparation; no SFC."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import time
from types import SimpleNamespace as NS

ROOT=Path(__file__).resolve().parents[2]
for part in ('src/rendering/ue','src/runtime','src/session','src/assets','src/transport'):
    sys.path.insert(0,str(ROOT/part))
from source_reader import SourceReader,AssetUnavailable
from scene_receiver import Receiver
from scene_definition import DefinitionPublisher
from runtime_files import TEST
import multi_scene as wire


def clone(packet,references,owner):
    packet=bytearray(packet);struct.pack_into('<I',packet,16,owner)
    checksum=2166136261
    for i,byte in enumerate(packet):checksum=((checksum^(0 if 12<=i<16 else byte))*16777619)&0xffffffff
    struct.pack_into('<I',packet,12,checksum)
    refs=json.loads(references);refs.update(owner_epoch=owner,packet_fnv1a=checksum)
    return bytes(packet),refs


def qualify(run,output,camera_scene):
    run=run.resolve();output=output.resolve();run.relative_to(ROOT/'artifacts');output.relative_to(ROOT/'artifacts')
    output.mkdir(parents=True,exist_ok=False)
    packet=(run/'gate/LIVE-SCENE-001-asset-5.bin').read_bytes()
    refs=(run/'gate/LIVE-SCENE-001-asset-5.json').read_bytes()
    original_owner=struct.unpack_from('<I',packet,16)[0]
    rx=Receiver(retain_assets=False);r=None
    try:
        wire.initialize(rx.channel);rx.channel.write(wire.OFFSET+12,struct.pack('<I',os.getpid()))
        rx.channel.write(12,struct.pack('<I',1))
        r=SourceReader(rx,TEST,os.getpid());r.enable_background()
        bad,badrefs=clone(packet,refs,original_owner+1)
        missing=badrefs['groups'][0]['primary']
        badrefs['resources']=[item for item in badrefs['resources'] if item['id']!=missing]
        def send(slot,generation,revision,mesh,associations):
            associations=json.dumps(associations).encode()
            rx.channel.write(65536+slot*2*1024*1024,mesh+associations)
            old=struct.unpack('<I',rx.channel.read(260+slot*64,4))[0]
            rx.channel.write(256+slot*64,struct.pack('<6I',generation,old,len(mesh),len(associations),
                struct.unpack_from('<I',mesh,16)[0],revision))
        send(0,1,1,bad,badrefs);send(1,1,2,packet,json.loads(refs))
        end=time.monotonic()+10
        while (1 not in r.unavailable_assets or 2 not in r.revisions) and time.monotonic()<end:
            r.admit();time.sleep(.001)
        if 1 not in r.unavailable_assets or 1 in r.revisions or 2 not in r.revisions:
            raise ValueError('Bad transfer blocked good admission or gained a binding')
        if any(struct.unpack('<2I',rx.channel.read(256+s*64,8))!=(1,1) for s in (0,1)):
            raise ValueError('Consumed transfer acknowledgement missing')
        later,laterrefs=clone(packet,refs,original_owner+2)
        send(0,2,3,later,laterrefs)
        end=time.monotonic()+10
        while 3 not in r.revisions and time.monotonic()<end:r.admit();time.sleep(.001)
        if 3 not in r.revisions or r.revisions[2][0]!=r.revisions[3][0] or len(r.assets)!=1:
            raise ValueError('Rejected slot reuse or shared geometry failed')
        if struct.unpack('<2I',rx.channel.read(256,8))!=(2,2):raise ValueError('Reused slot not acknowledged')
        transport=dict(actual_shared_slots=True,unavailable=dict(r.unavailable_assets),
            admitted_revisions=sorted(r.revisions),retained_assets=len(r.assets),slot_reuse_ack=[2,2])
    finally:
        if r:r.close()
        rx.close()
    # Use the raw FBCH packet and original textures. Camera/pose is explicitly
    # borrowed for a synthetic replay fixture, never claimed as a live FBCH pose.
    source=run/'gate/LIVE-SCENE-001-asset-16.bin'
    raw=source.read_bytes();references=source.with_suffix('.json').read_bytes()
    owner=struct.unpack_from('<I',raw,16)[0]
    session=json.loads((run/'manifest.json').read_text())['source_session']
    pid=json.loads((run/'result.json').read_text())['target_pid']
    r=SourceReader(NS(retain_assets=False,name=session,break_models=False),TEST,pid)
    begin=time.perf_counter();_,mesh,asset=r._prepare_transfer(owner,raw,references)
    if isinstance(asset,AssetUnavailable):raise asset
    r._admit_prepared(16,mesh,asset)
    pose=json.loads(camera_scene.read_text(encoding='utf-8-sig'))['frames'][0]
    instance=dict(session=session,owner_epoch=owner,revision=16,asset=asset.content,model=pose['model'])
    snapshot=dict(session=session,source_pid=pid,frame=1,sequence=1,instances=[instance],
                  camera=(pose['view'],pose['projection'],pose['viewport']))
    path=DefinitionPublisher(output/'fbch-input').publish(r,snapshot,instance)
    definition=json.loads(path.read_text())
    definition.update(source_packet=str(source.relative_to(ROOT)),
        source_scope='Saved FBCH geometry/images; explicit borrowed pose/camera for standalone synthetic qualification')
    scene=path.parent/'scene.json';scene.write_text(json.dumps(definition))
    evidence=definition.get('secondary_evidence',[])
    inactive=[item for item in evidence if item['status']=='inactive']
    if len(inactive)!=4 or any(item['status']!='inactive' for item in evidence):
        raise ValueError('FBCH inactive secondary fields were misinterpreted')
    if tuple(tuple(p) for p in definition['positions'])!=asset.positions:raise ValueError('Source positions changed')
    for image in definition['images'].values():
        if hashlib.sha256((scene.parent/image['file']).read_bytes()).hexdigest()!=image['sha256']:
            raise ValueError('FBCH primary image publication changed')
    report=dict(result='ASSET_ISOLATION_AND_FBCH_BASE_QUALIFIED',scope='Actual local IPC plus offline preparation; no SFC/GPU',
        transport=transport,fbch_scene=str(scene.relative_to(ROOT)),fbch_primary_images=len(definition['images']),
        fbch_vertices=len(asset.positions),fbch_corners=len(asset.corners),
        secondary_evidence=definition['secondary_evidence'],fbch_preparation_publication_ms=(time.perf_counter()-begin)*1000)
    (output/'qualified.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path);parser.add_argument('output',type=Path)
    parser.add_argument('--camera-scene',type=Path,default=ROOT/'artifacts/ue-foundation/source-reader/fca-input/scene.json')
    args=parser.parse_args();qualify(args.run,args.output,args.camera_scene)

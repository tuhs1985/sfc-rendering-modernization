"""Development-only SourceService -> Shipping registry Surface check. Never starts SFC.

The prepared index supplies packet paths and a synthetic close camera only.
Geometry, images, definitions and maps go through the production IPC reader.
Readbacks and deliberate stalls are diagnostic, not live timing measurements.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import threading
import time

import numpy as np
from PIL import Image
from qualify_registry import ROOT, publish_state, runtime_exe, source_row

for part in ('src/rendering/ue','src/rendering','src/assets','src/transport','src/runtime'):
    sys.path.insert(0,str(ROOT/part))
from appearance_profile import load, save_atomic
from asset_budget import DEFAULT_BUDGET
from asset_stream import descriptor, SLOT_BYTES
import multi_scene as wire
from owner_rebind import fnv
from scene_receiver import Receiver
from source_service import SourceService


PREPARED=ROOT/'artifacts/ue-foundation/Shipping/surface-20261211/density-prepared/prepared.json'
HULL=(1,)
PIECES=(5,6,7,8)


def fixture(prepared):
    records={r['revision']:r for r in json.loads(prepared.read_bytes())['records']}
    data={}
    for revision in HULL+PIECES:
        record=records[revision]
        scene=json.loads(Path(record['path']).read_bytes())
        path=ROOT/scene['source_packet']
        mesh=path.read_bytes()
        refs=path.with_suffix('.json').read_bytes()
        header=struct.unpack_from('<64I',mesh)
        if (header[4]!=record['owner'] or header[29]!=1 or
                hashlib.sha256(mesh).hexdigest()!=scene['source_packet_sha256']):
            raise ValueError(f'Unexpected saved packet or missing damage bounds for {revision}')
        pose=copy.deepcopy(scene['frames'][0])
        if revision in PIECES:
            rest=record['rest']
            if not rest['qualified'] or rest['root_owner_epoch']!=1:
                raise ValueError('Expected an aligned piece of owner 1')
            correction=np.eye(4)
            correction[:3,:3]*=rest['scale']
            correction[:3,3]=rest['offset']
            pose['model']=(np.asarray(pose['model'])@correction).tolist()
        binding=dict(owner_epoch=header[4],asset=dict(revision=revision),
                     source_binding=dict(model=header[10],source=header[12]))
        data[revision]=(binding,pose,mesh,refs)
    return data


def frame_packet(channel,rows,frame,sequence):
    packet=bytearray(wire.FRAME_BYTES)
    struct.pack_into('<QQ4I',packet,0,sequence,time.perf_counter_ns(),frame,rows[0][1],rows[0][7],len(rows))
    for i,row in enumerate(rows):
        struct.pack_into('<96I',packet,32+384*i,*row)
        # One synthetic heavy intact state. Pieces must obtain their fixed
        # heavy selection from their recovered native metadata alone.
        if row[7] in HULL:
            struct.pack_into('<5I',packet,32+384*wire.OWNERS+20*i,row[1],row[7],0x3f800000,0,1)
    struct.pack_into('<Q',packet,len(packet)-8,fnv(packet[:-8]))
    base=wire.OFFSET+64+(frame%wire.FRAMES)*wire.FRAME_SLOT
    generation=2*frame
    channel.write(base,struct.pack('<II',generation-1,0))
    channel.write(base+8,bytes(packet))
    channel.write(base,struct.pack('<I',generation))
    channel.write(wire.OFFSET+36,struct.pack('<I',frame))


def damage_events(output):
    path=output/'applied-damage.jsonl'
    try:lines=path.read_text(encoding='utf-8-sig').splitlines(keepends=True)
    except (PermissionError,FileNotFoundError):return {}
    events={}
    for line in lines:
        if line.endswith('\n'):
            event=json.loads(line)
            events[event['revision']]=event
    return events


def readback(output,stage,pose):
    path=output/f'registry-{stage}'
    _,_,width,height=map(int,pose['viewport'])
    rgb=np.fromfile(path.with_suffix('.bgra'),np.uint8).reshape(height,width,4)[:,:,2::-1].copy()
    Image.fromarray(rgb).save(path.with_suffix('.png'))
    visible=int(np.count_nonzero(np.max(abs(rgb.astype(np.int16)-rgb[0,0]),axis=2)>8))
    if visible<100:raise ValueError(f'No visible model at stage {stage}')
    return rgb,visible


class Producer:
    def __init__(self,service,data):
        self.service=service
        self.channel=service.receiver.channel
        self.data=data
        self.frame=0
        self.sequence=0
        self.streams={}
        self.revisions=()
        self.started=time.perf_counter()
        self.events=[]
        self.guards={}

    def record(self,event,**fields):
        entry=dict(event=event,ms=round(1000*(time.perf_counter()-self.started),3),
                   frame=self.frame,sequence=self.sequence,**fields)
        self.events.append(entry)
        with (self.service.folder/'timeline.jsonl').open('a',encoding='utf-8') as stream:
            stream.write(json.dumps(entry)+'\n')

    def switch(self,revisions):
        if self.revisions:
            binding,pose,*_=self.data[1]
            retired=source_row(binding,pose,self.frame+1,self.sequence+1,0)
            retired[4]=2
            publish_state(self.channel,retired,0)
        self.revisions=revisions
        self.channel.write(128,struct.pack('<I',1 if revisions==HULL else 5))
        for slot,revision in enumerate(revisions):
            binding,_,mesh,refs=self.data[revision]
            self.streams[slot]=(revision,binding['owner_epoch'],mesh+refs,len(mesh),0)
        self.record('offer',revisions=revisions)

    def tick(self,stage):
        for slot,(revision,owner,packet,n,offset) in list(self.streams.items()):
            base=256+slot*64
            generation,ack=struct.unpack('<II',self.channel.read(base,8))
            if ack!=generation:continue
            if offset==len(packet):
                del self.streams[slot]
                continue
            chunk=packet[offset:offset+SLOT_BYTES]
            self.channel.write(65536+slot*SLOT_BYTES,chunk)
            self.channel.write(base,descriptor(generation+1,ack,len(chunk),n,owner,revision,len(packet)-n,offset))
            self.streams[slot]=(revision,owner,packet,n,offset+len(chunk))
        self.frame+=1
        self.sequence=stage*1000000+self.frame
        rows=[]
        for revision in self.revisions:
            binding,pose,*_=self.data[revision]
            index=0 if revision==1 else revision-4
            row=source_row(binding,pose,self.frame,self.sequence,index)
            publish_state(self.channel,row,index)
            rows.append(row)
        frame_packet(self.channel,rows,self.frame,self.sequence)
        self.service.poll()
        if self.service.reader.unavailable_assets or self.service.surfaces.failures:
            raise ValueError((self.service.reader.unavailable_assets,self.service.surfaces.failures))
        for revision in self.revisions:
            base=wire.OFFSET+wire.ASSET_BASE+(revision-1)*wire.ASSET_SLOT
            guard=struct.unpack('<I',self.channel.read(base,4))[0]
            if guard and self.guards.get(revision)!=guard:
                self.guards[revision]=guard
                self.record('catalogue',revision=revision,generation=guard)
        time.sleep(.012)


def qualified(events,producer,mapped):
    for revision in producer.revisions:
        binding=producer.data[revision][0]
        row=events.get(revision)
        if not row or row['applied_tier']!=2 or row['surface_bound']!=mapped:return False
        if revision==1 and row['scalar_bits']!=0x3f800000:raise ValueError('Synthetic source damage mismatch')
        if (row['owner']!=binding['owner_epoch'] or row['applied_family']!=0 or not row['qualified']
                or row['native_fixed_heavy']!=(revision in PIECES)):
            raise ValueError(f'Wrong applied damage or identity: {row}')
        if producer.guards.get(revision)!=(4 if mapped else 2):return False
        if mapped:
            content=producer.service.reader.revisions[revision][0]
            path=producer.service.publisher.folder/f"{content}-{row['owner']}-{revision}.surface.json"
            patch=json.loads(path.read_bytes())
            if (patch['ue_damage_projection']['root_owner_epoch']!=1 or
                    row['surface_layout_key']!=patch['ue_surface_damage']['geometry_key']):
                raise ValueError('Wrong Surface layout for owner')
    return True


def run_case(exe,profile,game,output,data,delayed):
    output.mkdir()
    cfg=load(profile)
    cfg['values'].update(shading='Lit',damage_projection_mode='Surface stamps',damage_transition_seconds=0)
    launch=output/'fixture-profile.json'
    save_atomic(launch,cfg)
    env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
    env.update(SFC_UE_APPEARANCE_PROFILE=str(launch),SFC_DAMAGE_TEXTURES='1')
    phases=[]
    for revisions in (HULL,PIECES):
        for mapped in ((False,True) if delayed else (True,)):
            phases.append((revisions,mapped))
    steps=[dict(sequence=1000000*i,owners=len(revs),eligible=len(revs),asset_rejected=0,
                geometry_builds=1 if revs==HULL else 5,material_builds=1 if revs==HULL else 5)
           for i,(revs,_) in enumerate(phases,1)]
    check=output/'check.json'
    check.write_text(json.dumps(dict(schema='sfc.ue.registry-check.v1',steps=steps)))
    receiver=Receiver(retain_assets=False,break_models=True,asset_budget=DEFAULT_BUDGET)
    service=process=None
    entered={revs:threading.Event() for revs in (HULL,PIECES)}
    gates={revs:threading.Event() for revs in (HULL,PIECES)}
    try:
        channel=receiver.channel
        wire.initialize(channel)
        channel.write(12,struct.pack('<I',1))
        channel.write(wire.OFFSET+12,struct.pack('<I',os.getpid()))
        service=SourceService(receiver,game,os.getpid(),output,exe,environment=env)
        producer=Producer(service,data)
        fit=service.publisher.surface.prepare

        def controlled(inputs,revision,frame):
            group=HULL if revision in HULL else PIECES
            entered[group].set()
            if delayed and not gates[group].wait(180):raise TimeoutError('Fixture release')
            return fit(inputs,revision,frame)

        service.publisher.surface.prepare=controlled
        producer.switch(HULL)
        if not delayed:
            # Force the first UE catalogue scan to see generation 4 directly.
            deadline=time.monotonic()+90
            while producer.guards.get(1)!=4:
                if time.monotonic()>deadline:raise TimeoutError('Immediate fit')
                producer.tick(0)
        with (output/'process.log').open('wb') as log:
            args=service.arguments()+['-SFCDiagnostics','-SFCDamageTelemetry',
                                      f'-SFCOutput={output}',f'-SFCRegistryCheck={check}']
            process=subprocess.Popen(args,env=env,stdout=log,stderr=subprocess.STDOUT)
        producer.record('ue-start',pid=process.pid)
        evidence=[]
        for stage,(revisions,mapped) in enumerate(phases,1):
            if revisions!=producer.revisions:producer.switch(revisions)
            if delayed and mapped:
                producer.record('release-fit',revisions=revisions)
                gates[revisions].set()
            receipt_path=output/f'registry-{stage}.json'
            deadline=time.monotonic()+120
            ready_at=None
            while not receipt_path.exists():
                admission_error=output/'registry-admission-error.txt'
                if admission_error.exists():
                    raise RuntimeError(admission_error.read_text(encoding='utf-8-sig'))
                if process.poll() is not None:
                    if receipt_path.exists():break
                    raise RuntimeError(f'UE exited during stage {stage}: {process.returncode}')
                if time.monotonic()>deadline:
                    raise TimeoutError(f'Stage {stage}, guards={producer.guards}, events={damage_events(output)}, '
                                       f'unqualified={service.surfaces.unqualified}')
                # Hold below the next receipt threshold while poses continue.
                producer.tick(stage if ready_at and time.monotonic()-ready_at>.4 else stage-1)
                if ready_at is None:
                    events=damage_events(output)
                    if entered[revisions].is_set() and qualified(events,producer,mapped):
                        ready_at=time.monotonic()
                        producer.record('ue-mapped' if mapped else 'ue-base',
                                        applied=[events[r] for r in revisions])
            receipt=json.loads(receipt_path.read_text(encoding='utf-8-sig'))
            if (receipt['sequence']//1000000!=stage or receipt['frame']!=receipt['sequence']%1000000
                    or receipt['actual_meshes']!=len(revisions) or receipt['asset_rejected']
                    or receipt['retired']!=int(revisions==PIECES)
                    or any(receipt[k]!=steps[stage-1][k] for k in ('owners','eligible','geometry_builds','material_builds'))):
                raise ValueError(f'Unexpected registry identity or builds: {receipt}')
            events=damage_events(output)
            if not qualified(events,producer,mapped):raise ValueError('Binding changed before capture')
            if not mapped and gates[revisions].is_set():raise ValueError('Premature Surface release')
            rgb,visible=readback(output,stage,data[1][1])
            receipt.update(mapped=mapped,visible_pixels=visible,applied=[events[r] for r in revisions])
            producer.record('readback',stage=stage,visible_pixels=visible)
            if delayed and mapped:
                before=evidence[-1]
                for key in ('geometry_builds','material_builds','image_builds','actual_meshes','admissions'):
                    if before[key]!=receipt[key]:raise ValueError(f'Surface update changed {key}')
                delta=np.max(abs(rgb.astype(np.int16)-base_rgb),axis=2)
                changed=int(np.count_nonzero(delta>=8))
                receipt.update(changed_pixels_over_seven=changed,max_rgb_delta=int(delta.max()))
                if changed<20:raise ValueError(f'No substantial Surface image change at stage {stage}: {changed}')
            else:base_rgb=rgb.astype(np.int16)
            evidence.append(receipt)
        if process.wait(timeout=30)!=0:raise RuntimeError('Abnormal registry shutdown')
        if service.surfaces.notified!=5:raise ValueError('Expected one notification per binding')
        service.process=process  # Include the observed exit code in the service receipt.
        producer.record('normal-exit',code=process.returncode)
        report=dict(scope='Saved FCA, synthetic rest assembly and heavy damage, RegistryCheck readbacks only',
                    delayed=delayed,normal_exit=True,source=service.summary(),stages=evidence,
                    events=producer.events,session=receiver.name)
        (output/'qualified.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print('PASS',output,flush=True)
    finally:
        for gate in gates.values():gate.set()
        try:
            if service is not None:service.stop()
        finally:
            try:
                if process is not None and process.poll() is None:
                    try:process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.terminate()
                        process.wait(timeout=10)
            finally:receiver.close()


def run(exe,profile,game,output,mode,prepared):
    exe=runtime_exe(exe)
    if not exe.is_file():raise FileNotFoundError(exe)
    output=output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    original=profile.read_bytes()
    data=fixture(prepared)
    try:
        for case in (('delayed','immediate') if mode=='both' else (mode,)):
            run_case(exe,profile.resolve(),game.resolve(),output/case,data,case=='delayed')
    finally:
        if profile.read_bytes()!=original:raise ValueError('Original profile changed')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','profile','game','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--prepared',type=Path,default=PREPARED)
    parser.add_argument('--mode',choices=('delayed','immediate','both'),default='both')
    run(**vars(parser.parse_args()))

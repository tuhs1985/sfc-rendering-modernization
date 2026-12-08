"""Actual x86 source producer -> Python chunk assembly; no game or GPU."""
import argparse
import json
import hashlib
import subprocess
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
for part in ('src/assets','src/transport'):
    sys.path.insert(0,str(ROOT/part))
from asset_budget import DEFAULT_BUDGET
from scene_receiver import Receiver


def run(output):
    output=output.resolve();output.relative_to(ROOT/'artifacts')
    output.mkdir(parents=True,exist_ok=False)
    receiver=Receiver(asset_budget=DEFAULT_BUDGET,retain_assets=False)
    process=None;admitted=[];start=time.perf_counter()
    try:
        process=subprocess.Popen([str(ROOT/'artifacts/ue-foundation/gpu-exchange/budget_stream32.exe'),
            receiver.name,str(output)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        deadline=time.monotonic()+15
        while time.monotonic()<deadline:
            admitted.extend(receiver.drain(collect=True))
            if process.poll() is not None:break
            time.sleep(.001)
        if process.poll() is None:raise ValueError('Native asset fixture did not finish')
        log=process.communicate(timeout=2)[0]
        if process.returncode or len(admitted)!=2:raise ValueError(f'Chunk producer failed: {process.returncode}: {log}')
        large=next(mesh for _,mesh in admitted if mesh['header'][4]==1)
        small=next(mesh for _,mesh in admitted if mesh['header'][4]==2)
        if large['header'][17]!=24000 or large['header'][2]<=2*1024*1024 or small['header'][17]!=2:
            raise ValueError('Actual source counts/packet bytes changed')
        if receiver.channel.assembler.pending_bytes:raise ValueError('Assembly retained bytes after final consumption')
        for revision,_ in admitted:
            source=output/f'LIVE-SCENE-001-asset-{revision}.bin'
            digest=hashlib.sha256(source.read_bytes()+source.with_suffix('.json').read_bytes()).hexdigest()
            if receiver.revisions[revision]!=digest:raise ValueError('Transport changed captured mesh/reference bytes')
        result=dict(result='NATIVE_ASSET_STREAM_QUALIFIED',actual_x86_producer=True,
            legacy_mapping_version=4,asset_stream_version=1,slot_bytes=2*1024*1024,
            large_mesh_bytes=large['header'][2],large_triangles=large['header'][17],
            admitted_owners=[mesh['header'][4] for _,mesh in admitted],
            elapsed_seconds=time.perf_counter()-start,scope='Actual local IPC/capture; no SFC or GPU',log=log)
        (output/'qualified.json').write_text(json.dumps(result,indent=2))
        print(json.dumps(result,indent=2))
    finally:
        if process and process.poll() is None:
            process.terminate();process.wait(timeout=5)
        receiver.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output',type=Path)
    run(parser.parse_args().output)

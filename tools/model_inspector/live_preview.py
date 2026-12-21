"""One owner, one UE process and one update in flight. GPU preview exchanges metadata, CPU fallback and test paths read pixels."""
import json
import mmap
import ctypes
import os
from pathlib import Path
import queue
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time

from ue_preview import ROOT, ENGINE, PROJECT, appearance, scene_camera, definition, profile


def serve(folder, check):
    inbox = queue.SimpleQueue()
    closed = threading.Event()

    def read():
        try:
            for line in sys.stdin:
                inbox.put(json.loads(line))
        finally:
            closed.set()

    threading.Thread(target=read, daemon=True).start()
    transport = os.environ.get("SFC_INSPECT_TRANSPORT","gpu")
    gpu = not check and transport != "cpu"
    # Only replace a camera when the full scene has already been acknowledged.
    # Header matches InspectorChannel.h. Never wait for UE on pointer motion.
    mailbox = None
    if gpu and transport != "file":
        mailbox = mmap.mmap(-1,4096,tagname=sys.argv[1])
        address = ctypes.c_byte.from_buffer(mailbox)
        publish = ctypes.CDLL(sys.argv[2]).PublishPose
        publish.argtypes = [ctypes.c_void_p,ctypes.c_char_p]
    child = None
    previous = None
    previous_stage = None
    generation = seq = 0
    try:
        while not closed.is_set():
            if child and child.poll() is not None:
                raise RuntimeError('UE window closed.')
            try:
                request = inbox.get(timeout=.15)
            except queue.Empty:
                continue
            seq += 1
            key = {k:v for k,v in request.items() if k not in ('position','direction','up','inspection_revision')}
            # A revision still sends a fresh pose/sequence. Dormant clay preferences
            # must not invalidate resident textures on a textured or diagnostic hull.
            inspection=key.get('inspection',{})
            mode=inspection.get('mode','textured')
            if mode not in ('clay','clay_wireframe'):
                key['inspection']=dict(mode=mode)
                if mode=='normals':
                    key['inspection']['shading']=inspection['shading']
            stage = 0
            if request.get('atlas'):
                key['atlas'] = dict(request['atlas'])
                stage = key['atlas'].pop('stage')
                if type(stage) is not int or not 0 <= stage <= 3:
                    print(json.dumps({'error':'Invalid damage stage'}),flush=True)
                    continue
            try:
                view = scene_camera(request)['view']
                if key != previous:
                    current = folder / str(generation+1)
                    current.mkdir()
                    try:
                        settings = profile(request.get('profile'))
                        scene = definition(current,request,settings)
                        (current/'scene.json').write_text(json.dumps(scene,allow_nan=False),encoding='utf8')
                        appearance.save_atomic(current/'profile.json',settings)
                    except Exception:
                        shutil.rmtree(current)
                        raise
                    generation += 1
            except Exception as exc:
                print(json.dumps({'error':str(exc)[:300]}),flush=True)
                continue
            if child is None:
                args = [ENGINE/'Binaries/Win64/UnrealEditor.exe',PROJECT,'-game','-nop4','-nosplash','-d3d12',
                        '-NoAssetRegistryCache','-RenderOffscreen','-windowed','-ResX=960',f"-ResY={round(960*request['height']/request['width'])}",
                        '-nosound','-nolog','-unattended','-NoCrashDialog','-InspectorLive',f'-InspectorParent={os.getpid()}',
                        f'-SFCScene={current}/scene.json',f'-SFCOutput={folder}',
                        f'-SFCAppearance={current}/profile.json',f'-UserDir={folder}/user',
                        '-ExecCmds=t.MaxFPS 60,t.IdleWhenNotForeground 0']
                if check:
                    args.append('-InspectorTest')
                else:
                    args.append('-InspectorPixels='+sys.argv[1])
                    if gpu:
                        args.append('-InspectorGPU')
                child = subprocess.Popen(args,cwd=folder,env={k:v for k,v in os.environ.items() if not k.upper().startswith('SFC_')},
                                         stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            payload = struct.pack('<II16d',seq,generation,*(x for row in view for x in row))
            if stage == previous_stage and key == previous and mailbox is not None and publish(ctypes.byref(address),payload):
                print(json.dumps(dict(pid=child.pid,generation=generation)),flush=True)
                continue
            packet = folder/'next.tmp'
            packet.write_bytes(payload + struct.pack("<I",stage))
            packet.replace(folder/'next.bin')
            ack = folder/f'ready-{seq}'
            end = time.monotonic()+90
            while not ack.exists():
                if closed.wait(.005):
                    return
                if (folder/'rejected.txt').exists():
                    raise RuntimeError((folder/'rejected.txt').read_text(encoding='utf-8-sig')[:300])
                if child.poll() is not None or time.monotonic()>end:
                    raise RuntimeError(f'UE stopped responding (exit {child.poll()}).')
            ack.unlink()
            if key != previous and generation>1:
                shutil.rmtree(folder/str(generation-1))
            previous = key
            previous_stage = stage
            result = dict(pid=child.pid,generation=generation)
            if check:
                import hashlib
                image = folder/'check.bmp'
                result['pixels'] = hashlib.sha256(image.read_bytes()).hexdigest()
                image.unlink()
            print(json.dumps(result),flush=True)
    finally:
        if child is not None and child.poll() is None:
            (folder/'stop').touch()
            try:
                child.wait(timeout=8)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
                raise RuntimeError("Unreal timed out on shutdown.")


if __name__ == '__main__':
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/'artifacts/inspector') as tmp:
            serve(Path(tmp),'--check' in sys.argv)
    except Exception as exc:
        sys.exit(str(exc))

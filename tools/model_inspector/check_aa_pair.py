"""Check Off identity and replay actual GPU inspector slots through the CPU PNG resolver."""
import argparse
import ctypes as C
import json
import mmap
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid


def run(dll, model, profile, measurement=None):
    ptr, word = C.c_void_p, C.c_uint
    api = C.CDLL(str(dll))
    api.CreateInspector.restype = ptr
    api.CheckPair.argtypes = [ptr, ptr, ptr, word, word, word, C.POINTER(word)]
    api.DestroyInspector.argtypes = [ptr]
    user = C.windll.user32
    user.CreateWindowExW.restype = ptr
    user.DestroyWindow.argtypes = [ptr]
    hwnd = user.CreateWindowExW(0, 'STATIC', '', 0, 0, 0, 8, 8, None, None, None, None)
    if not hwnd:
        raise C.WinError()
    name = '{'+str(uuid.uuid4()).upper()+'}'
    env = dict(os.environ, SFC_INSPECT_TRANSPORT='gpu')
    worker = Path(__file__).with_name('live_preview.py')
    with mmap.mmap(-1, 4096+1920*1080*4, tagname=name) as mem, \
         subprocess.Popen([sys.executable, '-B', worker, name, dll], env=env,
                          text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
        address = C.addressof(C.c_byte.from_buffer(mem))
        reader = api.CreateInspector()
        try:
            mismatches=[]
            cases = (
                    (100, False, 0), (100, True, 0), (125, True, 0), (150, True, 0),
                    (150, True, 1), (200, True, 0), (150, True, 2), (200, True, 2),
                    (200, True, 3), (200, False, 0))
            if measurement is not None:
                cases = [(measurement['scale'], measurement['aa'], 0)]
            for seq, (size, aa, shift) in enumerate(cases, 1):
                request = dict(width=960*size//100, height=540*size//100, model=str(model),
                               profile=str(profile), position=[14+(shift==1), 11, -18],
                               direction=[-14-(shift==1), -11, 18], quality_scale=f'{size}%',
                               quality_interior_aa={2:'Adaptive',3:'Bends only'}.get(shift,'Off'), quality_aa='Triangle coverage' if aa else 'Off')
                if measurement is not None:
                    request.update(quality_scale=f'{size}%', quality_sampling=measurement['sampling'])
                child.stdin.write(json.dumps(request)+'\n')
                child.stdin.flush()
                res = json.loads(child.stdout.readline())
                if res.get('error'):
                    raise ValueError(res)
                until = time.monotonic()+12
                stats = (word*8)()
                while True:
                    hr = api.CheckPair(reader, address, hwnd, res['pid'], res['generation'], seq, stats)
                    if hr == 0:
                        break
                    if hr < 0 or time.monotonic() > until:
                        raise RuntimeError(f'Inspector pair {seq} failed ({hr:#x})')
                    time.sleep(.005)
                w, h, active, changed, visible, divergent, worst, total = stats
                print(json.dumps(dict(scale=size, width=w, height=h, active=active, changed=changed,
                                      visible=visible, over_one=divergent, worst=worst, error_sum=total)), flush=True)
                if (w, h, active) != (request['width'], request['height'], int(aa) | {2:4,3:8}.get(shift,0) | (16 if size==200 and shift==2 else 0)):
                    raise AssertionError('Wrong inspector generation or AA mode')
                if not aa and changed:
                    raise AssertionError('Off must preserve all BGRA bytes')
                if aa and (visible < 100 or divergent > w*h*.0001 or total > w*h*.01):
                    mismatches.append((size,visible,divergent,total))
                if measurement is not None:
                    api.TimePair.argtypes = [ptr, ptr, word, word, C.POINTER(C.c_double), word]
                    costs = (C.c_double*48)()
                    hr = api.TimePair(reader, address, res['generation'], seq, costs, len(costs))
                    if hr != 0:
                        raise RuntimeError(f'Inspector timestamp error {hr:#x}')
                    measurement.update(producer=res['pid'], transfer_ms=list(costs),
                                       width=w, height=h, changed=changed, over_one=divergent)
            if mismatches:
                raise AssertionError(f'Coverage missing or PNG and preview mismatch: {mismatches}')
        finally:
            api.DestroyInspector(reader)
            user.DestroyWindow(hwnd)
            child.stdin.close()
            child.wait(timeout=30)
        if child.returncode:
            raise RuntimeError(f'Inspector worker failed ({child.returncode})')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ('dll', 'model', 'profile'):
        parser.add_argument(option, type=Path)
    args = parser.parse_args()
    run(args.dll.resolve(), args.model.resolve(), args.profile.resolve())

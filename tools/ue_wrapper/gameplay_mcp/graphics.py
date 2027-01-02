"""Test-owned D3D11 source. One outstanding readback. No entry point accepts a user file."""
import ctypes as C
import hashlib
import json
from pathlib import Path
import time

from .catalog import ROOT
from .observer import STALE_MS

BIN = ROOT/'artifacts/ue-gameplay-mcp/bin'
DLL = BIN/'gpu.dll'
ENTRY = Path(__file__).with_name('gpu_server.py')
CAP = 8
RAW_LIMIT = 32*1024*1024
PNG_LIMIT = 640*1024


def expected(reference, width, mode, frame):
    if mode==2:
        return reference
    code = b''.join(bytes([i,i,i,255]) for i in frame.to_bytes(4,'little'))
    return code+reference[len(code):]


def check(head, session, request, generation, prior, length, *, now):
    def inside(rect):
        x,y,w,h = rect
        return (0<=x<x+w<=width and 0<=y<y+h<=height
                and all(type(v) is int for v in rect))
    try:
        width,height = head['extent']
        return (type(width) is int and type(height) is int and 0<width<=1920 and 0<height<=1080
                and length==4*width*height and head['session']==session and head['request']==request
                and head['generation']==generation and head['mission']>0 and
                head['frame']==head['image']>prior and 0<=now-head['tick']<=STALE_MS*1_000_000
                and inside(head['content']) and inside(head['viewport']))
    except (TypeError,KeyError,ValueError):
        return False


class Demand:
    def __init__(self):
        self.active = self.last = self.count = self.used = 0
        self.next_ns = 0

    def ask(self, ticket, amount, now):
        if (self.active or ticket<=self.last or self.count>=CAP or
                not 0<amount<=RAW_LIMIT-self.used or now<self.next_ns):
            return False
        self.active = self.last = ticket
        self.next_ns = now+250_000_000
        self.count += 1
        self.used += amount
        return True

    def finish(self, ticket):
        if ticket!=self.active:
            raise ValueError('Stale request')
        self.active = 0


def checked_library():
    files = [ROOT/'tests/gameplay_mcp_gpu.cpp',ROOT/'tests/paired_marker.h',DLL]
    if (any(p.resolve(strict=True)!=p or not p.is_file() or p.stat().st_nlink!=1 for p in files)
            or [hashlib.sha256(p.read_bytes()).hexdigest() for p in files]!=json.loads(
                   (BIN/'gpu.json').read_bytes())):
        raise ValueError('Rebuild the private graphics fixture')
    lib = C.CDLL(str(DLL))
    U, P = C.c_uint,C.c_void_p
    lib.start_gpu.argtypes = []
    lib.start_gpu.restype = P
    lib.resize_gpu.argtypes = (P,U,U,U)
    lib.step_gpu.argtypes = (P,U,U)
    lib.poll_gpu.argtypes = lib.poll_native.argtypes = (P,P,U,C.POINTER(U))
    lib.stats_gpu.argtypes = (P,C.POINTER(C.c_uint64),U)
    lib.end_gpu.argtypes = (P,)
    lib.end_gpu.restype = None
    return lib


class Device:
    def __init__(self):
        self.lib = checked_library()
        self.handle = self.lib.start_gpu()
        self.buffer = None
        self.generation = 0
        if not self.handle:
            raise RuntimeError('A local D3D11 hardware device is required')

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.lib.end_gpu(self.handle)
        self.handle = None

    def configure(self, width, height, mode):
        if not self.lib.resize_gpu(self.handle,width,height,mode):
            raise ValueError('Unsupported fixture extent or format')
        self.generation += 1
        self.extent = (width,height)
        self.channels = 'BGRA' if mode==1 else 'RGBA'
        self.size = width*height*4
        self.buffer = (C.c_ubyte*self.size)()

    def submit(self, frame, copy):
        if not 0<frame<=0xffffffff:
            raise ValueError('Invalid frame')
        result = self.lib.step_gpu(self.handle,frame,int(copy))
        if result<0:
            raise RuntimeError('Submission failed')
        return result

    def read(self, *, borrow_native=False):
        """Borrow only until the next poll. Latest.put copies these rows before returning."""
        frame = C.c_uint()
        poll = self.lib.poll_native if borrow_native else self.lib.poll_gpu
        status = poll(self.handle,self.buffer,self.size,C.byref(frame))
        if status<0:
            raise RuntimeError('GPU readback failed')
        return (frame.value,self.buffer if borrow_native else bytes(self.buffer)) if status else None

    def request(self, frame):
        # Standalone verification only. The producer uses a single nonblocking poll per step.
        if self.submit(frame,True)!=1:
            raise RuntimeError('Readback already in flight')
        end = time.perf_counter()+1
        while time.perf_counter()<end:
            pair = self.read()
            if pair:
                if pair[0]!=frame:
                    raise ValueError('Wrong frame')
                return pair[1]
            time.sleep(.001)
        raise TimeoutError('No graphics result')

    def stats(self):
        values = (C.c_uint64*6)()
        if not self.lib.stats_gpu(self.handle,values,6):
            raise RuntimeError('Device statistics unavailable')
        return dict(zip(('issued','ready','busy','cancelled','pending','resident_bytes'),values))


class Encoder:
    """Receiver side only. One image at a time, with no waiting list."""
    def __init__(self):
        from concurrent.futures import ThreadPoolExecutor
        self.pool = ThreadPoolExecutor(max_workers=1,thread_name_prefix='synthetic-frame')
        self.pending = None

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.pool.shutdown(wait=True,cancel_futures=True)

    @property
    def busy(self):
        return self.pending is not None

    def start(self, encode, *args):
        if self.busy:
            return False
        self.pending = self.pool.submit(encode,*args)
        return True

    def take(self, timeout=0):
        if not self.busy or (not timeout and not self.pending.done()):
            return None
        pending = self.pending
        value = pending.result(timeout=timeout)
        self.pending = None
        return value


def encode(raw, extent, channels='BGRA'):
    if channels not in ('RGBA','BGRA'):
        raise ValueError('Unsupported pixel order')
    # The GPU harness is separate from the stdlib-only recording server.
    import io
    from PIL import Image
    width,height = extent
    image = Image.frombytes('RGBA',(width,height),raw,'raw',channels)
    output = io.BytesIO()
    image.save(output,format='PNG',compress_level=2)
    data = output.getvalue()
    if len(data)>PNG_LIMIT:
        raise ValueError('Lossless image exceeds the development transport bound')
    return data

"""Protocol4 fresh scene transport/validation. No template import or native dereference."""
import ctypes
import hashlib
import io
import json
import math
from pathlib import Path
import struct
import time
from live_bridge import Channel, affine
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools/remix_runtime'))
from scene_capacity import OWNERS,ASSETS,STATE_OFFSET,VERSION

SIZE=16*1024*1024
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/assets'))
from mesh_decode import STRIDE,decode_mesh,_decode_mesh
DATA=65536
IMAGE_LIMIT=128*1024*1024
MEMORY_LIMIT=256*1024*1024


class SceneChannel(Channel):
    size=SIZE
    version=VERSION
    receiver_write=True  # explicit current-user-only acknowledgements

    def __init__(self,*args,asset_budget=None,**kwargs):
        self.fragment_event=None
        self.fragment_wakes=0
        self.fragment_timer=None
        self.assembler=None
        super().__init__(*args,**kwargs)
        if asset_budget is not None:
            if not kwargs.get('create',False):
                self.close();raise ValueError('Asset streaming must be negotiated by session creator')
            from asset_stream import Assembler,capability,OFFSET
            self.write(OFFSET,capability(asset_budget.mesh_bytes))
            self.assembler=Assembler(asset_budget.mesh_bytes)

    def _create_notifications(self,security):
        # Optional hint only. The mapping and slot guards remain authoritative.
        k=self.k
        k.CreateEventW.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_wchar_p]
        k.CreateEventW.restype=ctypes.c_void_p
        handle=ctypes.c_void_p
        k.CreateWaitableTimerExW.argtypes=[handle,ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_uint32]
        k.CreateWaitableTimerExW.restype=handle
        k.SetWaitableTimer.argtypes=[handle,ctypes.POINTER(ctypes.c_int64),ctypes.c_int32,handle,handle,ctypes.c_int]
        k.WaitForMultipleObjects.argtypes=[ctypes.c_uint32,ctypes.POINTER(handle),ctypes.c_int,ctypes.c_uint32]
        k.WaitForMultipleObjects.restype=ctypes.c_uint32
        ctypes.set_last_error(0)
        event=k.CreateEventW(security,False,False,self.name+'_BRK')
        if event and ctypes.get_last_error()==183:
            k.CloseHandle(event)
        else:
            self.fragment_event=event
            if event:
                # High resolution, auto reset. A normal 5 ms kernel timeout
                # can round up to an entire 15.6 ms system timer tick.
                self.fragment_timer=k.CreateWaitableTimerExW(None,None,2,0x100002)
                self.fragment_handles=(handle*2)(event,self.fragment_timer)

    def wait_fragment(self,interval):
        # Keep the sub-ms timer for worker completions. Bound idle waits by
        # the usual polling interval even with a legacy or absent sender.
        due=ctypes.c_int64(-50000)
        if interval==.005 and self.fragment_timer and self.k.SetWaitableTimer(
                self.fragment_timer,ctypes.byref(due),0,None,None,False):
            result=self.k.WaitForMultipleObjects(2,self.fragment_handles,False,5)
            if result==0:
                self.fragment_wakes+=1
                return True
            if result in (1,258):return False
        time.sleep(interval)
        return False

    def close(self):
        if self.fragment_timer:
            self.k.CloseHandle(self.fragment_timer)
            self.fragment_timer=None
        if self.fragment_event:
            self.k.CloseHandle(self.fragment_event)
            self.fragment_event=None
        if self.assembler is not None:self.assembler.close()
        super().close()

    def owner_indices(self):
        count=struct.unpack("<I",self.read(128,4))[0]
        if count>OWNERS:raise ValueError("Owner table high-water mark")
        return range(count)

    def sample_owner(self,index):
        if not 0<=index<OWNERS:raise ValueError('Owner index')
        offset=STATE_OFFSET+index*512
        guard=self.read(offset,4);value=struct.unpack('<I',guard)[0]
        if not value or value&1:return None
        row=struct.unpack('<96I',self.read(offset+4,384))
        return row if self.read(offset,4)==guard and row[45]==index else None

    def asset_transfer(self,index):
        if not 0<=index<4:raise ValueError('Transfer slot')
        offset=256+index*64
        if self.assembler is not None:
            descriptor=self.read(offset,64)
            generation,ack,size=struct.unpack_from('<3I',descriptor)
            if not generation or generation==ack:return None
            if not 1<=size<=STRIDE:raise ValueError('Asset chunk payload bounds')
            payload=self.read(DATA+index*STRIDE,size)
            if self.read(offset,64)!=descriptor:return None
            result=self.assembler.consume(index,descriptor,payload)
            if result is None:self.acknowledge(index,generation)
            return result
        desc=self.read(offset,24);generation,ack,nmesh,nrefs,owner,revision=struct.unpack('<6I',desc)
        if not generation or generation==ack:return None
        if generation<ack or not 256<=nmesh<STRIDE or not 1<=nrefs<=256*1024 or nmesh+nrefs>STRIDE or not 1<=revision<=ASSETS or not owner:
            raise ValueError('Transfer bounds/generation')
        payload=self.read(DATA+index*STRIDE,nmesh+nrefs)
        if self.read(offset,24)!=desc:return None
        return generation,revision,owner,payload[:nmesh],payload[nmesh:]

    def acknowledge(self,index,generation):
        if not 0<=index<4 or struct.unpack('<I',self.read(256+index*64,4))[0]!=generation:
            raise ValueError('Stale acknowledgement')
        # Aligned release store on Windows/x86, only after payload is consumed.
        ctypes.c_uint32.from_address(self.view+260+index*64).value=generation












def __getattr__(name):
    if name not in {'ImageStore','qualify_mesh','SceneConsumer'}:raise AttributeError(name)
    from scene_bundle import _development_review
    return getattr(_development_review(),name)

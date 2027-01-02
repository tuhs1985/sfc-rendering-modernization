"""Parent of the isolated paired_input.h test receiver. No handle, game or path selection."""
import ctypes as C
import hashlib
import json
import os
import struct
import subprocess
import sys
import time

from .catalog import ROOT
from .control import Observation
from .graphics import BIN
from .supervisor import Lifetime

EXE = BIN/'route.exe'
COMMAND = struct.Struct('<10I')
REPLY = struct.Struct('<29Q')
FIELDS = ('ok','pid','view','mission','frame','qpc','hz','battle','paused','selected',
          'zoom','orbit','focused','takeover','held','expired','stopped','downs','ups',
          'drags','wheels','leaks','x','y','width','private','errors','damage','final')
FAULTS = ('battle','long','ignore','freeze','focus','takeover','resize','mission','disconnect',
          'resume','second','expire')


def verify():
    paths = [ROOT/'tests/gameplay_mcp_route.cpp',ROOT/'tools/ue_wrapper/pairing/paired_input.h',
             ROOT/'tools/ue_wrapper/pairing/paired_frame.h',ROOT/'src/rendering/ue/ue_output_contract.h',EXE]
    pins = BIN/'route.json'
    if (any(p.resolve(strict=True)!=p or not p.is_file() or p.stat().st_nlink!=1
            for p in [pins,*paths]) or
            [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]!=json.loads(pins.read_bytes())):
        raise ValueError('Rebuild the isolated receiver before use')


def encode(steps):
    first = steps[0]
    if first[0]=='button' and len(steps)==1:
        return (1,*first[1:],0,0,0)
    if first[0]=='button' and len(steps)==2 and steps[1][0]=='move':
        return (2,*first[1:],*steps[1][1:],0)
    if first[0]=='key' and len(steps)==1:
        return ({'pause':3,'target':4}[first[1]],0,0,0,0,0)
    if first[0]=='wheel' and len(steps)==1:
        return (5,first[1],first[2],0,0,first[3]+3)
    raise ValueError('Unsupported intent')


class Synthetic:
    """A fresh process for one lease. Its watchdog never waits for a client."""
    def __init__(self,session='local',*,fault_checks=False):
        import msvcrt
        verify()
        self.session = session
        self.faults = fault_checks is True
        self.end = self.result = self.host = self.receiver = None
        self.closed = False
        self.proc = subprocess.Popen([str(EXE),'--fault-check' if self.faults else '--isolated'],
                cwd=BIN,creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,bufsize=0,stderr=subprocess.DEVNULL)
        try:
            self.handle = C.c_void_p(msvcrt.get_osfhandle(self.proc.stdout.fileno()))
            self.host = Lifetime(os.getpid(),type(EXE)(sys.executable).resolve())
            self.receiver = Lifetime(self.proc.pid,EXE)
            self.owner = self.host.identity,self.receiver.identity
            self._exchange(0,timeout=3)
        except BaseException:
            self.close()
            raise

    def _receive(self,timeout):
        end = time.perf_counter()+timeout
        size = C.c_uint32()
        while time.perf_counter()<end:
            if not C.windll.kernel32.PeekNamedPipe(self.handle,None,0,None,C.byref(size),None):
                raise BrokenPipeError('No test receiver')
            if size.value>=REPLY.size:
                d = dict(zip(FIELDS,REPLY.unpack(self.proc.stdout.read(REPLY.size))))
                if d['pid']!=self.proc.pid or not d['private'] or d['leaks'] or d['errors']:
                    raise ValueError('Unverified receiver')
                d.update(held=int(d['held']),private=True,actual_focus=False,point=[d.pop('x'),d.pop('y')])
                return d
            time.sleep(.001)
        raise TimeoutError('Receipt not returned in time')

    def _exchange(self,operation,*values,timeout=.12):
        if self.closed or not self.receiver.alive() or not self.host.alive():
            raise BrokenPipeError('No verified test receiver')
        message = COMMAND.pack(operation,*values,*([0]*(9-len(values))))
        try:
            if self.proc.stdin.write(message)!=len(message):
                raise BrokenPipeError('Trial packet interrupted')
            d = self._receive(timeout)
            if d['final']:
                self.end = d
                raise BrokenPipeError('Receiver lease expired')
            self.result = d
            return d
        except BaseException:
            # A delayed receipt must never satisfy a different request.
            self.close()
            raise

    def read(self):
        d = self._exchange(0)
        self.observed_ns = time.perf_counter_ns()
        if not d['ok'] or d['stopped']:
            return None
        return Observation(self.session,self.owner,d['mission'],d['view'],d['frame'],
                   d['qpc']*1_000_000_000//d['hz'],(640,400),(0,20,640,360),
                   (100,50,d['width'],d['width']*9//16),'battle' if d['battle'] else 'menu',
                   bool(d['paused']),bool(d['selected']),d['zoom'],d['orbit'],
                   bool(d['focused']),bool(d['takeover']),bool(d['held']),int(d['damage']))

    def dispatch(self,v,steps):
        if v.session!=self.session or v.owner!=self.owner:
            return False
        d = self._exchange(1,v.view,v.mission,v.frame,*encode(steps))
        return bool(d['ok'])

    def release(self):
        d = self._exchange(2)
        return bool(d['ok'] and not d['held'])

    def audit(self):
        return self._exchange(0)

    def probe(self,name):
        # Fault selection is private to the regression harness, never an MCP parameter.
        if not self.faults or name not in FAULTS:
            raise ValueError('No such trial')
        return self._exchange(10+FAULTS.index(name))

    def close(self):
        if self.closed:
            return self.end
        self.closed = True
        try:
            self.proc.stdin.close()
            # There may be one outstanding reply before the distinct terminal receipt.
            # Read it only to drain the pipe. Its operation remains unconfirmed.
            try:
                for _ in range(2):
                    if self.end:
                        break
                    d = self._receive(.5)
                    if d['final'] and d['ok']:
                        self.end = d
            except (OSError,ValueError,AttributeError,struct.error):
                self.end = None
        finally:
            self.proc.stdout.close()
            for identity in (self.receiver,self.host):
                if identity:
                    identity.close()
            try:
                self.proc.wait(timeout=1)
            except subprocess.TimeoutExpired:
                self.proc.terminate()
                self.proc.wait(timeout=1)
        return self.end

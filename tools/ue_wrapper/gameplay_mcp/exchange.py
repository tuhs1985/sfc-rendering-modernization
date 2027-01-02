"""Anonymous, inherited latest-value exchange. No endpoint can be discovered by PID."""
import ctypes
import multiprocessing as mp
import secrets


class Latest:
    """One producer, one observer. A dropped observation cannot slow the owner."""
    def __init__(self, capacity=32768, ctx=None):
        ctx = ctx or mp.get_context('spawn')
        if not 64<=capacity<=9*1024*1024:
            raise ValueError('Unexpected observation bound')
        self.storage = ctx.RawArray('B',capacity)
        self.lock = ctx.Lock()
        self.disconnected = ctx.RawValue('I',0)
        self.dropped = ctx.RawValue('Q',0)
        self.serial = ctx.RawValue('Q',0)
        self.header = ctx.RawValue('I',0)
        self.size = ctx.RawValue('I',0)

    def put(self, header, data=b''):
        total = len(header)+len(data)
        if self.disconnected.value:
            return False
        if not header or total>len(self.storage) or not self.lock.acquire(False):
            self.dropped.value += 1
            return False
        try:
            if self.disconnected.value:
                return False
            address = ctypes.addressof(self.storage)
            ctypes.memmove(address,header,len(header))
            if data:
                ctypes.memmove(address+len(header),data,len(data))
            self.header.value = len(header)
            self.size.value = total
            self.serial.value += 1
            return True
        finally:
            self.lock.release()

    def get(self, after=0):
        if self.disconnected.value or not self.lock.acquire(False):
            return None
        try:
            serial, head, total = self.serial.value,self.header.value,self.size.value
            if serial<=after or self.disconnected.value or not 0<head<=total<=len(self.storage):
                return None
            address = ctypes.addressof(self.storage)
            return serial,ctypes.string_at(address,head),ctypes.string_at(address+head,total-head)
        finally:
            self.lock.release()

    def detach(self):
        self.disconnected.value = 1


class Grant:
    """The supervisor creates at most one lease for one verified paired run."""
    def __init__(self, trial, preflight, enabled):
        if trial!='C' or preflight is not True or enabled is not True:
            raise ValueError('An explicit, preflighted C selection is required')
        self.token = secrets.token_hex(16)
        self.state = 'available'
        self.lifetimes = None

    def claim(self):
        if self.state!='available':
            raise ValueError('Already selected or retired')
        self.state = 'claimed'
        return self.token

    def bind(self, key, native, presenter):
        if (key!=self.token or self.state!='claimed' or native[0]==presenter[0] or
                any(len(t)!=2 or any(type(i) is not int or i<=0 for i in t) for t in (native,presenter))):
            raise ValueError('Session or process mismatch')
        self.lifetimes = (tuple(native),tuple(presenter))
        self.state = 'bound'

    def matches(self, key, native, presenter):
        return self.state=='bound' and key==self.token and self.lifetimes==(native,presenter)

    def retire(self):
        self.state = 'closed'
        self.lifetimes = None

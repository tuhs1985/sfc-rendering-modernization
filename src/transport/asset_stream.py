"""Negotiated v1 asset chunks; mapping/slot layout remains protocol4."""
import struct
from scene_capacity import ASSETS

OFFSET=160
MAGIC=0x31545341
SLOT_BYTES=2*1024*1024


def capability(budget):
    if type(budget) is not int or not SLOT_BYTES<=budget<=128*1024*1024:
        raise ValueError('Asset stream budget')
    return struct.pack('<8I',MAGIC,1,32,budget,SLOT_BYTES,1,0,0)


def descriptor(generation,ack,size,mesh,owner,revision,refs,offset):
    total=mesh+refs
    return struct.pack('<16I',generation,ack,size,mesh,owner,revision,refs,offset,total,revision,
                       int(offset+size==total),1,0,0,0,0)


class Assembler:
    def __init__(self,budget):
        capability(budget)
        self.budget=budget;self.pending={};self.pending_bytes=0;self.closed=False

    def consume(self,slot,raw,payload):
        if self.closed or not 0<=slot<4 or len(raw)!=64:
            raise ValueError('Closed/invalid asset stream')
        v=struct.unpack('<16I',raw)
        gen,ack,n,mesh,owner,rev,refs,offset,total,transfer,final,version,*reserved=v
        if (not gen or gen<=ack or not 1<=n<=SLOT_BYTES or len(payload)!=n or
            not 256<=mesh<total<=self.budget or not 1<=refs<=256*1024 or
            total!=mesh+refs or not owner or not 1<=rev<=ASSETS or transfer!=rev or
            version!=1 or any(reserved) or offset>total or n>total-offset or
            final!=int(offset+n==total)):
            raise ValueError('Asset chunk bounds/identity')
        identity=(mesh,refs,owner,rev,total)
        state=self.pending.get(slot)
        if state is None:
            if offset:raise ValueError('Asset chunk starts with gap')
            state=[identity,bytearray(total),0,gen-1]
            self.pending[slot]=state;self.pending_bytes+=total
        if state[0]!=identity or state[2]!=offset or gen!=state[3]+1:
            raise ValueError('Asset chunk changed identity/order')
        state[1][offset:offset+n]=payload;state[2]+=n;state[3]=gen
        if not final:return None
        del self.pending[slot];self.pending_bytes-=total
        view=memoryview(state[1])
        return gen,rev,owner,bytes(view[:mesh]),bytes(view[mesh:])

    def close(self):
        self.closed=True;self.pending.clear();self.pending_bytes=0

"""Canonical lossless source events. Tag zero terminates a 40-byte block.

Per-kind history contains only a scene number and eight unsigned fields.
No field or event is discarded. Row, memory and disk limits remain distinct.
"""
from source_records import ROW
from operation_trace import demand

MAX_ROWS=1<<24
SLOTS=1<<23
MAX_BYTES=ROW.size*SLOTS
WORD=0xffffffff


class Encoder:
    def __init__(self):
        self.state=[[0]*9 for _ in range(32)]
        self.count=0

    def feed(self,raw):
        demand(len(raw)%ROW.size==0 and self.count+len(raw)//ROW.size<=MAX_ROWS,'Bad logical extent')
        self.count+=len(raw)//ROW.size
        data=bytearray()
        for row in ROW.iter_unpack(raw):
            kind=row[1]
            demand(1<=kind<=31,'Bad logical kind')
            base=self.state[kind]
            pos=len(data)
            data.extend(b'\0\0')
            mask=kind
            for i,value in enumerate(row[:1]+row[2:]):
                if value==base[i]:
                    continue
                mask|=32<<i
                diff=(value-base[i])&WORD
                base[i]=value
                delta=((diff<<1)^-(diff>>31))&WORD
                while delta>=128:
                    data.append(128|(delta&127))
                    delta>>=7
                data.append(delta)
            data[pos]=mask&255
            data[pos+1]=mask>>8
        return data


def encode(blocks):
    worker=Encoder()
    data=bytearray()
    for raw in blocks:
        data.extend(worker.feed(raw))
        demand(len(data)<MAX_BYTES,'Full encoding')
    demand(data,'No rows')
    data.extend(bytes(ROW.size-len(data)%ROW.size))
    return data


def decode(data):
    demand(0<len(data)<=MAX_BYTES and len(data)%ROW.size==0,'Invalid physical extent')
    state=[[0]*9 for _ in range(32)]
    out=bytearray()
    off=0
    while off<len(data) and data[off]:
        demand(off+1<len(data) and len(out)<MAX_ROWS*ROW.size,'Excess or partial logical stream')
        header=data[off]|data[off+1]<<8
        kind=header&31
        demand(kind and header<16384,'Invalid delta header')
        off+=2
        base=state[kind]
        mask=header>>5
        while mask:
            bit=mask&-mask
            mask-=bit
            field=bit.bit_length()-1
            value=shift=0
            while True:
                demand(off<len(data) and shift<=28,'Incomplete or excessive integer')
                digit=data[off]
                off+=1
                value|=(digit&127)<<shift
                if not digit&128:
                    break
                shift+=7
            demand(digit and 0<value<=WORD,'Non-minimal or overflowing delta')
            base[field]=(base[field]+((value>>1)^-(value&1)))&WORD
        out.extend(ROW.pack(base[0],kind,*base[1:]))
    demand(out and 0<len(data)-off<=ROW.size and not any(data[off:]),'Unknown or missing delta tail')
    return out

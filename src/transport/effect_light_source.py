"""Read the existing frame-keyed native light bank without backend policy.

Positions, RGB and range retain source meaning. Raw records, manager/thread,
gate and enable bytes remain available for provenance. No physical units inferred.
"""
import math
import struct

SOURCE_OFFSET = 15*1024*1024+384*1024
SOURCE_MAGIC = 0x31464c53
SOURCE_BYTES = 16960
FRAME_BYTES = 4184
CELL_BYTES = 4224


def _session(channel):
    return tuple(int(channel.name[-32:][i:i+8],16) for i in range(0,32,8))


def initialize(channel, observe=False):
    """Initialize only the native source bank; observe enables native capture."""
    header = struct.pack('<11I', SOURCE_MAGIC,1,SOURCE_BYTES,*_session(channel),0,0,0,int(bool(observe)))
    channel.write(SOURCE_OFFSET, header+bytes(SOURCE_BYTES-len(header)))


def _header(channel, pid):
    raw = channel.read(SOURCE_OFFSET,64)
    words = struct.unpack('<16I',raw)
    return (words[:3]==(SOURCE_MAGIC,1,SOURCE_BYTES) and words[3:7]==_session(channel)
            and words[7]==pid and not words[8])


def _light(records, enables, gate, slot):
    if not gate or not all(enables[:slot+1]):
        return None
    words = records[slot]
    if words[0] not in (1,5):
        return None
    values = struct.unpack('<7f',struct.pack('<7I',*words[4:11]))
    position,rgb,source_range = values[:3],values[3:6],values[6]
    if (not all(math.isfinite(v) for v in values) or any(v<0 for v in rgb) or source_range<=0):
        return None
    return dict(slot=slot,type=words[0],position=position,rgb=rgb,range=source_range)


def read(channel, pid, frame):
    """Return a detached exact-frame snapshot, or None when not safely available.

    Invalid active light fields clear only that slot. A native off/prefix change
    returns a valid snapshot with fewer lights rather than stale cached lights.
    """
    if not 0<pid<=0xffffffff or not 0<frame<=0xffffffff:
        return None
    try:
        if not _header(channel,pid):
            return None
        cell = SOURCE_OFFSET+64+(frame%4)*CELL_BYTES
        guard = channel.read(cell,4)
        before = struct.unpack('<I',guard)[0]
        if not before or before&1:
            return None
        raw = channel.read(cell+8,8+FRAME_BYTES)
        if channel.read(cell,4)!=guard or not _header(channel,pid):
            return None
        captured,actual,manager,thread,gate,inner_captured = struct.unpack_from('<Q4IQ',raw)
        if actual!=frame or not captured or captured!=inner_captured:
            return None
        records = tuple(struct.unpack_from('<16I',raw,32+slot*64) for slot in range(64))
        enables = raw[8+4120:8+FRAME_BYTES]
        lights = tuple(value for slot in range(2,64) if (value:=_light(records,enables,gate,slot)) is not None)
        return dict(frame=actual,captured_qpc=captured,manager=manager,thread=thread,global_gate=gate,
                    raw_records=records,enable_bytes=enables,lights=lights)
    except (OSError,ValueError,struct.error):
        return None

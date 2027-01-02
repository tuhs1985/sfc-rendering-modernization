"""Bounded metadata from public native callbacks, separate from the display bus."""
from bisect import bisect_left, bisect_right
from collections import Counter, namedtuple
import ctypes
import hashlib
from pathlib import Path
import re
import struct
import sys
import uuid

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src/transport'))
from live_bridge import Channel

LIMIT=32768
ROW=struct.Struct('<6Q18I')
Packet=namedtuple('Packet','first resolve read write unpack end draws indexed resolves copies maps '
                   'stage errors width height samples fmt pack access bounded matched ordinal scene_checks scene_flags')


def paired(p):
    return (p.stage in (9,10) and not p.errors and (p.fmt,p.samples,p.pack)==(27,8,57)
            and p.access==0x21 and not p.bounded and p.copies>=2 and p.maps>=2 and p.resolves>=1
            and p.draws>=3 and p.width>0 and p.height>0
            and 0<p.first<=p.resolve<=p.read<=p.write<=p.unpack<=p.end)


def analyze(data,offers,hz):
    """Only join a pose by time inside the observed interval. This is not a draw ID."""
    if not data or len(data)%ROW.size or len(data)>LIMIT*ROW.size or hz<=0:
        raise ValueError('Invalid layer observations')
    offers=sorted(offers)
    prev=0
    routes=outputs=poses=intervals=combat=cpu=0
    paths,formats,failures,scenes=Counter(),Counter(),Counter(),Counter()
    simple=with_pose=unchecked=0
    for i,fields in enumerate(ROW.iter_unpack(data),1):
        p=Packet(*fields)
        if (p.ordinal!=i or p.end<=prev or p.first>p.end or (p.first and p.first<=prev)
                or p.stage>10 or p.matched>1 or p.indexed>p.draws or
                p.scene_checks>p.draws or p.scene_flags>127):
            raise ValueError('Invalid layer ordering')
        prev=p.end
        n=bisect_right(offers,p.end)-bisect_left(offers,p.first) if p.first else 0
        poses+=n
        intervals+=bool(n)
        paths[p.stage]+=1
        formats[f'{p.width}x{p.height}/{p.fmt}/{p.samples}/{p.pack}/{p.access}/{p.bounded}']+=1
        failures[p.errors]+=1
        scenes[p.scene_flags]+=1
        unchecked+=not p.scene_checks
        if paired(p):
            routes+=1
            combat+=bool(n)
            if p.stage==10 and p.resolves>=2 and p.matched:
                outputs+=1
                if p.scene_checks and not p.scene_flags:
                    simple+=1
                    with_pose+=bool(n)
            cpu+=p.write-p.read
    return dict(records=len(data)//ROW.size,stages=dict(paths),error_flags=dict(failures),
                row_bytes=ROW.size,scene_flags=dict(scenes),unchecked_scene=unchecked,
                scene_to_buffer=simple,pose_intervals_with_scene_to_buffer=with_pose,
                width_height_format_samples_pack_access_partial=dict(formats),paired_route=routes,
                complete_to_buffer=outputs,offers=len(offers),poses_in_interval=poses,
                intervals_with_poses=intervals,pose_intervals_with_pair=combat,
                mean_read_to_write_ms=1000*cpu/(routes*hz) if routes else None,
                sha256=hashlib.sha256(data).hexdigest(),write_intent_known=False,can_replace=False,
                scope='Observed resource route only. Pose proximity does not establish ownership. '
                      'The map interval is elapsed CPU time and can include unrelated work.')


class Survey(Channel):
    name_pattern=re.compile(r'Local\\SFCLayer_[a-f0-9]{32}\Z')
    size=64+LIMIT*ROW.size
    version=52

    def __init__(self):
        super().__init__('Local\\SFCLayer_'+uuid.uuid4().hex,create=True)

    def collect(self,folder,pid,offers,*,fixture=False):
        self.validate()
        producer,thread,written,lost,other,reserved,hz=struct.unpack('<6IQ',self.read(32,32))
        now=ctypes.c_int64()
        if (not ctypes.windll.kernel32.QueryPerformanceFrequency(ctypes.byref(now)) or hz!=now.value
                or not thread or not pid or producer!=pid or reserved or not 0<written<=LIMIT):
            raise ValueError(f'Layer binding mismatch. Expected PID {pid}, got {producer}, '
                             f'thread {thread}, packets {written}, frequency {hz}/{now.value}')
        raw=self.read(64,written*ROW.size)
        with (Path(folder)/'layer-route.bin').open('xb') as file:
            file.write(raw)
        result=analyze(raw,offers,hz)
        result.update(pid=pid,thread=thread,hz=hz,discarded=lost,other_thread_events=other,fixture=fixture)
        return result

"""Post-exit analysis of independent outer scenes. No in-game camera publication."""
from bisect import bisect_left, bisect_right
from collections import Counter, namedtuple
import ctypes
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import uuid

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'pairing'),str(ROOT/'src/transport')]
from live_bridge import Channel
from layer_survey import Packet, ROW as LAYER
from zoom_timing import read_poses

import fleet_storage as storage

LIMIT=storage.SCENES
HEADER=struct.Struct('<5Q10I')
FIELDS=namedtuple('Fields','start finish first last draw seq frame faults sets wrappers primary unbound owners epoch changes')
ROW=HEADER.size+32*8+6*160
CAMERAS=('begin','first','last','unqualified','draw','end')
FLAGS=('context','thread','depth','torn','capacity','different_primary_camera','device','bad_owner','order')


def camera(raw):
    """Expand only the native affine flags. No camera fitting or epsilon joins."""
    matrices=[]
    for i in (0,68):
        flag=raw[i+65]
        floats=list(struct.unpack_from('<16f',raw,i))
        if flag>1 or not all(map(math.isfinite,floats)):
            return None
        if flag:
            floats[12:]=[0.,0.,0.,1.]
        # A cleared, singular or non-affine view cannot qualify as camera motion.
        if not i and floats[12:]!=[0.,0.,0.,1.]:
            return None
        m=[floats[j:j+4] for j in range(0,16,4)]
        for j in range(4):
            pivot=max(range(j,4),key=lambda k:abs(m[k][j]))
            if abs(m[pivot][j])<1.e-10:
                return None
            m[j],m[pivot]=m[pivot],m[j]
            for k in range(j+1,4):
                a=m[k][j]/m[j][j]
                for t in range(j+1,4):
                    m[k][t]-=a*m[j][t]
        matrices.extend(floats)
    v=struct.unpack_from('<6f',raw,136)
    x,y,w,h,hw,hh=v
    if (not all(map(math.isfinite,v)) or min(x,y)<0 or min(w,h)<1 or
            max(x+w,y+h)>4096 or abs(2*hw-w)>.001 or abs(2*hh-h)>.001):
        return None
    return (*matrices,*v)


def owner_limit(data):
    return storage.OWNERS if data.startswith(storage.PREFIXES) else 32


def fixture_legacy(data):
    """Export only the small existing callback fixture to the v61 replay reader."""
    if not data.startswith(storage.PREFIXES) or any(f.owners>32 for f,_,_ in rows(data)):
        raise ValueError('Cannot truncate a fleet scene for replay')
    result=bytearray()
    for i in range(len(storage.PREFIX),len(data),storage.SCENE_SIZE):
        result.extend(data[i:i+HEADER.size+256])
        result.extend(data[i+storage.SCENE_SIZE-960:i+storage.SCENE_SIZE])
    return bytes(result)


def rows(data):
    capacity=owner_limit(data)
    start=len(storage.PREFIX) if capacity!=32 else 0
    stride=HEADER.size+8*capacity+960
    if not 0<len(data)-start<=LIMIT*stride or (len(data)-start)%stride:
        raise ValueError('Invalid scene trace length')
    previous=ordinal=0
    for offset in range(start,len(data),stride):
        f=FIELDS(*HEADER.unpack_from(data,offset))
        if (f.seq<=ordinal or not f.start or not previous<=f.start<=f.finish or f.faults>=512 or
            f.owners>capacity or f.unbound+f.primary>f.wrappers or f.changes>f.sets or
            bool(f.changes)!=bool(f.sets) or (not f.epoch and not f.faults) or
            (not f.sets and (f.first or f.last)) or (not f.primary and f.draw) or
            (f.sets and not f.start<=f.first<=f.last<=f.finish) or
            (f.primary and not f.start<=f.draw<=f.finish)):
            raise ValueError(f'Invalid scene metadata at ordinal {f.seq}')
        pos=offset+HEADER.size
        owners={}
        for i in range(f.owners):
            key,bits=struct.unpack_from('<II',data,pos+8*i)
            if not key or key in owners or not 0<bits<16:
                raise ValueError('Unknown, missing or duplicate identity')
            owners[key]=bits
        if data[pos+8*f.owners:pos+8*capacity]!=bytes(8*(capacity-f.owners)):
            raise ValueError('Partial or stale identity')
        if not f.faults and (bool(f.primary)!=any(v&4 for v in owners.values()) or
                             sum(bool(v&4) for v in owners.values())>f.primary):
            raise ValueError('Inconsistent primary count')
        pos+=8*capacity
        samples={}
        for name,available in zip(CAMERAS,(True,f.sets,f.sets,f.unbound,f.primary,True)):
            raw=data[pos:pos+160]
            if not available and any(raw):
                raise ValueError('Unexpected camera in unused slot')
            samples[name]=camera(raw) if available else None
            pos+=160
        yield f,owners,samples
        previous,ordinal=f.finish,f.seq


def analyze(data,poses,ends):
    """An interval is only a timing witness. Visibility is never inferred from silence."""
    stamps=[p['offered'] for p in poses]
    for ticks in (stamps,ends):
        if (ticks and ticks[0]<=0) or any(a>b for a,b in zip(ticks,ticks[1:])):
            raise ValueError('Invalid observation clock')
    if len(set(ends))!=len(ends):
        raise ValueError('Repeated display boundary')
    counts=Counter({name:0 for name in (
        'pose_matched','pose_camera_exact','pose_ids_exact','continuous_returns','no_primary',
        'moving_without_primary','resized_without_primary','exactly_one_display_interval',
        'ambiguous_offers','sequence_gaps','invalid','absent_view_set','pose_without_primary',
        'missing_close_camera','multi_view','mixed_pass','primary_frames','view_confirmed_at_close',
        'unclassified_wrappers','no_primary_after_ship','no_primary_with_visits')})
    faults=Counter()
    first={}
    previous=prev_cam=None
    span=0
    seen_ship=False
    widths=Counter()
    boundaries=set()
    for f,owners,cams in rows(data):
        counts['records']+=1
        counts['sequence_gaps']+=f.seq-(previous.seq if previous else 0)-1
        counts['unclassified_wrappers']+=f.unbound
        counts['absent_view_set']+=not f.sets
        counts['multi_view']+=f.changes>1
        counts['missing_close_camera']+=cams['end'] is None
        for i,name in enumerate(FLAGS):
            if f.faults&(1<<i):
                faults[name]+=1
        if previous:
            # QPC is a cross-check only. This does not identify the contents of a display.
            counts['exactly_one_display_interval']+=(
                bisect_left(ends,f.start)-bisect_right(ends,previous.finish)==1)
        if (not previous or f.seq!=previous.seq+1 or f.epoch!=previous.epoch or
                not f.frame or f.frame!=previous.frame+1):
            seen_ship=False
            span=0
            prev_cam=None
        primary={k for k,v in owners.items() if v&4}
        end=cams['end']
        usable=bool(f.frame and not f.faults and end and (not f.primary or cams['draw']))
        if not usable:
            counts['invalid']+=1
            first.setdefault('first_invalid',dict(seq=f.seq,frame=f.frame,faults=f.faults))
            seen_ship=False
            span=0
            prev_cam=None
        else:
            widths[f'{end[34]:g}x{end[35]:g}']+=1
            counts['view_confirmed_at_close']+=cams['last']==end
            if f.primary:
                counts['primary_frames']+=1
                for name in ('first','last','begin','end','unqualified'):
                    counts[name+'_matches_draw']+=cams[name]==cams['draw']
                if cams['draw']!=end:
                    counts['mixed_pass']+=1
                    first.setdefault('first_mixed',dict(seq=f.seq,frame=f.frame))
                if seen_ship and span:
                    counts['continuous_returns']+=1
                    first.setdefault('first_return',dict(seq=f.seq,frame=f.frame,between=span))
                span=0
                seen_ship=True
            else:
                counts['no_primary']+=1
                counts['no_primary_with_visits']+=bool(owners)
                if seen_ship:
                    counts['no_primary_after_ship']+=1
                    counts['moving_without_primary']+=prev_cam[:16]!=end[:16]
                    counts['resized_without_primary']+=prev_cam[32:]!=end[32:]
                    span+=1
            prev_cam=end
        # QPC can tie on adjacent callbacks. Never infer ownership at a boundary.
        boundaries.update((f.start,f.finish))
        lo,hi=bisect_right(stamps,f.start),bisect_left(stamps,f.finish)
        if hi-lo>1:
            counts['ambiguous_offers']+=hi-lo
        elif hi-lo==1 and usable and poses[lo]['frame']==f.frame:
            p=poses[lo]
            if not f.primary:
                counts['pose_without_primary']+=1
            else:
                counts['pose_matched']+=1
                a,b,v=p['camera']
                values=tuple(k for mat in (a,b) for r in mat for k in r)+tuple(v)
                counts['pose_camera_exact']+=values==cams['draw']
                ids=[i['owner_epoch'] for i in p['instances']]
                same=len(ids)==len(primary) and set(ids)==primary
                counts['pose_ids_exact']+=same
                if not same:
                    first.setdefault('first_id_difference',dict(seq=f.seq,frame=f.frame,
                        primary_only=sorted(primary-set(ids)),pose_only=sorted(set(ids)-primary)))
        previous=f
    counts['ambiguous_offers']+=sum(t in boundaries for t in stamps)
    counts['exactly_one_display_interval']+=len(ends)-bisect_right(ends,previous.finish)==1
    return dict(counts,**first,unmatched_offers=len(poses)-counts['pose_matched'],
                faults=dict(faults),viewports=dict(widths),last_seq=previous.seq,
                visibility_proven=False,suppression_allowed=False,
                row_size=HEADER.size+8*owner_limit(data)+960,sha256=hashlib.sha256(data).hexdigest())


class Observation(Channel):
    name_pattern=re.compile(r'Local\\SFCSceneObs_[a-f0-9]{32}\Z')
    detail_offset=64
    model_offset=72
    row_start=65536
    detail_start=row_start+LIMIT*storage.SCENE_SIZE
    detail_limit=storage.DRAWS
    model_start=detail_start+detail_limit*128
    model_limit=storage.MODELS
    size=model_start+model_limit*168
    version=65

    def __init__(self):
        super().__init__('Local\\SFCSceneObs_'+uuid.uuid4().hex,create=True)

    def read_closed(self,pid):
        if self.validate():
            raise ValueError('Unexpected scene state')
        header=self.read(32,32)
        producer,thread,count,dropped,abandoned,orphans,hz=struct.unpack('<6IQ',header)
        freq=ctypes.c_int64()
        if (not ctypes.windll.kernel32.QueryPerformanceFrequency(ctypes.byref(freq)) or
                not pid or producer!=pid or not thread or not 0<count<=LIMIT or freq.value!=hz):
            raise ValueError('Wrong observer binding or no sealed scene records')
        data=storage.CURRENT+self.read(self.row_start,count*storage.SCENE_SIZE)
        if self.read(32,32)!=header:
            raise ValueError('Producer is still running')
        return data,dict(pid=pid,thread=thread,hz=hz,dropped=dropped,abandoned=abandoned,orphans=orphans)

    def read_draws(self,pid,retain=False):
        return Observation._read_stream(self,pid,self.detail_offset,self.detail_start,
                                        'owner-draws',retain)

    def read_models(self,pid,retain=False):
        return Observation._read_stream(self,pid,Observation.model_offset,Observation.model_start,
                                        'model-draws',retain)

    def _read_stream(self,pid,offset,start,name,retain):
        if self.validate() or not pid or struct.unpack('<I',self.read(32,4))[0]!=pid:
            raise ValueError('Wrong trace producer')
        header=self.read(offset,8)
        count,dropped=struct.unpack('<II',header)
        limit,stride,_=storage.SIZES[name]
        if count>limit or (not retain and (dropped or (not count and name=='owner-draws'))):
            raise ValueError('Missing or saturated '+name)
        data=self.read(start,count*stride) if count else b''
        if len(data)!=count*stride or self.read(offset,8)!=header:
            raise ValueError('Incomplete or changing '+name)
        return (data,dict(dropped=dropped)) if retain else data

    def collect(self,folder,pid):
        meta=storage.store(folder,lambda:self.read_closed(pid),lambda:self.read_draws(pid,True),
                           lambda:self.read_models(pid,True))
        summary=review(folder)
        summary.update({k:meta[k] for k in ('pid','thread','hz','dropped','abandoned','orphans')})
        return summary


def review(folder):
    data=storage.load(folder,'outer-scenes')
    fleet=data.startswith(storage.PREFIXES)
    path=folder/'zoom-poses.bin'
    poses=list(read_poses(path)) if path.is_file() else []
    route=folder/'layer-route.bin'
    ends=[Packet(*r).end for r in LAYER.iter_unpack(route.read_bytes())] if route.is_file() else []
    result=analyze(data,poses,ends)
    if fleet:
        meta=storage.inspect(folder)['streams']['outer-scenes']
        result.update({k:meta[k] for k in ('pid','thread','hz','dropped','abandoned','orphans')})
    if fleet or (folder/'owner-draws.bin').exists():
        from draw_visibility import reconcile
        stats=json.loads((folder/'zoom-poses.json').read_bytes())
        if stats['records']!=len(poses) or stats['errors'] or stats['dropped'] or stats['waiting_dropped']:
            raise ValueError('Incomplete reader admission trace')
        details=storage.load(folder,'owner-draws')
        result['draws']=reconcile(data,details,poses,stats['waiting'])
        if fleet or (folder/'model-draws.bin').exists():
            from review_models import compare
            result['models']=compare(data,details,storage.load(folder,'model-draws'))
    return result


def fixture(exe):
    channel=Observation()
    try:
        with subprocess.Popen([str(exe)],env=dict(os.environ,SFC_SCENE_OBS=channel.name),
                              stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as child:
            try:
                out,_=child.communicate(timeout=12)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
                raise
            if child.returncode:
                raise ValueError(out.decode(errors='replace'))
            data,meta=channel.read_closed(child.pid)
        r=analyze(data,[],[])
        expected=dict(records=10,sequence_gaps=1,primary_frames=2,no_primary=4,
                      absent_view_set=1,view_confirmed_at_close=4,mixed_pass=0,invalid=4)
        if (any(r[k]!=v for k,v in expected.items()) or meta['abandoned']!=1 or
                meta['dropped'] or meta['orphans'] or
                r['faults']!=dict(depth=1,torn=1,thread=1,capacity=1)):
            raise ValueError(f'Unexpected native diagnostic {r} {meta}')
        return dict(expected,abandoned=meta['abandoned'],faults=r['faults'])
    finally:
        channel.close()


if __name__=='__main__':
    if sys.argv[1:]==['--fixture']:
        from stage_observation import FIXTURE
        print(json.dumps(fixture(FIXTURE)))
    elif len(sys.argv)==2 and re.fullmatch(r'\d{8}-\d{6}-\d{6}-in-game',sys.argv[1]):
        print(json.dumps(review(ROOT/'artifacts/remix-runtime/runs'/sys.argv[1]),indent=2))
    else:
        raise SystemExit('Usage: observation.py --fixture | <in-game folder name>')

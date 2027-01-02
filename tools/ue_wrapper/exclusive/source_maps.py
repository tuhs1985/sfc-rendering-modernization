"""Map lifetimes across the first Present and the last. Never repair a v68 trace."""
from collections import Counter
import hashlib
import json
import struct

import operation_trace as op
from operation_trace import demand

VERSION=69
KINDS=(*op.OPS,'device_begin','device_end')


class Work(op.Work):
    # This trial reuses the authenticated pipe layout and random name. Its
    # version is part of the claim checked by both endpoints.
    version=VERSION


class Survey(op.Survey):
    def __init__(self):
        op.layers.Survey.__init__(self)
        try:
            self.work=Work(self.name)
        except BaseException:
            op.layers.Survey.close(self)
            raise
        self.capture=None


def lifetimes(events,frames,*,audit=False):
    """An actual opening is required, including for data still mapped at exit.

    Ordinal zero ends with the unsampled initialization Present. Device
    teardown is separate from the end of the last complete display. Only the
    known, supervised readback fixture may include its exact extra copy.
    """
    demand(type(frames) is int and 0<frames<=op.layers.LIMIT,'No layer boundaries')
    return _walk(events,frames,audit)


def offscreen_lifetime(events):
    """Private HAL with no swapchain. Reject any display, including ordinal zero."""
    return _walk(events,None,False)


NOTICE=struct.Struct('<IIQ')


def direct_lifetime(events,data,thread):
    """Private no-display experiment with EXE-owned D3D11 release notifications.

    Callback registration follows the very same resource's init callback.
    Require two complete, independently numbered streams. The optional late
    case is a real buffer destruction after the SDK has stopped reporting.
    Such a receipt can never supply a missing map/unmap or in-stream release.
    """
    demand(thread>0 and len(data)==2049*NOTICE.size,'Missing lifetime receipts')
    raw=list(NOTICE.iter_unpack(data))
    return _walk(events,None,False,raw,thread)


def game_lifetimes(events,frames):
    """v69 native sessions may probe devices before opening the display.

    Never switch devices after a Present. Only actual destroy callbacks for
    unmapped, still-live buffers may follow a device end, all before reuse.
    No relaxation of the single-device HAL or private notification controls.
    """
    demand(type(frames) is int and 0<frames<=op.layers.LIMIT,'No layer boundaries')
    return _walk(events,frames,False,game=True)


def _walk(events,frames,audit,notices=None,thread=0,*,game=False):
    births={}
    opened={}
    retired=set()
    counts=Counter()
    tail=[]
    frame=initial=previous=prefix=late=0
    begun=ended=False
    devices=[]
    live=set()
    display_end=pending_display=external_display=0
    current=None
    for i,e in enumerate(events,1):
        demand(i<=op.MAX_EVENTS and e.frame==frame and 0<e.op<len(KINDS) and
               0<e.tick>=previous and (game or not ended),'Invalid device order')
        previous=e.tick
        k=KINDS[e.op]
        if pending_display:
            demand(k=='present' and e.a==pending_display,'Unconfirmed external display transfer')
            pending_display=0
        if not begun or (game and ended and k=='device_begin'):
            demand(k=='device_begin' and not frame and not live and not any(e[3:]),'Unknown or overlapping device')
            begun,ended=True,False
            if game:
                current=dict(begin=i,end=0,created=0,retired=0,post_end_buffers=0,
                             presents=0,maps=0,initial_ops=Counter())
                devices.append(current)
            continue
        demand(k!='device_begin','Device changed')
        if ended:
            demand(k=='destroy' and e.a in live and births[e.a]==1,'Unexpected work after device end')
            current['post_end_buffers']+=1
        if k=='device_end':
            demand(not opened and not any(e[3:]),'Unclosed access at device end')
            if game:
                demand(all(births[key]==1 for key in live),'Non-buffer still live at device end')
                current['end']=i
                if not frame:
                    demand(current['created'] and not set(current['initial_ops'])-
                           {'create','destroy','clear','zclear'},'Unexpected work on startup device')
            if not game or frame:
                demand(frame==(0 if frames is None else frames+1),'Missing display before device end')
            ended=True
            continue
        if game:
            if not frame and not ended and k!='present':
                current['initial_ops'][k]+=1
            if k in ('draw','indexed','ps'):
                refs=e[4:10] if k=='ps' else e[3:8]
                demand(all(not key or key in live for key in refs),'Unknown or retired drawing resource')
            elif k in ('copy','resolve','region','buffer_copy'):
                demand(e.a in live,'Unknown transfer source')
                if e.b not in live:
                    # The swapchain endpoint can be external to init_resource.
                    # It is witnessed only by the immediately following Present.
                    demand(k in ('copy','resolve') and e.b and e.b not in births and
                           (not frame or e.b==external_display),'Unknown transfer destination')
                    pending_display=external_display=e.b
            elif k=='present':
                demand(e.a==external_display if external_display else e.a in live,'Unknown display')
            elif k in ('clear','zclear','upload','buffer_upload'):
                demand(e.a in live,'Unknown target resource')
        if k=='present':
            demand(frames is not None and frame<=frames and e.a and not any(e[4:]),'Unexpected display')
            if not frame:
                prefix=i
                initial=len(opened)
            if game:
                current['presents']+=1
                display_end=i
            frame+=1
            continue
        post=frames is not None and frame>frames
        if post and k!='destroy':
            if audit and k!='buffer_unmap':
                demand(len(tail)<3,'Unexpected work after fixture')
                tail.append(e)
            else:
                demand(k in ('buffer_unmap','unmap'),'New work after final display')
                late+=1
        if k not in ('create','destroy','map','unmap','buffer_map','buffer_unmap'):
            continue
        key=e.a
        demand(key and key not in retired,'Retired or missing generation')
        counts[k]+=1
        if notices is not None:
            demand(key<len(notices) and (k!='create' or key==len(births)+1),
                   'Resource creation order differs')
            tick=notices[key][2]
            demand((e.tick>=tick if k=='destroy' else e.tick<=tick),'Invalid retirement order')
        if k=='create':
            demand(key not in births and key!=external_display and e.b in range(1,6) and
                   e.c<=1 and not any(e[6:]),'Duplicate or invalid creation')
            births[key]=e.b
            if game:
                live.add(key)
                current['created']+=1
        elif k=='destroy':
            demand(key in births and not any(e[4:]) and all(item[0]!=key for item in opened),
                   'Unknown release or release while mapped')
            retired.add(key)
            if game:
                live.remove(key)
                current['retired']+=1
        else:
            buf=k.startswith('buffer')
            demand(key in births and buf==(births[key]==1),'Missing or incompatible map origin '+str(key))
            if k in ('map','buffer_map'):
                ident=(key,e.c)
                demand(e.b in range(1,5) and e.d<=1 and not any(e[7:]) and
                       (not buf or (not e.c and not e.d)) and ident not in opened,'Invalid map')
                opened[ident]=frame
                if game:
                    current['maps']+=1
            else:
                ident=(key,e.b)
                demand(not any(e[5:]) and ident in opened and (not buf or not e.b),
                       'Unpaired close '+str(ident))
                if post and not audit:
                    demand(opened[ident]<=frames,'Late map')
                del opened[ident]
    demand(ended and (prefix or frames is None) and not opened,'Incomplete map witness')
    extra={}
    if game:
        demand(not live and devices[-1]['presents']==frames+1 and
               all(x['created']==x['retired'] for x in devices),'Missing device retirement')
        extra=dict(devices=devices,display_end=display_end,external_display=external_display,
                   post_end_buffers=sum(x['post_end_buffers'] for x in devices))
    if notices is not None:
        n=len(births)
        stop=notices[0][2]
        demand(0<n<len(notices) and notices[0][:2]==(1,thread) and stop>=previous and
               all(x==(0,0,0) for x in notices[n+1:]),'Unbound device shutdown')
        late_ticks={}
        for key,kind in births.items():
            hits,tid,tick=notices[key]
            demand(hits==1 and tid==thread,'Wrong notification count or thread')
            if key not in retired:
                demand(kind==1 and tick>stop,'Missing in-stream retirement')
                late_ticks[key]=tick-previous
        extra=dict(direct_retirements=n,late_buffer_ticks=late_ticks)
    else:
        demand(births.keys()<=retired,'Incomplete map witness or missing retirement')
    if audit:
        demand([KINDS[e.op] for e in tail]==['copy','map','unmap'],'Wrong fixture tail')
    return dict(prefix=prefix,initial_open=initial,late_closes=late,maps=counts['map']+counts['buffer_map'],
                retired=len(retired),created=len(births),counts=dict(counts),suppression_allowed=False,**extra)


def inspect(folder,route,*,replay=None):
    """Keep v52 route matching and its separate, closed-frame clocks."""
    meta=json.loads((folder/'graphics-ops.json').read_bytes())
    demand(meta['version']==VERSION and not meta['discarded'] and not meta['other'] and
           all(meta[k] and meta[k]==route[k] for k in ('pid','thread','hz')) and
           not route['discarded'] and not route['other_thread_events'],'Unbound graphics journal')
    path=folder/'graphics-ops.z'
    demand(path.stat().st_size==meta['compressed']<=op.PACKED,'Unexpected archive size')
    raw=op.unpack(path.read_bytes(),meta['bytes'])
    demand(hashlib.sha256(raw).hexdigest()==meta['sha256'],'Journal changed')
    data=(folder/'layer-route.bin').read_bytes()
    demand(len(data)==route['records']*op.layers.ROW.size and
           hashlib.sha256(data).hexdigest()==route['sha256'],'Route changed')
    events=(op.Event(*fields) for fields in op.EVENT.iter_unpack(raw))
    if route['fixture']:
        info=lifetimes(events,route['records'],audit=True)
    else:
        demand(meta['capacity']==op.LIMIT and 0<meta['peak_pending']<=op.LIMIT,'Invalid observer pressure')
        info=game_lifetimes(events,route['records'])
        demand(meta['closed']==info['display_end']*op.EVENT.size,'Wrong final Present')
    start=info['prefix']*op.EVENT.size
    end=meta['closed']
    demand(type(end) is int and start<end<len(raw) and not end%op.EVENT.size,'Bad display boundary')
    rows=[op.layers.Packet(*row) for row in op.layers.ROW.iter_unpack(data)]
    closed=memoryview(raw)[start:end]
    result=op.analyze(closed,rows,ranges=True)
    if route['fixture']:
        # A separately proven late buffer closure may accompany the fixture's
        # pixel audit. Never offer this exception on a game journal.
        checked=b''.join(op.EVENT.pack(*e) for e in op.EVENT.iter_unpack(raw[end:-op.EVENT.size])
                         if KINDS[e[2]]!='buffer_unmap')
        op.review_tail(closed,checked,len(rows),True)
    report=dict(lifetime=info,graphics=result,suppression_allowed=False)
    if replay is not None:
        demand(not route['fixture'] and not result['unsupported'],'Unsupported contact replay')
        device=info['devices'][-1]
        # Include the presenting device's initial state and all post-display
        # callbacks. Ordinals and packet counts still cover only closed frames.
        initial=memoryview(raw)[device['begin']*op.EVENT.size:start]
        report['replay']=replay(rows,closed,initial,memoryview(raw)[end:])
    return report

"""Audit native-image timing. There is no ship gate in B or C."""
import math
import statistics
import struct

LIMIT = 32768
STOP = struct.Struct('<IIQQQ6I')
SIGNALS = {0x10:'close',8:'keyboard_focus_lost',6:'window_inactive',0x1c:'application_inactive'}
FOREGROUND = ('none','ue','sfc','other')


def window_stop(raw,token,producer,consumer,state):
    """Decode the first window signal that set stop. Never infer intent from focus."""
    if len(raw)!=STOP.size:
        raise ValueError('Wrong stop observation length')
    magic,msg,a,b,when,p,c,phase,source,role,held=STOP.unpack(raw)
    if (magic!=0x31545350 or msg not in SIGNALS or not (a or b) or not when or
            f'{a:016x}{b:016x}'!=token or p!=producer or c!=consumer or not p or not c or p==c or
            not 0<=phase<=3 or (msg!=0x10 and not phase) or role>=len(FOREGROUND) or
            state.get('stop')!=1 or not 0<source<=state.get('latestShown',0)):
        raise ValueError('Unbound or invalid window stop observation')
    return dict(signal=SIGNALS[msg],when=when,source=source,phase=phase,
                foreground=FOREGROUND[role],held=held)


def read_window_stop(folder,token,producer,consumer,state):
    try:
        with (folder/'user/Saved/paired-window-stop.bin').open('rb') as stream:
            raw=stream.read(STOP.size+1)
    except FileNotFoundError:
        return None
    return window_stop(raw,token,producer,consumer,state)


ROW = struct.Struct('<8Q') # starting, published, observed, import issued, release submitted, output queued, source, serial


def dist(values):
    if not values:
        return None
    a=sorted(values)
    return dict(n=len(a),median=statistics.median(a),p95=a[math.ceil(.95*len(a))-1],
                p99=a[math.ceil(.99*len(a))-1],worst=a[-1])


def summarize(raw,state,hz):
    if not hz or hz<=0 or len(raw)%ROW.size:
        raise ValueError('Damaged paired timing stream')
    source=[]
    output=[]
    stage=[[] for _ in range(5)]
    invalid=dropped=published=0
    native_only=state.get('native_only',False)
    ms=1000/hz
    for i,row in enumerate(ROW.iter_unpack(raw),1):
        start,copied,observed,imported,submitted,queued,identity,serial=row
        if identity!=i or not start or (source and start<=source[-1]):
            invalid+=1
            continue
        source.append(start)
        if not serial:
            invalid+=int(any(row[1:6]))
            dropped+=int(not native_only)
            continue
        published+=1
        if serial!=published or copied<start or native_only:
            invalid+=1
            continue
        stage[0].append((copied-start)*ms)
        if not queued:
            if (observed or imported or submitted):
                invalid+=1
            continue
        # RHI thread may issue the release before or after the render thread
        # finishes recording its graph. Neither timestamp signals scanout.
        if not (copied<=observed<=imported<=queued and imported<=submitted) or (output and queued<=output[-1]):
            invalid+=1
            continue
        output.append(queued)
        for values,period in zip(stage[1:],(observed-copied,imported-observed,submitted-imported,queued-start)):
            values.append(period*ms)
    # UE-first may retain the loading panel during a diagnostic first gap.
    # Preserve the exact older report shape when there were no such outputs.
    loading=state.get('skipped',0)
    panels=state.get('transitionPanels',0)
    before=state['outputs']-state['repeats']-state['shown']-loading-panels
    complete=(0<len(source)==state['nativeEvents']<=LIMIT and not invalid and before>=0 and loading>=0 and panels>=0 and
              dropped==state['busy'] and published==state['published'] and len(output)==state['shown'])
    intervals=lambda times: dist([(b-a)*ms for a,b in zip(times,times[1:])])
    return dict(**({'loading_outputs':loading} if loading else {}),
                **({'transition_outputs':panels} if panels else {}),
                complete=complete,invalid=invalid,unique=len(output),source=len(source),pending=published-len(output),
                dropped=dropped,repeats=state['repeats'],before_first=before,
                source_intervals_ms=intervals(source),unique_intervals_ms=intervals(output),
                native_copy_cpu_ms=dist(stage[0]),copy_to_observation_ms=dist(stage[1]),
                import_cpu_ms=dist(stage[2]),rhi_issue_delay_ms=dist(stage[3]),image_age_ms=dist(stage[4]),
                note='CPU QPC from post-overlay through UE output recording only. Not scanout, GPU duration or ship admission.')

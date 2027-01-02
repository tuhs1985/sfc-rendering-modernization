"""Balanced standalone tests. No SFC session, input, game window or display capture."""
from datetime import datetime, timezone
from pathlib import Path
import base64
import ctypes as C
import hashlib
import json
import math
import multiprocessing as mp
import sys
import time

if __name__ in ('__main__','__mp_main__'):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from gameplay_mcp import graphics as g
from gameplay_mcp.gpu_server import Producer, MODE, SIZE, VIEW, Latest, Reader

ARMS = ('off','counters','images')
ORDER = tuple(ARMS[(i+j)%3] for i in range(3) for j in range(3))
FRAMES = 210
REQUESTS = tuple(range(10,193,26))
FREQ = 60
SESSION = 'local-isolated-benchmark'
STEADY_US = 33333  # Report only. This fixture has no enhanced deadline.
HD = (1920,1080)
clock = time.perf_counter_ns


def schedule(size):
    if size not in (SIZE,HD):
        raise ValueError('Unsupported test extent')
    return REQUESTS if size==SIZE else REQUESTS[::2]


def viewport(size):
    return VIEW if size==SIZE else (200,30,1720,1020)


def percentiles(samples):
    seq = sorted(samples)
    if not seq:
        return {}
    return {'p'+str(p):seq[math.ceil(len(seq)*p/100)-1] for p in (50,95,99,100)}


def good(row):
    size = tuple(row.get("size",SIZE))
    expected = schedule(size) if row['arm']=='images' else ()
    gpu = row['gpu']
    return (row['sample_frames']==FRAMES and len(row['work_us'])==FRAMES and
            len(row['interval_us'])==FRAMES-1 and
            row['sampled']==(0 if row['arm']=='off' else FRAMES) and
            not any(row[k] for k in ('total_dropped','skipped','missed','rejected')) and
            not any(gpu[k] for k in ('pending','cancelled','busy')) and
            gpu['issued']==gpu['ready']==len(expected) and row['raw_bytes']==len(expected)*4*size[0]*size[1] and
            tuple(x['frame'] for x in row['images'])==expected and
            all(x['matched'] and 0<=x['age_us']<=g.STALE_MS*1000 for x in row['images']) and
            all(0<=n<=STEADY_US for key in ('work_us','interval_us') for n in row[key]))


def evaluate(rows):
    ok = (tuple(row['arm'] for row in rows)==ORDER and
          len({tuple(r.get('size',SIZE)) for r in rows})==1 and all(map(good,rows)))
    result = dict(complete=ok,production=False)
    for arm in ARMS:
        cases = [r for r in rows if r['arm']==arm]
        intervals = [n for r in cases for n in r['interval_us']]
        costs = [n for r in cases for n in r['work_us']]
        result[arm] = dict(work_us=percentiles(costs),interval_us=percentiles(intervals),
            long_intervals=sum(x>STEADY_US for x in intervals),long_steps=sum(x>STEADY_US for x in costs),
            image_age_us=percentiles(x['age_us'] for r in cases for x in r['images']),
            source_misses=sum(r['total_dropped'] for r in cases),
            reader_skipped=sum(r['skipped'] for r in cases),sampled=sum(r['sampled'] for r in cases),
            returned=sum(len(r['images']) for r in cases),matched=sum(
                x['matched'] for r in cases for x in r['images']))
    return result


def working_set():
    # PROCESS_MEMORY_COUNTERS on Windows with two DWORDs followed by eight SIZE_Ts.
    class Memory(C.Structure):
        _fields_ = [('cb',C.c_uint32),('faults',C.c_uint32),('sizes',C.c_size_t*8)]
    info = Memory()
    info.cb = C.sizeof(info)
    if not C.windll.psapi.GetProcessMemoryInfo(C.c_void_p(-1),C.byref(info),info.cb):
        raise OSError('Memory counters missing')
    return info.sizes[1]


def source(port, go, arm, counters, images, size):
    requests = schedule(size)
    with g.Device() as dev:
        dev.configure(*size,0)
        for f in range(1,31):
            dev.submit(f,False)
        p = Producer(dev,counters,images,SESSION,size,viewport(size))
        port.send('ready')
        if not go.wait(8):
            return
        starts,work,skew = [],[],[]
        cpu = time.process_time_ns()
        origin = clock()
        ticket = 0
        for frame in range(1,FRAMES+1):
            delay = origin+(frame-1)*1_000_000_000//FREQ-clock()
            if delay>0:
                time.sleep(delay/1e9)
            starts.append(clock())
            skew.append((starts[-1]-origin-(frame-1)*1_000_000_000//FREQ)//1000)
            if arm=='images' and frame in requests:
                ticket += 1
            p.step(frame,ticket)
            work.append((clock()-starts[-1])//1000)
        elapsed,spent = clock()-origin,time.process_time_ns()-cpu
        port.send(dict(size=size,arm=arm,work_us=work,elapsed_us=elapsed//1000,source_cpu_us=spent//1000,
                       sample_frames=p.trace.records,interval_us=[(b-a)//1000 for a,b in zip(starts,starts[1:])],
                       rejected=p.expired+p.shed,total_dropped=counters.dropped.value if counters else 0,
                       wake_skew_us=skew,source_bytes=working_set(),gpu=dev.stats()))
    port.close()


def check_image(pair, snapshot, prior, size):
    serial,head,raw = pair
    h = json.loads(head)
    valid = (g.check(h,SESSION,serial,1,prior,len(raw),now=clock()) and
             h['mode']==MODE and tuple(h['extent'])==size and tuple(h['viewport'])==viewport(size) and
             raw[:16]==g.expected(bytes(16),size[0],0,h['frame']))
    if not valid:
        raise ValueError('Unexpected frame identity or image')
    frame = h['frame']
    pose = snapshot.get(frame,{})
    match = (pose.get('offer_qpc')==h['tick'] and
             all(h[k]==pose[k] for k in ('view','mission','items','sequence','generation')) and
             all(h['camera'][k]==pose['camera'][k] for k in ('view','projection','viewport')))
    encoded = base64.b64encode(g.encode(raw,size,h['channels']))
    return dict(frame=frame,matched=match,request=serial,age_us=(clock()-h['tick'])//1000,
                digest=hashlib.sha256(encoded).hexdigest(),encoded=len(encoded))


def run(arm, size, encoder):
    raw_bytes = 4*size[0]*size[1]
    requests = schedule(size)
    ctx = mp.get_context('spawn')
    channel = None if arm=='off' else Latest(ctx=ctx)
    images = Latest(raw_bytes+4096,ctx) if arm=='images' else None
    reader = Reader(channel,SESSION,MODE) if channel else None
    go = ctx.Event()
    rx,tx = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=source,args=(tx,go,arm,channel,images,size))
    proc.start()
    tx.close()
    try:
        if not rx.poll(10) or rx.recv()!='ready':
            raise TimeoutError('No local GPU producer')
        last = count = 0
        snapshots,got = {},[]
        start = clock()
        cpu = time.process_time_ns()
        go.set()
        while clock()-start<10_000_000_000:
            if reader and channel.serial.value!=reader.serial:
                h = reader.current()
                if h.get('status')=='observed' and (h.get('frame') or 0)>last:
                    count += 1
                    last = h['frame']
                    if last in requests:
                        snapshots[last] = h
            if encoder.busy:
                finished = encoder.take()
                if finished is not None:
                    got.append(finished)
            if images and not encoder.busy and images.serial.value>len(got):
                item = images.get(len(got))
                if item:
                    encoder.start(check_image,item,snapshots.copy(),got[-1]['frame'] if got else 0,size)
            if rx.poll():
                if reader and channel.serial.value>reader.serial:
                    continue
                if encoder.busy:
                    got.append(encoder.take(timeout=1))
                result = rx.recv()
                break
            time.sleep(.001)
        else:
            raise TimeoutError('Fixture exceeded independent wall bound')
        result.update(observer_cpu_us=(time.process_time_ns()-cpu)//1000,
                      observer_bytes=working_set(),images=got,raw_bytes=len(got)*raw_bytes,sampled=count,
                      missed=(len(requests)-len(got)) if images else 0,
                      skipped=reader.skipped if reader else 0)
        if reader and count+reader.skipped+result['total_dropped']!=FRAMES:
            raise ValueError('Missing or double-counted observation')
        proc.join(3)
        if proc.exitcode!=0:
            raise RuntimeError('Producer failed or did not exit')
        return result
    finally:
        rx.close()
        for slot in (channel,images):
            if slot:
                slot.detach()
        if proc.is_alive():
            proc.terminate()
            proc.join(2)
        proc.close()


def main():
    if sys.argv[1:] not in (['--synthetic'],['--synthetic','--1080p']):
        raise SystemExit(2)
    from PIL import Image
    Image.init()
    size = HD if '--1080p' in sys.argv else SIZE
    with g.Encoder() as encoder:
        rows = [run(arm,size,encoder) for arm in ORDER]
    summary = evaluate(rows)
    record = dict(schema=1,extent=size,target_hz=FREQ,requests=schedule(size),summary=summary,rows=rows,
                  fixture=json.loads((g.BIN/'gpu.json').read_bytes()),
                  source={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in Path(__file__).parent.glob('*.py')})
    folder = g.BIN.parent/'bench'
    folder.mkdir(exist_ok=True)
    where = folder/(datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%fZ')+'.json')
    with where.open('x',encoding='utf-8') as f:
        json.dump(record,f,separators=(',',':'))
    if evaluate(json.loads(where.read_bytes())['rows'])!=summary:
        raise ValueError('Inconsistent recorded results')
    print(where.name,hashlib.sha256(where.read_bytes()).hexdigest())
    print(json.dumps(summary))
    if not summary['complete']:
        raise SystemExit(1)


if __name__=='__main__':
    main()

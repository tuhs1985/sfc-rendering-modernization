"""Opt-in standalone GPU test endpoint. Only the marked synthetic source is accepted."""
import base64
import json
import multiprocessing as mp
from pathlib import Path
import sys
import time

if __name__ in ('__main__','__mp_main__'):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from gameplay_mcp import graphics as gpu
from gameplay_mcp.exchange import Latest
from gameplay_mcp.feed import Feed,Reader
from gameplay_mcp.observer import PoseMirror, STALE_MS
from gameplay_mcp.server import READ
from gameplay_mcp.transport import failure, response, serve, tool
from zoom_timing import ZoomTrace

SIZE = (640,360)
VIEW = (40,10,600,340)
MODE = 'synthetic-gpu'
GAME_CLOCK = 1_000_000_000


def sample(frame,tick,view):
    matrix = [[int(i==j) for i in range(4)] for j in range(4)]
    model = [row[:] for row in matrix]
    model[0][3] = frame
    return dict(frame=frame,sequence=frame,offered=tick,cohort_hash=42,
                camera=(matrix,matrix,(*view,view[2]//2,view[3]//2)),
                instances=[dict(owner_epoch=1,revision=2,model=model)])


def telemetry(frame,seq,owners,evidence):
    by_key = {}
    for e in evidence:
        key = e['owner'],e['revision']
        if frame==e['frame'] and seq==e['sequence']:
            if key in by_key:
                raise ValueError('Two damage levels for one pose')
            if type(e['level']) is int and 0<=e['level']<=3:
                by_key[key] = e['level']
    return [dict(owner=r['owner_epoch'],revision=r['revision'],model=r['model'],kind='ship',
                 visible=None,damage=by_key.get((r['owner_epoch'],r['revision']))) for r in owners]


class Producer:
    """One call per generated frame. Never wait for GPU completion or a client."""
    def __init__(self, dev, channel, images, session, size=SIZE, view=VIEW):
        self.gpu = dev
        self.channel, self.images, self.session = channel,images,session
        self.extent, self.view = size,view
        self.trace = ZoomTrace()
        self.roster = []
        self.mirror = PoseMirror(channel,session,MODE,GAME_CLOCK) if channel else None
        self.pending = None
        self.issued = self.accepted = self.expired = self.shed = 0
        self.state = dict(generation=dev.generation,latestShown=0,repeats=0,transitionPhase=0,
                          hostActive=0,held=0,controlReady=0,width=size[0],height=size[1],stop=0,error=0)
        self.demand = gpu.Demand()

    def step(self, frame, requested=0):
        now = time.perf_counter_ns()
        if self.state['generation']!=self.gpu.generation:
            # The fixture discarded the old resource. Retire its demand without a retry.
            if self.pending is not None:
                self.demand.finish(self.pending['request'])
                self.pending = None
                self.expired += 1
            self.extent = self.gpu.extent
            self.view = (0,0,*self.extent)
            self.state.update(generation=self.gpu.generation,width=self.extent[0],height=self.extent[1])
        scene = sample(frame,now,self.view)
        damage = [dict(frame=frame,sequence=frame,owner=1,revision=2,level=2)]
        if not self.roster:
            self.roster.append(dict(kind='first intact',epoch=1,frame=frame,offered=now))
        self.trace.observe(scene)
        if self.pending is not None:
            data = self.gpu.read(borrow_native=True)
            if data is not None:
                mapped,raw = data
                header = self.pending
                self.pending = None
                self.demand.finish(header['request'])
                if mapped!=header['frame'] or not gpu.check(header,self.session,header['request'],
                        self.gpu.generation,0,len(raw),now=time.perf_counter_ns()):
                    self.expired += 1
                elif self.images.put(json.dumps(header,separators=(',',':')).encode('ascii'),raw):
                    self.accepted += 1
                else:
                    self.shed += 1
        copy = False
        if self.images and not self.images.disconnected.value and requested>self.issued:
            self.issued = requested
            copy = self.demand.ask(requested,self.gpu.size,now)
            if not copy:
                self.shed += 1
        result = self.gpu.submit(frame,copy)
        if copy:
            if result!=1:
                self.demand.finish(requested)
                self.shed += 1
            else:
                self.pending = dict(session=self.session,request=requested,image=frame,frame=frame,
                            sequence=frame,tick=now,generation=self.gpu.generation,view=1,mission=1,
                            mode=MODE,stage='synthetic D3D11 surface',orientation='top-left',
                            extent=self.extent,content=(0,0,*self.extent),viewport=self.view,
                            channels=self.gpu.channels,
                            items=telemetry(frame,frame,scene['instances'],damage),
                            camera=dict(view=scene['camera'][0],projection=scene['camera'][1],
                                        viewport=self.view),frequency_hz=GAME_CLOCK)
        self.state['latestShown'] = frame
        if self.mirror:
            self.mirror.sample(self.trace,self.roster,self.state,damage=damage)
            if self.pending is not None and self.pending['frame']==frame:
                self.pending.update(view=self.mirror.view,mission=self.mirror.mission)


def run(channel, images, wanted, session):
    try:
        with gpu.Device() as device:
            device.configure(*SIZE,0)
            producer = Producer(device,channel,images,session)
            start = time.perf_counter()
            for frame in range(1,1801):
                if channel.disconnected.value or images.disconnected.value:
                    return
                producer.step(frame,wanted.value)
                time.sleep(max(.001,start+frame/60-time.perf_counter()))
    finally:
        images.detach()
        channel.detach()


class GpuApp(Feed):
    def __init__(self):
        super().__init__(synthetic=True)
        self.mode = self.selector = MODE
        self.limits = gpu.Demand()
        self.images = self.wanted = None
        self.serial = self.prior = 0
        self.encoder = gpu.Encoder()

    def info(self):
        return dict(super().info(),pixels=True,max_requests=gpu.CAP,max_raw_bytes=gpu.RAW_LIMIT,
                    scope='Synthetic marked source. No game or desktop access.')

    def tools(self):
        return super().tools()+[tool('get_game_frame','Request one fresh marked D3D11 test image.',
                                    READ,['session'])]

    def start(self):
        import secrets
        # Load the encoder in the isolated client before starting the freshness clock.
        from PIL import Image
        Image.init()
        ctx = mp.get_context('spawn')
        self.channel = Latest(ctx=ctx)
        self.wanted = ctx.RawValue('I',0)
        self.images = Latest(4*SIZE[0]*SIZE[1]+4096,ctx)
        token = secrets.token_hex(16)
        self.reader = Reader(self.channel,token,self.mode)
        self.proc = ctx.Process(target=run,args=(self.channel,self.images,self.wanted,token))
        self.proc.start()

    def call(self, name, args):
        if name=='start_trial' and not self.proc and args.get('trial')==MODE:
            self.start()
            return response(self.info())
        if name!='get_game_frame':
            return super().call(name,args)
        if not self.connected() or args['session']!=self.reader.session:
            return failure('No matching test session.')
        tick = time.perf_counter_ns()
        ticket = self.wanted.value+1
        if not self.limits.ask(ticket,4*SIZE[0]*SIZE[1],tick):
            return failure('Request already pending, rate limited or at the test quota.')
        try:
            self.wanted.value = ticket
            while self.connected() and time.perf_counter_ns()-tick<STALE_MS*1_000_000:
                item = self.images.get(self.serial)
                if item is None:
                    time.sleep(.001)
                    continue
                self.serial,head,pixels = item
                h = json.loads(head)
                if not gpu.check(h,args['session'],ticket,1,self.prior,len(pixels),now=time.perf_counter_ns()):
                    continue
                if (h['tick']<tick or tuple(h['extent'])!=SIZE or tuple(h['viewport'])!=VIEW
                        or pixels[:16]!=gpu.expected(bytes(16),SIZE[0],0,h['frame'])):
                    return failure('Frame identity did not match.')
                if not self.encoder.start(gpu.encode,pixels,h['extent'],h['channels']):
                    return failure('Image encoder busy.')
                while (png := self.encoder.take()) is None:
                    if not self.connected() or time.perf_counter_ns()-tick>=STALE_MS*1_000_000:
                        self.cancel()
                        return failure('Image encoder did not finish within the bound.')
                    if self.channel.serial.value!=self.reader.serial:
                        self.reader.current()
                    time.sleep(.001)
                data = base64.b64encode(png).decode('ascii')
                h.update(returned_age_ms=(time.perf_counter_ns()-h['tick'])/1e6,freshness='recent',
                         raw_bytes_used=self.limits.used,requests=self.limits.count)
                if not self.connected() or h['returned_age_ms']>STALE_MS:
                    return failure('Expired while encoding.')
                result = response(h)
                result['content'].append(dict(type='image',mimeType='image/png',data=data))
                self.prior = h['frame']
                return result
            return failure('No current GPU result within the observation bound.')
        finally:
            self.limits.finish(ticket)

    def close(self):
        super().close()
        self.encoder.__exit__()

    def cancel(self):
        if self.images:
            self.images.detach()
        super().cancel()


if __name__=='__main__':
    if sys.argv[1:]!=['--gpu-fixture']:
        raise SystemExit(2)
    serve(GpuApp(),sys.stdin.buffer,sys.stdout.buffer)

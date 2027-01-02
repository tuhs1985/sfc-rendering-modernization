"""Optional session-scoped counter server. The normal server never enters this module."""
import json
import multiprocessing as mp
import os
from pathlib import Path
import secrets
import sys
import time

if __name__ in ('__main__','__mp_main__'):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from gameplay_mcp.exchange import Latest
from gameplay_mcp.observer import STALE_MS, PoseMirror
from gameplay_mcp.recording import read_offers, camera, require
from gameplay_mcp.server import READ
from gameplay_mcp.transport import failure, response, serve, tool
from zoom_timing import MAGIC, ZoomTrace


class Reader:
    def __init__(self, slot, session, mode):
        self.slot, self.session, self.mode = slot,session,mode
        self.cached = None
        self.serial = self.skipped = 0

    def current(self, now=None):
        unavailable = dict(status='unavailable',session=self.session,mode=self.mode,control=False,
                           pixels=False,enhanced_reset=None,reason='No current sample.')
        if self.slot.disconnected.value:
            return unavailable
        pair = self.slot.get(self.serial)
        if pair is not None:
            serial, header, payload = pair
            head = json.loads(header)
            require(head['session']==self.session and head['mode']==self.mode)
            self.skipped += serial-self.serial-1
            self.serial = serial
            self.cached = head,payload
        if not self.cached or self.slot.disconnected.value:
            return unavailable
        head,payload = self.cached
        tick = now if now is not None else time.perf_counter_ns()
        elapsed = (tick-head['observed_ns'])/1e6
        # Fresh counters may describe an old presentation. Age is a lower bound
        # from first observation, never a claim of when the source was rendered.
        seen = head['source_first_observed_ns']
        require(elapsed>=0 and (seen is None or 0<=seen<=head['observed_ns']))
        source_age = (tick-seen)/1e6 if seen is not None else None
        info = dict(head,serial=self.serial,control=False,pixels=False,enhanced_reset=None,
                    sampled_age_ms=elapsed,dropped=self.slot.dropped.value,reader_skipped=self.skipped,
                    source_age_min_ms=source_age,source_stale=None if seen is None else source_age>STALE_MS,
                    pose_to_image='unmatched')
        if elapsed>STALE_MS or head['incomplete']:
            return dict(info,status='unavailable',freshness='stale',reason='Expired or incomplete observation.')
        info.update(status='observed',freshness='recent')
        if payload:
            data = MAGIC+payload
            records = read_offers(data,dict(bytes=len(data),records=1,dropped=0,errors=0))
            pose = records.get(head['frame'])
            require(pose is not None and pose['sequence']==head['sequence'] and
                    pose['offered']==head['offer_qpc'] and head['stage']=='native offer')
            damage = {(x['owner'],x['revision']):x['level'] for x in head.get('damage',[])
                      if self.mode in ('synthetic','synthetic-gpu') and x['frame']==pose['frame']
                      and x['sequence']==pose['sequence']
                      and type(x['level']) is int and 0<=x['level']<=3}
            items = []
            for row in pose['instances']:
                key = row['owner_epoch'],row['revision']
                items.append(dict(kind='fragment' if key[0]>=0x80000000 else 'ship',owner=key[0],
                                  revision=key[1],model=row['model'],visible=None,damage=damage.get(key)))
            info.update(camera=camera(pose['camera']),items=items)
        return info


def fixture(channel, session):
    """A temporary local producer for protocol tests. It opens no windows or devices."""
    mirror = PoseMirror(channel,session,'synthetic',1_000_000_000)
    history = ZoomTrace()
    state = dict(generation=1,latestShown=0,repeats=0,transitionPhase=0,hostActive=0,
                 held=0,controlReady=0,width=1920,height=1080,stop=0,error=0)
    matrix = [[int(i==j) for i in range(4)] for j in range(4)]
    roster = []
    for frame in range(1,301):
        if channel.disconnected.value:
            return
        state['latestShown'] = frame
        tick = time.perf_counter_ns()
        if frame==1:
            roster.append(dict(kind='first intact',epoch=1,frame=frame,offered=tick))
        history.observe(dict(frame=frame,sequence=frame,cohort_hash=42,offered=tick,
            camera=(matrix,matrix,(200,30,1720,1020,860,510)),instances=[
                dict(owner_epoch=1,revision=2,model=matrix)]))
        mirror.sample(history,roster,state,damage=[
            dict(owner=1,revision=2,frame=frame,sequence=frame,level=2)])
        time.sleep(1/60)


def worker(channel, session, synthetic):
    # The coordinator has its own lifetime. Client pipe backpressure never blocks a test or cleanup.
    with open(os.devnull,'w',encoding='utf8') as null:
        sys.stdout = sys.stderr = null
        try:
            if synthetic:
                fixture(channel,session)
            else:
                from gameplay_mcp.supervisor import comparison_type
                comparison_type()(channel,session).run()
        finally:
            channel.detach()


class Feed:
    def __init__(self, *, synthetic):
        self.synthetic = synthetic
        self.mode = 'synthetic' if synthetic else 'paired-c'
        self.selector = 'synthetic-counters' if synthetic else 'authorized-local-c'
        self.channel = self.proc = self.reader = None

    def tools(self):
        return [
            tool('list_sources','Show the one operator-selected source.'),
            tool('get_session','Return the selected source and observation status.'),
            tool('start_trial','Start the single locally selected trial once.',
                 {'trial':{'type':'string','enum':[self.selector]}},['trial'],write=True),
            tool('stop_trial','Permanently detach observation. Leave game exit and cleanup to its owner.',
                 READ,['session'],write=True),
            tool('get_trial_report','Current counters and one pose if available. No pixels or input.',
                 READ,['session']),
            tool('wait_for_observation','Return a fresh publication after a serial or explicitly time out.',
                 dict(READ,after={'type':'integer','minimum':0,'maximum':2147483647},
                      timeout_ms={'type':'integer','minimum':1,'maximum':3000}),['session','after','timeout_ms'])]

    def info(self):
        return dict(mode=self.mode,source=self.selector,session=self.reader.session if self.reader else None,
                    control=False,pixels=False,enabled=self.proc is None,stale_ms=STALE_MS,
                    started=self.proc is not None,connected=self.connected(),
                    scope='Coordinator observations only. No live coverage decision or admission measurement.')

    def connected(self):
        return bool(self.reader and not self.channel.disconnected.value and self.proc.is_alive())

    def call(self, name, args):
        if name in ('list_sources','get_session'):
            return response(self.info())
        if name=='start_trial':
            if self.proc or args['trial']!=self.selector:
                return failure('Already used or not the operator-selected trial.')
            ctx = mp.get_context('spawn')
            self.channel = Latest(ctx=ctx)
            token = secrets.token_hex(16)
            self.reader = Reader(self.channel,token,self.mode)
            self.proc = ctx.Process(target=worker,args=(self.channel,token,self.synthetic))
            self.proc.start()
            return response(self.info())
        if not self.connected() or args['session']!=self.reader.session:
            return failure('No matching active session.')
        if name=='stop_trial':
            self.cancel()
            return response(dict(status='detached',game_exit_requested=False))
        if name=='get_trial_report':
            return response(self.reader.current())
        if name=='wait_for_observation':
            end = time.perf_counter()+args['timeout_ms']/1000
            while self.connected() and time.perf_counter()<end:
                sample = self.reader.current()
                if sample.get('freshness')=='recent' and sample['serial']>args['after']:
                    return response(sample)
                time.sleep(.005)
            return failure('No fresh observation before the bound or the source closed.')
        return failure('Unsupported operation.')

    def cancel(self):
        if self.channel:
            self.channel.detach()
        self.reader = None

    def close(self):
        self.cancel()
        if self.proc and self.proc.pid:
            self.proc.join(1)
            if not self.proc.is_alive():
                self.proc.close()


def main():
    if sys.argv[1:]==['--check-c']:
        from gameplay_mcp.supervisor import check
        check()
        return 0
    if sys.argv[1:] not in (['--fixture'],['--authorize-c-observation']):
        return 2
    serve(Feed(synthetic=sys.argv[1]=='--fixture'),sys.stdin.buffer,sys.stdout.buffer)
    return 0


if __name__=='__main__':
    raise SystemExit(main())

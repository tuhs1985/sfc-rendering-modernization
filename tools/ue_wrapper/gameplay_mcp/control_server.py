"""Separate stdio controller for the local test receiver only. No application selection."""
import secrets
from pathlib import Path
import sys
import time

if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from gameplay_mcp.control import Gate, Refused, MAX_ACTIONS, describe, require
from gameplay_mcp.server import READ, FRAME, SESSION
from gameplay_mcp.synthetic_route import Synthetic
from gameplay_mcp.transport import serve, tool, response, failure

MODE = 'synthetic-pair'
REF = dict(READ,mission=FRAME,view=FRAME,frame=FRAME)
ID = dict(type='string',pattern='[A-Za-z0-9_-]{1,48}',maxLength=48)
DISPATCH = dict(REF,arm=SESSION,request=ID)
XY = dict(type='integer',minimum=0,maximum=32766)
POINT = dict(DISPATCH,x=XY,y=XY)
WAIT = dict(READ,after=FRAME,timeout_ms=dict(type='integer',minimum=1,maximum=1200),request=ID)


def options(*values):
    return dict(type='string',enum=list(values))


def command(name,label,schema):
    return tool(name,label,schema,list(schema),write=True)


ACTIONS = [
    command('click_ui','Choose a point inside the synthetic content.',
            dict(POINT,expect=options('menu','battle','target'))),
    command('send_game_key','Use a logical receiver binding.',
            dict(DISPATCH,key=options('pause','target'),expect=options('paused','running','target'))),
    command('drag','Drag less than half a view along each axis.',
            dict(POINT,end_x=XY,end_y=XY,expect=options('orbited'))),
    command('zoom','Scroll one or two steps in the test window.',
            dict(POINT,steps=dict(type='integer',minimum=-2,maximum=2,enum=[-2,-1,1,2]),
                 expect=options('closer','farther')))]
TOOLS = [
    tool('list_sources','Show the single test receiver.'),
    tool('get_session','Check the current isolated trial and limits.'),
    command('start_trial','Start one hidden, isolated test receiver.',dict(trial=options(MODE))),
    command('stop_trial','Release and close the isolated receiver.',READ),
    tool('wait_for_observation','Wait for a fresh synthetic observation and optionally verify an action.',
         WAIT,['session','after','timeout_ms']),
    tool('get_trial_report','Read bounded receipts, independent outcomes and gaps.',READ,['session']),
    command('arm_control','Opt in for one verified synthetic view.',REF),
    command('release_control','Disarm and release. Observation may continue.',READ),
    *ACTIONS]


def counters(d):
    return {key:d[key] for key in ('ups','downs','drags','wheels','held','leaks','errors',
            'point','expired','private','actual_focus')} if d else {}


class ControlApp:
    def __init__(self):
        self.peer = self.gate = self.session = self.final = None
        self.started = False
        self.until = 0

    def tools(self):
        return TOOLS

    def info(self):
        return dict(mode=MODE,session=self.session,gameplay=False,pixels=False,
                    source='Synthetic receiver publications. Foreground simulated.',
                    can_start=not self.started,active=bool(self.peer),max_actions=MAX_ACTIONS,
                    armed=bool(self.peer and self.gate.armed),max_seconds=60)

    def report(self):
        if self.final:
            return self.final
        return dict(self.gate.report(),mode=MODE,gameplay=False,enhanced_reset=None,
                    rendering_status='unavailable',audio=None,route=counters(self.peer.result),
                    source='Synthetic owned test pair only',verified_focus=False)

    def view(self,v):
        age = time.perf_counter_ns()-v.tick
        require(0<=age<=250_000_000)
        return dict(describe(v),age_ms=age/1e6,mode=MODE,gameplay=False,armed=self.gate.armed,
                    control_ready=bool(self.gate.armed and len(self.gate.ledger)<MAX_ACTIONS and not self.gate.pending and
                                       time.perf_counter_ns()>=self.gate.cooldown),
                    source='Receiver state sampled at publication. No SFC pixels.')

    def wait(self,args):
        end = min(self.until,time.perf_counter_ns()+args['timeout_ms']*1_000_000)
        request = args.get('request')
        if request:
            require(request in self.gate.ledger,'No such submission.')
        while time.perf_counter_ns()<end:
            v = self.gate.observe(time.perf_counter_ns())
            if not v:
                return failure('No fresh receiver state.')
            status = self.gate.ledger[request][1]['status'] if request else None
            if status=='unconfirmed':
                return failure('Unconfirmed effect. Check the retained trial report.')
            if v.frame>args['after'] and status in (None,'verified'):
                return response(self.view(v))
            time.sleep(.004)
        self.gate.disarm('Observation timed out')
        return failure('Observation timed out. No automatic retry.')

    def call(self,name,args):
        try:
            if self.peer and (self.peer.closed or self.peer.proc.poll() is not None or
                              time.perf_counter_ns()>=self.until):
                self.close()
            if name in ('list_sources','get_session'):
                return response(self.info())
            if name=='start_trial':
                require(not self.started and args['trial']==MODE,'Trial selector unavailable.')
                self.started = True
                self.session = secrets.token_hex(16)
                self.peer = Synthetic(self.session)
                self.until = time.perf_counter_ns()+60_000_000_000
                self.gate = Gate(self.peer,self.session,self.peer.owner,authorized=True)
                return response(self.info())
            require(self.session and self.session==args.get('session'),'Session mismatch.')
            if self.final and name in ('stop_trial','get_trial_report'):
                return response(self.final)
            require(self.peer and self.gate,'Trial closed.')
            if name=='wait_for_observation':
                return self.wait(args)
            if name=='get_trial_report':
                self.gate.observe(time.perf_counter_ns())
                return response(self.report())
            if name=='arm_control':
                result = self.gate.arm(args,time.perf_counter_ns())
                return response(dict(self.view(self.gate.current),**result))
            if name=='release_control':
                self.gate.disarm('Operator released')
                return response(self.report())
            if name=='stop_trial':
                self.close()
                return response(self.final)
            require(name in {t['name'] for t in ACTIONS})
            return response(self.gate.perform(name,args,time.perf_counter_ns()))
        except Refused as exc:
            return failure(str(exc))

    def cancel(self):
        if self.peer and self.gate:
            self.gate.disarm('Client cancelled')

    def close(self):
        if not self.peer:
            return
        if self.gate:
            self.gate.disarm('Trial closed')
        result = self.peer.close()
        clean = bool(result and result['final'] and not result['held'] and not result['leaks'] and not result['errors']
                     and result['downs']==result['ups'] and self.peer.proc.returncode==0)
        if self.gate:
            self.final = dict(self.report(),route=counters(result),clean=clean)
        self.peer = None


if __name__=='__main__':
    if sys.argv[1:]!=['--isolated-control']:
        raise SystemExit(2)
    serve(ControlApp(),sys.stdin.buffer,sys.stdout.buffer)

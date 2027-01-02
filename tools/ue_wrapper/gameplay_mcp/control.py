"""Source-bound actions. No OS calls. An adapter must check ownership again at delivery."""
from dataclasses import dataclass
import json
import re
import secrets

from .observer import STALE_MS

MAX_ACTIONS = 32
MAX_AGE = STALE_MS*1_000_000
VERIFY_NS = 850_000_000
COOLDOWN_NS = 100_000_000


class Refused(ValueError):
    pass


def require(ok,reason='No matching current view.'):
    if not ok:
        raise Refused(reason)


@dataclass(frozen=True)
class Observation:
    session: str
    owner: tuple                 # checked process lifetimes, never supplied by MCP
    mission: int
    view: int
    frame: int                   # increasing source, never count a repeated presentation
    tick: int                    # source time in perf_counter_ns
    extent: tuple
    content: tuple               # image content in returned pixels
    client: tuple                # same content in presenter client coordinates
    stage: str
    paused: bool
    target: bool
    zoom: int
    orbit: int
    focused: bool
    takeover: bool
    held: bool
    damage: int | None = None

    @property
    def visible_state(self):
        return self.stage,self.paused,self.target,self.zoom,self.orbit,self.damage

    @property
    def context(self):
        return (self.session,self.owner,self.mission,self.view,self.extent,self.content,self.client)


def describe(v):
    return dict(session=v.session,mission=v.mission,view=v.view,frame=v.frame,tick=v.tick,
                extent=list(v.extent),content=list(v.content),orientation='top-left',stage=v.stage,
                paused=v.paused,target=v.target,zoom=v.zoom,orbit=v.orbit,focused=v.focused,damage=v.damage,
                player_priority=v.takeover,held=v.held)


def geometry(v):
    w,h = v.extent
    a,b,r,s = v.content
    x,y,p,q = v.client
    return (all(type(n) is int for n in (*v.extent,*v.content,*v.client)) and
            0<=a<a+r<=w<=32767 and 0<=b<b+s<=h<=32767 and
            0<=x<x+p<=32767 and 0<=y<y+q<=32767)


def position(v,u,t):
    """Map top-left image pixels once. The host handles its own client-to-game transform."""
    a,b,r,s = v.content
    x,y,p,q = v.client
    require(geometry(v) and type(u) is int and type(t) is int and a<=u<a+r and b<=t<b+s,
            'Point is outside the game content.')
    return x+(u-a)*p//r,y+(t-b)*q//s


def action(v,op,args):
    """An allowlist of logical test actions, never caller-provided window messages or keys."""
    expectation = args.get('expect')
    if op=='click_ui':
        require((v.stage,expectation) in (('menu','battle'),('battle','menu'),('battle','target')))
        require(expectation!='target' or not v.target)
        return (('button',*position(v,args['x'],args['y'])),)
    require(v.stage=='battle')
    if op=='send_game_key':
        key = args.get('key')
        require((key=='pause' and expectation==('running' if v.paused else 'paused')) or
                (key=='target' and expectation=='target' and not v.target))
        return (('key',key),)
    if op=='zoom':
        steps = args.get('steps')
        require(type(steps) is int and 1<=abs(steps)<=2 and
                expectation==('closer' if steps>0 else 'farther'))
        return (('wheel',*position(v,args['x'],args['y']),steps),)
    if op=='drag':
        start = position(v,args['x'],args['y'])
        end = position(v,args['end_x'],args['end_y'])
        require(expectation=='orbited' and start!=end and
                all(2*abs(a-b)<=n for a,b,n in zip(start,end,v.client[2:])))
        return (('button',*start),('move',*end))
    raise Refused('Unsupported action.')


def effect(expect,before,after):
    if expect in ('menu','battle'):
        return before.stage!=after.stage==expect
    if after.stage!='battle':
        return False
    if expect in ('paused','running'):
        return before.paused!=after.paused and after.paused==(expect=='paused')
    if expect=='target':
        return not before.target and after.target
    if expect=='orbited':
        return before.orbit!=after.orbit
    if expect=='closer':
        return after.zoom>before.zoom
    return expect=='farther' and after.zoom<before.zoom


class Gate:
    """An exclusive in-memory lease. IDs never roll over and unresolved requests never replay."""
    def __init__(self,route,session,owner,*,authorized=False):
        self.route,self.session,self.owner = route,session,owner
        self.enabled = authorized is True
        self.current = self.start = self.pending = self.token = self.last_verified = None
        self.ledger = {}
        self.cooldown = self.floor = 0
        self.reason = 'Unarmed'
        self.uncertain = False

    @property
    def armed(self):
        return self.token is not None

    def disarm(self,reason):
        active = self.armed or self.pending is not None
        self.token = None
        if self.pending is not None:
            request,before,when = self.pending
            self.ledger[request][1].update(status='unconfirmed',reason=reason)
            self.pending = None
        if active:
            self.reason = reason
            if self.current:
                self.floor = max(self.floor,self.current.frame)
            try:
                if self.route.release() is False:
                    self.uncertain = True
            except Exception:
                self.uncertain = True
        self.start = None

    def _readable(self,v,now):
        return (v and v.session==self.session and v.owner==self.owner and v.frame>0 and
                v.view>0 and v.mission>0 and geometry(v) and 0<=now-v.tick<=MAX_AGE)

    def observe(self,now):
        try:
            v = self.route.read()
        except Exception:
            self.disarm('Observation lost')
            self.uncertain = True
            return None
        old = self.current
        now = max(now,getattr(self.route,'observed_ns',now))
        if not self._readable(v,now) or (old and (old.frame>v.frame or old.tick>v.tick or
                (old.frame==v.frame)!=(old.tick==v.tick) or
                (old.frame==v.frame and old.visible_state!=v.visible_state))):
            self.disarm('Expired or mismatched observation')
            return None
        self.current = v
        if not self.armed:
            return v
        if (v.context!=self.start.context or not v.focused or v.takeover or
                (v.held and not self.pending)):
            self.disarm('Control or view changed')
        elif self.pending:
            request,before,when = self.pending
            entry = self.ledger[request][1]
            if now-when>=VERIFY_NS:
                self.disarm('Effect not observed before bound')
            elif (v.frame>before.frame and v.tick>when and not v.held and
                  effect(entry['expect'],before,v)):
                entry.update(status='verified',verified_frame=v.frame,verified_tick=v.tick)
                self.pending = None
                self.last_verified = request
        return v

    def _match(self,args,now):
        old = self.current
        if not self._readable(old,now):
            self.disarm('Selection expired')
            raise Refused('Select a fresh observation.')
        require(args.get('session')==self.session and
                all(args.get(k)==getattr(old,k) for k in ('mission','view','frame')))
        v = self.observe(now)
        require(v and old.context==v.context and v.focused and not v.held and not v.takeover and
                v.visible_state==old.visible_state)
        return v

    def arm(self,args,now):
        require(self.enabled and not self.armed and not self.uncertain and len(self.ledger)<MAX_ACTIONS,
                'Control is unavailable or already armed.')
        v = self._match(args,now)
        require(args['frame']>self.floor and v.stage in ('menu','battle'))
        self.start = v
        self.reason = None
        self.token = secrets.token_hex(16)
        return dict(arm=self.token,armed=True,frame=v.frame,session=self.session)

    def perform(self,op,args,now):
        request = args.get('request')
        require(args.get('session')==self.session and type(request) is str and
                re.fullmatch('[A-Za-z0-9_-]{1,48}',request))
        fingerprint = json.dumps((op,args),sort_keys=True,allow_nan=False)
        if request in self.ledger:
            signature,entry = self.ledger[request]
            require(signature==fingerprint,'Request identity already used for another command.')
            return dict(entry)
        require(self.armed and args.get('arm')==self.token and len(self.ledger)<MAX_ACTIONS
                and not self.pending and now>=self.cooldown,'Stale grant, busy, capped or rate limited.')
        v = self._match(args,now)
        require(self.armed and v.context==self.start.context)
        steps = action(v,op,args)
        now = max(now,getattr(self.route,'observed_ns',now))
        entry = dict(request=request,action=op,mission=v.mission,view=v.view,
                     requested_frame=args['frame'],dispatch_frame=v.frame,submitted_ns=now,
                     receipt=False,status='submitted',expect=args['expect'],verified_frame=None)
        self.ledger[request] = (fingerprint,entry)
        self.pending = request,v,now
        self.cooldown = now+COOLDOWN_NS
        try:
            entry['receipt'] = self.route.dispatch(v,steps) is True
        except Exception:
            entry['receipt'] = False
        if not entry['receipt']:
            self.disarm('Delivery uncertain')
        return dict(entry)

    def report(self):
        return dict(session=self.session,armed=self.armed,reason=self.reason,
                    last_verified=self.last_verified,release_uncertain=self.uncertain,
                    actions=[dict(x[1]) for x in self.ledger.values()])

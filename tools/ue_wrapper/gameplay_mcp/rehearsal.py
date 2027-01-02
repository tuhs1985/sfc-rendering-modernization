"""Local development rehearsal. Deterministic generated inputs. Never target a real game."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time

if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from gameplay_mcp.client import Client
from gameplay_mcp.synthetic_route import BIN

CENTER = dict(x=320,y=200)
STEPS = (
    ('start','click_ui','battle',CENTER),
    ('pause','send_game_key','paused',dict(key='pause')),
    ('resume','send_game_key','running',dict(key='pause')),
    ('orbit','drag','orbited',dict(x=190,y=190,end_x=270,end_y=160)),
    ('select','send_game_key','target',dict(key='target')),
    ('closer','zoom','closer',dict(CENTER,steps=2)),
    ('maximum','zoom','closer',dict(CENTER,steps=2)),
    ('pull','zoom','farther',dict(CENTER,steps=-2)),
    ('back','zoom','farther',dict(CENTER,steps=-2)),
    ('forfeit','click_ui','menu',dict(x=45,y=45)))
SERVER = Path(__file__).with_name('control_server.py')


def require(ok):
    if not ok:
        raise RuntimeError('Synthetic observation did not advance as expected')


def context(v):
    return {k:v[k] for k in ('session','frame','mission','view')}


def point(v):
    return {k:v[k] for k in ('frame','mission','view','stage','damage','zoom','target','paused','orbit')}


def wait(c,session,after,condition,*,limit=1.2,request=None):
    end = time.monotonic()+limit
    while (time_left := end-time.monotonic())>0:
        args = dict(session=session,after=after,timeout_ms=max(1,min(1200,int(1000*time_left))))
        if request:
            args['request'] = request
        v = c.call('wait_for_observation',**args)
        require(v['mode']=='synthetic-pair' and v['session']==session and v['gameplay'] is False
                and v['frame']>after)
        if condition(v):
            return v
        after = v['frame']
    raise TimeoutError('No action will be repeated')


def run(interrupt):
    arms,marks = [],[]
    with Client([sys.executable,'-I','-B',str(SERVER),'--isolated-control']) as c:
        session = c.call('start_trial',trial='synthetic-pair')['session']
        after = 0
        try:
            for mission in (1,2):
                v = wait(c,session,after,lambda x:x['mission']==mission and x['stage']=='menu')
                boundary = v
                # The turnover image revokes the old lease. Require a new published menu.
                v = wait(c,session,boundary['frame'],lambda x:x['mission']==mission and
                         x['view']==boundary['view'] and x['stage']=='menu')
                require(v['damage']==0 and v['zoom']==5 and not v['armed'])
                v = c.call('arm_control',**context(v))
                token = v['arm']
                arms.append(point(v))
                for label,op,expect,args in STEPS:
                    if not v['control_ready']:
                        v = wait(c,session,v['frame'],lambda x:x['control_ready'])
                    require(v['mission']==mission and v['view']==arms[-1]['view'] and v['armed'])
                    request = f'm{mission}-{label}'
                    submitted = c.call(op,**context(v),request=request,arm=token,expect=expect,**args)
                    require(submitted['receipt'] and submitted['verified_frame'] is None)
                    if interrupt and label=='select':
                        c.send(dict(method='notifications/cancelled',params=dict(requestId=c.seq)))
                        break
                    v = wait(c,session,submitted['dispatch_frame'],lambda x:True,request=request)
                    if label=='maximum':
                        require(v['zoom']==9 and v['target'] and v['damage']==0)
                        marks.append(point(v))
                        v = wait(c,session,v['frame'],lambda x:x['damage']==2)
                        require(v['zoom']==9 and v['mission']==mission and v['target'])
                        marks.append(point(v))
                    if label=='back':
                        require(v['zoom']==5 and v['damage']==2)
                        marks.append(point(v))
                if interrupt:
                    break
                after = v['frame']
        finally:
            final = c.call('stop_trial',session=session)
    final.pop('session')
    return dict(final,interrupted=interrupt,arms=arms,milestones=marks,
                description='Isolated generated events and published receiver state. No game or UE host.')


def passed(result):
    try:
        r = result
        if (not r['clean'] or r['gameplay'] or r['armed'] or r['release_uncertain'] or
                r['enhanced_reset'] is not None or r['route']['held'] or r['route']['leaks']
                or r['route']['errors'] or r['route']['actual_focus'] or not r['route']['private']):
            return False
        stop = r['interrupted']
        count = 1 if stop else 2
        expected = 5 if stop else count*len(STEPS)
        if (len(r['arms'])!=count or len(r['actions'])!=expected or
                len(r['milestones'])!=(0 if stop else count*3)):
            return False
        prior = view = 0
        for i,arm in enumerate(r['arms']):
            if (arm['mission']!=i+1 or arm['view']<=view or arm['frame']<=prior or
                    arm['damage'] or arm['stage']!='menu' or arm['target'] or arm['zoom']!=5):
                return False
            prior,view = arm['frame'],arm['view']
            batch = r['actions'][i*len(STEPS):(i+1)*len(STEPS)]
            for action,(label,op,expect,_) in zip(batch,STEPS):
                if (action['mission']!=i+1 or action['view']!=view or action['action']!=op or
                        action['expect']!=expect or action['request']!=f'm{i+1}-{label}' or
                        not action['receipt'] or not prior<=action['requested_frame']<=action['dispatch_frame']):
                    return False
                if stop and label=='select':
                    return (r['last_verified']=='m1-orbit' and action['status']=='unconfirmed'
                            and action['verified_frame'] is None and r['route']['downs']==5)
                if (action['status']!='verified' or action['verified_frame']<=action['dispatch_frame']
                        or action['verified_tick']<=action['submitted_ns']):
                    return False
                prior = action['verified_frame']
            marks = r['milestones'][3*i:3*i+3]
            if (not all(p['mission']==i+1 and p['view']==view and p['stage']=='battle'
                        and p['target'] and not p['paused'] and p['orbit'] for p in marks)
                    or [(p['damage'],p['zoom']) for p in marks]!=[(0,9),(2,9),(2,5)]
                    or not (batch[6]['verified_frame']<=marks[0]['frame']<marks[1]['frame']
                        <=batch[7]['dispatch_frame']<batch[8]['verified_frame']
                        <=marks[2]['frame']<batch[9]['verified_frame'])):
                return False
        return (r['last_verified']=='m2-forfeit' and r['route']['drags']==2 and
                r['route']['wheels']==8 and r['route']['downs']==r['route']['ups']==12)
    except (KeyError,TypeError,IndexError):
        return False


def main():
    if sys.argv[1:]!=['--synthetic']:
        raise SystemExit(2)
    folder = BIN.parent/'rehearsals'
    folder.mkdir(exist_ok=True)
    for interrupt in (False,True):
        record = run(interrupt)
        record['passed'] = passed(record)
        record['fixture'] = json.loads((BIN/'route.json').read_bytes())
        file = folder/(datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%fZ')+'.json')
        with file.open('x',encoding='utf8') as f:
            json.dump(record,f,separators=(',',':'))
        print(file.name,hashlib.sha256(file.read_bytes()).hexdigest(),record['passed'],
              record['last_verified'],record['route'])
        require(passed(json.loads(file.read_bytes())))


if __name__=='__main__':
    main()

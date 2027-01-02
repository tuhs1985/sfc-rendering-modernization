"""Pure control policy. All callbacks below have zero operating system interaction."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
from gameplay_mcp.control import Gate, Observation, Refused, describe, action, position, MAX_ACTIONS

MS = 1_000_000
KEY = ((345,2314),(278,6809))


def view(**change):
    item = Observation('abc',KEY,1,4,10,600*MS,(640,400),(0,20,640,360),(100,50,1280,720),
                       'menu',False,False,0,0,True,False,False)
    return replace(item,**change)


class Manual:
    def __init__(self):
        self.current = view()
        self.sent = []
        self.releases = 0

    def read(self):
        return self.current

    def dispatch(self, context, steps):
        self.sent.append((context,steps))
        return True

    def release(self):
        self.releases += 1


class Tests(unittest.TestCase):
    def setUp(self):
        self.peer = Manual()
        self.gate = Gate(self.peer,'abc',KEY,authorized=True)
        self.now = 600*MS
        self.base = dict(session='abc',view=4,mission=1,frame=10)
        self.op = dict(self.base,request='button-1',x=320,y=200,expect='battle')

    def arm(self):
        self.gate.observe(self.now)
        self.op['arm'] = self.gate.arm(self.base,self.now)['arm']
        self.assertTrue(self.gate.armed)

    def issue(self, **kwargs):
        return self.gate.perform('click_ui',dict(self.op,**kwargs),self.now)

    def update(self,ms=25,frame=11,**change):
        self.now += ms*MS
        self.peer.current = replace(self.peer.current,frame=frame,tick=self.now,**change)
        self.gate.observe(self.now)

    def test_no_control_without_local_approval_or_exact_offer(self):
        for enable in (None,False,1):
            g = Gate(self.peer,'abc',KEY,authorized=enable)
            g.observe(self.now)
            with self.assertRaises(Refused):
                g.arm(self.base,self.now)
        with self.assertRaises(Refused):
            self.gate.arm(self.base,self.now)
        self.gate.observe(self.now)
        for key,val in [('session','z'),('mission',4),('view',5),('frame',12)]:
            with self.assertRaises(Refused):
                self.gate.arm(dict(self.base,**{key:val}),self.now)
        self.assertEqual(self.peer.sent,[])

    def test_mapping_rejects_bars_outside_and_inexact_numbers(self):
        v = view()
        self.assertEqual(position(v,0,20),(100,50))
        self.assertEqual(position(v,639,379),(1378,768))
        self.assertEqual(position(v,320,200),(740,410))
        for point in [(0,-1),(0,0),(640,78),(120,380),(True,29),(1.1,64)]:
            with self.assertRaises(Refused):
                position(v,*point)
        with self.assertRaises(Refused):
            position(view(content=(0,20,640,392)),19,88)
        with self.assertRaises(Refused):
            position(view(client=(0,0,0,0)),19,88)

    def test_intents_are_small_ordered_and_do_not_contain_raw_codes(self):
        v = view(stage='battle')
        self.assertEqual(action(v,'zoom',dict(x=20,y=90,steps=-2,expect='farther'))[0],
                         ('wheel',140,190,-2))
        self.assertEqual(action(v,'send_game_key',dict(key='pause',expect='paused')),
                         (('key','pause'),))
        self.assertEqual(len(action(v,'drag',dict(x=10,y=25,end_x=90,end_y=28,expect='orbited'))),2)
        for op,args in [('drag',dict(x=10,y=25,end_x=10,end_y=25,expect='orbited')),
                        ('zoom',dict(x=30,y=39,steps=10,expect='closer')),
                        ('zoom',dict(x=30,y=39,steps=1,expect='farther')),
                        ('send_game_key',dict(key='alt',expect='paused')),
                        ('send_game_key',dict(key='pause',expect='running')),
                        ('send_game_key',dict(key='tab',expect='target')),
                        ('system',dict(x=2,y=22,expect='battle'))]:
            with self.assertRaises(Refused):
                action(v,op,args)

    def test_receipt_is_not_an_effect_and_retry_is_read_only(self):
        self.arm()
        self.assertEqual(self.issue()['status'],'submitted')
        self.assertEqual(self.issue()['status'],'submitted')
        self.assertEqual(len(self.peer.sent),1)
        with self.assertRaises(Refused):
            self.issue(x=330)
        with self.assertRaises(Refused):
            self.issue(request='other')
        self.gate.observe(self.now+40*MS)
        self.assertEqual(self.gate.last_verified,None)
        self.update(60,11,stage='battle',held=True)
        self.assertIsNone(self.gate.last_verified)
        self.update(20,12,held=False)
        self.assertEqual(self.gate.last_verified,'button-1')
        self.assertEqual(self.issue()['verified_frame'],12)
        self.assertEqual(len(self.peer.sent),1)
        with self.assertRaises(Refused):
            self.issue(request='obsolete')

    def test_no_new_source_no_confirmation_no_automatic_rearming(self):
        self.arm()
        self.issue()
        self.now += 275*MS
        self.gate.observe(self.now)
        self.assertFalse(self.gate.armed)
        self.assertEqual(self.issue()['status'],'unconfirmed')
        self.assertEqual(self.peer.releases,1)
        old = self.op['arm']
        self.update()
        with self.assertRaises(Refused):
            self.issue(request='unarmed',frame=11)
        grant = self.gate.arm(dict(self.base,frame=11),self.now)
        self.assertNotEqual(old,grant['arm'])
        with self.assertRaises(Refused):
            self.issue(request='obsolete',frame=11)
        self.assertEqual(len(self.peer.sent),1)

    def test_no_assumptions_on_timeout_or_a_delivery_exception(self):
        for ack in (False,None,'timeout'):
            self.setUp()
            self.arm()
            def send_lost(ctx,acts):
                self.peer.sent.append(acts)
                if ack=='timeout':
                    raise TimeoutError('unknown delivery')
                return ack
            self.peer.dispatch = send_lost
            self.assertEqual(self.issue()['status'],'unconfirmed')
            self.assertEqual(self.issue()['status'],'unconfirmed')
            self.assertFalse(self.gate.armed)
            self.assertEqual(len(self.peer.sent),1)
            self.assertEqual(self.peer.releases,1)
        self.setUp()
        self.arm()
        self.issue()
        for i in range(1,12):
            self.update(100,10+i)
        self.assertFalse(self.gate.armed)
        self.assertEqual(self.issue()['status'],'unconfirmed')
        self.assertIsNone(self.gate.last_verified)

    def test_loss_on_either_side_of_delivery(self):
        variants = [dict(focused=False),dict(takeover=True),dict(mission=2),dict(view=5),
                    dict(content=(0,0,640,360)),dict(client=(0,0,123,456)),
                    dict(owner=((345,2314),(278,6810))),dict(session='def'),dict(frame=8)]
        for change in variants:
            for before in (True,False):
                self.setUp()
                self.arm()
                if not before:
                    self.issue()
                self.peer.current=replace(self.peer.current,**change)
                if before:
                    with self.assertRaises(Refused):
                        self.issue()
                else:
                    self.gate.observe(self.now+1)
                    self.assertEqual(self.issue()['status'],'unconfirmed')
                self.assertFalse(self.gate.armed,change)
                self.assertEqual(len(self.peer.sent),0 if before else 1)
                self.assertEqual(self.peer.releases,1)
                self.assertIsNone(self.gate.last_verified)

    def test_stale_submission_releases_and_repeated_source_cannot_claim_an_effect(self):
        self.arm()
        self.now += 270*MS
        with self.assertRaises(Refused):
            self.issue()
        self.assertFalse(self.gate.armed)
        self.assertEqual(self.peer.sent,[])
        self.setUp()
        self.arm()
        self.issue()
        self.update(30,11)
        self.peer.current=replace(self.peer.current,stage='battle')
        self.gate.observe(self.now+1)
        self.assertIsNone(self.gate.last_verified)
        self.assertFalse(self.gate.armed)

    def test_release_without_verified_receiver_retires_the_grant(self):
        self.arm()
        self.peer.release = lambda:False
        self.issue()
        self.gate.disarm('cancel')
        self.assertTrue(self.gate.uncertain)
        self.update()
        with self.assertRaises(Refused):
            self.gate.arm(dict(self.base,frame=11),self.now)
        self.assertEqual(len(self.peer.sent),1)

    def test_capped_session_and_cancellation(self):
        self.arm()
        self.issue()
        self.gate.disarm('cancel')
        self.gate.disarm('again')
        self.assertEqual(self.peer.releases,1)
        self.assertFalse(self.gate.armed)
        self.assertEqual(self.issue()['status'],'unconfirmed')
        self.assertEqual(describe(self.peer.current)['content'],[0,20,640,360])
        self.assertNotIn('owner',describe(self.peer.current))
        self.assertLessEqual(MAX_ACTIONS,64)

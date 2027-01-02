"""Synthetic coordinator controls. No copied game or production sessions."""
import json
import multiprocessing as mp
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
from gameplay_mcp import exchange as x
from gameplay_mcp.observer import PoseMirror
from zoom_timing import ZoomTrace


def publish_child(channel, ready, finish):
    if not channel.put(b'first',b'\x01\x02'):
        raise RuntimeError('Initial publication failed')
    ready.set()
    if not finish.wait(4):
        raise RuntimeError('No completion')


def pose(frame, owner=1, width=1720):
    matrix = [[int(y==z) for y in range(4)] for z in range(4)]
    return dict(frame=frame,offered=frame*123,sequence=frame,cohort_hash=frame,
                camera=(matrix,matrix,(200,30,width,1020,width/2,510)),instances=[
                    dict(owner_epoch=owner,revision=owner,model=matrix)])


class SlotTests(unittest.TestCase):
    def test_owned_slot_crosses_a_real_process_and_sheds_load(self):
        ctx = mp.get_context('spawn')
        slot = x.Latest(128,ctx)
        self.assertIsNone(slot.get())
        started,finish = ctx.Event(),ctx.Event()
        child = ctx.Process(target=publish_child,args=(slot,started,finish))
        child.start()
        try:
            self.assertTrue(started.wait(5))
            self.assertEqual(slot.get(),(1,b'first',b'\x01\x02'))
        finally:
            finish.set()
            child.join(6)
        self.assertEqual(child.exitcode,0)
        child.close()
        with slot.lock:
            self.assertFalse(slot.put(b'busy'))
            self.assertIsNone(slot.get())
        self.assertFalse(slot.put(b'x'*129))
        self.assertEqual(slot.dropped.value,2)
        self.assertEqual(slot.get(),(1,b'first',b'\x01\x02'))
        self.assertTrue(slot.put(b'last'))
        self.assertEqual(slot.get(),(2,b'last',b''))
        slot.detach()
        self.assertFalse(slot.put(b'after'))
        self.assertIsNone(slot.get())

    def test_checked_session_authority(self):
        for trial,prepared,authorized in [('A',True,True),('C',False,True),('C',True,False),
                                           ('B',True,True),('normal',True,True)]:
            with self.subTest(trial=trial), self.assertRaises(ValueError):
                x.Grant(trial,prepared,authorized)
        owner = x.Grant('C',True,True)
        key = owner.claim()
        with self.assertRaises(ValueError):
            owner.claim()
        with self.assertRaises(ValueError):
            owner.bind('wrong',(1,10),(2,23))
        with self.assertRaises(ValueError):
            owner.bind(key,(1,11),(1,11))
        owner.bind(key,(1,20),(2,30))
        self.assertTrue(owner.matches(key,(1,20),(2,30)))
        self.assertFalse(owner.matches(key,(1,21),(2,30)))
        self.assertFalse(owner.matches(key,(1,20),(3,31)))
        with self.assertRaises(ValueError):
            owner.bind(key,(1,20),(2,30))
        owner.retire()
        self.assertFalse(owner.matches(key,(1,20),(2,30)))
        with self.assertRaises(ValueError):
            owner.claim()
        self.assertNotEqual(x.Grant('C',True,True).claim(),key)


class CountMirror(unittest.TestCase):
    def setUp(self):
        self.slot = x.Latest()
        self.trace = ZoomTrace()
        self.events = []
        self.state = dict(generation=1,latestShown=0,repeats=0,transitionPhase=0,hostActive=1,
                          held=0,controlReady=1,width=1920,height=1080,stop=0,error=0)
        self.mirror = PoseMirror(self.slot,'session','isolated',10_000_000)

    def advance(self, frame, owner=1, width=1720):
        self.state['latestShown'] += 1
        self.trace.observe(pose(frame,owner,width))
        self.mirror.sample(self.trace,self.events,self.state)
        msg = self.slot.get()
        return json.loads(msg[1]), msg[2]

    def test_skipped_subscriber_updates_are_separate_from_dropped_publications(self):
        from gameplay_mcp.feed import Reader
        reader = Reader(self.slot,'session','isolated')
        self.events.append(dict(kind='first intact',epoch=1,frame=1,offered=123))
        self.advance(1)
        self.advance(2)
        first = reader.current()
        self.assertEqual((first['reader_skipped'],first['dropped']),(1,0))
        with self.slot.lock:
            self.assertFalse(self.slot.put(b'busy'))
        self.advance(3)
        self.advance(4)
        second = reader.current()
        self.assertEqual((second['reader_skipped'],second['dropped']),(2,1))
        self.assertEqual(reader.current()['reader_skipped'],2)

    def test_menus_retirement_and_fresh_data(self):
        self.events.append(dict(kind='first intact',epoch=1,frame=1,offered=123))
        first, raw = self.advance(1)
        self.assertEqual(first['mission'],1)
        self.assertEqual(first['frame'],1)
        self.assertTrue(raw)
        self.mirror.sample(self.trace,self.events,self.state)
        self.assertEqual(self.slot.get()[0],1)
        self.state['repeats'] = 3
        self.state['transitionPhase'] = 1
        self.mirror.sample(self.trace,self.events,self.state)
        menu = self.slot.get()
        self.assertEqual(menu[2],b'')
        self.assertEqual(json.loads(menu[1])['stage'],'waiting panel')
        self.state['transitionPhase'] = 0
        self.events.append(dict(kind='empty',last_epoch=1,retired_frame=1))
        self.mirror.sample(self.trace,self.events,self.state)
        self.assertIsNone(json.loads(self.slot.get()[1])['mission'])
        self.events.append(dict(kind='first intact',epoch=3,frame=5,offered=615))
        second, raw = self.advance(5,3)
        self.assertEqual(second['mission'],2)
        self.assertGreater(second['view'],first['view'])
        newer,_ = self.advance(6,3,1410)
        self.assertGreater(newer['view'],second['view'])

    def test_stale_and_unrecoverable_poses_do_not_become_current(self):
        self.events.append(dict(kind='first intact',epoch=1,frame=1,offered=123))
        self.advance(1)
        self.state['latestShown'] += 1
        self.mirror.sample(self.trace,self.events,self.state)
        self.assertEqual(self.slot.get()[2],b'')
        self.trace.dropped = 1
        self.mirror.sample(self.trace,self.events,self.state)
        self.assertEqual(json.loads(self.slot.get()[1])['stage'],'incomplete')
        self.assertEqual(self.slot.get()[2],b'')

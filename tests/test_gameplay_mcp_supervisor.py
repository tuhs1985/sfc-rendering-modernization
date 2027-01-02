"""Coordinator observation tests. No live mode, process attachment or real input."""
import json
import os
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
from gameplay_mcp.client import Client
from gameplay_mcp import supervisor, feed
from gameplay_mcp.exchange import Latest
from gameplay_mcp.observer import PoseMirror
from test_gameplay_mcp_observer import pose
from zoom_timing import ZoomTrace


class Supervisor(unittest.TestCase):
    def test_exact_lifetime_and_release(self):
        with supervisor.Lifetime(os.getpid(),Path(sys.executable)) as current:
            pid,tick = current.identity
            self.assertEqual(pid,os.getpid())
            self.assertGreater(tick,0)
            with supervisor.Lifetime(pid,Path(sys.executable)) as again:
                self.assertEqual(again.identity,(pid,tick))
            self.assertTrue(current.alive())
        self.assertFalse(current.alive())
        with self.assertRaises(ValueError):
            supervisor.Lifetime(os.getpid(),Path(sys.executable).with_name('wrong-name.exe'))

    def test_only_exact_development_c_is_eligible(self):
        cfg = dict(supervisor.SELECTION,host='h',observer='o',launcher='l',timing_receipt='r',
                   tactical_pose_capture=True,extent=[1920,1080],pointer_check=False)
        self.assertTrue(supervisor.eligible('C',cfg))
        self.assertTrue(supervisor.eligible('C',dict(cfg,extent=(1920,1080))))
        for extent in ([640,360],[1080,1920],True,1920,'1920x1080',[1920.0,1080]):
            self.assertFalse(supervisor.eligible('C',dict(cfg,extent=extent)),extent)
        self.assertFalse(supervisor.eligible('A',cfg))
        for key in ('host','timing_receipt','tactical_pose_capture',*supervisor.SELECTION):
            self.assertFalse(supervisor.eligible('C',dict(cfg,**{key:False})),key)
        self.assertFalse(supervisor.eligible('C',dict(cfg,pointer_check=True)))

    def test_observer_only_fixture_explicit_path(self):
        with Client([sys.executable,'-I','-B',str(Path(feed.__file__).resolve()),'--fixture']) as client:
            listed = {a['name'] for a in client.request('tools/list',{})['tools']}
            self.assertNotIn('arm_control',listed)
            self.assertNotIn('open_recording',listed)
            info = client.call('start_trial',trial='synthetic-counters')
            self.assertEqual(info['mode'],'synthetic')
            token = info['session']
            with self.assertRaises(ValueError):
                client.call('start_trial',trial='synthetic-counters')
            with self.assertRaises(ValueError):
                client.call('get_trial_report',session='different')
            first = client.call('wait_for_observation',session=token,after=0,timeout_ms=2000)
            self.assertTrue(first['sequence']>0)
            current = client.call('get_trial_report',session=token)
            self.assertEqual(current['mode'],'synthetic')
            self.assertFalse(current['pixels'])
            self.assertFalse(current['control'])
            self.assertIsNone(current['enhanced_reset'])
            self.assertEqual(current['items'][0]['kind'],'ship')
            self.assertEqual(current['items'][0]['damage'],2)
            reply = client.call('stop_trial',session=token)
            self.assertEqual(reply['status'],'detached')
            with self.assertRaises(ValueError):
                client.call('get_trial_report',session=token)

    def test_reject_old_samples_and_wrong_identity(self):
        slot = Latest()
        trace = ZoomTrace()
        trace.observe(pose(1))
        mirror = PoseMirror(slot,'token','synthetic',10_000_000)
        state = dict(generation=1,latestShown=4,repeats=0,transitionPhase=0,hostActive=1,
                     held=0,controlReady=1,width=1920,height=1080,stop=0,error=0)
        mirror.sample(trace,[dict(kind='first intact',epoch=1)],state)
        reader = feed.Reader(slot,'token','synthetic')
        self.assertIsNotNone(reader.current()['camera'])
        with self.assertRaises(ValueError):
            feed.Reader(slot,'other','synthetic').current()
        old = reader.current(now=time.perf_counter_ns()+500_000_000)
        self.assertEqual(old['freshness'],'stale')
        self.assertNotIn('items',old)
        self.assertNotIn('camera',old)
        slot.detach()
        self.assertEqual(reader.current()['status'],'unavailable')

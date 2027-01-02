"""Replay captured host states without attaching to a window or granting any control."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
from gameplay_mcp import catalog
from gameplay_mcp.exchange import Latest
from gameplay_mcp.feed import Reader
from gameplay_mcp.observer import PoseMirror
from zoom_timing import ZoomTrace

SESSIONS = ROOT/'artifacts/engine-pairing/session'
CASES = """
20261231-093359-641347-input
20261231-093401-979863-switch
20261231-093422-076916-framed
20261231-093032-292567-first
20261231-093110-989235-first-recover
20261231-102225-017254-first-takeover
20261231-102232-323449-first-shutdown
20261231-102239-649340-first-gap
20261231-102306-227012-first-gap-timeout
20261231-102257-936534-first-gap-idle
20261231-102326-563868-first-gap-cancel
20261231-102336-873981-first-gap-close
20261231-102347-150214-first-gap-exit
""".split()
DIGEST = 'b48e85ddc3078c93d2934c27d83b8d6f3d627c0139f7ea7d022e316f4f58b89b'


def observer():
    channel = Latest()
    trace = ZoomTrace()
    mirror = PoseMirror(channel,'test','paired-c',10_000_000)
    reader = Reader(channel,'test','paired-c')
    def see(state):
        mirror.sample(trace,[],state)
        return reader.current()
    return see


class ReplayRoute(unittest.TestCase):
    def test_focus_can_leave_and_return_without_new_pixels(self):
        from unittest.mock import patch
        see = observer()
        state = dict(latestShown=1,generation=1,transitionPhase=0,hostActive=1,held=0,
                     width=1920,height=1080,controlReady=1,error=0,stop=0,repeats=0)
        with patch('time.perf_counter_ns') as stamp:
            stamp.return_value = 1_000_000_000
            first = see(state)
            stamp.return_value += 2_000_000
            away = see(dict(state,hostActive=0,controlReady=0))
            stamp.return_value += 300_000_000
            back = see(dict(state,repeats=79))
            self.assertLess(first['view'],away['view'])
            self.assertLess(away['view'],back['view'])
            self.assertEqual(back['sampled_age_ms'],0)
            self.assertFalse(back['source_changed'])
            self.assertEqual(back['source_age_min_ms'],302)
            self.assertTrue(back['source_stale'])
            self.assertFalse(back['control'])
            stamp.return_value += 1_000_000
            held = see(dict(state,held=1,repeats=80))
            self.assertGreater(held['serial'],back['serial'])
            self.assertTrue(held['held'])
            release = see(dict(state,repeats=81,inputReleases=1))
            self.assertGreater(release['view'],held['view'])
            self.assertTrue(release['source_stale'])
            fresh = see(dict(state,latestShown=2,repeats=82,inputReleases=1))
            self.assertFalse(fresh['source_stale'])
            self.assertEqual(fresh['source_age_min_ms'],0)
            self.assertFalse(fresh['control'])


@unittest.skipUnless(all((SESSIONS/n/'session.json').exists() for n in CASES),'Retained UE package evidence')
class SavedHost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = {n:(SESSIONS/n/'session.json').read_bytes() for n in CASES}
        if catalog.signature(data)!=DIGEST:
            raise AssertionError('Retained host observations changed')
        cls.control = {n[23:]:json.loads(raw) for n,raw in data.items()}

    def test_packaged_transition_and_focus_truth(self):
        import paired_game,proof,stage_present
        package = proof.verify_package()
        plugin = stage_present.receipt()[0]
        self.assertEqual(len(self.control),13)
        for mode,d in self.control.items():
            with self.subTest(mode=mode):
                self.assertEqual(d['mode'],mode)
                self.assertEqual((d['receipt'],d['observer']),(package,plugin))
                self.assertTrue(d['passed'] and d['timing']['complete'] and paired_game.handoff_proven(d))
                if mode.startswith('first-gap'):
                    self.assertTrue(paired_game.transition_proven(d))
                if mode in ('input','switch','first-recover'):
                    self.assertEqual([d['input'][k] for k in ('testUp','testDrag','testWheel','inputReleases')],
                                     [2,1,1,2])
                self.assertEqual((d['host_exit'],d['native_exit'],d['final']['held'],d['final']['inputError']),
                                 (0,0,0,0))
                see = observer()
                before = see(d['before_stop'])
                if mode in ('first-shutdown','first-takeover','first-gap-idle'):
                    self.assertEqual(before['status'],'unavailable')
                last = see(d['final'])
                self.assertEqual(last['status'],'unavailable')
                self.assertFalse(last['control'])

    def test_returning_image_is_not_a_control_grant(self):
        d = self.control['first-gap']
        see = observer()
        # Replay only exact transition fields. Geometry comes from the fixture extent.
        blocked = []
        for e in d['transition_events']:
            state = dict(latestShown=e['source'],held=e['held'],hostActive=e['host_active'],
                         controlReady=e['ready'],transitionPhase=e['transitionPhase'],
                         transitionCount=e['transitionCount'],transitionResumed=e['transitionResumed'],
                         width=d['extent'][0],height=d['extent'][1],generation=1,error=0,stop=0,repeats=0)
            info = see(state)
            blocked.append(info['source_image'])
            self.assertFalse(info['control'] or info['input_route_ready'])
            self.assertIsNone(info['frame'])
            self.assertIsNone(info['mission'])
            self.assertEqual(info['transition_phase'],e['transitionPhase'])
            self.assertEqual(info['transition_count'],e['transitionCount'])
        self.assertEqual(blocked,[100,101,102])
        resumed = see(d['before_stop'])
        self.assertTrue(resumed['input_route_ready'])
        self.assertGreater(resumed['view'],info['view'])
        self.assertFalse(resumed['control'])
        self.assertNotIn('camera',resumed)

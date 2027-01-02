"""Exercise real paired input code on dedicated, invisible test receivers only."""
from pathlib import Path
import os
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
from gameplay_mcp import synthetic_route as r
from gameplay_mcp.control import Gate, Refused


@unittest.skipUnless(r.EXE.is_file(),'Build the isolated Windows route fixture first')
class LocalWindows(unittest.TestCase):
    def setUp(self):
        self.peer = r.Synthetic(fault_checks=True)
        self.addCleanup(self.peer.close)
        self.peer.read()
        self.g = Gate(self.peer,'local',self.peer.owner,authorized=True)

    def command(self,op='click_ui',**params):
        snap = self.g.observe(time.perf_counter_ns())
        self.assertIsNotNone(snap)
        cmd = dict(session='local',mission=snap.mission,view=snap.view,frame=snap.frame)
        auth = self.g.arm(cmd,time.perf_counter_ns())
        # Arming rechecks the view. Use that frame even if a publication intervened.
        return self.g.perform(op,dict(cmd,frame=auth['frame'],arm=auth['arm'],request='id',**params),
                              time.perf_counter_ns())

    def test_menu_effect_received_by_the_scaled_target(self):
        self.assertNotEqual(self.peer.proc.pid,os.getpid())
        call = self.command(x=320,y=200,expect='battle')
        self.assertEqual(call['status'],'submitted')
        self.assertTrue(call['receipt'])
        self.assertFalse(self.g.last_verified)
        for _ in range(20):
            time.sleep(.012)
            self.g.observe(time.perf_counter_ns())
            if self.g.last_verified:
                break
        self.assertEqual(self.g.last_verified,'id')
        d = self.peer.audit()
        self.assertEqual(d['point'],[960,540])
        self.assertEqual((d['ups'],d['downs'],d['held'],d['leaks']),(1,1,0,0))
        self.assertTrue(d['private'])
        self.assertFalse(d['actual_focus'])

    def test_original_owner_expires_held_controls_when_caller_hangs(self):
        self.peer.probe('battle')
        self.command('drag',x=180,y=216,end_x=239,end_y=175,expect='orbited')
        time.sleep(.32)
        audit = self.peer.audit()
        self.assertEqual([audit[x] for x in ('downs','ups','drags','held','leaks')],[1,1,1,0,0])
        self.assertEqual(audit['point'],[717,465])
        self.assertTrue(audit['expired'])
        self.assertFalse(self.g.observe(time.perf_counter_ns()).focused)
        self.assertFalse(self.g.armed)

    def test_cancel_focus_takeover_changed_view_peer_loss_and_new_mission(self):
        for signal in ('focus','takeover','resize','mission','disconnect','cancel'):
            with self.subTest(signal=signal):
                if signal!='focus':
                    self.peer.close()
                    self.setUp()
                self.peer.probe('battle')
                self.peer.probe('long')
                self.command('send_game_key',key='pause',expect='paused')
                self.assertEqual(self.peer.audit()['held'],1)
                if signal=='cancel':
                    self.g.disarm('cancel')
                else:
                    self.peer.probe(signal)
                    self.g.observe(time.perf_counter_ns())
                self.assertFalse(self.g.armed)
                self.assertEqual(self.g.report()['actions'][0]['status'],'unconfirmed')
                audit = self.peer.audit()
                self.assertEqual([audit[x] for x in ('downs','ups','held','leaks')],[1,1,0,0])
                self.assertFalse(self.g.uncertain)

    def test_lost_reply_cannot_become_a_release_or_a_fresh_observation(self):
        self.peer.probe('long')
        receive = self.peer._receive
        def drop_reply(timeout):
            # The outgoing click reached the pipe, but the reply was never consumed.
            self.peer._receive = receive
            raise TimeoutError
        view = self.peer.read()
        self.peer._receive = drop_reply
        with self.assertRaises(TimeoutError):
            self.peer.dispatch(view,(('button',740,410),))
        self.assertTrue(self.peer.closed)
        with self.assertRaises(BrokenPipeError):
            self.peer.read()
        end = self.peer.close()
        self.assertTrue(end['final'])
        self.assertEqual([end[k] for k in ('held','leaks','downs','ups')],[0,0,1,1])
        self.assertEqual(self.peer.proc.returncode,0)

    def test_receiver_lease_expires_without_a_command_or_eof(self):
        self.peer.probe('battle')
        self.peer.probe('long')
        self.command('send_game_key',key='pause',expect='paused')
        self.peer.probe('expire')
        self.assertEqual(self.peer.proc.wait(timeout=2),0)
        self.assertFalse(self.peer.proc.stdin.closed)
        end = self.peer.close()
        self.assertTrue(end['final'])
        self.assertEqual([end[k] for k in ('held','leaks','downs','ups')],[0,0,1,1])

    def test_eof_independently_releases_held_client(self):
        self.peer.probe('battle')
        self.peer.probe('long')
        self.command('send_game_key',key='pause',expect='paused')
        final = self.peer.close()
        self.assertEqual((final['held'],final['leaks'],final['downs'],final['ups']),(0,0,1,1))
        self.assertEqual(self.peer.proc.returncode,0)

    def test_receiver_may_accept_the_event_without_the_view_ever_changing(self):
        self.peer.probe('ignore')
        result = self.command(x=320,y=200,expect='battle')
        self.assertTrue(result['receipt'])
        deadline = time.monotonic()+1.5
        while self.g.armed and time.monotonic()<deadline:
            self.g.observe(time.perf_counter_ns())
            time.sleep(.01)
        self.assertEqual(self.g.report()['actions'][0]['status'],'unconfirmed')
        self.assertEqual(self.peer.audit()['downs'],1)
        self.assertIsNone(self.g.last_verified)

    def test_frozen_image_while_still_receiving_stops_proof(self):
        self.peer.probe('freeze')
        call = self.command(x=320,y=200,expect='battle')
        self.assertTrue(call['receipt'])
        for _ in range(9):
            time.sleep(.012)
            self.g.observe(time.perf_counter_ns())
        self.assertEqual(self.peer.audit()['ups'],1)
        self.assertTrue(self.g.armed)
        self.assertIsNone(self.g.last_verified)
        time.sleep(.19)
        self.g.observe(time.perf_counter_ns())
        self.assertFalse(self.g.armed)
        self.assertEqual(self.g.report()['actions'][0]['status'],'unconfirmed')

    def test_a_background_or_retired_view_never_reaches_the_sink(self):
        initial = self.peer.read()
        self.peer.probe('focus')
        self.assertFalse(self.peer.dispatch(initial,(('button',740,410),)))
        self.peer.probe('resume')
        self.assertFalse(self.peer.dispatch(initial,(('button',740,410),)))
        self.assertEqual(self.peer.audit()['downs'],0)
        self.assertEqual(self.peer.audit()['leaks'],0)

"""A process per synthetic MCP session. The normal session and recordings stay observation-only."""
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT/'tools/ue_wrapper/gameplay_mcp'
sys.path.insert(0,str(FOLDER.parent))
from gameplay_mcp.client import Client
from gameplay_mcp.synthetic_route import EXE
from gameplay_mcp.transport import Protocol
from gameplay_mcp.control_server import ControlApp


class Authorization(unittest.TestCase):
    def test_default_observers_do_not_advertise_actions(self):
        from gameplay_mcp.server import ReplayApp
        from gameplay_mcp.feed import Feed
        from gameplay_mcp.gpu_server import GpuApp
        for app in [ReplayApp(),Feed(synthetic=True),Feed(synthetic=False),GpuApp()]:
            try:
                ops = {t['name'] for t in app.tools()}
                self.assertFalse(ops & {'click_ui','arm_control','drag','send_game_key','zoom'})
            finally:
                app.close()

    def test_bad_schemas_never_boot_a_fixture(self):
        app = ControlApp()
        p = Protocol(app)
        p.stage = 'ready'
        for op, args in [('start_trial',dict(trial='authorized-local-c')),
                         ('start_trial',dict(trial='synthetic-pair',alternate_window=1)),
                         ('click_ui',dict(session='a',x=True,y=10)),
                         ('send_game_key',dict(key='escape')),('zoom',dict(steps=99)),
                         ('connect_game',dict(pid=999))]:
            msg = dict(jsonrpc='2.0',method='tools/call',id=2,params=dict(name=op,arguments=args))
            self.assertEqual(p.handle(msg)['error']['code'],-32602)
            self.assertIsNone(app.peer)
        app.close()


def context(v):
    return {k:v[k] for k in ('session','mission','view','frame')}


@unittest.skipUnless(EXE.is_file(),'Build synthetic route first')
class DevelopmentClient(unittest.TestCase):
    def setUp(self):
        cmd = [sys.executable,'-I','-B',str(FOLDER/'control_server.py'),'--isolated-control']
        self.client = self.enterContext(Client(cmd))
        self.start = self.client.call('start_trial',trial='synthetic-pair')
        self.session = self.start['session']
        self.anchor = self.client.call('wait_for_observation',session=self.session,after=0,timeout_ms=900)
        self.grant = self.client.call('arm_control',**context(self.anchor))
        self.id = 'menu-01'
        self.cmd = dict(context(self.grant),request=self.id,arm=self.grant['arm'],
                        x=320,y=200,expect='battle')

    def test_single_click_and_replay_does_not_act(self):
        c = self.client
        receipt = c.call('click_ui',**self.cmd)
        self.assertTrue(receipt['receipt'])
        self.assertEqual(receipt['status'],'submitted')
        update = c.call('wait_for_observation',session=self.session,after=receipt['dispatch_frame'],
                        request=self.id,timeout_ms=950)
        self.assertEqual(update['stage'],'battle')
        self.assertGreater(update['frame'],receipt['dispatch_frame'])
        self.assertEqual(c.call('click_ui',**self.cmd)['status'],'verified')
        with self.assertRaises(ValueError):
            c.call('click_ui',**dict(self.cmd,x=120))
        report = c.call('get_trial_report',session=self.session)
        self.assertEqual(report['route']['downs'],1)
        self.assertEqual(report['route']['ups'],1)
        self.assertEqual(report['route']['leaks'],0)
        self.assertEqual(report['last_verified'],self.id)
        self.assertFalse(report['gameplay'])
        self.assertIsNone(report['enhanced_reset'])
        final = c.call('stop_trial',session=self.session)
        self.assertTrue(final['clean'])
        self.assertEqual(final['route']['held'],0)
        with self.assertRaises(ValueError):
            c.call('start_trial',trial='synthetic-pair')

    def test_cancel_command_revokes_without_losing_the_record(self):
        c = self.client
        c.call('click_ui',**self.cmd)
        c.send(dict(method='notifications/cancelled',params={'requestId':c.seq}))
        r = c.call('get_trial_report',session=self.session)
        self.assertEqual(r['actions'][0]['status'],'unconfirmed')
        self.assertIsNone(r['last_verified'])
        self.assertFalse(r['armed'])
        self.assertEqual(r['route']['held'],0)
        self.assertEqual(c.call('click_ui',**self.cmd)['status'],'unconfirmed')
        self.assertEqual(r['route']['downs'],1)

    def test_valid_click_on_empty_menu_stops_sequence(self):
        c = self.client
        c.call('click_ui',**dict(self.cmd,x=50,y=340))
        with self.assertRaises(ValueError):
            c.call('wait_for_observation',session=self.session,after=self.anchor['frame'],
                   request=self.id,timeout_ms=200)
        report = c.call('get_trial_report',session=self.session)
        self.assertEqual(report['actions'][0]['status'],'unconfirmed')
        self.assertFalse(report['armed'])
        self.assertIsNone(report['last_verified'])
        self.assertEqual(report['route']['downs'],1)

    def test_no_scope_extensions_and_age_enforced(self):
        c = self.client
        for args in [dict(self.cmd,session='other'),dict(self.cmd,x=-1),dict(self.cmd,y=6),
                     dict(self.cmd,arm='stale'),dict(self.cmd,cmd='not allowed')]:
            with self.assertRaises(ValueError):
                c.call('click_ui',**args)
        time.sleep(.3)
        with self.assertRaises(ValueError):
            c.call('click_ui',**self.cmd)
        result = c.call('get_trial_report',session=self.session)
        self.assertEqual(result['route']['downs'],0)
        self.assertFalse(result['armed'])

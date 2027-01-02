"""Read complete reports through a fresh client, including no-write and no-launch checks."""
from pathlib import Path
import json
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
from gameplay_mcp import catalog
from gameplay_mcp.client import Client, SERVER


GUARDED = r"""
import os, runpy, sys
def refuse(event,args):
    if (event.startswith(('socket.','subprocess.','winreg.Set','winreg.Create','winreg.Delete')) or
        event in ('os.mkdir','os.remove','os.unlink','os.system','os.rename','os.startfile','os.rmdir') or
        event=='open' and (args[2] & (os.O_RDWR|os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_APPEND)) or
        event=='import' and args[0] in ('inspector_mcp','development_mcp','coordinator')):
        os._exit(90)
sys.addaudithook(refuse)
sys.argv=sys.argv[1:]
runpy.run_path(sys.argv[0],run_name='__main__')
"""


class OfflineRoundtrip(unittest.TestCase):
    def test_discovery_in_a_read_only_peer(self):
        with Client([sys.executable,'-I','-B','-c',GUARDED,str(SERVER)]) as client:
            tools = client.request('tools/list',{})['tools']
            self.assertTrue(all(x['annotations']['readOnlyHint'] for x in tools))
            self.assertFalse(client.call('list_sources')['live'])

    def test_real_inspector_remains_independent_during_replay(self):
        inspector = ROOT/'tools/model_inspector/inspector_mcp.py'
        probes = [('initialize',dict(protocolVersion='2025-11-25')),('tools/list',{}),
                  ('tools/call',dict(name='get_state',arguments={}))]
        data = b''.join(json.dumps(dict(jsonrpc='2.0',method=m,id=i,params=args)).encode()+b'\n'
                        for i,(m,args) in enumerate(probes,1))
        with Client([sys.executable,'-I','-B','-c',GUARDED,str(SERVER)]) as c:
            before = c.call('get_session')
            if catalog.present(catalog.APPROVED['missions-005']):
                before = c.call('open_recording',source='missions-005')
            alternate = subprocess.run([sys.executable,'-I','-B','-c',GUARDED,str(inspector)],
                            input=data,cwd=ROOT,timeout=10,capture_output=True,check=True)
            hello,tools,state = (json.loads(r)['result'] for r in alternate.stdout.splitlines())
            self.assertEqual(hello['serverInfo']['name'],'sfc-inspector')
            names = {t['name'] for t in tools['tools']}
            self.assertIn('load_model',names)
            self.assertIn('capture_render',names)
            self.assertFalse(names & {t['name'] for t in c.request('tools/list',{})['tools']})
            self.assertFalse(json.loads(state['content'][0]['text'])['open'])
            self.assertEqual(c.call('get_session'),before)

    @unittest.skipUnless(all(catalog.present(x) for x in catalog.APPROVED.values()),'Local recordings')
    def test_closed_evidence_session_and_frame_selection(self):
        with Client([sys.executable,'-I','-B','-c',GUARDED,str(SERVER)]) as client:
            old = None
            for key in catalog.APPROVED:
                info = client.call('open_recording',source=key)
                token = info['session']
                if old:
                    with self.assertRaisesRegex(ValueError,'current session'):
                        client.call('get_trial_report',session=old)
                self.assertEqual(client.call('get_session'),info)
                report = client.call('get_trial_report',session=token)
                self.assertEqual(report['source'],key)
                if key=='missions-005':
                    first = client.call('get_visible_ships',session=token,frame=2288)
                    self.assertEqual(first['native_interval']['ordinal'],2854)
                    self.assertIsNone(first['offer_qpc'])
                    self.assertNotIn('native_interval',client.call('get_camera',session=token,frame=2140))
                if key=='packaged-first':
                    self.assertFalse(report['gameplay'])
                    self.assertEqual(len(report['patches']),8)
                    self.assertIsNone(client.call('get_game_frame',session=token,image=1)['pixels'])
                    old = token
                    continue
                frame = report['first_offer_frame']
                self.assertEqual(client.call('get_camera',session=token,frame=frame)['mission'],1)
                self.assertIsNone(client.call('get_game_frame',session=token,image=1)['pixels'])
                self.assertTrue(client.call('get_visible_ships',session=token,frame=frame)['items'])
                self.assertIn('qpc',client.call('get_performance',session=token,frame=frame))
                old = token
        with Client() as client:
            with self.assertRaisesRegex(ValueError,'current session'):
                client.call('get_trial_report',session=old)

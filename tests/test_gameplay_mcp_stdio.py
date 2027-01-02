"""Exercise the local SFC protocol in its own process. No game or registered client."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT/'tools/ue_wrapper/gameplay_mcp/server.py'
VERSION = '2025-11-25'


def invoke(name, **args):
    return ('tools/call', {'name': name, 'arguments': args})


def wire(*calls, start=True):
    batch = []
    if start:
        batch = [{'jsonrpc':'2.0', 'id':0, 'method':'initialize', 'params':{
            'protocolVersion':VERSION, 'clientInfo':{'name':'sfc_test','version':'1'}, 'capabilities':{}}},
                 {'jsonrpc':'2.0', 'method':'notifications/initialized'}]
    batch.extend(dict(jsonrpc='2.0', id=i+1, method=name, params=args)
                 for i, (name, args) in enumerate(calls))
    payload = b''.join(json.dumps(x).encode()+b'\n' for x in batch)
    proc = subprocess.run([sys.executable,'-I','-B',str(SERVER)], input=payload, cwd=ROOT,
                          capture_output=True, timeout=30)
    if proc.returncode or proc.stderr:
        raise AssertionError((proc.returncode,proc.stderr[:640]))
    replies = [json.loads(line) for line in proc.stdout.splitlines()]
    if [r.get('id') for r in replies] != list(range(0 if start else 1,len(calls)+1)):
        raise AssertionError('Missing, extra or reordered stdio replies')
    return replies


class LocalProtocol(unittest.TestCase):
    def test_transport_and_discovery(self):
        hello,listing,sources,current,pong = wire(('tools/list',{}),invoke('list_sources'),
                                                 invoke('get_session'),('ping',{}))
        self.assertEqual(hello['result']['protocolVersion'], VERSION)
        self.assertEqual(hello['result']['serverInfo']['name'], 'sfc-gameplay')
        tools = listing['result']['tools']
        self.assertTrue(all(x['inputSchema']['additionalProperties'] is False for x in tools))
        self.assertTrue({'open_recording','get_game_frame','get_trial_report'} <= {x['name'] for x in tools})
        self.assertFalse({'click_ui','start_trial','arm_control','send_game_key'} & {x['name'] for x in tools})
        catalog = sources['result']['structuredContent']
        self.assertIn('native-b', [x['id'] for x in catalog['sources']])
        self.assertFalse(catalog['control'])
        self.assertIsNone(current['result']['structuredContent']['session'])
        self.assertEqual(pong['result'],{})

    def test_reject_unknown_arguments_tools_and_requests(self):
        replies = wire(invoke('open_recording',source='../'),
                       invoke('open_recording',source='native-b',path='C:/'),
                       invoke('get_camera',frame=True,session='old'),
                       invoke('click_ui',x=3,y=2),('run_game',{}),invoke('get_session'))
        self.assertEqual([r['error']['code'] for r in replies[1:6]],[-32602]*4+[-32601])
        self.assertIsNone(replies[-1]['result']['structuredContent']['session'])
        self.assertIn('error',wire(('tools/list',{}),start=False)[0])

    def test_bounded_parser_recovers_without_echoing_input(self):
        payload = (b'{' + b'X'*50000 + b'}\n' +
                   b'{"jsonrpc":"2.0","id":11,"method":"ping","method":"ping"}\n' +
                   b'{"jsonrpc":"2.0","id":12,"method":"ping"}\n')
        proc = subprocess.run([sys.executable,'-I','-B',str(SERVER)],input=payload,
                              cwd=ROOT,capture_output=True,timeout=10,check=True)
        self.assertNotIn(b'XXXX',proc.stdout)
        first, second, last = [json.loads(x) for x in proc.stdout.splitlines()]
        self.assertIn('error',first)
        self.assertIn('error',second)
        self.assertEqual(last['result'],{})

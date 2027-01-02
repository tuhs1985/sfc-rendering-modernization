"""Small development client. Start a fresh stdio peer, inspect one recording and exit."""
import argparse
import json
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
import threading

HERE = Path(__file__).resolve().parent
SERVER = HERE/'server.py'


class Client:
    """One outstanding request. Never resend an action on timeout."""
    def __init__(self, command=None):
        self.command = command or [sys.executable,'-I','-B',str(SERVER)]
        self.responses = Queue(maxsize=4)
        self.seq = 0

    def _read(self):
        try:
            while line := self.proc.stdout.readline(1024*1024+1):
                if not line.endswith(b'\n'):
                    break
                self.responses.put_nowait(line)
        finally:
            self.responses.put_nowait(None)

    def __enter__(self):
        self.proc = subprocess.Popen(self.command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                     cwd=HERE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        self.reader = threading.Thread(target=self._read,daemon=True)
        self.reader.start()
        try:
            hello = self.request('initialize',dict(protocolVersion='2025-11-25',
                         capabilities={},clientInfo=dict(name='sfc-trial-reader',version='1')))
            if (hello.get('protocolVersion')!='2025-11-25' or
                    hello['serverInfo']['name']!='sfc-gameplay' or 'tools' not in hello['capabilities']):
                raise ValueError('Different server')
            self.send(dict(method='notifications/initialized'))
            return self
        except BaseException:
            self.__exit__(*sys.exc_info())
            raise

    def send(self, data):
        self.proc.stdin.write(json.dumps(dict(jsonrpc='2.0',**data),allow_nan=False).encode()+b'\n')
        self.proc.stdin.flush()

    def request(self, method, params, timeout=25):
        self.seq += 1
        self.send(dict(id=self.seq,method=method,params=params))
        try:
            raw = self.responses.get(timeout=timeout)
        except Empty as exc:
            raise TimeoutError('Server did not reply in time') from exc
        if not raw:
            raise ValueError('Peer closed without reply')
        reply = json.loads(raw)
        if reply.get('jsonrpc')!='2.0' or reply.get('id')!=self.seq or 'result' not in reply:
            raise ValueError('Invalid request or unexpected response')
        return reply['result']

    def call(self, name, **args):
        value = self.request('tools/call',dict(name=name,arguments=args))
        if value.get('isError'):
            raise ValueError(value['structuredContent']['reason'])
        return value['structuredContent']

    def __exit__(self, error, *rest):
        try:
            try:
                self.proc.stdin.close()
            except BrokenPipeError:
                pass
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=5)
            self.reader.join(2)
        finally:
            self.proc.stdout.close()
        if error is None and self.proc.returncode:
            raise RuntimeError('Gameplay reader did not exit cleanly')


def replay(source):
    with Client() as client:
        opened = client.call('open_recording',source=source)
        session = opened['session']
        result = client.call('get_trial_report',session=session)
        if result['session']!=session or result['source']!=source or result['mode']!='recorded':
            raise ValueError('Wrong recording')
        return result


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',nargs='?',help='Approved source ID, omit to list')
    args = cli.parse_args()
    if args.source:
        report = replay(args.source)
    else:
        with Client() as client:
            report = client.call('list_sources')
    print(json.dumps(report,indent=2))

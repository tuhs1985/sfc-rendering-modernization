"""Development-only client/launcher for Epic's existing Unreal MCP server.

No custom server, game launch, package edit, asset import or profile write.
"""
import argparse
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
ENGINE = Path('C:/Project/Dependencies/UE_5.8')
PORT = 18058
URL = f'http://127.0.0.1:{PORT}/mcp'
OUTPUT = ROOT / 'artifacts/ue-foundation/mcp-development'
PLUGINS = 'ModelContextProtocol,EditorToolset,AutomationTestToolset,NiagaraToolsets,SFCEditorTools'


class Client:
    """Serial, finite-timeout Streamable HTTP requests to Epic's loopback server."""

    def __init__(self):
        self.sequence = 0
        self.session = None
        self.initialized = self.request('initialize', {
            'protocolVersion': '2025-11-25', 'capabilities': {},
            'clientInfo': {'name': 'sfc-development-check', 'version': '1'},
        })
        self.request('notifications/initialized', notification=True)

    def request(self, method, params=None, notification=False):
        self.sequence += 1
        message = {'jsonrpc': '2.0', 'method': method}
        if params is not None:
            message['params'] = params
        if not notification:
            message['id'] = self.sequence
        headers = {'Content-Type': 'application/json',
                   'Accept': 'application/json, text/event-stream'}
        if self.session:
            headers['Mcp-Session-Id'] = self.session
        request = urllib.request.Request(URL, json.dumps(message).encode(), headers)
        # Ignore unrelated proxy settings for this explicitly local endpoint.
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
                request, timeout=60) as response:
            self.session = response.headers.get('Mcp-Session-Id', self.session)
            raw = response.read().decode('utf-8')
        if not raw.strip():
            return None
        if raw.lstrip().startswith(('data:', 'event:')):
            raw = '\n'.join(line[5:].lstrip() for line in raw.splitlines()
                            if line.startswith('data:'))
        result = json.loads(raw)
        if 'error' in result:
            raise RuntimeError(result['error'])
        result = result.get('result')
        if isinstance(result, dict) and result.get('isError'):
            raise RuntimeError(result)
        return result

    def call(self, name, arguments=None):
        return self.request('tools/call', {'name': name, 'arguments': arguments or {}})

    def close(self):
        if not self.session:
            return
        request = urllib.request.Request(URL, method='DELETE', headers={
            'Mcp-Session-Id': self.session,
        })
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
                request, timeout=10):
            pass


def launch(scene, profile):
    scene, profile = scene.resolve(strict=True), profile.resolve(strict=True)
    project = ROOT / 'src/ue_wrapper/SFCUEWrapper.uproject'
    editor = ENGINE / 'Engine/Binaries/Win64/UnrealEditor.exe'
    if not editor.is_file():
        raise ValueError('Pinned Unreal Editor is not installed.')
    version = json.loads((ENGINE / 'Engine/Build/Build.version').read_text())
    if tuple(version[k] for k in ('MajorVersion', 'MinorVersion', 'PatchVersion', 'Changelist')) != (5, 8, 4, 58902052):
        raise ValueError('Use qualified UE 5.8.4 CL 58902052.')
    with socket.socket() as connection:
        if connection.connect_ex(('127.0.0.1', PORT)) == 0:
            raise ValueError('Development MCP port is occupied; use the running editor.')
    OUTPUT.mkdir(parents=True, exist_ok=True)
    args = [str(editor), str(project), '/Game/BridgeMap',
            f'-EnablePlugins={PLUGINS}', '-ModelContextProtocolStartServer',
            f'-ModelContextProtocolPort={PORT}', '-NoSplash', '-NoSound',
            f'-SFCScene={scene}', f'-SFCAppearance={profile}',
            f'-abslog={OUTPUT / "editor.log"}']
    process = subprocess.Popen(args, cwd=ROOT)
    receipt = dict(pid=process.pid, args=args, url=URL, scene=str(scene),
                   scene_sha256=hashlib.sha256(scene.read_bytes()).hexdigest(),
                   profile_sha256=hashlib.sha256(profile.read_bytes()).hexdigest(),
                   project_sha256=hashlib.sha256(project.read_bytes()).hexdigest())
    (OUTPUT / 'launch.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    return dict(pid=process.pid, url=URL, message='Development editor starting.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--launch', action='store_true')
    parser.add_argument('--preview', action='store_true', help='Start captured-ship PIE in the running editor.')
    parser.add_argument('--stop-preview', action='store_true', help='Stop PIE, leaving the editor/server open.')
    parser.add_argument('--scene', type=Path, default=ROOT / 'artifacts/ue5-proof/second-captured-scene/input/scene.json')
    parser.add_argument('--profile', type=Path, default=ROOT / 'artifacts/ue-foundation/appearance/profiles/calibration.json')
    parser.add_argument('--name', default='list_toolsets', help='Existing Epic MCP tool name.')
    parser.add_argument('--arguments', type=Path, help='JSON file containing tool arguments.')
    parser.add_argument('--output', type=Path, help='Save full response locally rather than print it.')
    args = parser.parse_args()
    if sum((args.launch, args.preview, args.stop_preview)) > 1:
        parser.error('Choose one of --launch, --preview or --stop-preview.')
    if args.launch:
        result = launch(args.scene, args.profile)
    else:
        client = Client()
        try:
            if args.preview or args.stop_preview:
                arguments = dict(toolset_name='EditorToolset.EditorAppToolset',
                                 tool_name='StartPIE' if args.preview else 'StopPIE',
                                 arguments={'options': {'bSimulate': False,
                                            'playMode': 'PlayMode_InEditorFloating',
                                            'warmupSeconds': 0}} if args.preview else {})
                result = client.call('call_tool', arguments)
            else:
                arguments = json.loads(args.arguments.read_text(encoding='utf-8-sig')) if args.arguments else {}
                result = client.call(args.name, arguments)
        finally:
            client.close()
    text = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(text, encoding='utf-8')
        print(f'Response saved: {args.output}')
    else:
        print(text)


if __name__ == '__main__':
    main()

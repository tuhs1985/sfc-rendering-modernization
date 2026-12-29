"""Development-only client/launcher for Epic's existing Unreal MCP server.

No custom server, game launch, package edit, asset import or profile write.
"""
import argparse
from dataclasses import dataclass
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess

ROOT = Path(__file__).resolve().parents[2]
ENGINE = None  # Tests can supply an isolated editor.
PORT = 18058
URL = f'http://127.0.0.1:{PORT}/mcp'
OUTPUT = ROOT / 'artifacts/ue-foundation/mcp-development'
PLUGINS = 'ModelContextProtocol,EditorToolset,AutomationTestToolset,NiagaraToolsets,SFCEditorTools'
BUILD = (5, 8, 4, 58902052)


class TargetError(ValueError):
    """No editor request may be sent until the actual peer is identified."""


def editor_paths():
    project = ROOT / 'src/ue_wrapper/SFCUEWrapper.uproject'
    from engine_location import engine_root
    engine = ENGINE or engine_root()
    editor = engine / 'Engine/Binaries/Win64/UnrealEditor.exe'
    if not project.is_file():
        raise TargetError(f'Missing SFC editor project: {project}')
    version = json.loads((engine / 'Engine/Build/Build.version').read_text())
    if not editor.is_file() or tuple(version.get(k) for k in (
            'MajorVersion', 'MinorVersion', 'PatchVersion', 'Changelist')) != BUILD:
        raise TargetError('Use the qualified UE 5.8.4 editor, CL 58902052.')
    return editor, project


@dataclass(frozen=True)
class Target:
    pid: int
    editor: Path
    project: Path
    command: str

    @classmethod
    def load(cls):
        try:
            editor, project = editor_paths()
            receipt = json.loads((OUTPUT / 'launch.json').read_text(encoding='utf-8'))
            args = receipt['args']
            if (receipt['url'] != URL or args[:2] != [str(editor), str(project)]
                    or receipt['project_sha256'] != hashlib.sha256(project.read_bytes()).hexdigest()
                    or not any(re.fullmatch(r'-SFCMcpSession=[0-9a-f]{32}', arg) for arg in args)
                    or f'-ModelContextProtocolPort={PORT}' not in args):
                raise TargetError('Stale or mismatched SFC launch record. Restart the development editor.')
            return cls(receipt['pid'], editor, project, subprocess.list2cmdline(args))
        except (OSError, KeyError, TypeError, json.JSONDecodeError) as error:
            raise TargetError('Missing or invalid launch record or build. Start the SFC development editor.') from error

    def check(self, owner):
        if (owner.get('pid') != self.pid or owner.get('executable') != str(self.editor)
                or owner.get('command') != self.command):
            raise TargetError('Wrong editor, project or session. Check the SFC development launcher.')


def connection_owner(client_port):
    # Verify the peer of this exact open TCP connection before sending even
    # initialize. A port-only check could identify a different editor on restart.
    script = f"""
    $ErrorActionPreference='Stop'
    $rows=@(Get-CimInstance -Namespace root/StandardCimv2 -ClassName MSFT_NetTCPConnection -Filter 'LocalPort={PORT}')
    $listeners=@($rows | Where-Object State -eq 2)
    $peer=@($rows | Where-Object {{ $_.State -eq 5 -and $_.RemotePort -eq {int(client_port)} -and
        $_.LocalAddress -eq '127.0.0.1' -and $_.RemoteAddress -eq '127.0.0.1' }})
    if ($listeners.Count -ne 1 -or $listeners[0].LocalAddress -ne '127.0.0.1' -or
        $peer.Count -ne 1 -or $listeners[0].OwningProcess -ne $peer[0].OwningProcess) {{ exit 2 }}
    $proc=Get-CimInstance Win32_Process -Filter ('ProcessId='+$peer[0].OwningProcess)
    [Console]::OutputEncoding=[System.Text.Encoding]::UTF8
    [Console]::Write((@{{pid=$proc.ProcessId;executable=$proc.ExecutablePath;command=$proc.CommandLine}} | ConvertTo-Json -Compress))
    """
    shell = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    try:
        result = subprocess.run([str(shell), '-NoProfile', '-NonInteractive', '-Command', script],
                                capture_output=True, timeout=12, check=True,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        return json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as error:
        raise TargetError('Could not verify a single local SFC editor listener. Check the editor and port.') from error


class EditorConnection(http.client.HTTPConnection):
    """Direct loopback transport. Never follow redirects or inherit a proxy."""

    def __init__(self, target):
        super().__init__('127.0.0.1', PORT, timeout=60)
        self.target = target

    def connect(self):
        try:
            super().connect()
            self.target.check(connection_owner(self.sock.getsockname()[1]))
        except BaseException:
            self.close()
            raise


class Client:
    """Serial, finite-timeout Streamable HTTP requests to Epic's loopback server."""

    def __init__(self):
        self.connection = EditorConnection(Target.load())
        self.sequence = 0
        self.session = None
        try:
            self.initialized = self.request('initialize', {
                'protocolVersion': '2025-11-25', 'capabilities': {},
                'clientInfo': {'name': 'sfc-development-check', 'version': '1'},
            })
            self.request('notifications/initialized', notification=True)
        except Exception:
            self.connection.close()
            raise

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
        with self.exchange('POST', headers, json.dumps(message).encode()) as response:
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

    def exchange(self, method, headers, body=None):
        self.connection.request(method, '/mcp', body=body, headers=headers)
        response = self.connection.getresponse()
        if not 200 <= response.status < 300:
            response.close()
            raise TargetError(f'Editor HTTP {response.status}. Verify the SFC session and reconnect.')
        return response

    def close(self):
        try:
            if self.session:
                with self.exchange('DELETE', {'Mcp-Session-Id': self.session}) as response:
                    response.read()
        finally:
            self.connection.close()


def verify(client):
    listing = client.call('list_toolsets')
    text = '\n'.join(item['text'] for item in listing['content'] if item['type'] == 'text')
    if not re.search(r'^- EditorToolset\.EditorAppToolset:', text, re.MULTILINE):
        raise TargetError('Unreal Editor toolsets are not ready. Wait for startup and verify again.')
    target = client.connection.target
    return dict(url=URL, pid=target.pid, project=str(target.project),
                editor=str(target.editor), build=BUILD, discovery='ready')


def check_preview_images(scene, data):
    """Catch missing capture files before PIE asks the bridge to load them."""
    def local(name):
        if (not isinstance(name, str) or name in ('', '.', '..') or ':' in name
                or Path(name).name != name):
            raise TargetError(f'Expected a local preview filename in {scene.name}.')
        return scene.parent / name

    try:
        root = json.loads(data)
        if 'asset_reference' in root:
            base = local(root['asset_reference'])
            source = json.loads(base.read_bytes())
            if ('asset_reference' in source or source['session'] != root['session']
                    or source['asset']['content'] != root['asset']['content']):
                raise TargetError(f'Wrong preview asset reference: {base.name}')
            root = {**root, **source}
        if 'ue_image_pack' in root:
            # UE checks individual pack ranges and pixel hashes while reading.
            pack = root['ue_image_pack']
            identity = pack.get('parent_content', root['asset']['content'])
            if not re.fullmatch('[0-9a-fA-F]{64}', identity):
                raise TargetError('Invalid preview image pack identity.')
            path = local(identity + '.sfcimg')
            if not path.is_file() or path.stat().st_size != pack['bytes']:
                raise TargetError(f'Missing or truncated preview image pack: {path}')
            return
        for group in (root['images'], root.get('ue_roughness', {}), root.get('ue_emission', {})):
            for image in group.values():
                path = local(image['file'])
                size = 4 * image['width'] * image['height']
                if size <= 0 or not path.is_file() or path.stat().st_size != size:
                    raise TargetError(f'Missing or truncated preview image: {path}. '
                                      'Use a complete capture with its companion files.')
                with path.open('rb') as stream:
                    if hashlib.file_digest(stream, 'sha256').hexdigest() != image['sha256'].lower():
                        raise TargetError(f'Preview image hash mismatch: {path}')
    except (AttributeError, KeyError, TypeError, json.JSONDecodeError, UnicodeError) as error:
        raise TargetError(f'Invalid preview image metadata in {scene.name}.') from error


def default_scene():
    """Prefer the verified captured-ship fixture once its companions are cached."""
    reference = OUTPUT.parent / 'mcp-damage-preview/preview-input.json'
    try:
        capture = Path(json.loads(reference.read_bytes())['scene']).resolve()
        if capture.is_relative_to((ROOT/'artifacts').resolve()) and capture.is_file():
            key = hashlib.sha256(capture.read_bytes()).hexdigest()
            path = OUTPUT / 'preview-cache' / key[:24] / 'original.json'
            if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == key:
                return path
    except (OSError, ValueError, TypeError, KeyError):
        # Only the optional default is absent. Explicit --scene still fails preflight.
        pass
    return ROOT / 'artifacts/ue5-proof/second-captured-scene/input/scene.json'


def launch(scene, profile, layout=1):
    scene, profile = scene.resolve(strict=True), profile.resolve(strict=True)
    editor, project = editor_paths()
    scene_data = scene.read_bytes()
    check_preview_images(scene, scene_data)
    with socket.socket() as connection:
        if connection.connect_ex(('127.0.0.1', PORT)) == 0:
            raise TargetError('Port 18058 is occupied. Verify the existing editor before use.')
    OUTPUT.mkdir(parents=True, exist_ok=True)
    import editor_damage_preview as preview
    import damage_resources
    source_scene, saved_profile = scene, profile
    originals = damage_resources.manifest(preview.GAME,OUTPUT)
    scene, profile, damage = preview.prepare(scene, profile, OUTPUT/'preview-cache', layout)
    if scene != source_scene:
        scene_data = scene.read_bytes()
        check_preview_images(scene,scene_data)
    args = [str(editor), str(project), '/Game/BridgeMap',
            f'-EnablePlugins={PLUGINS}', '-ModelContextProtocolStartServer',
            f'-ModelContextProtocolPort={PORT}', '-NoSplash', '-NoSound', '-NoWrite',
            f'-SFCMcpSession={secrets.token_hex(16)}',
            f'-SFCScene={scene}', f'-SFCAppearance={profile}',
            f'-SFCPreviewOriginals={originals}',
            f'-abslog={OUTPUT / "editor.log"}']
    if damage.get('geometry_key'):
        args.append('-SFCPreviewLayout='+damage['geometry_key'])
    receipt = dict(args=args, url=URL, scene=str(scene),
                   input_scene=str(source_scene), saved_profile=str(saved_profile), damage=damage,
                   originals=str(originals),
                   scene_sha256=hashlib.sha256(scene_data).hexdigest(),
                   profile_sha256=hashlib.sha256(profile.read_bytes()).hexdigest(),
                   project_sha256=hashlib.sha256(project.read_bytes()).hexdigest())
    pending = OUTPUT / f'launch-{secrets.token_hex(8)}.tmp'
    try:
        with pending.open('x', encoding='utf-8') as stream:
            process = subprocess.Popen(args, cwd=ROOT)
            json.dump(dict(pid=process.pid, **receipt), stream, indent=2)
        pending.replace(OUTPUT / 'launch.json')
    finally:
        pending.unlink(missing_ok=True)
    return dict(pid=process.pid, url=URL, damage=damage, message='Development editor starting.')


def preview_request(tool):
    """Compatibility presets for Epic's Play-in-Editor operations."""
    arguments = {}
    if tool == 'StartPIE':
        arguments['options'] = dict(bSimulate=False, playMode='PlayMode_InEditorFloating', warmupSeconds=0)
    return dict(toolset_name='EditorToolset.EditorAppToolset', tool_name=tool, arguments=arguments)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--launch', action='store_true')
    mode.add_argument('--verify', action='store_true', help='Verify the local editor and rediscover its toolsets without changing the scene.')
    mode.add_argument('--preview', dest='preset', action='store_const', const='StartPIE',
                      help='Start captured-ship PIE in the running editor.')
    mode.add_argument('--stop-preview', dest='preset', action='store_const', const='StopPIE',
                      help='Stop PIE, leaving the editor/server open.')
    mode.add_argument('--name', default='list_toolsets', help='Existing Epic MCP tool name.')
    parser.add_argument('--scene', type=Path)
    parser.add_argument('--layout', type=int, choices=range(5),
                        help='Launch with prepared layout 1 (default) through 4, or 0 for original damage.')
    parser.add_argument('--profile', type=Path, default=ROOT / 'artifacts/ue-foundation/appearance/profiles/calibration.json')
    parser.add_argument('--arguments', type=Path, help='JSON file containing tool arguments.')
    parser.add_argument('--output', type=Path, help='Save full response locally rather than print it.')
    args = parser.parse_args()
    if args.arguments and (args.launch or args.verify or args.preset):
        parser.error('Use --arguments only with a generic MCP request.')
    if args.layout is not None and not args.launch:
        parser.error('--layout applies at editor launch only.')
    if args.launch:
        result = launch(args.scene or default_scene(), args.profile, 1 if args.layout is None else args.layout)
    else:
        if args.preset:
            name, arguments = 'call_tool', preview_request(args.preset)
        else:
            name = args.name
            arguments = json.loads(args.arguments.read_text(encoding='utf-8-sig')) if args.arguments else {}
        client = Client()
        try:
            result = verify(client) if args.verify else client.call(name, arguments)
        finally:
            client.close()
    text = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(text, encoding='utf-8')
        print(f'Response saved: {args.output}')
    else:
        print(text)


if __name__ == '__main__':
    try:
        main()
    except ConnectionRefusedError:
        raise SystemExit('SFC editor unavailable on port 18058. Start the development editor and wait for startup.')
    except (TargetError, OSError, http.client.HTTPException) as error:
        raise SystemExit(f'SFC editor connection failed. {error}')

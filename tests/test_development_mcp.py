import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/ue_wrapper'))
import development_mcp as mcp


class EditorConnectionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='SFC target ')
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for name, value in [('ROOT', root), ('ENGINE', root / 'UE'), ('OUTPUT', root / 'out')]:
            change = patch.object(mcp, name, value)
            change.start()
            self.addCleanup(change.stop)
        self.project = root / 'src/ue_wrapper/SFCUEWrapper.uproject'
        self.editor = root / 'UE/Engine/Binaries/Win64/UnrealEditor.exe'
        self.version = root / 'UE/Engine/Build/Build.version'
        self.scene = root / 'sample scene.json'
        self.profile = root / 'profile.json'
        for file in [self.project, self.editor, self.scene, self.profile, self.version]:
            file.parent.mkdir(exist_ok=True, parents=True)
            file.write_text('{}')
        self.scene.write_text('{"images": {}}')
        self.version.write_text(json.dumps(dict(MajorVersion=5, MinorVersion=8,
                                                PatchVersion=4, Changelist=58902052)))

    def launch(self, pid=15):
        with patch.object(mcp.socket, 'socket') as sock, patch.object(mcp.subprocess, 'Popen') as spawn:
            sock.return_value.__enter__.return_value.connect_ex.return_value = 1
            spawn.return_value.pid = pid
            mcp.launch(self.scene, self.profile)
            args = spawn.call_args.args[0]
        return dict(pid=pid, executable=str(self.editor), command=subprocess.list2cmdline(args))

    def test_launch_targets_only_development_editor(self):
        identity = self.launch()
        self.assertIn('-NoWrite', identity['command'])
        self.assertIn('-ModelContextProtocolPort=18058', identity['command'])
        self.assertIn('-SFCMcpSession=', identity['command'])
        self.assertNotIn('AllToolsets', identity['command'])
        self.assertEqual(self.profile.read_text(), '{}')
        self.assertEqual(self.project.read_text(), '{}')

    def test_reconnect_rejects_previous_launch_even_if_pid_reused(self):
        first = self.launch()
        old = mcp.Target.load()
        old.check(first)
        second = self.launch()
        with self.assertRaises(mcp.TargetError):
            old.check(second)
        new = mcp.Target.load()
        new.check(second)
        with self.assertRaises(mcp.TargetError):
            new.check(first)

    def test_wrong_project_same_name_and_wrong_engine_fail_before_request(self):
        actual = self.launch()
        wrong = str(self.project.parent.parent / self.project.name)
        for owner in [dict(actual, command=actual['command'].replace(str(self.project), wrong)),
                      dict(actual, executable='C:/other/UnrealEditor.exe'), dict(actual, pid=16), {}]:
            with self.subTest(owner=owner), patch.object(mcp, 'connection_owner', return_value=owner), \
                    patch.object(mcp.socket, 'create_connection') as connect:
                sock = connect.return_value
                sock.getsockname.return_value = ('127.0.0.1', 42345)
                with self.assertRaises(mcp.TargetError):
                    mcp.Client()
                sock.sendall.assert_not_called()
                sock.close.assert_called_once()

    def test_no_redirect_or_other_port_on_error(self):
        self.launch()
        with patch.object(mcp, 'EditorConnection') as connection:
            response = connection.return_value.getresponse.return_value
            response.status = 307
            with self.assertRaisesRegex(mcp.TargetError, '307'):
                mcp.Client()
            connection.return_value.request.assert_called_once()
            response.close.assert_called_once()

    def test_missing_editor_stops_before_any_rpc(self):
        self.launch()
        with patch.object(mcp.socket, 'create_connection', side_effect=ConnectionRefusedError) as connect:
            with self.assertRaises(ConnectionRefusedError):
                mcp.Client()
            self.assertEqual(connect.call_count, 1)
            self.assertEqual(connect.call_args.args[0], ('127.0.0.1', 18058))

    def test_preview_shortcuts_dispatch_the_same_epic_requests(self):
        options = {'bSimulate': False, 'playMode': 'PlayMode_InEditorFloating', 'warmupSeconds': 0}
        for flag, tool, args in [('--preview', 'StartPIE', {'options': options}),
                                 ('--stop-preview', 'StopPIE', {})]:
            request = dict(toolset_name='EditorToolset.EditorAppToolset', tool_name=tool, arguments=args)
            path = self.scene.with_name('request.json')
            path.write_text(json.dumps(request))
            for command in [[flag], ['--name', 'call_tool', '--arguments', str(path)]]:
                with self.subTest(command=command), patch.object(mcp, 'Client') as client, \
                        patch.object(sys, 'argv', ['mcp'] + command), patch('sys.stdout', new=io.StringIO()):
                    client.return_value.call.return_value = {}
                    mcp.main()
                    client.return_value.call.assert_called_once_with('call_tool', request)
                    client.return_value.close.assert_called_once()

    def test_conflicting_requests_are_rejected_before_connection(self):
        for args in [['--preview', '--name', 'list_toolsets'], ['--stop-preview', '--arguments', str(self.scene)],
                     ['--verify', '--preview'], ['--launch', '--stop-preview']]:
            with self.subTest(args=args), patch.object(mcp, 'Client') as client, \
                    patch.object(sys, 'argv', ['mcp'] + args), patch('sys.stderr', new=io.StringIO()):
                client.return_value.call.return_value = {}
                with self.assertRaises(SystemExit) as error:
                    mcp.main()
                self.assertEqual(error.exception.code, 2)
                client.assert_not_called()

    def test_discovery_requires_a_toolset_entry(self):
        client = Mock()
        client.call.return_value = {'content': [{'type': 'text', 'text': 'Still loading EditorToolset.EditorAppToolset'}]}
        with self.assertRaises(mcp.TargetError):
            mcp.verify(client)
        client.call.return_value = {'content': [{'type': 'text', 'text': '- EditorToolset.EditorAppToolset: Ready'}]}
        self.assertEqual(mcp.verify(client)['discovery'], 'ready')
        self.assertEqual([call.args for call in client.call.call_args_list], [('list_toolsets',)] * 2)

    def test_invalid_input_does_not_spawn_or_replace_receipt(self):
        self.launch()
        old = (mcp.OUTPUT / 'launch.json').read_bytes()
        self.project.unlink()
        with patch.object(mcp.subprocess, 'Popen') as spawn:
            with self.assertRaises((mcp.TargetError, OSError)):
                mcp.launch(self.scene, self.profile)
            spawn.assert_not_called()
        self.assertEqual((mcp.OUTPUT / 'launch.json').read_bytes(), old)

    def test_missing_receipt_or_changed_project_cannot_connect(self):
        with self.assertRaises(mcp.TargetError):
            mcp.Target.load()
        self.launch()
        self.project.write_text('changed')
        with self.assertRaises(mcp.TargetError):
            mcp.Target.load()

    def test_wrong_build_and_wrong_url_rejected(self):
        self.launch()
        receipt = mcp.OUTPUT / 'launch.json'
        data = json.loads(receipt.read_text())
        receipt.write_text(json.dumps(dict(data, url='http://127.0.0.1:8000/mcp')))
        with self.assertRaises(mcp.TargetError):
            mcp.Target.load()
        receipt.write_text(json.dumps(data))
        self.version.write_text(self.version.read_text().replace('58902052', '1'))
        with self.assertRaises(mcp.TargetError):
            mcp.Target.load()

    def assert_preview_rejected(self, message):
        with patch.object(mcp.socket, 'socket') as sock, patch.object(mcp.subprocess, 'Popen') as spawn:
            sock.return_value.__enter__.return_value.connect_ex.return_value = 1
            spawn.return_value.pid = 12
            with self.assertRaisesRegex(mcp.TargetError, message):
                mcp.launch(self.scene, self.profile)
            spawn.assert_not_called()

    def test_incomplete_preview_fails_before_editor_start_and_preserves_receipt(self):
        self.launch()
        old = (mcp.OUTPUT / 'launch.json').read_bytes()
        image = self.scene.with_name('hull.bgra')
        descriptor = dict(file=image.name, width=1, height=1,
                          sha256=hashlib.sha256(b'BGRA').hexdigest())
        for role in ('images', 'ue_emission', 'ue_roughness'):
            scene = {'images': {}, role: {'hull': descriptor}}
            self.scene.write_text(json.dumps(scene))
            image.unlink(missing_ok=True)
            for payload in (None, b'BGR', b'BAD!'):
                if payload is not None:
                    image.write_bytes(payload)
                with self.subTest(role=role, payload=payload):
                    self.assert_preview_rejected('hull.bgra')
                    self.assertEqual((mcp.OUTPUT / 'launch.json').read_bytes(), old)
        image.write_bytes(b'BGRA')
        self.launch()

    def test_referenced_packed_preview_checks_pack_instead_of_loose_files(self):
        base = self.scene.with_name('ship.base')
        pack = self.scene.with_name('a' * 64 + '.sfcimg')
        identity = dict(asset={'content': 'b' * 64}, session='session')
        self.scene.write_text(json.dumps(dict(identity, asset_reference=base.name)))
        base.write_text(json.dumps(dict(identity, images={'hull': {
            'file': 'hull.bgra', 'width': 1, 'height': 1, 'sha256': hashlib.sha256(b'BGRA').hexdigest()}},
            ue_image_pack=dict(version=1, parent_content=pack.stem, bytes=4, offsets={'hull.bgra': 0}))))
        pack.write_bytes(b'BGR')
        self.assert_preview_rejected('sfcimg')
        pack.write_bytes(b'BGRA')
        self.launch()

    def test_preview_rejects_nonlocal_names(self):
        for data in ({'asset_reference': '../outside.json'},
                     {'images': {'hull': {'file': '../outside.bgra', 'width': 1, 'height': 1}}}):
            self.scene.write_text(json.dumps(data))
            with self.subTest(data=data):
                self.assert_preview_rejected('local')

    def test_occupied_port_preserves_previous_receipt(self):
        self.launch()
        previous = (mcp.OUTPUT / 'launch.json').read_bytes()
        with patch.object(mcp.socket, 'socket') as sock, patch.object(mcp.subprocess, 'Popen') as spawn:
            sock.return_value.__enter__.return_value.connect_ex.return_value = 0
            with self.assertRaisesRegex(ValueError, 'occupied'):
                mcp.launch(self.scene, self.profile)
            spawn.assert_not_called()
        self.assertEqual((mcp.OUTPUT / 'launch.json').read_bytes(), previous)


@unittest.skipUnless(os.environ.get('SFC_MCP_TEST_ORIGINALS'), 'requires an idle captured-ship development editor')
class EditorPreviewTests(unittest.TestCase):
    """Opt in with an originals manifest and a disposable intact ship with damage UVs."""

    def test_bound_artwork_progression_and_manifest_guard(self):
        manifest = Path(os.environ['SFC_MCP_TEST_ORIGINALS']).resolve(strict=True)
        self.assertEqual(json.loads(manifest.read_bytes())['schema'], 'sfc.damage-originals.v1')
        client = mcp.Client()
        self.addCleanup(client.close)
        verified = mcp.verify(client)
        launch = json.loads((mcp.OUTPUT / 'launch.json').read_bytes())
        self.assertEqual(launch['pid'], verified['pid'])
        expected = launch['damage']
        prepared = bool(expected['layout'])
        app = 'EditorToolset.EditorAppToolset'
        damage = 'SFCEditorTools.SFCDamagePreviewToolset'
        for key in (app, damage):
            schema = client.call('describe_toolset', {'toolset_name': key})
            self.assertEqual(json.loads(schema['content'][0]['text'])['name'], key)

        def call(key, name, **args):
            result = client.call('call_tool', dict(toolset_name=key, tool_name=name, arguments=args))
            value = json.loads(result['content'][0]['text'])['returnValue']
            return json.loads(value) if key == damage else value

        self.assertFalse(call(app, 'IsPIERunning'), 'Leave existing PIE sessions alone')
        client.call('call_tool', mcp.preview_request('StartPIE'))
        self.addCleanup(client.call, 'call_tool', mcp.preview_request('StopPIE'))
        with tempfile.TemporaryDirectory() as directory:
            selection = Path(directory) / 'selected.json'
            selection.write_text('{"schema":"sfc.ue.damage-selection.v2"}')

            def reject_selection_as_manifest():
                reply = call(damage, 'SetDamageLevel', tier=2, manifest=str(selection))
                self.assertFalse(reply['success'])
                self.assertIn('Model Inspector', reply['error'])

            reject_selection_as_manifest()
            for tier in (-1, 0, 1, 2, 1, 0, -1):
                def set_level():
                    state = call(damage, 'SetDamageLevel', tier=tier, manifest=str(manifest))
                    self.assertTrue(state['success'], state.get('error'))
                    self.assertEqual(state['damage_source'], expected['source'])
                    self.assertEqual(state['prepared'], prepared)
                    self.assertEqual(state['atlas_stage'], tier+1)
                    owner, = state['instances']
                    self.assertEqual(owner['tier'], tier)
                    self.assertEqual(owner['surface_bound'], prepared)
                    self.assertEqual(owner['surface_layout_key'], expected.get('geometry_key',''))
                    return state

                settled = set_level()
                deadline = time.monotonic() + settled['transition_seconds'] + 5
                while settled['instances'][0]['transition_active'] and time.monotonic() < deadline:
                    time.sleep(0.1)
                    settled = set_level()
                self.assertFalse(settled['instances'][0]['transition_active'])
                self.assertEqual(settled['instances'][0]['weights'], [int(i==tier) for i in range(3)])
                self.assertEqual(settled['geometry_builds'], 1)
                self.assertEqual(settled['library_generation'], 1)
            reject_selection_as_manifest()
            after = call(damage, 'SetDamageLevel', tier=-1, manifest=str(manifest))
            self.assertEqual(after['instances'], settled['instances'])
            self.assertEqual(after['library_generation'], settled['library_generation'])


if __name__ == '__main__':
    unittest.main()

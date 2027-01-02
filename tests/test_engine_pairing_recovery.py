"""Disk boundary tests for a deferred paired trial, never a game installation."""
from dataclasses import replace
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
import recover_trial as recovery
import graphics_transaction as tx
from coordinator import CRITICAL, critical_hashes
from copied_preferences import protected_ini_sha256
from runtime_context import development


class DeferredTrial(unittest.TestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.game=Path(directory.name)/'test copy'
        self.context=replace(development(Path(directory.name)),game_root=self.game)
        self.game.mkdir()
        self.run_dir=self.context.artifact('remix-runtime/runs')/'20261231-030319-879031-in-game'
        self.run_dir.mkdir(parents=True)
        self.control=self.context.artifact('engine-pairing/native-control.json')
        self.control.parent.mkdir()
        for name in CRITICAL:
            (self.game/name).write_bytes(b'untouched')
        (self.game/'dxgi.dll').write_bytes(b'original')
        self.ini=b'[Network]\r\nPlayerName=before\r\n[3D]\r\nWidth=1920\r\n'
        (self.game/'sfc.ini').write_bytes(self.ini)
        hashes=critical_hashes(self.game)
        signature=protected_ini_sha256(self.ini)
        self.control.write_text(json.dumps(dict(test=dict(hashes,**{'sfc.ini':signature}),
            assets={'artifacts/remix-runtime/native-light-tests/m1_light_component.dll':'b'*64})))
        (self.run_dir/'dxgi-original.rollback').write_bytes(b'original')
        (self.run_dir/'ReShade.original.ini').write_bytes(b'untouched')
        (self.game/'dxgi.dll').write_bytes(b'full')
        (self.game/'sfc.ini').write_bytes(self.ini.replace(b'before',b'after'))
        trial=dict(probe='PAIRED-NATIVE-001',presenter_trial='C')
        self.manifest=dict(**trial,copied_critical_before=hashes,copied_sfc_protected_sha256=signature,
            full_support_qualification=dict(ue_read_only=True,source_component='b'*64),
            original_suppressed=False,native_output=False,tester_config_owned=False,reshade_config_isolated=False)
        self.result=dict(**trial,broad_proxy_restored=False,result='PARTIAL',final_report_complete=True,
                         error='Game still running: proxy rollback deferred',gate_controller_left_running=False)
        (self.run_dir/'manifest.json').write_text(json.dumps(self.manifest))
        (self.run_dir/'result.json').write_text(json.dumps(self.result))
        self.enterContext(patch.multiple(tx,OLD_SHA=hashes['dxgi.dll'],FULL_SHA=tx.digest(self.game/'dxgi.dll')))
        self.enterContext(patch.multiple(recovery,CONTEXT=self.context,TEST=self.game))
        self.running=self.enterContext(patch.object(recovery,'game_running',return_value=False))

    def test_explicit_recovery_is_read_only_by_default_and_preserves_history_and_name(self):
        prior=(self.run_dir/'result.json').read_bytes()
        (self.game/'ReShade.log').write_bytes(b'last shutdown')
        recovery.recover(self.run_dir)
        self.assertEqual((self.game/'dxgi.dll').read_bytes(),b'full')
        self.assertFalse((self.run_dir/'recovery.json').exists())
        recovery.recover(self.run_dir,execute=True)
        self.assertEqual((self.game/'dxgi.dll').read_bytes(),b'original')
        self.assertEqual((self.game/'sfc.ini').read_bytes(),self.ini.replace(b'before',b'after'))
        self.assertEqual((self.run_dir/'result.json').read_bytes(),prior)
        self.assertEqual((self.run_dir/'ReShade.recovery.log').read_bytes(),b'last shutdown')
        self.assertEqual(json.loads((self.run_dir/'recovery.json').read_bytes())['critical_after'],
                         critical_hashes(self.game))
        with self.assertRaises(ValueError):
            recovery.recover(self.run_dir,execute=True)

    def test_never_restore_while_running_or_after_a_restart(self):
        (self.game/'ReShade.log').write_bytes(b'shutdown')
        for flags in ([True],[False,True]):
            self.running.side_effect=flags
            with self.assertRaises(RuntimeError):
                recovery.recover(self.run_dir,execute=True)
            self.assertEqual((self.game/'dxgi.dll').read_bytes(),b'full')
        self.running.side_effect=None
        recovery.recover(self.run_dir,execute=True)
        self.assertEqual((self.game/'dxgi.dll').read_bytes(),b'original')

    def test_refuse_to_write_outside_the_control_or_into_the_accepted_install(self):
        for altered in (replace(self.context,game_root=self.game.parent),
                        replace(self.context,accepted_root=self.game),
                        replace(self.context,mode='release')):
            with patch.object(recovery,'CONTEXT',altered),self.assertRaises(ValueError):
                recovery.recover(self.run_dir,execute=True)
            self.assertEqual((self.game/'dxgi.dll').read_bytes(),b'full')

    def test_refuse_mismatched_run_backups_or_unrelated_settings(self):
        def changed(data,**updates):
            return json.dumps(dict(data,**updates)).encode()
        for file,bad in [
                (self.run_dir/'manifest.json',changed(self.manifest,probe='UNKNOWN')),
                (self.run_dir/'manifest.json',changed(self.manifest,full_support_qualification={})),
                (self.run_dir/'result.json',changed(self.result,presenter_trial='B')),
                (self.run_dir/'result.json',changed(self.result,broad_proxy_restored=True)),
                (self.run_dir/'result.json',changed(self.result,gate_controller_left_running=True)),
                (self.run_dir/'dxgi-original.rollback',b'wrong'),
                (self.run_dir/'ReShade.original.ini',b'changed'),
                (self.game/'dxgi.dll',b'other'),
                (self.game/'ReShade.ini',b'manually changed'),
                (self.game/'sfc.ini',self.ini.replace(b'1920',b'800')),
                (self.game/'StarFleetOP.exe',b'another game')]:
            with self.subTest(path=file,mutation=bad[:14]):
                saved=file.read_bytes()
                try:
                    file.write_bytes(bad)
                    before=critical_hashes(self.game)
                    with self.assertRaises(ValueError):
                        recovery.recover(self.run_dir,execute=True)
                    self.assertEqual(before,critical_hashes(self.game))
                    self.assertFalse((self.run_dir/'recovery.json').exists())
                finally:
                    file.write_bytes(saved)
        with self.assertRaises(ValueError):
            recovery.recover(self.run_dir.parent,execute=True)

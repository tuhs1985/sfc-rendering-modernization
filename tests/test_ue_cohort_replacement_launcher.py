"""Explicit cohort replacement wiring, receipts and recovery; never launches SFC."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/ue_wrapper'))
from run_additive_session import AdditiveSession
from run_cohort_replacement_session import CohortReplacementSession
import qualify_native_gate as qualification


class CohortReplacementLauncherTests(unittest.TestCase):
    def test_window_opt_in_is_scoped_to_one_export_checkout(self):
        import run_export_watch as watch
        with patch.object(watch.WatchSession,'run',autospec=True) as run:
            watch.main(['--execute','--ue-window'])
            first=run.call_args.args[0]
            self.assertTrue(first.diagnostic_window)
            self.assertEqual(first.argv,['--execute'])
            watch.main([])
            second=run.call_args.args[0]
            self.assertFalse(second.diagnostic_window)
            self.assertEqual(second.argv,[])

    def test_preflight_requires_separate_cohort_replacement_receipt(self):
        session = CohortReplacementSession.__new__(CohortReplacementSession)
        session.q = {'ue_additive': True}
        with patch.object(AdditiveSession, '_prepare', return_value=False), patch.object(
            qualification, 'require_cohort_qualification', return_value={'evidence': 'qualified-cohort'}
        ) as require:
            self.assertFalse(session._prepare())
        require.assert_called_once_with(replacement=True)
        self.assertTrue(session.q['ue_cohort_replacement'])
        self.assertNotIn('ue_additive', session.q)
        self.assertEqual(session.q['world_offset'], [0, 0, 0])

    def test_environment_and_actual_service_arguments_request_cohort_zero_offset(self):
        session = CohortReplacementSession.__new__(CohortReplacementSession)
        session.env = {'SFC_NATIVE_INSERTION_ADDITIVE': '1'}
        with patch.object(AdditiveSession, '_prepare_game'):
            session._prepare_game()
        self.assertEqual(session.env['SFC_NATIVE_INSERTION_ALL_SHIPS'], '1')
        self.assertEqual(session.env['SFC_D3D9_PLAYER_REPLACEMENT'], '1')
        self.assertEqual(session.env['SFC_NATIVE_INSERTION_ADDITIVE'], '0')
        self.assertEqual(session.env['SFC_NATIVE_INSERTION_POLICY'], 'ExtraFrame')
        session.receiver = NS(); session.pid = 42
        session.work = ROOT / 'artifacts/cohort-launcher-test'
        session.ue_exe = ROOT / 'ue.exe'
        with patch('run_cohort_replacement_session.AdmissionCheckoutService') as service:
            session._after_launch()
        kwargs = service.call_args.kwargs
        self.assertTrue(kwargs['replacement'])
        self.assertEqual(kwargs['world_offset'], (0, 0, 0))
        service.return_value.start.assert_called_once_with()
        # The actual shared cohort argument builder must select replacement,
        # not merely a preview or a player-specific selection.
        from run_cohort_additive_session import AdmissionCheckoutService
        instance = AdmissionCheckoutService.__new__(AdmissionCheckoutService)
        instance.executable = session.ue_exe
        instance.reader = NS(session='source', source_pid=42)
        instance.publisher = NS(folder=session.work / 'definitions')
        instance.folder = session.work
        instance.consumer = ROOT / 'receiver.exe'
        instance.world_offset = kwargs['world_offset']; instance.replacement = True
        args = instance.arguments()
        self.assertIn('-SFCNativeCohort', args)
        self.assertIn('-SFCNativeReplacement', args)
        self.assertNotIn('-SFCNativeAdditive', args)
        for axis in 'XYZ':
            self.assertIn(f'-SFCWorldOffset{axis}=0', args)

    def test_saved_manifest_and_report_describe_actual_suppression(self):
        with tempfile.TemporaryDirectory() as folder:
            session = CohortReplacementSession.__new__(CohortReplacementSession)
            session.work = Path(folder); session.metadata = {}
            with patch.object(AdditiveSession, '_initialize'):
                session._initialize()
            manifest = json.loads((session.work / 'manifest.json').read_text())
            self.assertEqual(manifest['probe'], 'UE-COHORT-REPLACEMENT-001')
            self.assertTrue(manifest['native_all_ships'])
            self.assertEqual(manifest['world_offset'], [0, 0, 0])
            session.native_result = {'primary_suppressed': 7, 'secondary_suppressed': 5}
            session.result = {}; session.inspection_summary = {'assets': 2}
            session.proxy_restored = True; session.normal = True; session.error = None
            with patch('reports.save'):
                session._report()
            self.assertTrue(session.result['original_suppressed'])
            self.assertEqual(session.result['original_suppressed_submissions'], 12)
            self.assertTrue(session.result['cohort_output'])
            session.native_result = {}
            with patch('reports.save'):
                session._report()
            self.assertFalse(session.result['original_suppressed'])

    def test_replacement_qualification_rejects_additive_or_unsuppressed_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            build = root / 'artifacts/ue-foundation/Shipping/build-receipt.json'
            build.parent.mkdir(parents=True); build.write_text('{}')
            receipt = root / 'cohort-replacement-qualification.json'
            good = dict(result='UE_REPLACEMENT_NATIVE_GATE_QUALIFIED', cohort_test=True,
                        primary_world_rendering_disabled=True, files={'paired': 'hash'},
                        native_package_receipt=qualification.hashlib.sha256(b'{}').hexdigest(),
                        requested_owners=6, seen_owners=6, commits=60, suppressed=120,
                        invalid=0, partial=0, appearance_contract=qualification.appearance_contract())
            with patch.object(qualification, 'ROOT', root), patch.object(
                qualification, 'QUALIFICATION', root / 'qualification.json'
            ), patch.object(qualification, 'qualification_files', return_value={'paired': 'hash'}):
                for changes in ({'result': 'UE_ADDITIVE_NATIVE_GATE_QUALIFIED'},
                                {'suppressed': 0}, {'requested_owners': 1},
                                {'invalid': 1}, {'partial': 1}, {'files': {}},
                                {'appearance_contract': 'stale'}):
                    receipt.write_text(json.dumps(dict(good, **changes)))
                    with self.assertRaises(ValueError):
                        qualification.require_cohort_qualification(replacement=True)
                receipt.write_text(json.dumps(good))
                self.assertEqual(qualification.require_cohort_qualification(replacement=True), good)

    def test_interrupted_cohort_replacement_uses_qualified_recovery_only(self):
        from session_recovery import supported_transaction
        manifest = dict(probe='UE-COHORT-REPLACEMENT-001',
                        full_support_qualification={'ue_cohort_replacement': True})
        self.assertTrue(supported_transaction(manifest))
        manifest.pop('full_support_qualification')
        self.assertFalse(supported_transaction(manifest))
        self.assertFalse(supported_transaction(dict(probe='UE-COHORT-REPLACEMENT-UNKNOWN',
                                                   full_support_qualification={'enabled': True})))

    def test_actual_file_recovery_refuses_live_game_and_preserves_preferences(self):
        # Reuse the file-boundary fixture, not another implementation of recovery.
        from test_return_startup_safety import StartupSafetyTests
        StartupSafetyTests().recovery_case(
            {'probe': 'UE-COHORT-REPLACEMENT-001',
             'full_support_qualification': {'ue_cohort_replacement': True}},
            preferences=True)


if __name__ == '__main__':
    unittest.main()

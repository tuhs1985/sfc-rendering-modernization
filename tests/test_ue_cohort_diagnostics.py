"""Checkout-only native owner counters; no renderer or SFC launch."""
import struct
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for part in ('src/assets', 'src/runtime', 'src/transport', 'tools/ue_wrapper'):
    sys.path.insert(0, str(ROOT / part))

from cohort_diagnostics import snapshot, STORE_BYTES, OWNER_OFFSET


class CohortDiagnosticsTests(unittest.TestCase):
    def fixture(self):
        raw = bytearray(STORE_BYTES)
        struct.pack_into('<16I', raw, 0, 0x31434e53, 3, STORE_BYTES, 123,
                         1, 2, 3, 4, 12, 24, 2, 0, 0, 0, 0, 0)
        struct.pack_into('<8I', raw, OWNER_OFFSET, 10, 17, 44, 55, 12, 24, 2, 100)
        self.raw = raw
        self.calls = []
        def read(offset, size):
            self.calls.append((offset, size))
            return bytes(self.raw)
        reader = NS(session='Local\\SFCBridge_' + ''.join(f'{i:08x}' for i in (1, 2, 3, 4)),
                    source_pid=123, revisions={17: ('asset', 10, 44, 55), 18: ('other', 11, 66, 77)},
                    assets={'asset': NS(model='assets/models/fbch/fbch.mod'),
                            'other': NS(model='assets/models/fcv/fcv.mod')})
        return NS(channel=NS(read=read)), reader

    def test_join_keeps_missing_counters_distinct_from_failed_rendering(self):
        receiver, reader = self.fixture()
        result = snapshot(receiver, reader)
        self.assertEqual(result['status'], 'observed')
        fbch, other = result['owners']
        self.assertEqual((fbch['model'], fbch['inserted'], fbch['suppressed']),
                         ('assets/models/fbch/fbch.mod', 12, 24))
        self.assertEqual(other['status'], 'not_observed_in_native_counters')
        self.assertEqual(len(self.calls), 2)

    def test_wrong_session_pid_and_layout_do_not_become_evidence(self):
        receiver, reader = self.fixture()
        struct.pack_into('<I', self.raw, 4, 2)
        self.assertEqual(snapshot(receiver, reader)['status'], 'identity_mismatch')
        for offset in (4, 8, 12, 16):
            receiver, reader = self.fixture()
            struct.pack_into('<I', self.raw, offset, 999)
            self.assertEqual(snapshot(receiver, reader)['status'], 'identity_mismatch')

    def test_changed_or_uninitialized_table_is_inconclusive_without_retry(self):
        receiver, reader = self.fixture()
        original = receiver.channel.read
        def changed(offset, size):
            data = original(offset, size)
            self.raw[-1] ^= 1
            return data
        receiver.channel.read = changed
        self.assertEqual(snapshot(receiver, reader)['status'], 'changed_during_snapshot')
        self.assertEqual(len(self.calls), 2)
        self.raw[:] = bytes(STORE_BYTES)
        receiver.channel.read = original
        self.assertEqual(snapshot(receiver, reader)['status'], 'not_initialized')

    def test_recycled_or_foreign_binding_does_not_inherit_counters(self):
        receiver, reader = self.fixture()
        struct.pack_into('<I', self.raw, OWNER_OFFSET + 8, 999)
        result = snapshot(receiver, reader)
        self.assertEqual(result['owners'][0]['status'], 'native_binding_mismatch')
        self.assertNotIn('suppressed', result['owners'][0])

    def test_closed_channel_is_diagnostic_only(self):
        receiver, reader = self.fixture()
        def closed(offset, size):
            raise ValueError('mapping closed')
        receiver.channel.read = closed
        self.assertEqual(snapshot(receiver, reader)['status'], 'unavailable')

    def test_actual_mapping_preserves_counters_after_producer_exit(self):
        from live_scene import SceneChannel
        from scene_capacity import COHORT_OFFSET
        _, reader = self.fixture()
        channel = SceneChannel(create=True)
        try:
            channel.write(COHORT_OFFSET, bytes(self.raw))
            # No producer is attached. The parent-owned mapping retains the
            # exact final bytes after the game's handle is gone.
            result = snapshot(NS(channel=channel), reader)
            self.assertEqual(result['owners'][0]['suppressed'], 24)
            self.assertEqual(channel.read(COHORT_OFFSET, STORE_BYTES), bytes(self.raw))
        finally:
            channel.close()

    def test_checkout_samples_only_after_stop_and_summary_reuses_result(self):
        from run_cohort_additive_session import AdmissionCheckoutService
        from native_output_service import CohortSourceService
        receiver, reader = self.fixture()
        service = AdmissionCheckoutService.__new__(AdmissionCheckoutService)
        service.receiver, service.reader = receiver, reader
        with patch.object(CohortSourceService, 'stop') as stop:
            service.stop()
            stop.assert_called_once_with()
        self.assertEqual(len(self.calls), 2)
        receiver.channel.read = lambda *args: self.fail('Summary reread native mapping')
        with patch.object(CohortSourceService, 'summary', return_value={'assets': 2}):
            result = service.summary()
        self.assertEqual(result['native_owner_counters']['owners'][0]['inserted'], 12)

    def test_checkout_reports_unavailable_asset_once_without_frame_spam(self):
        from run_cohort_additive_session import AdmissionCheckoutService
        from native_output_service import CohortSourceService
        service=AdmissionCheckoutService.__new__(AdmissionCheckoutService)
        service.reader=NS(unavailable_assets={24:{'model':'assets/models/fca/fca.mod',
            'reason':'Decoded image session budget: used=24, incoming=24, limit=40'}})
        with patch.object(CohortSourceService,'poll'),patch('builtins.print') as output:
            service.poll();service.poll()
        self.assertEqual(output.call_count,1)
        self.assertIn('fca.mod',output.call_args.args[0])
        self.assertIn('session budget',output.call_args.args[0])


if __name__ == '__main__':
    unittest.main()

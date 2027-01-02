"""Development-only paired presenter. Fixtures never launch a game."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/ue_wrapper/pairing'))

import pin_baseline as pin


class Baseline(unittest.TestCase):
    def test_detects_mutation_missing_and_extra_without_rewriting_baseline(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            a, b = root/'a', root/'b'
            a.write_bytes(b'first')
            b.write_bytes(b'second')
            frozen = pin.inventory([b, a], root)
            self.assertEqual(frozen, pin.inventory([a, a, b], root))
            a.write_bytes(b'other')
            b.unlink()
            c = root/'c'
            c.write_bytes(b'second')
            self.assertEqual(pin.differences(frozen, pin.inventory([a, c], root)), ['a', 'b', 'c'])
            self.assertEqual(a.read_bytes(), b'other')

    def test_refuses_existing_record_and_missing_inputs(self):
        with tempfile.TemporaryDirectory() as td:
            marker = Path(td)/'frozen.json'
            with self.assertRaises(FileNotFoundError):
                pin.inventory([marker], marker.parent)
            pin.freeze(marker, {'v': 1})
            original = marker.read_bytes()
            with self.assertRaises(FileExistsError):
                pin.freeze(marker, {'v': 2})
            self.assertEqual(marker.read_bytes(), original)

import audit_zoom as audit


class Evidence(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(frame=f, sequence=f+2, hash=42, offered=i+2, start=i,
                          presented=i+30, adaptive_budget_us=budget, outcome=2, generation=1)
                     for f, i, budget in [(4, 100, 50000), (5, 10000102, 33333)]]
        self.poses = [dict(frame=r['frame'], sequence=r['sequence'], cohort_hash=r['hash'],
                           offered=r['offered'], instances=[]) for r in self.rows]

    def test_only_real_mission_boundary_allows_new_startup(self):
        self.assertEqual(audit.single_mission(self.rows, 10_000_000), [True, False])
        self.rows[-1]['adaptive_budget_us'] = 50000
        with self.assertRaisesRegex(ValueError, 'budget'):
            audit.single_mission(self.rows, 10_000_000)

    def test_repeated_source_is_not_an_extra_present(self):
        pose = self.poses[0]
        with self.assertRaisesRegex(ValueError, 'repeated'):
            audit.ordered([pose, dict(pose)], ('frame', 'offered'))
        self.rows[1]['presented'] = self.rows[0]['presented']
        with self.assertRaisesRegex(ValueError, 'stale|repeated'):
            audit.single_mission(self.rows, 10_000_000)

    def test_join_never_reuses_a_nearby_pose(self):
        for field in ('sequence', 'offered', 'cohort_hash'):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'stale'):
                audit.join(self.rows[1], {5: dict(self.poses[1], **{field: 1})})
        self.assertIsNone(audit.join(self.rows[0], {5: self.poses[1]}))

    def test_same_camera_requires_both_model_transforms(self):
        pose = dict(camera=('view',), instances=[dict(owner_epoch=2, model=[1]),
                                                dict(owner_epoch=1, model=[3])])
        audit.match(pose, dict(pose, instances=pose['instances'][::-1]))
        with self.assertRaisesRegex(ValueError, 'transform'):
            audit.match(pose, dict(pose, instances=[pose['instances'][0]]))
        with self.assertRaisesRegex(ValueError, 'transform'):
            audit.match(pose, dict(pose, instances=[pose['instances'][0], dict(owner_epoch=1, model=[4])]))

from unittest.mock import Mock
import native_control as control


class NativeOnly(unittest.TestCase):
    def test_rejects_enhanced_features_before_launch(self):
        from source_service import source_environment
        env = source_environment({'SFC_D3D9_GAME_OUTPUT':'1'}, 'test', 'channel', 'game')
        control.check_native(env)
        for key in control.DISABLED:
            with self.assertRaisesRegex(ValueError, key):
                control.check_native(dict(env, **{key:'1'}))

    def test_poll_never_requests_render_or_activation_for_unverified_owner(self):
        reader = Mock()
        reader.owner_slots = {}
        reader.retired_epochs = {}
        reader.revisions = {}
        reader.observe_owners.return_value = [[0, 2, 0, 0, 1, 6, 7, 3]]
        reader.snapshot.return_value = None
        tap = control.NativeTrace(reader)
        tap.poll()
        self.assertEqual(tap.roster.rows,[])
        self.assertIsNone(tap.anchor)
        self.assertEqual(tap.trace.records, 0)
        reader.admit.assert_called_once()
        reader.snapshot.assert_called_once_with(owners_observed=True)

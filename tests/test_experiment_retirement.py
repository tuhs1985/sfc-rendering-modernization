"""Real offline frame retirement and logical budget checks."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'/d) for d in ('ue_wrapper','remix_runtime')]
import evidence_budget as budget
import experiment_storage as store


class Retirement(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.frames = self.root/'ue-taa-audit/aft/scale150'
        self.frames.mkdir(parents=True)
        self.files = [self.frames/f'frame-{i}.bin' for i in range(64,80)]
        for i, p in enumerate(self.files):
            p.write_bytes(bytes([i])*4096)
        self.patch = patch.object(store, 'ARTIFACTS', self.root)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def test_whole_tree_and_reservation(self):
        other = self.root/'unknown/build'
        other.mkdir(parents=True)
        (other/'test').write_bytes(b'abc')
        with patch.object(budget,'ARTIFACT_BYTES',65540):
            self.assertEqual(budget.require_artifact_space(self.root,1),65539)
            with self.assertRaisesRegex(ValueError,'artifact'):
                budget.require_artifact_space(self.root,2)
            self.assertTrue(self.files[0].exists())

    def test_verified_and_repeatable(self):
        profile = self.frames/'calibration.json'
        profile.write_text('protected')
        store.retire(self.frames)
        self.assertTrue(all(not p.exists() for p in self.files))
        store.retire(self.frames)
        for i,p in enumerate(self.files):
            self.assertEqual(store.frame_bytes(p),bytes([i])*4096)
        self.assertEqual(profile.read_text(),'protected')

    def test_failed_verification(self):
        with patch.object(store,'verify',side_effect=ValueError):
            with self.assertRaises(ValueError):
                store.retire(self.frames)
        self.assertTrue(all(p.is_file() for p in self.files))

    def test_incomplete_and_outside(self):
        self.files[-1].unlink()
        store.retire(self.frames)
        self.assertTrue(self.files[0].exists())
        with self.assertRaises(ValueError):
            store.retire(self.root/'inspector/aft/scale150')

    def test_hardlink(self):
        (self.root/'protected').hardlink_to(self.files[-1])
        with self.assertRaises(ValueError):
            store.retire(self.frames)
        self.assertTrue(all(p.is_file() for p in self.files))

    def test_legacy_scope_and_new_experiment(self):
        import evidence_storage
        for folder in ('ue-foundation/Shipping','ue-foundation/Development',
                       'ue-foundation/replay','remix-runtime/runs','d3d9-proof',
                       'player-replacement','inspector','misc'):
            path=self.root/folder/'sample'
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(b'12')
        self.assertEqual(budget.inventory(self.root),(65552,6,2))
        with patch.object(budget,'ARTIFACT_BYTES',65552):
            self.assertEqual(evidence_storage.require_ue_space(self.root,0),8)
            with self.assertRaisesRegex(ValueError,'artifact budget'):
                evidence_storage.require_ue_space(self.root,1)

    def test_modified_before_removal(self):
        real=store.verify
        def change(archive,files):
            real(archive,files)
            files[-1].write_bytes(b'changed')
        with patch.object(store,'verify',side_effect=change):
            with self.assertRaisesRegex(ValueError,'changed'):
                store.retire(self.frames)
        self.assertTrue(all(p.exists() for p in self.files))
        self.assertEqual(self.files[-1].read_bytes(),b'changed')

    def test_existing_archive_never_overwritten(self):
        target=self.frames/'frames.zip'
        target.write_bytes(b'prior')
        store.retire(self.frames)
        self.assertEqual(target.read_bytes(),b'prior')
        self.assertTrue(all(p.is_file() for p in self.files))

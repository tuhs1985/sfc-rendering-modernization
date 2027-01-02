"""The new operation survey must stay independent of production and 005."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import observe_operations as trial
import verify_operations as verify
from observe_scene import SceneObservation
from observe_layers import NativeLayers
import operation_trace as op


class Trial(unittest.TestCase):
    def test_distinct_control_and_no_suppression(self):
        probe=trial.OperationTrial([])
        self.assertIsInstance(probe,SceneObservation)
        self.assertEqual(('B',1,'EXCLUSIVE-WORK-001'),(probe.trial,probe.missions,probe.probe_id))
        self.assertNotEqual(probe.files.ADDON,NativeLayers.files.ADDON)
        self.assertNotEqual(probe.receipt,NativeLayers.receipt)
        for option in ('--suppress','--two-missions','--execute=1','--skip','--start'):
            with self.assertRaises(ValueError):
                trial.OperationTrial([option])

    def test_refuse_rebinding_or_stale_game_process(self):
        fixture=SimpleNamespace(pid=7,normal=False)
        with self.assertRaises(ValueError):
            trial.check_exit(fixture,7)
        fixture.normal=True
        with self.assertRaises(ValueError):
            trial.check_exit(fixture,8)

    def test_preserve_parent_cleanup(self):
        launch=trial.OperationTrial([])
        launch.survey=SimpleNamespace(capture=None)
        with patch.object(SceneObservation,'_stop_extensions') as clean:
            launch._stop_extensions()
        clean.assert_called_once()
        self.assertIn('operation',launch.error.lower())

    def test_proof_bound_to_role_clock_and_release(self):
        sample=dict(version=68,discarded=0,other=0,bytes=480,closed=432,compressed=48,
                    hz=100,thread=8,pid=7,capacity=op.LIMIT,peak_pending=8,sha256='3'*64)
        route=dict(hz=100,thread=8,pid=7,fixture=False)
        self.assertTrue(trial.complete(sample,route,7))
        for k in ('version','discarded','other','hz','thread','pid','capacity','closed','bytes','sha256'):
            self.assertFalse(trial.complete(dict(sample,**{k:1}),route,7),k)
        self.assertFalse(trial.complete(dict(sample,peak_pending=op.LIMIT+1),route,7))
        self.assertFalse(trial.complete(dict(sample,compressed=op.PACKED+1),route,7))
        self.assertFalse(trial.complete(sample,dict(route,fixture=True),7))
        self.assertFalse(trial.complete(sample,route,8))

    def test_receipt_has_only_private_inputs(self):
        parts=('20270101-071548-640241-work-fixture','test-r21oe_xr','test-2_munc4d','test-rjyfuwnv')
        self.assertEqual(4,len(verify.locate(parts)))
        for i in range(4):
            for stale in ('../test-old','.',r'C:\\temp','SFCRemixReturn.dll'):
                with self.assertRaises(ValueError):
                    verify.locate([stale if j==i else s for j,s in enumerate(parts)])
        with self.assertRaises(ValueError):
            verify.locate((*parts[:3],parts[2]))


if __name__=='__main__':
    unittest.main()

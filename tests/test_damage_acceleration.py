"""CPU parity and isolated worker failover. No installed game or GPU required."""
from pathlib import Path
import os
import sys
import threading
import unittest
from unittest.mock import Mock,patch
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import prepare_damage_library as prep
import layout_inputs as inputs
import damage_acceleration as auto


class Acceleration(unittest.TestCase):
    def setUp(self):
        scope=patch.multiple(auto,_device=None,_enabled=True,_status='cpu')
        scope.start()
        self.addCleanup(scope.stop)

    def test_same_visibility_including_buried_faces_and_bucket_boundaries(self):
        rng=np.random.default_rng(52)
        triangles=rng.normal(size=(65,3,3))
        triangles[0]=0
        points=np.concatenate([triangles.mean(1),triangles[:,0],triangles[:,1]])
        ids=np.tile(np.arange(len(triangles)),3)
        for views in [1,24,96]:
            args=(triangles,points,ids,views)
            np.testing.assert_array_equal(inputs.expose_cpu(*args),inputs.expose_reference(*args))

    def test_dense_projection_spans_multiple_batches(self):
        xyz=np.tile(np.eye(3),(301,1,1))
        ids=np.arange(len(xyz))
        args=(xyz,xyz.mean(1),ids,1)
        np.testing.assert_array_equal(inputs.expose_cpu(*args),inputs.expose_reference(*args))

    def test_missing_device_or_validation_failure_disables_worker(self):
        for error in (OSError('missing'),ValueError('mismatch')):
            auto._enabled=True
            with patch('damage_compute.Device') as device:
                device.return_value.verify.side_effect=error
                cpu=Mock(return_value='safe')
                for _ in range(2):
                    self.assertEqual(auto.visibility([1],range(300),[],96,cpu),'safe')
                device.assert_called_once()
                self.assertEqual(cpu.call_count,2)
                self.assertFalse(auto._enabled)

    def test_device_loss_after_upload_retries_cpu(self):
        auto._device=Mock()
        auto._device.raster.side_effect=RuntimeError('lost')
        pack=Mock()
        pack.stamps={'a':Mock(tiers=[np.empty((256,256,1))]*3)}
        cpu=Mock(return_value='cpu atlas')
        result=auto.rasterize(pack,True,range(300),{'charts':[1]},1,None,True,cpu)
        self.assertEqual(result,'cpu atlas')
        self.assertFalse(auto._enabled)
        cpu.assert_called_once()

    def test_invalid_candidate_does_not_disable_the_device(self):
        auto._device=Mock()
        auto._device.raster.side_effect=ValueError('Degenerate stamp frame')
        pack=Mock()
        pack.stamps={'a':Mock(tiers=[np.empty((256,256,1))]*3)}
        with self.assertRaisesRegex(ValueError,'Degenerate stamp frame'):
            auto.rasterize(pack,True,range(300),{'charts':[1]},1,None,True,Mock())
        self.assertTrue(auto._enabled)

    def test_cpu_override_skips_detection(self):
        with patch.dict(os.environ,SFC_DAMAGE_CPU_ONLY='1'),patch.object(auto,'_get') as init:
            auto.enable()
            auto.visibility([1],range(300),[],96,Mock())
            init.assert_not_called()

    def test_child_exit_retries_once_without_gpu(self):
        with prep.HullWorker(None,None,Mock(exists=lambda:False),threading.Event()) as session:
            session.cpu_only=False
            with patch.object(session,'_request',side_effect=[ChildProcessError(),42]) as call:
                self.assertEqual(session.call({}),42)
                self.assertTrue(session.cpu_only)
                self.assertEqual(call.call_count,2)
            with patch.object(session,'_request',side_effect=ChildProcessError()) as call:
                with self.assertRaises(ChildProcessError):
                    session.call({})
                call.assert_called_once()


if __name__=='__main__':
    unittest.main()

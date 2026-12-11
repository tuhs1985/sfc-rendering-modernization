import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
from qualify_lumen_history import decode_history,require_accumulation

class HistoryProbeTests(unittest.TestCase):
    def test_pinned_shader_packing_and_saturation(self):
        frames,fast=decode_history(np.array([0x00,0x0f,0x1f,0xff],np.uint8),10)
        np.testing.assert_allclose(frames,[0,10,10,10]);np.testing.assert_allclose(fast,[0,0,1/15,1])
        frames,_=decode_history(np.array([0x0e,0x0f],np.uint8),20)
        np.testing.assert_allclose(frames,[14,20])
    def test_invalid_effective_cap_is_not_decoded_as_zero_history(self):
        for cap in (0,-1,float('nan')):
            with self.assertRaises(ValueError):decode_history(np.array([15],np.uint8),cap)
    def test_persistence_boolean_does_not_prove_accumulation(self):
        with self.assertRaises(ValueError):require_accumulation(dict(available=False))
        with self.assertRaises(ValueError):require_accumulation(dict(available=True,fraction_over1=0))
        require_accumulation(dict(available=True,fraction_over1=.75))

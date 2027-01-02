"""Original maximum-zoom control must keep the same second-mission FCA."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import world_zoom as zoom


def sample():
    return [dict(frame=k,scene=k-490,mission=2,viewport=[200,30,1720,1020],
                 view=np.eye(4),projection=np.diag([1,1,1,10. if k in zoom.MAXIMUM else 14.15]),
                 words=(4,4,1050812962,0,1),draws=[dict(owner=4,revision=4,model=np.eye(4))])
            for k in zoom.FRAMES]


class Zoom(unittest.TestCase):
    def test_preserve_pullback_and_real_maximum(self):
        rows=sample()
        self.assertEqual(len(zoom.check_zoom(rows)),6)
        for i,value in ((0,14.15),(3,10.),(4,float('nan'))):
            rows=sample()
            rows[i]['projection'][3,3]=value
            with self.assertRaises(ValueError):
                zoom.check_zoom(rows)

    def test_no_missing_or_crossed_damage_receipts(self):
        for mutation in (dict(scene=1),dict(mission=1),dict(words=(4,4,0,0,1)),
                         dict(viewport=[200,30,1680,980]),
                         dict(draws=[dict(owner=4,revision=3,model=np.eye(4))])):
            rows=sample()
            rows[1].update(mutation)
            with self.assertRaises(ValueError):
                zoom.check_zoom(rows)
        with self.assertRaises(ValueError):
            zoom.check_zoom(sample()[1:])

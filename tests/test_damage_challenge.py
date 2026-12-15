import sys
from pathlib import Path
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import damage_challenge as ch


class Challenge(unittest.TestCase):
    def test_local_failure_retains_original(self):
        source, curved = {1:'source'}, {1:'curved',2:'other'}
        for reason in ('fold','edge','distortion','gap'):
            self.assertIs(ch.select(source,curved,[reason]),source)
        self.assertIs(ch.select(source,curved,[]),curved)
        self.assertIs(ch.select(source,{},[]),source)

    def test_fit_rejects_bad_surface(self):
        stats=dict(open_ink=0,frontier=0,folds=0,stretch=1)
        self.assertEqual(ch.failures(stats,.001,np.ones(9)),[])
        for key in stats:
            self.assertTrue(ch.failures(dict(stats,**{key:3}),0,np.ones(9)))
        self.assertTrue(ch.failures(stats,0,np.zeros(9)))
        self.assertTrue(ch.failures(stats,.1,np.ones(9)))

    def test_anchor_inside_all_nine_masks(self):
        art = np.zeros((256,256,9))
        art[52,47,:8] = 1
        art[52,41,:] = .7
        art[185,124,:] = 1
        point = ch.anchor(art,0)
        np.testing.assert_allclose(point,[41.5/256,52.5/256])

    def test_threshold_trials_keep_crossing_and_geometry_checks(self):
        from damage_thresholds import fits
        m=dict(boundary=.2979,seam=0,ink=.6,stretch=1.87,folds=0)
        self.assertFalse(fits(m,.05,1))
        self.assertTrue(fits(m,.30,.08))
        for changed in (dict(ink=.05),dict(folds=1),dict(stretch=2.1)):
            self.assertFalse(fits(dict(m,**changed),1,1))

import sys
from pathlib import Path
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import damage_targets as dt


class TargetTests(unittest.TestCase):
    def test_seam_roughness_only_contributes_where_painted(self):
        import check_damage_exterior as ce
        samples=np.zeros((2,72))
        samples[0,63]=.9
        self.assertEqual(ce.contributions(samples)[0,63],0)
        samples[:,0]=[1,.5]
        samples[1,63]=.9
        np.testing.assert_allclose(ce.contributions(samples)[:,63],[.9,.45])
        self.assertEqual(samples[1,63],.9)

    def test_density_is_area_not_length(self):
        baseline=np.arange(1,10,dtype=float)
        self.assertTrue(np.array_equal(dt.targets(baseline,2),baseline*2))
        self.assertEqual(dt.tile(100,1.25),78.125)
        self.assertEqual(dt.tile(100,1),62.5)

    def test_infeasible_is_reported(self):
        self.assertFalse(dt.accept(np.full(9,110.),np.full(9,100.)))
        self.assertFalse(dt.accept(np.ones(9),np.full(9,np.nan)))
        self.assertTrue(dt.accept(np.ones(9),np.ones(9)))

    def test_overlap_and_impossible_capacity(self):
        layer=(np.array([0]),np.ones((1,9)))
        layers=[layer,layer,(np.array([1]),np.ones((1,9)))]
        chosen,actual=dt.choose(layers,3,np.full(9,99.))
        self.assertEqual(chosen,[0,2])
        self.assertFalse(dt.accept(np.full(9,99.),actual))

    def test_pilot_calibration(self):
        masks=np.ones((2,2,9))
        target=dt.pilot(masks,2)
        np.testing.assert_allclose(target[:3],[3.92,7.8,16.45])
        np.testing.assert_allclose(dt.pilot(masks,1),target/2)
        self.assertAlmostEqual(target[8],16.45)

    def test_remaining_area_respects_prior_paint(self):
        full=(np.array([0]),np.ones((1,9)))
        empty=(np.array([1]),np.ones((1,9)))
        canvas=np.zeros((2,9))
        canvas[0] = 1
        selected,actual=dt.extend(canvas,[full,empty],np.full(9,100.))
        self.assertEqual(selected,[1])
        np.testing.assert_allclose(actual,100.)

    def test_progression_and_repair(self):
        masks=np.array([[0.,.4,.9,.1,.2,.3,.2,.3,.4]])
        out=dt.sequence(masks)
        np.testing.assert_allclose(out[0,:,0],[0,0,.2,.4,.65,.9,.65,.4,.2,0,0])

    def test_finish_prefers_balanced_art_before_first_fit(self):
        first = (np.array([0]),np.full((1,9),.54))
        better = (np.array([0]),np.full((1,9),.55))
        chosen,total=dt.extend(np.full((1,9),0.),[first,better],np.full(9,55.))
        self.assertEqual(chosen,[1])

    def test_replace_single_oversized_mark_without_resizing(self):
        layers=[(np.array([0]),np.full((1,9),v)) for v in (.5,.4,.3)]
        self.assertEqual(dt.substitute(layers,1,np.full(9,40.)),1)
        self.assertEqual(dt.substitute(layers,1,np.full(9,60.)),0)

    def test_roughness_matches_header(self):
        colors=np.array([[0,0,0],[1,1,1],[1,0,0],[0,1,0],[0,0,1]],float)
        np.testing.assert_array_equal(np.rint(dt.roughness(colors,{})*255),[230,89,242,217,204])

    def test_variants_require_matching_sources_coverage_size_and_distinctness(self):
        from copy import deepcopy
        a=dict(source='a',art='b',profile='c',layout=0,marks=[dict(point=[0,1,2])],
               stats=dict(tile=62.5,accepted=True,coverage=[10]*9,target=[10]*9))
        b=deepcopy(a)
        b.update(layout=1,marks=[dict(point=[1,0,2])])
        self.assertFalse(dt.variant_errors([a],b))
        self.assertIn('duplicate',dt.variant_errors([a,b],b))
        b['stats'].update(tile=50,coverage=[8]*9)
        b['source']='other'
        self.assertEqual(set(dt.variant_errors([a],b)),{'identity','size','coverage'})

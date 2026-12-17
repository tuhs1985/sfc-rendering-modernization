import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import damage_repack as p


def layer(i,alpha=1.):
    return np.array([i]),np.full((1,9),alpha,np.float32)


class RepackTests(unittest.TestCase):
    def test_does_not_count_overlapping_alpha_twice(self):
        self.assertAlmostEqual(p.coverage([layer(0,.5),layer(0,.5)],2)[0],37.5)

    def test_reserves_existing_and_checks_new_placements(self):
        result = p.fill([layer(0)],[layer(0),layer(1),layer(1),layer(2)],4,np.full(9,75.))
        self.assertEqual(result['added'],[1,3])
        self.assertTrue(result['within_tolerance'])

    def test_station_replaces_visible_stretch_without_changing_good_anchors(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        import library_layout
        def measure(uv,region,tile):
            return dict(bad=float(uv==1),severe=0,coverage=[0,0,int(uv!=3)])
        marks=[dict(uv=i,region=0) for i in range(4)]
        sample=SimpleNamespace(size=4,measure=measure)
        def layers(samples,items):
            return [layer(m['uv'],float(m['uv']!=3)) for m in items]
        with patch.object(p,'layers',layers):
            before=[marks[0],marks[1],marks[3]]
            result=library_layout.station_repair(sample,before,[marks[2]],1)
            self.assertEqual(result,([marks[0],marks[3],marks[2]],1,1))
            self.assertEqual(library_layout.station_repair(sample,before,[],1),
                             ([marks[0],marks[3]],1,0))

    def test_infeasible_target(self):
        r = p.fill([layer(0)],[layer(0)],4,np.full(9,75.))
        self.assertEqual(r['added'],[])
        self.assertFalse(r['within_tolerance'])
        self.assertEqual(r['shortfall'],[50.]*9)

    def test_no_overfill_and_zero_ink(self):
        self.assertEqual(p.fill([layer(0)],[layer(1),layer(2,0)],4,np.full(9,25.))['added'],[])

    def test_weighs_all_levels(self):
        a = layer(1)
        a[1][:,:8] = 0
        self.assertEqual(p.fill([], [a,layer(2)],4,np.full(9,25.))['added'],[1])

    def test_two_complementary_placements_beat_one_near_match(self):
        left,right = layer(1),layer(2)
        left[1][:,4:] = 0
        right[1][:,:4] = 0
        result = p.fill([], [layer(0,.9),left,right],4,np.full(9,25.))
        self.assertEqual(result['added'],[2,1])

    def test_singular_fit_preserves_local_original(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        skin = SimpleNamespace(parent=[3,4],bary=np.array([np.eye(3),np.eye(3)]))
        mark = dict(uv={3:np.eye(3,2)})
        with patch.object(p.retry,'retry',side_effect=np.linalg.LinAlgError('Singular matrix')):
            row,u,v = p.fit_or_original(SimpleNamespace(skin=skin),mark,10.,False)
        self.assertEqual(row['fallback'],'Singular matrix')
        self.assertEqual(list(v),[0])
        np.testing.assert_array_equal(u[0],mark['uv'][3])
        self.assertIs(u,v)

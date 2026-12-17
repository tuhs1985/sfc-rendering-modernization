"""Custom card support must follow connected exterior faces across material seams."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/ue_wrapper'))
from damage_continuation import extend


class ContinuationTest(unittest.TestCase):
    def setUp(self):
        self.xyz = np.array([[[0,0,0],[1,0,0],[0,1,0]],
                             [[0,1,0],[1,0,0],[1,1,0]],
                             [[1,1,0],[1,0,0],[2,0,0]]], float)
        self.rows = [(0,np.eye(3),self.xyz[0,:,:2]*.25+.25)]

    def run_chart(self, alpha=1):
        mapped = dict(charts=[dict(rows=self.rows)])
        extend(self.xyz, mapped, lambda uv, i: np.full(len(uv),alpha)-.5, 2., [np.array([2.,1.])])
        return self.rows

    def test_independent_vertices_rectangular_card_and_multiple_edges(self):
        self.rows[0][2][:,0] *= .5
        self.xyz[2,2] = [1.8,0,.6]
        self.run_chart()
        self.assertEqual([f for f,_,_ in self.rows],[0,1,2])
        np.testing.assert_allclose(self.rows[-1][2],[[.25,.5],[.25,.25],[.375,.25]])

    def test_real_gap(self):
        self.xyz[1,:,2] += .0001
        self.assertEqual(len(self.run_chart()),1)

    def test_ambiguous_edge(self):
        self.xyz = np.concatenate((self.xyz,self.xyz[1:2]))
        self.assertEqual(len(self.run_chart()),1)

    def test_no_pigment(self):
        self.assertEqual(len(self.run_chart(0)),1)

    def test_partial_cut_not_reopened(self):
        self.rows[0][1][0] = [.5,.5,0]
        self.assertEqual(len(self.run_chart()),1)

    def test_foldback(self):
        self.xyz[1,2] = [.1,.1,.01]
        self.assertEqual(len(self.run_chart()),1)

    def test_partial_destination_stays_clipped(self):
        cut = np.eye(3)
        cut[1] = [.2,.8,0]
        self.rows.append((1,cut,np.eye(3,2)))
        self.assertEqual(len(self.run_chart()),2)

    def test_card_raster_crosses_window_and_recovers_from_overflow(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        import damage_selection
        import library_atlas
        cards = damage_selection.cards
        # An opaque island exists only at heavy damage. The two preceding
        # levels must not stop the last one from crossing the shared edge.
        paint = np.ones((16,16,8),np.float32)
        blank = paint*0
        stamp = cards.Stamp(4.,4.,(blank,blank,paint))
        pack = SimpleNamespace(stamps={'a':stamp},relief=False)
        layout = dict(faces=3,charts=[dict(key='a',age=0,region=0,rows=self.rows)])
        def render():
            return cards.rasterize(layout,self.xyz,pack,0)
        tex,corners,keys = render()
        _,tags = library_atlas.sample(tex,corners,np.arange(3),np.full((3,3),1/3),by_chart=True)
        self.assertEqual(tags.tolist(),[0,0,0])
        with patch('damage_continuation.cut_length',side_effect=[4.,2.]):
            _,protected,_ = render()
        self.assertTrue((protected[1:]==-1).all())
        self.assertEqual(len(self.rows),1)
        build = library_atlas.build
        def limited(*args,**kwargs):
            if len(args[1]['charts'][0]['rows'])>1:
                raise ValueError('Atlas overflow')
            return build(*args,**kwargs)
        with patch.object(library_atlas,'build',limited),self.assertWarns(UserWarning):
            _,corners,_ = render()
        self.assertTrue((corners[0]>=0).all())
        self.assertTrue((corners[1:]==-1).all())

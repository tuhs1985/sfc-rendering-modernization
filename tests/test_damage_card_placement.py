"""The offline custom solver must work without stock art or chart data."""
import unittest
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import damage_selection as selection
from damage_cards import Stamp
import card_placement as placement


def stamp(w=4,offset=0,glow=0):
    pixels=np.zeros((32,32,8),np.float32)
    pixels[6:26,8+offset:20+offset,3]=1
    pixels[...,4]=glow
    return Stamp(w,3,(pixels,pixels,pixels))


class CardPlacementTest(unittest.TestCase):
    def test_physical_dimensions_and_alpha_drive_placement(self):
        def solve(card):
            surface=placement.exterior.Skin(
                xyz=np.array([[[0.,0,0],[12,0,0],[0,12,0]]]),tri=np.array([[0,1,2]]),
                parent=np.array([0]),bary=np.eye(3)[None],labels=np.array([0]),
                graph={},joins=[],open_edges=3,cuts=0)
            return placement.solve(surface,{'a':card},1,2,0,True,lambda:None)
        def signature(charts):
            return [(c['key'],c['age'],c['rows'][0][2].tolist()) for c in charts]
        base=signature(solve(stamp()))
        self.assertTrue(base)
        self.assertEqual(base,signature(solve(stamp(glow=1))))
        self.assertNotEqual(base,signature(solve(stamp(offset=5))))
        self.assertNotEqual(base,signature(solve(stamp(w=5))))

    def test_regional_credit_tracks_painted_area_without_hull_names(self):
        points=np.zeros((100,3))
        groups=placement.Regions(points,np.repeat([11,47],[80,20]),np.full(3,.10))
        ink=np.ones((2,3))
        groups.add(np.arange(8),np.ones((8,3)))
        self.assertGreater(groups.credit(np.arange(80,82),ink),groups.credit(np.arange(8,10),ink))
        # A crossing earns credit on the receiving surface even if seeded elsewhere.
        self.assertAlmostEqual(groups.credit(np.array([8,80]),ink),.5)
        groups.add(np.arange(80,82),ink)
        self.assertEqual(groups.credit(np.arange(82,84),ink),0.)
        np.testing.assert_allclose(groups.deficit(np.array([8,83]),0),[0,0])

    def test_single_shell_balances_distant_areas_at_each_tier(self):
        points=np.zeros((100,3))
        points[50:,0]=10
        regions=placement.Regions(points,np.zeros(100),np.full(3,.1))
        regions.add(np.arange(5),np.ones((5,3)))
        self.assertEqual(regions.credit(np.array([7]),np.ones((1,3))),0)
        self.assertEqual(regions.credit(np.array([70]),np.ones((1,3))),1)
        regions.add(np.arange(50,55),np.tile([0.,0.,1.],(5,1)))
        self.assertEqual(regions.credit(np.array([70]),np.array([[0.,0.,1.]])),0)
        self.assertEqual(regions.credit(np.array([70]),np.array([[1.,0.,0.]])),1)

    def test_disconnected_thin_shells(self):
        from types import SimpleNamespace
        xyz=np.array([[[0.,0,0],[2,0,0],[0,2,0]]])
        skin=SimpleNamespace(xyz=np.concatenate([xyz,xyz+[0,0,.001]]),graph={})
        self.assertEqual(set(placement.unfold(skin,0,xyz[0].mean(0),10)),{0})

    def test_late_hits_only_reserve_reachable_art(self):
        card=stamp()
        card=Stamp(4,3,(*card.tiers[:2],np.ones_like(card.tiers[-1])))
        full=placement.footprint(card,1)
        late=placement.footprint(card,1,2)
        np.testing.assert_equal(full[0],late[0])
        self.assertLess(late[2],full[2])

    def test_cache_versions(self):
        from types import SimpleNamespace
        pack=SimpleNamespace(shape='a'*64,relief=True)
        row=dict(layout='b'*64,key='c'*64)
        old=selection.binding_key(row,pack)
        pack.placement='authored-footprint.2'
        previous=selection.binding_key(row,pack)
        pack.placement=selection.lookup.DIRECT
        self.assertNotEqual(previous,selection.binding_key(row,pack))
        self.assertNotEqual(old,selection.binding_key(row,pack))


    def test_late_heavy_cannot_steal_existing_light(self):
        from types import SimpleNamespace
        import library_atlas
        paint=np.ones((8,8,8),np.float32)
        blank=paint*0
        older=selection.cards.Stamp(1.,1.,(paint*.7,)*3)
        late=selection.cards.Stamp(1.,1.,(blank,blank,paint))
        pack=SimpleNamespace(stamps={'older':older,'late':late},relief=False)
        xyz=np.array([[[0.,0,0],[1,0,0],[0,1,0]]])
        rows=[(0,np.eye(3),xyz[0,:,:2])]
        charts=[dict(key=k,age=a,rows=rows,region=0) for k,a in [('late',2),('older',0)]]
        tex,uv,keys=selection.cards.rasterize(dict(faces=1,charts=charts),xyz,pack,0)
        _,tags=library_atlas.sample(tex,uv,np.array([0]),np.ones((1,3))/3,by_chart=True)
        self.assertEqual(keys[tags[0]],'older')

    def test_cancel_before_placement(self):
        from types import SimpleNamespace
        surface=SimpleNamespace(xyz=np.array([[[0.,0,0],[2,0,0],[0,2,0]]]))
        def stop():
            raise InterruptedError
        with self.assertRaises(InterruptedError):
            placement.solve(surface,{'a':stamp()},1,2,0,True,stop)

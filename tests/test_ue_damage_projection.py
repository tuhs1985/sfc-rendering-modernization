"""Optional UE interpretation: no source edits or cross-session projection frames."""
import copy
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/rendering/ue'))
from damage_projection import ProjectionFrames, projection_coordinates, axis_weights, blend_samples

def asset(points=None,triangles=None):
    points=points or ((0.,0.,0.),(2.,0.,0.),(0.,3.,0.),(0.,0.,4.))
    triangles=triangles or ((0,2,1),(0,1,3),(0,3,2),(1,2,3))
    return NS(positions=points,corners=tuple((i,(0,0,1),(0,0)) for t in triangles for i in t),
              polygons=tuple((0,3*i) for i in range(len(triangles))),geometry_content=str(points))

class ProjectionTests(unittest.TestCase):
    def fixture(self):
        a=asset();b=asset(tuple(tuple(v/2 for v in p) for p in a.positions),((0,2,1),))
        return NS(session='A',assets={'intact':a,'piece':b},revisions={1:('intact',5,1,1),2:('piece',0x80000001,2,2)},
                  origins={1:{'fragment':None},2:{'fragment':{'parent_owner_epoch':5,'index':0}}})
    def test_intact_and_piece_share_root_and_rest_coordinates_after_parent_retirement(self):
        r=self.fixture();f=ProjectionFrames();a=f.frame(r,1);b=f.frame(r,2)
        self.assertTrue(b['qualified'],b);self.assertEqual(b['scale'],2)
        self.assertEqual(a['root_owner_epoch'],b['root_owner_epoch'])
        self.assertEqual(a['seed'],b['seed']);self.assertEqual(b,f.frame(r,2))
        for p,q in zip(r.assets['intact'].positions,r.assets['piece'].positions):
            self.assertEqual(projection_coordinates(p,a),projection_coordinates(q,b))
    def test_unknown_or_changed_shape_falls_back_without_rejecting_ship(self):
        r=self.fixture();r.revisions.pop(1);self.assertFalse(ProjectionFrames().frame(r,2)['qualified'])
        r=self.fixture();r.assets['piece']=asset(((0,0,0),(1,0,0),(0,1.5,0),(.1,0,2)),((0,2,1),))
        self.assertFalse(ProjectionFrames().frame(r,2)['qualified'])
    def test_session_isolation_and_ambiguity(self):
        r=self.fixture();f=ProjectionFrames();f.frame(r,1);r.session='B'
        with self.assertRaisesRegex(ValueError,'session'):f.frame(r,2)
        r=self.fixture();r.revisions[3]=('intact',5,1,1);r.origins[3]={'fragment':None}
        frames=ProjectionFrames()
        self.assertEqual(frames.frame(r,2)['parent_revision'],1)
        # A second genuinely different shape can prove the same subset.
        r.assets['other']=asset(triangles=((0,2,1),(0,1,3),(0,3,2)))
        r.assets['other'].geometry_content='distinct-triangles'
        r.revisions[3]=('other',5,1,1)
        self.assertFalse(frames.frame(r,2)['qualified'])
        r.assets['other']=asset(((0,0,0),(1,0,0),(0,1.5,0),(.1,0,2)))
        self.assertEqual(frames.frame(r,2)['parent_revision'],1)

    def test_late_parent_is_retried(self):
        r=self.fixture();frames=ProjectionFrames();parent=r.revisions.pop(1)
        self.assertFalse(frames.frame(r,2)['qualified'])
        r.revisions[1]=parent
        self.assertTrue(frames.frame(r,2)['qualified'])

    def test_ties_nonzero_normal_and_sharpness(self):
        self.assertEqual(axis_weights((1,1,0),'Hard-axis'),(1,0,0))
        self.assertEqual(axis_weights((1,1.0000005,0),'Hard-axis'),(1,0,0))
        self.assertEqual(axis_weights((1,1.1,0),'Hard-axis'),(0,1,0))
        self.assertEqual(axis_weights((1,1,0),'Triplanar'),(.5,.5,0))
        self.assertGreater(axis_weights((2,1,0),'Triplanar',8)[0],axis_weights((2,1,0),'Triplanar',1)[0])
    def test_alpha_premultiplication_does_not_bleed_black(self):
        rgba,si,rough=blend_samples((.5,.5,0),((1,0,0,1),(0,0,0,0),(0,0,0,0)),((2,0,0),(0,0,0),(0,0,0)),(.2,1,1))
        self.assertEqual(rgba,(1,0,0,.5));self.assertEqual(si,(2,0,0));self.assertAlmostEqual(rough,.2)
    def test_returned_frame_cannot_mutate_cached_rest_transform(self):
        r=self.fixture();frames=ProjectionFrames();first=frames.frame(r,2)
        first['offset'][0]=12345
        self.assertNotEqual(frames.frame(r,2)['offset'][0],12345)
        self.assertTrue(all(not p.vertex_maps for p in frames.proofs.values()))

    def test_immutable_arrays(self):
        r=self.fixture();before=copy.deepcopy(r.assets);ProjectionFrames().frame(r,2)
        self.assertEqual(vars(before['piece']),vars(r.assets['piece']))



class VolumeTests(unittest.TestCase):
    def test_growth_reversal_and_seam(self):
        from damage_projection import volume_coverage
        seen = [set() for _ in range(3)]
        for i in range(-160,161):
            p = (i/100, .26, .35)
            masks = volume_coverage(p,.01,.07)
            self.assertEqual(sorted(masks),list(masks))
            for k,m in enumerate(masks):
                if m>.5: seen[k].add(i)
            # Same physical point approached from perpendicular triangles.
            left = volume_coverage((p[0]-1e-8,p[1],p[2]),.01,.07)
            right = volume_coverage((p[0],p[1]+1e-8,p[2]),.01,.07)
            self.assertLess(max(abs(a-b) for a,b in zip(left,right)),.0001)
        self.assertTrue(set()<seen[0]<seen[1]<seen[2])

    def test_fragment_and_coincident_feather(self):
        from damage_projection import volume_coverage
        reader=ProjectionTests().fixture()
        frames=ProjectionFrames()
        for rev in [1,2]:
            frame=frames.frame(reader,rev)
            positions=reader.assets[reader.revisions[rev][0]].positions
            rows=[volume_coverage(tuple(x/100 for x in projection_coordinates(p,frame)),0,0) for p in positions]
            self.assertTrue(all(x in (0,1) for row in rows for x in row))
            if rev==1: parent=rows
            else: self.assertEqual(parent,rows)

if __name__=='__main__':unittest.main()

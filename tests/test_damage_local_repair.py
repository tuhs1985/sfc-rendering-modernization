import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import damage_local_repair as lr


class RepairTest(unittest.TestCase):
    def test_reuse_exception_requires_continuity_and_detail(self):
        for excess in (.2012,.423):
            self.assertTrue(lr.reuse_ok("remap",True,[0,excess],[.938]*9,.956))
        for label,joint,reuse,kept,protected in [
                ("feather",True,.2,.94,.95),("turn",True,.2,.94,.95),
                ("remap",False,.2,.94,.95),("remap",True,.46,.94,.95),
                ("remap",True,.2,.89,.95),("remap",True,.2,.94,.89)]:
            self.assertFalse(lr.reuse_ok(label,joint,[reuse],[.99]*8+[kept],protected))
        self.assertTrue(lr.reuse_ok("feather",False,[.08],[.76]*9,.91))

    def setUp(self):
        self.xyz=np.array([[[0.,0,0],[1,0,0],[0,1,0]],[[0.,0,0],[1,0,0],[0,0,1]]])
        self.line=np.eye(3)[:2]
        self.skin=SimpleNamespace(xyz=self.xyz,graph={i:[(1-i,self.line,self.line,True)] for i in range(2)})
        self.good=self.xyz[0,:,:2]
        self.bad=self.good*np.array([1,.01])

    def test_unfold_keeps_correct_face_and_scale(self):
        result=lr.recover(self.skin,{0:self.good,1:self.bad},1)
        np.testing.assert_array_equal(result.uv[0],self.good)
        np.testing.assert_allclose(result.uv[1],self.good*[1,-1])
        self.assertEqual(result.remapped,{1})
        np.testing.assert_array_equal(self.bad[2],[0,.01])

    def test_detect_fold_with_no_scale_error(self):
        result=lr.recover(self.skin,{0:self.good,1:self.good},1)
        self.assertLess(result.uv[1][2,1],0)

    def test_never_continue_across_unlinked_gap(self):
        self.skin.graph={0:[],1:[]}
        result=lr.recover(self.skin,{0:self.good,1:self.bad},1)
        self.assertEqual(set(result.uv),{0})

    def test_fade_monotone_and_clamped(self):
        np.testing.assert_allclose(lr.fade(np.array([[.2,0,0],[.2,.5,0],[.2,1,0],[3.,0,0]]),
                                            self.xyz[:1,:2],1),[0,.5,1,1])

    def test_stop_at_blank_contact(self):
        result=lr.recover(self.skin,{0:self.good,1:self.bad},1,pigment=lambda line:0.)
        self.assertEqual(set(result.uv),{0})
        self.assertEqual(len(result.cuts),1)

    def test_retry_is_rigid_and_repeatable(self):
        repaired=lr.recover(self.skin,{0:self.good,1:self.bad},1)
        tries=list(lr.alternatives(self.skin,repaired,np.zeros(3)))
        self.assertEqual([k for k,_ in tries],[90,-90,180])
        for k,patch in tries:
            np.testing.assert_allclose(lr.risk(self.xyz,np.array(list(patch.uv.values())),1),1)

    def test_source_retention_ignores_duplicates_and_respects_feather(self):
        uv=np.array([[[0.,0],[1,0],[1,1]],[[0,0],[0,1],[1,1]]])
        masks=np.ones((8,8,9))
        xyz=np.dstack([uv,np.zeros(uv.shape[:2])])
        a=lr.retention(xyz,uv,masks,[],.1)
        b=lr.retention(xyz,uv,masks,[xyz[0,:2]],.4)
        c=lr.retention(xyz[[0,0]],uv[[0,0]],masks,[],.1)
        np.testing.assert_allclose(a,1)
        self.assertTrue(np.all(b<a))
        self.assertTrue(np.all(c<.6))

    def test_only_expand_on_compromised_component(self):
        selected=lr.compromised(np.array([5,5,9,9]),np.array([4.,1.,4.,1.]),np.array([6.,4.,1.,9.]))
        self.assertEqual(selected,{5})
        self.assertFalse(lr.compromised(np.array([5,5]),np.array([4.,1.]),np.array([6.,4.])))

    def test_detect_repeated_bright_art(self):
        uv=np.array([[[0.,0],[1,0],[1,1]],[[0,0],[0,1],[1,1]]])
        # Offset the diagonal to avoid exact samples on shared edges.
        uv[:,1:,1]+=0.012
        xyz=np.dstack([uv,np.zeros(uv.shape[:2])])
        masks=np.ones((16,16,1))
        _,once=lr.retention(xyz,uv,masks,[],.1,repeat=True)
        _,twice=lr.retention(np.stack([xyz[0],xyz[0]+[0,0,1]]),uv[[0,0]],masks,[],.1,repeat=True)
        self.assertLess(once[0],.01)
        self.assertGreater(twice[0],.4)

    def test_slender_edges_are_separated(self):
        self.skin.graph[0].append((1,self.line,self.line,False))
        self.skin.graph[1].append((0,self.line,self.line,False))
        self.assertEqual(len(lr.slender(self.skin,2)),1)

    def test_retry_must_keep_both_sides_of_the_contact(self):
        source={0:self.good,1:self.good*[1,-1]}
        patch=lr.Repair(source,set(),set(),[])
        check=lambda line: np.ones((len(line),9))
        self.assertTrue(lr.crosses(self.skin,patch,[0,1],check,.1))
        patch.cuts=self.xyz[:1,:2]
        self.assertFalse(lr.crosses(self.skin,patch,[0,1],check,.1))
        patch.cuts=[]
        del patch.uv[1]
        self.assertFalse(lr.crosses(self.skin,patch,[0,1],check,.1))

"""Compare recorded indexed hulls without using approximate culling to decide visibility."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))


class Geometry(unittest.TestCase):
    def classify(self,x,reverse=False):
        from review_geometry import classify
        vertices=np.array([[x,-.2,.5,1.],[x+.2,.2,.5,1.],[x+.3,-.2,.5,1.]])
        normals=np.array([[0.,0.,1. if reverse else -1.]])
        mesh=(vertices,np.array([[0,1,2]]),vertices[:1,:3],normals)
        return classify(mesh,np.eye(4),np.eye(4),1720)

    def test_whole_front_triangle_is_positive_evidence(self):
        self.assertEqual('front',self.classify(0)[0])
        self.assertEqual('uncertain',self.classify(0,True)[0])

    def test_partial_is_not_an_offscreen_decision(self):
        self.assertEqual('uncertain',self.classify(.9)[0])
        self.assertEqual('uncertain',self.classify(-1.2)[0])
        self.assertEqual(('outside','right',8.6),self.classify(1.01))

    def test_clocks_are_observation_gaps_and_never_invent_a_time(self):
        from review_startup import opening
        self.assertEqual(dict(first_list=4,first_publication=8,to_publication_ms=92.,
                              to_ready_offer_ms=193.,publication_to_ready_ms=101.),
                         opening(1000,100,(4,120),(8,192),293))
        blank=opening(1000,100,None,None,None)
        self.assertTrue(all(x is None for x in blank.values()))
        early=opening(1000,200,(3,100),(3,130),130)
        self.assertEqual(-70,early['to_publication_ms'])
        self.assertEqual(0,early['publication_to_ready_ms'])


if __name__=='__main__':
    unittest.main()

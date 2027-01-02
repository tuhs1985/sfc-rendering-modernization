"""The comparison must use authentic, ordered operations from a single back surface."""
import sys
from pathlib import Path
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import world_hud as hud


class PackedComparison(unittest.TestCase):
    def setUp(self):
        self.pen=dict(kind='letter',role=2,mode=28,image=5,generation=91,
                      order=1,x=2,y=1,w=2,h=1,colour=65535,clip=(0,0,4,3),key=7)
        self.library={(2,1,7):bytes((128,255))}

    def test_single_surface_and_order(self):
        pen=self.pen
        for k,v in [('image',6),('generation',92),('role',1),('mode',27),
                    ('x',-1),('key',8),('order',1),('clip',(0,0,1921,10))]:
            with self.subTest(field=k), self.assertRaises(ValueError):
                hud.prepare([pen,{**pen,'order':2,k:v}],self.library)
        self.assertEqual(len(hud.prepare([dict(kind='sky'),pen],self.library)),1)

    def test_candidate_matches_even_when_writes_are_invisible(self):
        start=np.zeros((3,4),dtype='<u2')
        bright=np.full_like(start,65535)
        src=hud.prepare([self.pen],self.library)
        target=start.copy()
        target[1,2:]=(33808,65535)
        stats=hud.compare(start,target,src)
        self.assertEqual((stats['coverage'],stats['changed']),(2,2))
        self.assertEqual(hud.compare(bright,bright,src)['changed'],0)
        target[0,0]=1
        with self.assertRaises(ValueError):
            hud.compare(start,target,src)

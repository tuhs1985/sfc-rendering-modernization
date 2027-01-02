"""Mixed, late and unidentified commands are never a licence to suppress."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import world_split as split


def rows():
    s=split.FIRST
    # Two simultaneous namespaces, each using placement ID one. The
    # unknown quad drains AFTER a new primitive begins, before a linked
    # model and the pause command. Preserve the original source ordinal.
    def row(k,*a):
        return [s,split.C.NAMES.index(k),*a,*([0]*(8-len(a)))]
    return np.array([
        row('immediate',1,0,7), row('immediate',2,12,7),
        row('accepted',1,0,0,6,0,44,1,0),
        row('device',7,1,4,4,6,1,1,1),row('applied',7,44,0,1,44),
        row('placed',1,1,1,8,5,0,7,9),
        row('accepted',1,2,0,3,0,44,257,1),
        row('device',8,1,4,3,3,1,1,1),row('applied',8,44,0,1,44),
        row('accepted',2,0,0,6,0,44,1,12),
        row('device',9,1,4,4,6,1,1,1),row('applied',9,44,0,1,44)],dtype='<u4')


class Split(unittest.TestCase):
    def test_original_producer_survives_late_drain(self):
        accept,tags,calls,_,handles=split.label(rows())
        self.assertEqual(tags.tolist(),[22,1,12])
        d=split.report(accept,tags,calls,np.array([3,6,6]),handles,count=1)
        self.assertEqual(d['unknown']['ranges'],1)
        self.assertEqual(d['groups']['unknown_quads']['before'],1)
        self.assertEqual(d['groups']['pause']['after'],1)
        self.assertEqual(d['native']['mixed'],0)
        self.assertEqual(d['native']['contributors'],{'unknown_quads':1,'linked_hull':1,'pause':1})
        self.assertEqual(d['translated']['mixed'],1)
        self.assertEqual(d['translated']['lists_and_primitives'],1)
        self.assertFalse(d['suppression_allowed'])

    def test_missing_or_displaced_identity_and_lengths_rejected(self):
        for i,k,v in ((0,2,5),(0,0,1),(0,4,6),(6,8,1),(5,6,0),(7,6,6),(8,2,5),
                      (2,4,2),(2,9,10),(3,4,2),(7,9,0)):
            with self.subTest(i=i,k=k,v=v),self.assertRaises(ValueError):
                a=rows()
                a[i,k]=v
                split.label(a)

    def test_back_to_same_class_does_not_hide_interior_ui(self):
        d=split.packets(np.array([3,6,3]),np.array([12]),np.array([1,12,1]))
        self.assertEqual(d['pause_and_other'],1)
        self.assertEqual(d['contributors'],{'linked_hull':1,'pause':1})
        with self.assertRaises(ValueError):
            split.packets(np.array([3]),np.array([2]),np.array([1]))

    def test_cannot_borrow_work_from_adjacent_scene(self):
        for scene,other in ((split.FIRST,(2,)),(split.FIRST+1,(3,))):
            with self.assertRaises(ValueError):
                split.Capture().interval(scene,(3,),other)

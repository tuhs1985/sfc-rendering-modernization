"""Repeated submissions, layout controls and missing inputs for offline methods."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import world_fleet as fleet
import world_pause as pause


def sample(frame,order):
    m=tuple(np.eye(4).reshape(-1).tolist())
    placements=[(o,r,j,(*m[:3],float(j),*m[4:]),None,None) for o,r,j in order]
    return SimpleNamespace(frame=frame,scene=frame+5,camera=m*2+(200,30,1720,1020,860,510),
                           placements=placements,pieces=0)


class Formations(unittest.TestCase):
    def test_preserve_every_placement_and_order(self):
        a=sample(70,[(9,5,2),(9,5,3),(12,7,4),(9,5,5),(9,5,6)])
        b=sample(71,[(12,7,2),(9,5,3)])
        views,slots,revisions=fleet.schedule([a,b])
        self.assertEqual(revisions,{9:5,12:7})
        self.assertEqual(len(slots),5)
        self.assertEqual([d['model'][0][3] for d in views[0]['draws']],[2,3,4,5,6])
        self.assertEqual([d['owner'] for d in views[1]['draws']],[3,1])
        self.assertEqual(b.placements[0][:2],(12,7))

    def test_no_future_owner_or_lod_alias(self):
        valid=sample(3,[(2,4,1)])
        with self.assertRaises(ValueError):
            fleet.schedule([sample(2,[(2,0,1)]),valid])
        for repeat in [[(2,5,2)],[(3,4,3)],[(2,4,2),(2,4,2)],[(2,4,3),(2,4,2)]]:
            with self.assertRaises(ValueError):
                fleet.schedule([valid,sample(4,repeat)])
        valid.pieces=1
        with self.assertRaises(ValueError):
            fleet.schedule([valid])

    def test_peak_counts_and_budget(self):
        order=[(i+5,i+1,i+1) for i in range(256)]
        self.assertEqual(len(fleet.schedule([sample(3,order)])[1]),256)
        with self.assertRaises(ValueError):
            fleet.schedule([sample(3,[*order,(5,1,257)])])


class ProjectedCoverage(unittest.TestCase):
    mesh={'indices':[0,1,2],'corners':[[i,[],[]] for i in range(3)]}
    points=np.array([[0.,0.,100.],[2.,0.,100.],[0.,2.,100.]])

    def test_overlapping_and_uncovered_are_distinct(self):
        valid=np.ones((2,2),bool)
        depth=np.full(valid.shape,90.)
        self.assertEqual(fleet.empty_pose(self.points,self.mesh,depth,valid),('nearer',1))
        tiny=self.points*[.1,.1,1.]
        self.assertEqual(fleet.empty_pose(tiny,self.mesh,depth,valid),('no_strict_centre',0))
        with self.assertRaises(ValueError):
            fleet.empty_pose(self.points,self.mesh,depth+10,valid)
        valid[0,0]=False
        with self.assertRaises(ValueError):
            fleet.empty_pose(self.points,self.mesh,depth,valid)

    def test_actual_triangle_and_float32_bound(self):
        def check(plane,delta,x=.5):
            return fleet.check_depth(self.points+[0,0,plane-100],self.mesh,
                                     np.array([x]),np.array([.5]),np.array([plane-delta]))
        self.assertEqual(check(100,2),[])
        self.assertEqual(check(5200000,3)[0]['step_cm'],.5)
        for plane,delta,x in ((5200000,4.5,.5),(100,3,.5),(5200000,3,1.75)):
            with self.assertRaises(ValueError):
                check(plane,delta,x)


class Layouts(unittest.TestCase):
    def test_centres_and_discriminating_scores(self):
        self.assertEqual([pause.box(v) for v in pause.VIEWS.values()],
                         [(896,516),(996,516),(876,496),(976,496)])
        black=np.zeros((1080,1920,3),np.uint8)
        self.assertEqual(pause.scores(black),[0]*4)
        for i,v in enumerate(pause.VIEWS.values()):
            image=black.copy()
            x,y=pause.box(v)
            for u,_ in pause.PROBES:
                for j in (17,18,19,20,34,35,36,37):
                    image[y+j,x+u,1]=255
            scores=pause.scores(image)
            self.assertEqual(int(np.argmax(scores)),i)
            self.assertEqual(scores[i],96)

    def test_reject_bad_shape(self):
        with self.assertRaises(ValueError):
            pause.scores(np.zeros((2,2,3),np.uint8))

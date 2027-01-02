"""Decisions that cannot follow from triangle count or a visible backdrop."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import world_scenery as scenery

class SkyEvidence(unittest.TestCase):
    def test_unique_index(self):
        key=(12,32,222)
        slot=('space/SPACE04.mod',0,())
        self.assertEqual(scenery.choose({key:[slot]},key),('space/SPACE04.mod',0))
        for invalid in ([],[slot,slot],[('other/ship.mod',0,())],[('space/../else.mod',0,())]):
            with self.assertRaises(ValueError):
                scenery.choose({key:invalid},key)

    def test_exact_camera_and_translation(self):
        view=tuple(float(i) for i in range(38))
        sky=tuple(0. if i in (3,7,11) else x for i,x in enumerate(view))
        self.assertTrue(scenery.same_axes(view,sky))
        for j in (0,3,7,11,16,33):
            wrong=list(sky)
            wrong[j]+=1
            self.assertFalse(scenery.same_axes(view,tuple(wrong)))
        self.assertFalse(scenery.same_axes(view,None))
        self.assertFalse(scenery.same_axes(None,sky))
        self.assertFalse(scenery.same_axes(view[:-1],sky[:-1]))

class OrdinalChecks(unittest.TestCase):
    def test_local_slot_and_matching_camera(self):
        import world_ordnance as shots
        view=dict(view=[[1,0,0,0]]*4,projection=[[2,0,0,0]]*4,viewport=[200,30,1720,1020],
                  scene=12,frame=7,mission=1,draws=[dict(owner=2,ordinal=3)])
        row=(12,7,4,1,30,63,1234,None,b'missile.mod'+bytes(57))
        pose=tuple(float(i) for i in range(16))
        expected=tuple(sum(view['view']+view['projection'],[])+[200,30,1720,1020,860,510])
        shot=shots.placement(view,row,pose,expected,5)
        self.assertEqual((shot['owner'],shot['ordinal'],shot['role']),(5,4,'missile'))
        for bad in ((11,7,4),(12,6,4),(12,7,3)):
            with self.assertRaises(ValueError):shots.placement(view,bad+row[3:],pose,expected,5)
        with self.assertRaises(ValueError):shots.placement(view,row,pose,expected[:-1],5)
        with self.assertRaises(ValueError):shots.placement(view,row,pose,expected,2)
        with self.assertRaises(ValueError):shots.placement(view,row[:3]+(2,)+row[4:],pose,expected,5)

    def test_two_pass_evidence(self):
        import world_ordnance as shots
        passes=[(4,173,171,42),(4,172,170,42)]
        shots.check_passes(passes)
        for failing in (passes[:1],passes[::-1],passes[:1]+[(4,172,170,48)],
                        [(1,173,171,42),passes[-1]]):
            with self.assertRaises(ValueError):shots.check_passes(failing)

class ComparisonChecks(unittest.TestCase):
    def test_only_ordnance_differs(self):
        import review_world as review
        control=dict(frame=10,scene=15,mission=1,viewport=[0,30,1920,1020],
                     view=[1],projection=[2],draws=[dict(owner=1)])
        trial=dict(control,draws=control['draws']+[dict(owner=5,role='missile')])
        review.compare(trial,control)
        for change in (dict(frame=8),dict(view=[2]),dict(scene=14),dict(mission=2),
                       dict(viewport=[0,0,1920,1080]),dict(draws=[])):
            with self.assertRaises(ValueError):review.compare(trial,dict(control,**change))

    def test_difference_is_on_the_final_image(self):
        import review_world as review
        import numpy as np
        a=np.zeros((12,12,3),dtype=np.uint8)
        b=a.copy()
        b[3,4,0]=202
        b[8,7,2]=255
        b[0,0,0]=1
        boxes=[[3,2,6,5],[6,7,9,9]]
        result=review.subtract(a,b,boxes)
        self.assertEqual((result['other_pixels'],result['other_peak']),(0,1))
        self.assertEqual([m['peak'] for m in result['missiles']],[202,255])
        for bad in ([[0,0,2,2]],boxes+boxes,[[-2,2,6,5]],[[0,0,13,12]]):
            with self.assertRaises(ValueError):review.subtract(a,b,bad)
        with self.assertRaises(ValueError):review.subtract(a,a,boxes)

class BlackSkyChecks(unittest.TestCase):
    def test_projected_texture_bounds_are_conservative(self):
        import numpy as np
        from render_scenery import black_regions
        pts=np.array([[-.6,-.8,1],[.6,-.8,1],[0,.6,1]])
        uv=np.array([[.95,.4],[1.05,.4],[1,.6]])
        bmp=np.zeros((64,64,3),dtype=np.uint8)
        bmp[31,32]=255
        self.assertEqual(black_regions(pts,uv,bmp),1)
        bmp[31,1]=255
        with self.assertRaises(ValueError):
            black_regions(pts,uv,bmp)
        self.assertEqual(black_regions(pts+[3,0,0],uv,bmp),0)
        self.assertEqual(black_regions(pts*[1,1,-1],uv,bmp),0)
        with self.assertRaises(ValueError):
            black_regions(pts*np.nan,uv,bmp)

    def test_dark_frame_cannot_qualify_a_sequence_by_itself(self):
        from render_scenery import validate_track
        dark=dict(coloured=0,verified_black_triangles=3,unexplained=0,covered=24)
        sky=dict(coloured=2,unexplained=0,covered=24)
        validate_track([sky,dark])
        for sequence in ([],[dark],[sky,dict(dark,verified_black_triangles=0)],
                         [sky,dict(sky,unexplained=1)],[sky,dict(dark,covered=0)]):
            with self.assertRaises(ValueError):
                validate_track(sequence)


class SamplePriority(unittest.TestCase):
    def test_prefer_complete_view_on_equal_effect_count(self):
        from world_session import pick_effect
        from collections import Counter
        self.assertEqual(pick_effect({1:Counter(drone=1),2:Counter(drone=1,grid=4)},'drone'),2)
        self.assertEqual(pick_effect({1:Counter(shield=3),2:Counter(shield=1,grid=4)},'shield'),1)
        self.assertIsNone(pick_effect({1:Counter(grid=1)},'pause'))

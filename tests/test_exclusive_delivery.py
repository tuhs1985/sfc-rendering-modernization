"""An extra post-effect callback is not a new tactical scene."""
from pathlib import Path
from types import SimpleNamespace as Row
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import observation
from layer_survey import Packet
from review_layers import timeline


def paired(index,start):
    return Packet(start+10,start+60,start+62,start+63,start+64,start+65,
                  11,6,2,2,2,10,0,1920,1080,8,27,57,33,0,1,index,1,0)


def extra(index,start):
    return Packet(start+10,start+20,0,0,0,start+21,
                  1,0,1,2,2,1,0,1920,1080,8,27,0,0,0,0,index,1,66)


def frame(seq,start):
    f=Row(seq=seq,frame=seq-1,start=start+5,draw=start+14,finish=start+50,
          epoch=1,faults=0,primary=1)
    return f,{1:7},dict(begin=(1,),draw=(1,),end=(1,))


class Delivery(unittest.TestCase):
    def setUp(self):
        self.rows=[paired(1,100),paired(2,200),extra(3,300),extra(4,400),paired(5,500)]
        self.stamps=[100,199,299,399,499,599]
        self.scenes=[frame(1,100),frame(2,200),frame(3,500)]
        self.poses=[dict(frame=1,offered=222),dict(frame=2,offered=522)]

    def check(self):
        from review_delivery import delivery
        return delivery(self.rows,self.stamps,self.scenes,self.poses,1000)

    def test_two_interstitial_callbacks_keep_their_original_ordinals(self):
        with self.assertRaisesRegex(ValueError,'Duplicate pose'):
            timeline(self.rows,self.poses,self.stamps,1000,segments=True)
        r=self.check()
        self.assertEqual([3,4],r['between_scenes'])
        self.assertEqual((3,2,2),(r['linked_scenes'],r['linked_poses'],r['numbered']))
        self.assertEqual((1,5),(r['first_ordinal'],r['last_ordinal']))
        self.assertFalse(r['can_replace'])

    def test_missing_pose_does_not_erase_a_scene(self):
        self.poses.pop(0)
        r=self.check()
        self.assertEqual(3,r['linked_scenes'])
        self.assertEqual(1,r['linked_poses'])

    def test_do_not_discard_unknown_routes(self):
        for replacement in [paired(3,300),*(self.rows[2]._replace(**{field:value})
                for field,value in (('draws',2),('indexed',1),('errors',2),('first',0),
                                    ('stage',2),('read',320),('ordinal',99),('scene_flags',0)))]:
            with self.subTest(row=replacement),self.assertRaises(ValueError):
                self.rows[2]=replacement
                self.check()

    def test_duplicate_missing_or_split_scene_rejected(self):
        for change in (dict(seq=4),dict(frame=1),dict(frame=4),dict(faults=1),
                       dict(epoch=2),dict(start=490),dict(finish=570),dict(primary=0)):
            test=frame(3,500)
            vars(test[0]).update(change)
            self.scenes[-1]=test
            with self.subTest(change=change),self.assertRaises(ValueError):
                self.check()

    def test_reject_stale_pose_at_display_and_invalid_timing(self):
        for replacements in ([dict(frame=1,offered=222)]*2,[dict(frame=2,offered=322)],
                             [dict(frame=1,offered=522)],[dict(frame=2,offered=559)],
                             list(reversed(self.poses))):
            self.poses=replacements
            with self.subTest(poses=self.poses),self.assertRaises(ValueError):
                self.check()
        self.poses=[dict(frame=2,offered=522)]
        self.stamps[3]=290
        with self.assertRaises(ValueError):
            self.check()


if __name__=='__main__':
    unittest.main()

"""Audit the standalone ordering experiment with the public source and UE markers."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))


class Ordering(unittest.TestCase):
    def test_either_stage_can_be_first_but_each_must_have_its_own_image(self):
        from duplex_order import interleave
        rows=[dict(frame=i,origin=i*20,display='returned',end=i*20+29) for i in (1,2,3)]
        samples=[(45,1),(65,2),(85,3)]
        stages=[(29,7,1),(49,7,2),(69,7,3)]
        self.assertEqual(interleave(rows,samples,stages,1000)['taken_before_next_submit'],2)
        self.assertEqual(interleave(rows,[(48,1),(68,2),(85,3)],[(25,7,1),(45,7,2),(65,7,3)],1000)
                         ['taken_before_next_submit'],0)
        self.assertRaises(ValueError,interleave,rows,samples,stages+stages[:1],1000)
        self.assertRaises(ValueError,interleave,rows,[(45,1),(65,2),(85,2)],stages,1000)
        self.assertRaises(ValueError,interleave,rows,[(55,1),(65,2),(85,3)],stages,1000)
        partial=interleave(rows,samples,stages[:2],1000)
        self.assertEqual((partial['matched'],partial['unmatched']),(1,1))

    def test_preserve_misses_streaks_and_original_mission_origin(self):
        from duplex_order import service
        rows=[dict(frame=i,origin=i*20,deadline=i*20+(50 if i<2 else 33),offered=i*20+1,
                   display=d,inserted=g,elapsed_ms=-1 if i==1 else 1000+i,late=l)
              for i,(d,g,l) in enumerate((('busy',True,None),('returned',False,True),
               ('returned',True,False),('superseded',False,None),('returned',True,True),
               ('pending',True,None),('returned',True,False)),1)]
        s=service(rows,1000,True)
        self.assertEqual(s['startup']['without_return'],1)
        self.assertEqual(s['measured']['missed'],4)
        self.assertEqual(s['measured']['longest'],3)
        self.assertEqual(s['measured']['final_only'],2)
        self.assertEqual(s['measured']['insertion_misses'],2)
        self.assertEqual(service(rows,1000,False)['measured']['missed'],2)
        rows[2]['deadline']+=15
        self.assertRaises(ValueError,service,rows,1000,True)

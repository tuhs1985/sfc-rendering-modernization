"""Independent order and rejection controls for the isolated Device3 stream."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import source_records as rec


class OrderedRanges(unittest.TestCase):
    def test_split_and_merged_in_one_translation(self):
        labels=[(10,6),(20,12),(30,6)]
        self.assertEqual([(0,0,6,10),(0,6,3,20),(1,0,9,20),(1,9,6,30)],
                         rec.partition(labels,[9,15]))
        self.assertEqual([],rec.partition([],[]))

    def test_partial_shared_unknown_and_missing(self):
        for labels,calls in [([(1,6)],[4,2]), ([(1,3)],[3,3]), ([(1,6)],[3]),
                             ([(0,6)],[6]), ([(2,5),(8,1)],[6]), ([(1,0)],[]),
                             ([(2,3)],[0,3]), ([(1,219)],[219]), ([],[6])]:
            with self.subTest(labels=labels,calls=calls),self.assertRaises(ValueError):
                rec.partition(labels,calls)

    def test_source_packet_wrong_role_size_and_loss(self):
        rows=rec.recipe(1,False,False)
        self.assertEqual(42,sum(n for _,n in rec.parse(rows,1,False,False)))
        for i in range(len(rows)):
            with self.subTest(i=i),self.assertRaises(ValueError):
                rec.parse(rows[:i]+rows[i+1:],1,False,False)
        for name in (rec.PIECE,rec.RETURN,rec.REQUEST,rec.SLICE,rec.END):
            i=next(j for j,row in enumerate(rows) if row[1]==name)
            altered=list(rows[i])
            altered[3]^=1
            with self.assertRaises(ValueError):
                rec.parse(rows[:i]+[tuple(altered)]+rows[i+1:],1,False,False)
        with self.assertRaises(ValueError):
            rec.parse(rows,1,True,False)
        with self.assertRaises(ValueError):
            rec.parse(rows,2,False,False)

    def test_wrong_half_even_when_counts_match(self):
        left=rec.recipe(3,False,True)
        right=rec.recipe(3,True,True)
        self.assertEqual(24,sum(n for _,n in rec.parse(left,3,False,True)))
        self.assertEqual(len(left),len(right))
        with self.assertRaises(ValueError):
            rec.parse(left,3,True,True)

    def test_surface_stroke_shadows_and_no_change_intent(self):
        for style in range(3):
            pre=bytes(6144)
            packet=rec.writer_recipe(1,style,128)
            result=rec.replay(pre,packet,1,style)
            self.assertEqual(0x3ff,result[64*34+13])
            self.assertEqual(0,result[64*19+42])
            for i in range(len(packet)):
                with self.assertRaises(ValueError):
                    rec.replay(pre,packet[:i]+packet[i+1:],1,style)
            with self.assertRaises(ValueError):
                rec.replay(pre,rec.writer_recipe(1,style,127),1,style)

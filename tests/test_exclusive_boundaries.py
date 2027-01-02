import copy
import sys
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'
sys.path.insert(0,str(HERE))
import boundaries as b


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.rows=[
            dict(kind='SAMPLE',event_or_detail=event,thread='12',sequence_or_event=str(i+1),
                 ecx='0x1000' if i<3 else '0x3000',data1='0x2000',data2='0x3000',
                 data3=str(int(i==1)),data5='0x2000',elapsed_ms='123',hit='1',
                 return_or_stack0=hex(b.CALLERS[i]))
            for i,event in enumerate(b.ORDER)]

    def test_requires_no_owner_or_draw(self):
        self.assertEqual(b.review(self.rows)['outer_intervals'],1)
        self.assertFalse(b.review(self.rows)['camera_proven'])

    def test_wrong_context(self):
        for index,field in [(0,'data3'),(1,'ecx'),(1,'thread'),(1,'data1'),(2,'return_or_stack0'),
                            (2,'sequence_or_event'),(3,'ecx'),(3,'data5')]:
            with self.subTest(index=index,field=field):
                rows=copy.deepcopy(self.rows)
                rows[index][field]='1' if field=='data3' else '0'
                with self.assertRaises(ValueError):
                    b.review(rows)

    def test_incomplete_reordered_or_repeated(self):
        for rows in ([],self.rows[1:],self.rows[:-1],self.rows+self.rows[-1:],
                     [self.rows[i] for i in (0,2,1,3)]):
            with self.assertRaises(ValueError):
                b.review(rows)


if __name__=='__main__':
    unittest.main()

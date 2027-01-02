"""Regression tests for the private gate experiment. No game or desktop."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
import review_gate_pair as gp


def scene():
    # frame, alternative, native colour/depth errors, side colour/depth
    # errors, selected indices expected/seen, rejected, native/side calls
    return [[n,m,0,0,int(m in (1,2,3,11)),int(n!=545 and m in (1,2,3)),12,
             12 if m in (5,9,16) else 0,int(m in (6,13,14)),5,5 if m in (4,10,11,12,16) else 0,0,0,50,10,100,
             0,0,int(m in (1,2,3,11)),0,2 if m==16 else 0]
            for n in (545,1112,1812,2498) for m in range(1,17)]


class GatePair(unittest.TestCase):
    def test_report_has_no_live_authority(self):
        result=gp.measure(scene(),{n:12 for n in (545,1112,1812,2498)})
        self.assertFalse(result['can_replace'])
        self.assertEqual(result['matched']['bracket'],4)
        self.assertEqual(result['matched']['target'],4)
        self.assertEqual(result['matched']['ranges'],4)
        self.assertEqual(result['matched']['entry'],0)

    def test_adjacent_ship_passes(self):
        counts={n:12 for n in (545,1112,1812,2498)}
        rows=[r+[0] for r in scene()]+[r[:20]+[0,1] for r in scene()]
        result=gp.both_orders(rows,counts,1,'twins')
        self.assertEqual(result['shared_packets'],8)
        self.assertEqual(result['per_owner']['shared_packets'],0)
        self.assertEqual(result['per_owner']['matched']['ranges'],4)
        for altered in (rows[:-1],rows[64:]+rows[:64],rows[:64]*2,rows+rows[-1:]):
            with self.assertRaises(ValueError):
                gp.both_orders(altered,counts,1,'twins')
        rows[-1][-2]=1
        with self.assertRaises(ValueError):
            gp.both_orders(rows,counts,1,'twins')

    def test_stale_and_resource_controls(self):
        for i,col,value in [(11,4,0),(13,10,1),(14,8,0),(6,4,1),(7,5,1),(12,10,0),(12,11,1),(10,12,1),(10,15,23),(16,20,0),(5,20,3)]:
            rows=scene()
            rows[i-1][col]=value
            with self.subTest(mode=i),self.assertRaises(ValueError):
                gp.measure(rows,{n:12 for n in (545,1112,1812,2498)})

    def test_distinct_depth_and_repeated_reference(self):
        rows=scene()
        counts={n:12 for n in (545,1112,1812,2498)}
        with self.assertRaises(ValueError):
            gp.measure(rows,counts,'depth')
        rows[0][5]=17
        self.assertEqual(gp.measure(rows,counts,'depth')['matched']['replay'],4)
        rows[14][4]=8
        rows[14][19]=1
        self.assertEqual(gp.measure(rows,counts,'depth')['absent_changed'],1)

    def test_control_inputs(self):
        import struct
        payload=struct.pack('<I',3)
        for first,owner in enumerate((3,1,2)):
            payload+=struct.pack('<5I',545,owner,1,3*first,3)+struct.pack('<4fII2f',3,4,.9,1,0,0,1,1)*3
        self.assertEqual(gp.arrange(payload,'twins'),payload)
        actual=gp.arrange(payload,'recorded')
        self.assertEqual(struct.unpack_from('<I',actual)[0],2)
        self.assertEqual(struct.unpack_from('<5I',actual,4),(545,1,1,0,3))
        self.assertEqual(struct.unpack_from('<5I',actual,120),(545,2,1,3,3))
        self.assertEqual(actual[24:120],payload[140:236])
        depth=gp.arrange(payload,'depth')
        self.assertAlmostEqual(struct.unpack_from('<f',depth,32)[0],.912)
        self.assertEqual(depth[120:],payload[120:])
        for bad in (payload[:-1],payload+b'!',b''):
            with self.assertRaises(ValueError):
                gp.arrange(bad,'depth')

    def test_repeat_and_pressure(self):
        cases=[*scene(),*scene()]
        altered=next(r for r in reversed(cases) if r[1]==12)
        altered[2]=104
        altered[16]=1
        counts={n:12 for n in (545,1112,1812,2498)}
        result=gp.series(cases,counts,2)
        self.assertEqual(result['matched']['frozen'],7)
        self.assertEqual(result['native_changes']['frozen'],1)
        self.assertEqual(result['replay_raw_side'],8)
        with self.assertRaises(ValueError):
            gp.series(cases[:-1],counts,2)

    def test_colour_amplitude_and_location(self):
        for i,col,value in [(10,16,1),(10,19,1),(10,17,301),(10,18,2),(6,16,10)]:
            rows=scene()
            rows[i-1][col]=value
            with self.subTest(mode=i,col=col),self.assertRaises(ValueError):
                gp.measure(rows,{n:12 for n in (545,1112,1812,2498)})

    def test_reject_bad_capture(self):
        for col,value in [(0,1),(1,3),(6,9),(8,1),(9,0)]:
            rows=scene()
            rows[4][col]=value
            with self.subTest(col=col),self.assertRaises(ValueError):
                gp.measure(rows,{n:12 for n in (545,1112,1812,2498)})
        for rows in [scene()[:-1],scene()+scene()[:1],scene()[::-1]]:
            with self.assertRaises(ValueError):
                gp.measure(rows,{n:12 for n in (545,1112,1812,2498)})

    def test_no_false_success_from_ambiguous_image(self):
        rows=scene()
        rows[0][4:6]=[0,0]
        with self.assertRaises(ValueError):
            gp.measure(rows,{n:12 for n in (545,1112,1812,2498)})
        rows=scene()
        for col in [2,3,4,5,7]:
            rows=scene()
            rows[4][col]=9
            if col in (2,4):rows[4][14+col]=1
            report=gp.measure(rows,{n:12 for n in (545,1112,1812,2498)})
            self.assertEqual(report['matched']['bracket'],3)
            self.assertEqual(report['native_changes'].get('bracket',0),int(col in (2,3)))

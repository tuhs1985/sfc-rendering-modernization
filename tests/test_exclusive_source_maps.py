"""Version 69 includes the device startup interval which precedes v52."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import source_maps as sm
import operation_trace as op


def trace(rows):
    frame=0
    for i,(name,*words) in enumerate(rows,1):
        yield op.Event(i,frame,sm.KINDS.index(name),*words,*([0]*(8-len(words))))
        frame+=name=='present'


def check(rows):
    return sm.lifetimes(trace(rows),1)


class Lifetimes(unittest.TestCase):
    def setUp(self):
        self.rows=[('device_begin',),('create',17,1),('buffer_map',17,2),('present',8),
                   ('buffer_unmap',17),('buffer_map',17,2),('present',8),
                   ('buffer_unmap',17),('destroy',17),('device_end',)]

    def test_two_distinct_ends(self):
        r=check(self.rows)
        self.assertEqual((1,1,2),(r['initial_open'],r['late_closes'],r['maps']))
        self.assertEqual(1,r['retired'])
        self.assertFalse(r['suppression_allowed'])

    def test_missing_open_repeated_end_and_zero_lifetime_are_rejected(self):
        for i in [0,1,2,3,4,5,6,7,8,9]:
            with self.subTest(i=i),self.assertRaises(ValueError):
                check(self.rows[:i]+self.rows[i+1:])
        for row in [('buffer_unmap',17),('destroy',17),('device_end',),('create',17,1),
                    ('draw',17),('unmap',17),('buffer_map',17,2),('map',17,1),
                    ('buffer_upload',17),('present',8),('buffer_unmap',99),('destroy',99)]:
            with self.subTest(row=row),self.assertRaises(ValueError):
                check(self.rows[:7]+[row]+self.rows[7:])

    def test_subresources_reuse_and_unsupported_map(self):
        sample=[('create',7,3),('map',7,1,1),('map',7,2,2),
                ('unmap',7,2),('unmap',7,1),('destroy',7)]
        self.assertEqual(4,check(self.rows[:4]+sample+self.rows[4:])['maps'])
        for fault in [[('map',7,3,0)], [('create',7,3),('buffer_map',7,1)],
                      [*sample,('create',7,3)],[*sample[:3],('unmap',7,0)],
                      [*sample[:2],('map',7,2,1)],[('create',7,1),('buffer_map',7,0)]]:
            with self.assertRaises(ValueError):
                check(self.rows[:4]+fault+self.rows[4:])

    def test_post_present_is_not_a_blanket_allowlist(self):
        with self.assertRaises(ValueError):check(self.rows[:-1]+[('copy',8,3),self.rows[-1]])
        with self.assertRaises(ValueError):check(self.rows+[('destroy',18)])
        with self.assertRaises(ValueError):check([self.rows[0]]+self.rows)
        with self.assertRaises(ValueError):check(self.rows[:2]+[('buffer_map',17,1)]+self.rows[2:])
        with self.assertRaises(ValueError):check(self.rows[:7]+[('buffer_unmap',17,0,1)]+self.rows[8:])
        with self.assertRaises(ValueError):
            sm.lifetimes(trace(self.rows),2)

    def test_hidden_readback_does_not_excuse_unknown_shutdown(self):
        # Additional GPU witness is allowed in the hidden child only.
        prefix=self.rows[:3]+[('create',19,3)]+self.rows[3:7]
        audit=[('copy',8,19),('map',19,1),('unmap',19)]
        trail=[('destroy',19)]+self.rows[7:]
        result=sm.lifetimes(trace(prefix+audit+trail),1,audit=True)
        self.assertEqual(result['late_closes'],1)
        with self.assertRaises(ValueError):check(prefix+audit+trail)
        with self.assertRaises(ValueError):
            sm.lifetimes(trace(prefix+audit+audit+trail),1,audit=True)
        with self.assertRaises(ValueError):
            sm.lifetimes(trace(prefix+audit+[('buffer_unmap',19)]+trail),1,audit=True)

    def test_direct_release_must_be_later_than_device_end(self):
        rows=[('device_begin',),('create',1,1),('create',2,1),('buffer_map',2,2),
              ('buffer_unmap',2),('destroy',2),('device_end',)]
        with self.assertRaises(ValueError):
            sm.offscreen_lifetime(trace(rows))
        valid=[(1,23,7),(1,23,9),(1,23,6)]
        def review(receipts,stream=rows):
            blob=b''.join(sm.NOTICE.pack(*x) for x in receipts).ljust(2049*16,b'\0')
            return sm.direct_lifetime(trace(stream),blob,23)
        good=review(valid)
        self.assertEqual((1,2,1),(good['retired'],good['direct_retirements'],good['maps']))
        self.assertEqual({1:2},good['late_buffer_ticks'])
        self.assertFalse(good['suppression_allowed'])
        for index,row in ((0,(1,23,6)),(1,(0,0,0)),(1,(2,23,9)),(1,(1,24,9)),(1,(1,23,7)),
                          (1,(1,23,4)),(2,(1,23,8)),(2,(1,23,3))):
            edited=valid.copy()
            edited[index]=row
            with self.subTest(index=index,row=row),self.assertRaises(ValueError):
                review(edited)
        for stream in (rows[:1]+[('create',1,3)]+rows[2:],rows[:4]+rows[5:],
                       rows[:2]+[('create',3,1)]+rows[3:],rows[:5]+rows[6:]):
            with self.assertRaises(ValueError):
                review(valid,stream)
        with self.assertRaises(ValueError):
            review(valid+[(1,23,9)])
        with self.assertRaises(ValueError):
            sm.direct_lifetime(trace(rows),b'',23)

    def test_preserve_prior_shutdown_rejection(self):
        data=b''.join(op.EVENT.pack(*r) for r in trace(self.rows))
        with self.assertRaisesRegex(ValueError,'Unbound work'):
            op.review_tail(data[:7*48],data[7*48:9*48],1,False)

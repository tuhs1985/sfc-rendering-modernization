"""Reject stale receipts, truncated joins and promotion of partial checks."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import review_source as review
import stage_source_burst as burst
import stage_source_stream as stream


class Review(unittest.TestCase):
    def test_comparison_preserves_types_and_unknowns(self):
        actual={'calls':1,'data':{20:('one','two')},'suppression_allowed':False}
        expected=json.loads(json.dumps(actual))
        review.same(expected,actual,'match')
        for diff in ({'calls':True},{'calls':0},{'data':{}},{'extra':1},
                     {'suppression_allowed':0},{'suppression_allowed':True}):
            with self.subTest(diff=diff),self.assertRaises(ValueError):
                review.same(dict(expected,**diff),actual,'test')
        with self.assertRaises(ValueError):
            review.same({},actual,'missing')

    def test_stream_requires_all_receipts(self):
        bound=[stream.full.recipe(i) for i in range(90)]
        with self.assertRaises(ValueError):
            stream.review(b'',bound)
        with self.assertRaises(ValueError):
            stream.review(bytes(90*stream.SUMMARY.size),bound[:-1])

    def test_negative_has_exact_progress_before_mismatch(self):
        for deferred,calls in ((False,3),(True,4)):
            row=(8,calls,2,1,6,0)
            stream.unannounced(8,row,deferred)
            for index in range(6):
                changed=list(row)
                changed[index]+=1
                with self.assertRaises(ValueError):
                    stream.unannounced(8,tuple(changed),deferred)

    def test_samples_are_not_complete_frames(self):
        sizes=[125,132,894,1250]
        rows=[]
        for group,mode in burst.load.sequence():
            if mode!=2:
                continue
            n=sizes[group]-2
            count=min(16,n-(16*(len(rows)//4))%n)
            rows.append(stream.SUMMARY.pack(len(rows)+1,count,count,count,count*6,1))
        good=b''.join(rows)
        summary=burst.sample_summary(good,sizes)
        self.assertEqual((5207,195805,0,False),tuple(summary[k] for k in
                         ('checked','not_checked','verified_frames','full_proof')))
        with self.assertRaises(ValueError):
            burst.verify_join(good,sizes)
        for damaged in (good[:-1],good+rows[0],rows[1]+good[len(rows[0]):],good[:-4]+bytes(4)):
            with self.assertRaises(ValueError):
                burst.sample_summary(damaged,sizes)

    def test_wrong_id_or_partial_inventory(self):
        runs=dict.fromkeys(review.CASES,'test-ab_cd987')
        runs['maps']='20270101-123456-123456-source-fixture'
        self.assertEqual(set(runs),set(review.locate(runs)))
        for bad in ({},{**runs,'more':'test-12345678'},{**runs,'maps':'test-12345678'},
                    {**runs,'load':'../some-path'},{**runs,'burst':None}):
            with self.assertRaises(ValueError):
                review.locate(bad)

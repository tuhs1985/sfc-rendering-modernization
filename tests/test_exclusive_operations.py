"""Match observed source work with the operation counters without assigning pixels."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
from test_exclusive_delivery import paired,extra,frame,Row
import draw_visibility as dv
import review_operations as ops


def scene(seq,start,primary=True):
    f,ids,cams=frame(seq,start)
    f.primary=int(primary)
    f.wrappers=1+f.primary
    calls=[Row(kind=dv.ALTERNATE,ordinal=1,tick=start+12)]
    if primary:
        calls.append(Row(kind=dv.PRIMARY,ordinal=2,tick=start+14,owner=seq))
    else:
        f.draw=0
        cams['draw']=None
        ids={}
    return f,ids,cams,calls,{},Row(outcome=0,tick=start+45)


class Operations(unittest.TestCase):
    def setUp(self):
        self.rows=[paired(1,100),paired(2,200),extra(3,300),paired(4,400)]
        self.scenes=[scene(1,100,False),scene(2,200),scene(3,400)]
        self.stamps=[100,200,300,400,500]

    def audit(self):
        return ops.account(self.rows,self.stamps,self.scenes,1000)

    def test_background_is_separate_from_missing_present_and_ship(self):
        report=self.audit()
        self.assertEqual({'other_models':1,'primary':2,'no_scene':1},report['intervals'])
        self.assertEqual(1,report['interstitial'])
        self.assertEqual(3,report['source']['alternate'])
        self.assertEqual(2,report['source']['primary'])
        self.assertEqual(34,report['observed']['draws'])
        self.assertEqual(27,report['conversion']['draws_before_pack'])
        self.assertEqual(6,report['conversion']['pack_and_unpack'])
        self.assertEqual(1,report['conversion']['outside_pair'])
        self.assertFalse(report['world_isolated'])
        self.assertFalse(report['suppression_allowed'])
        self.assertIsNone(report['executed_gpu_draws'])
        self.assertEqual(3,report['conversion']['mapped_round_trips'])

    def test_no_semantics_by_matching_a_count(self):
        self.rows[1]=self.rows[1]._replace(draws=4,indexed=2)
        report=self.audit()
        self.assertEqual(1,report['primary_counts']['same'])
        self.assertEqual(1,report['primary_counts']['different'])
        self.assertEqual(2,report['primary_counts']['unattributed'])

    def test_missing_model_and_broken_display_fail(self):
        self.scenes[0][3].clear()
        with self.assertRaises(ValueError):
            self.audit()
        for mutant in (dict(ordinal=99),dict(first=200),dict(end=333),dict(matched=0),
                       dict(draws=1,indexed=0),dict(resolve=240)):
            self.setUp()
            self.rows[1]=self.rows[1]._replace(**mutant)
            with self.subTest(mutant=mutant),self.assertRaises(ValueError):
                self.audit()

    def test_target_change_is_reported_not_assigned_to_ui(self):
        self.rows[3]=self.rows[3]._replace(scene_flags=14)
        q=self.audit()
        self.assertEqual(1,q['primary_counts']['target_risk'])
        self.assertEqual([4],q['target_examples'])
        self.assertFalse(q['world_isolated'])

    def test_cannot_join_two_scenes_or_silently_drop_one(self):
        self.scenes.insert(1,scene(2,110))
        with self.assertRaises(ValueError):
            self.audit()
        self.setUp()
        self.scenes.append(scene(4,600))
        with self.assertRaises(ValueError):
            self.audit()
        self.setUp()
        self.scenes.pop(1)
        self.scenes[1][0].seq=2
        with self.assertRaises(ValueError):
            self.audit()

    def test_non_tactical_or_partial_start_is_preserved(self):
        self.rows[2]=extra(3,300)._replace(errors=276,stage=8)
        q=self.audit()
        self.assertEqual(0,q['interstitial'])
        self.assertEqual({'276':1},q['errors_outside_pairs'])
        self.assertEqual(4,q['observed']['presents'])
        self.assertEqual(1,q['conversion']['outside_pair'])

    def test_orphan_camera_and_counter_mismatch(self):
        self.scenes[0][2]['end']=None
        with self.assertRaises(ValueError):
            self.audit()
        self.setUp()
        self.scenes[-1][0].primary=2
        with self.assertRaises(ValueError):
            self.audit()


if __name__=='__main__':
    unittest.main()

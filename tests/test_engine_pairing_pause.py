"""Native layer localization. A bright mark is evidence, never draw authority."""
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper/pairing'))


class TestPauseBoundary(unittest.TestCase):
    def test_measure_control_pixels_and_wrong_anchor(self):
        from pause_survey import score, PAIRS, LINES
        self.assertEqual(len(PAIRS)*len(LINES),96)
        for fill in (0,127,255):
            self.assertEqual(score(lambda x,y:fill),0)
        pixels={(x,y) for x,_ in PAIRS for y in LINES}
        self.assertEqual(score(lambda x,y:255*((x,y) in pixels)),96)
        self.assertEqual(score(lambda x,y:255*((x+100,y) in pixels)),0)
        self.assertEqual(score(lambda x,y:155*((x,y) in pixels)),0)
        self.assertEqual(score(lambda x,y:255 if (x,y) in pixels else 231),0)

    def test_separate_draw_stages_and_never_claim_intent(self):
        from pause_survey import classify
        for data,expected in [((85,80,80,79,0),'scene'),
                              ((0,2,93,90,92),'cpu_interval'),
                              ((0,2,0,90,0),'later'),
                              ((0,85,85,85,0),'ambiguous'),
                              ((85,82,0,0,95),'ambiguous'),
                              ((0,1,94,92,0),'ambiguous'),
                              ((29,18,92,92,90),'ambiguous'),
                              ((0,1,5,0,6),'no_signal')]:
            self.assertEqual(classify(*data),expected)
        with self.assertRaises(ValueError):
            classify(97,0,0,0,0)

    @staticmethod
    def route(ordinal):
        import layer_survey as ls
        return ls.Packet(1,2,3,4,5,6,4,1,2,2,2,10,0,1920,1080,8,27,57,33,0,1,ordinal,1,0)

    @staticmethod
    def record(ordinal=1,flags=31,score=90):
        import pause_survey as ps
        # hidden position absent, normal position first appears between CPU maps
        return ps.RECORD.pack(ordinal,flags,2,0,0,0,0,0,0,0,0,score,score,score,
                              6,1,4,0,*([0]*(2*ps.MAX_DRAWS-4)))

    def test_validate_ordinal_and_reject_corrupt_scores_or_missing_draws(self):
        from pause_survey import decode
        one=[self.route(1)]
        data=self.record()
        self.assertEqual(decode(data,one)[0]['positions'],['no_signal','cpu_interval'])
        for damaged in (data[:-1],data+data,self.record(8),self.record(score=97),
                        self.record(flags=64),data[:-1]+b'\1'):
            with self.assertRaises(ValueError):
                decode(damaged,one)

    def test_bad_route_or_unfinished_query_never_classified(self):
        from pause_survey import decode
        row=self.route(1)
        for bad in [dict(errors=1),dict(matched=0),dict(width=960),dict(stage=9)]:
            self.assertEqual(decode(self.record(),[row._replace(**bad)])[0]['state'],'route_rejected')
        self.assertEqual(decode(self.record(flags=15,score=0),[row])[0]['state'],'pending')

    def test_cannot_mistake_a_collision_for_permission(self):
        from pause_survey import summarize,decode
        report=summarize(decode(self.record(),[self.route(1)]))
        self.assertFalse(report['can_replace'])
        self.assertFalse(report['write_intent_known'])
        self.assertEqual(report['usable'],1)
        self.assertEqual(report['positions']['normal']['cpu_interval'],1)

    def test_pause_probe_is_distinct_from_unmodified_native_role(self):
        import observe_layers as old,observe_pause as new,stage_pause
        regular=old.NativeLayers([])
        trial=new.NativePause([])
        self.assertEqual(trial.trial,'B')
        self.assertIs(trial.files,stage_pause)
        self.assertNotEqual(regular.files.ADDON,trial.files.ADDON)
        self.assertNotEqual(regular.probe_id,trial.probe_id)
        self.assertNotEqual(regular.label,trial.label)
        self.assertFalse(trial.ue_first)
        self.assertFalse(trial.pointer_check)

    def test_no_positive_claim_from_metadata_or_incomplete_reduction(self):
        from stage_pause import validate_fixture
        with self.assertRaises(ValueError):
            validate_fixture([],dict(records=84),'SFC_PAUSE_CONTROL_PASS frames=12 pixels=24883200')
        with self.assertRaises(ValueError):
            validate_fixture([dict(state='pending')]*12,dict(records=84),'SFC_LAYER_FIXTURE_PASS')

    def test_prefixes_are_ordered_while_unfinished_samples_stay_unknown(self):
        import pause_survey as ps
        one=[self.route(1)]
        for flags,state in ((0,'incomplete'),(3,'incomplete'),(7,'incomplete'),
                            (15,'pending'),(47,'skipped')):
            self.assertEqual(ps.decode(self.record(flags=flags,score=0),one)[0]['state'],state)
        for flags in (2,4,9,11,16,23,32,48,63):
            with self.assertRaises(ValueError):
                ps.decode(self.record(flags=flags,score=0),one)
        values=list(ps.RECORD.unpack(self.record()))
        for idx,bad in ((3,1),(14,0),(15,1<<29),(15,0)):
            clone=values.copy()
            clone[idx]=bad
            with self.assertRaises(ValueError):
                ps.decode(ps.RECORD.pack(*clone),one)

    def test_never_join_unrelated_processes_or_unpinned_payloads(self):
        import pause_survey as ps
        import review_pause as review
        one=[self.route(1)]
        data=self.record()
        route=dict(pid=119,thread=10,pause=ps.report(data,one,119,10))
        self.assertEqual(len(review.check_counts(data,one,route)),1)
        for field in ('thread','pid','record_bytes','stride','sha256','usable','can_replace'):
            other=dict(route,pause={**route['pause'],field:42})
            with self.assertRaises(ValueError):
                review.check_counts(data,one,other)
        with self.assertRaises(ValueError):
            review.check_counts(self.record(score=81),one,route)

    @staticmethod
    def trial():
        import pause_survey as ps
        items,poses=[],[]
        for i in range(3*10):
            ordinal=1+i*ps.STRIDE
            mark=10<=i<20
            draws=((6,1),(48,3)) if mark else ((6,1),)
            items.append(dict(ordinal=ordinal,state='ready',overflow=0,draws=draws,
                        scores=(0,)*5+((0,0,88,88,88) if mark else (0,)*5),
                        positions=['no_signal','cpu_interval' if mark else 'no_signal']))
            for j in range(ps.STRIDE):
                poses.append(dict(frame=ordinal+j,offered=1000+17*(ordinal+j),camera=[[],[],[200,30,1720,1020]]))
        return items,poses

    def test_clocked_pause_brackets_report_correlations_only(self):
        from review_pause import assess
        items,poses=self.trial()
        info=assess(items,poses,1,1000)
        self.assertFalse(info['can_replace'])
        self.assertFalse(info['write_intent_known'])
        self.assertEqual(info['normal']['bracketed'][0]['stage'],'cpu_interval')
        self.assertEqual(info['normal']['bracketed'][0]['extra_draws'],[dict(count=48,state=3,minimum_extra=1)])
        self.assertFalse(info['hidden']['bracketed'])
        items[10]['overflow']=2
        sample=assess(items,poses,1,1000)['normal']['bracketed'][0]
        self.assertIsNone(sample['extra_draws'])

    def test_motion_other_location_or_missing_samples_cannot_bridge_the_gap(self):
        from review_pause import assess
        for mode in ('two','skip','moving','short','partial','viewport','transition','gap'):
            items,poses=self.trial()
            middle=items[14]
            if mode=='two':middle['positions'][0]='scene'
            if mode=='skip':middle['state']='pending'
            if mode=='moving':poses[middle['ordinal']-1]['camera'][0]=[1]
            if mode=='short':items=items[:22]
            if mode=='partial':middle['positions'][1]='ambiguous'
            if mode=='viewport':poses[middle['ordinal']-1]['camera'][2]=[0,30,1920,1020]
            if mode=='transition':poses[middle['ordinal']-1]['camera'][2]=[200,30,1680,980]
            if mode=='gap':
                for pose in poses[middle['ordinal']-1:]:pose['offered']+=1000
            self.assertEqual(assess(items,poses,1,1000)['normal']['bracketed'],[],mode)

    def test_translated_controls_require_all_images(self):
        from review_counter import compare
        with self.assertRaises(ValueError):
            compare(bytes(320))

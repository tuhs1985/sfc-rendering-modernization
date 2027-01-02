import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
import audit_missions as check


class ResetEvidence(unittest.TestCase):
    def setUp(self):
        self.poses={}
        self.offers=[]
        self.roster=dict(roster_limit_reached=False,roster=[
            dict(kind='first intact',frame=10,offered=2000,epoch=1),
            dict(kind='empty',retired_frame=14,last_epoch=1),
            dict(kind='first intact',frame=25,offered=9000,epoch=2)])
        for first,tick,owner in [(10,2000,1),(25,9000,2)]:
            for n,delta in enumerate([0,999,1000,1035]):
                f=first+n
                self.poses[f]=dict(frame=f,offered=tick+delta,sequence=f,cohort_hash=f+7,
                                    instances=[dict(owner_epoch=owner,revision=9)])
                self.offers.append(dict(frame=f,offered=tick+delta,sequence=f,hash=f+7,owner=owner,
                     revision=9,start=tick+delta-2,presented=tick+delta+14,
                     adaptive_budget_us=50000 if delta<1000 else 33333,outcome=2,policy=2))

    def evaluate(self):
        return check.budgets(self.poses,self.roster,self.offers,1000)

    def test_zoom_and_miss_streaks_use_pose_identity_and_contiguous_frames(self):
        rows=self.offers[:4]
        for i,r in enumerate(rows):
            pose=self.poses[r['frame']]
            pose['camera']=([[1,0,0,0],[0,1,0,0],[0,0,1,0]],[],(0,0,1024,768))
            pose['instances'][0]['model']=[[0,0,0,int(i==3)*3],[0,0,0,0],[0,0,0,-10]]
            r['outcome']=3
        labels={(1,9):'fca'}
        report=check.delivery([rows[0],*rows[2:]],self.poses,labels,1000)
        self.assertEqual(report['maximum_on_axis'][0]['model'],'fca')
        self.assertEqual(report['maximum_on_axis'][0]['offers'],2)
        self.assertEqual(report['maximum_on_axis'][0]['misses'],2)
        self.assertEqual(report['worst_fallback_streak'],[2,12,13])
        self.assertEqual(report['first_five_seconds']['misses'],3)
        self.assertEqual(report['first_five_seconds']['offers'],3)
        self.assertIsNone(report['first_inserted_frame'])
        rows[2]['outcome']=2
        report=check.delivery(rows,self.poses,{(1,8):'old'},1000)
        self.assertEqual(report['first_inserted_frame'],12)
        self.assertIsNone(report['maximum_on_axis'][0]['model'])
        self.assertEqual(report['maximum_on_axis'][0]['misses'],2)
        self.assertEqual(report['worst_fallback_streak'],[2,10,11])

    def test_performance_series_never_swaps_an_unrelated_session_into_a_mission(self):
        h=dict(pid=77,frequency=1000)
        samples=[dict(zoom=dict(begin_ns=q*1000000),processes=dict(sfc=dict(pid=77),ue=dict(pid=78)))
                 for q in (2010,2130,2225)]
        targets=dict(sfc=77,ue=78)
        check.match_samples(samples,targets,h)
        for bad in (dict(sfc=2,ue=78),dict(sfc=77,ue=80),dict(sfc=77,ue=77)):
            self.assertRaises(ValueError,check.match_samples,samples,bad,h)
        self.assertRaises(ValueError,check.match_samples,samples[::-1],targets,h)
        self.assertRaises(ValueError,check.match_samples,[],targets,h)

    def test_saved_worker_report_contains_launcher_exit_metadata(self):
        saved=dict(schema='sfc.performance.v1',stop_reason='stop',error=None,bytes=101,samples=9)
        summary=dict(saved,helper_exit=0,helper_error=None)
        check.match_summary(summary,saved,101,9)
        for bad in (saved,dict(summary,helper_exit=2),dict(summary,helper_error='timeout'),
                    dict(summary,bytes=102),dict(summary,samples=10)):
            self.assertRaises(ValueError,check.match_summary,bad,saved,101,9)
        for size,n in ((98,9),(101,10)):
            self.assertRaises(ValueError,check.match_summary,summary,saved,size,n)

    def test_counted_timeout_starts_window_not_first_insertion(self):
        self.offers[4]['outcome']=3
        missions=self.evaluate()['missions']
        self.assertEqual([m['startup_offers'] for m in missions],[2,2])
        self.assertEqual([m['startup_fallbacks'] for m in missions],[0,1])
        self.assertEqual([m['steady_frame'] for m in missions],[12,27])
        self.assertEqual(missions[1]['steady_offers'],2)
        self.assertIsNone(check.boundaries(self.poses,self.roster,1000)['enhanced_reset'])

    def test_incomplete_or_unjustified_reset_is_not_accepted(self):
        old=copy.deepcopy(self.roster)
        for bad in (dict(last_epoch=0),dict(retired_frame=11),dict(retired_frame=25),dict(kind='pause')):
            self.roster=copy.deepcopy(old)
            self.roster['roster'][1].update(bad)
            self.assertRaises(ValueError,self.evaluate)
        for bad in (dict(epoch=1),dict(offered=9001),dict(frame=26)):
            self.roster=copy.deepcopy(old)
            self.roster['roster'][2].update(bad)
            self.assertRaises(ValueError,self.evaluate)
        self.roster=old
        self.roster['roster_limit_reached']=True
        self.assertRaises(ValueError,self.evaluate)
        self.roster['roster_limit_reached']=False
        self.assertRaises(ValueError,check.boundaries,self.poses,self.roster,10000)
        self.roster['roster'].pop(1)
        self.assertRaises(ValueError,self.evaluate)

    def test_old_epoch_missing_stable_phase_and_deadline_drift_fail_closed(self):
        for n,bad in [(4,dict(owner=1)),(4,dict(owner=0x80000001)),(4,dict(revision=8)),
                      (4,dict(hash=10)),(5,dict(offered=9000)),(6,dict(policy=1))]:
            before=self.offers[n]
            self.offers[n]=dict(before,**bad)
            self.assertRaises(ValueError,self.evaluate)
            self.offers[n]=before
        self.offers=self.offers[:-2]
        self.assertRaises(ValueError,self.evaluate)

    def test_wrong_grace_is_identified_in_either_mission(self):
        self.offers[0]['adaptive_budget_us']=33333
        self.offers[4]['adaptive_budget_us']=33333
        self.offers[6]['adaptive_budget_us']=50000
        result=self.evaluate()
        self.assertFalse(result['enhanced_reset'])
        self.assertEqual([m['wrong_budget_frames'] for m in result['missions']],[[10],[25,27]])

    def test_missing_pose_is_counted_without_shifting_first_offer(self):
        del self.poses[26]
        result=self.evaluate()
        self.assertEqual(result['missions'][1]['unmatched_poses'],1)
        self.assertEqual(result['missions'][1]['first_frame'],25)
        self.assertTrue(result['enhanced_reset'])

    def test_new_native_requester_can_precede_its_prepared_pose(self):
        # A new hull opened the wait while UE could still return the other hulls.
        self.offers[5].update(owner=3,revision=12)
        self.poses[27]['instances'].append(dict(owner_epoch=3,revision=12))
        native=dict(status='observed',omitted=0,owners=[dict(
            owner_epoch=3,revision=12,status='observed',unavailable=1,last_frame=28)])
        def run():
            return check.budgets(self.poses,self.roster,self.offers,1000,native=native)
        result=run()
        self.assertTrue(result['enhanced_reset'])
        second=result['missions'][1]
        self.assertEqual(second['startup_offers'],2)
        self.assertEqual(second['unmatched_poses'],0)
        self.assertEqual(second['requesters_before_pose'],[
            dict(frame=26,owner=3,revision=12,first_pose=27)])
        self.assertEqual(len(self.poses[26]['instances']),1)
        self.offers[5]['adaptive_budget_us']=33333
        self.assertEqual(run()['missions'][1]['wrong_budget_frames'],[26])
        for key,value in [('revision',11),('status','native_binding_mismatch'),('last_frame',25),('unavailable',0)]:
            saved=native['owners'][0][key]
            native['owners'][0][key]=value
            self.assertRaises(ValueError,run)
            native['owners'][0][key]=saved
        self.assertRaises(ValueError,self.evaluate)
        self.poses[26]['instances'].append(dict(owner_epoch=3,revision=18))
        self.assertRaises(ValueError,run)
        self.poses[26]['instances'].pop()
        self.poses[25]['instances'].append(dict(owner_epoch=3,revision=12))
        self.assertRaises(ValueError,run)
        self.poses[25]['instances'].pop()
        self.poses[27]['instances'].pop()
        self.assertRaises(ValueError,run)

    def test_preparation_before_acquire_does_not_consume_grace(self):
        self.poses[25]['offered']=self.roster['roster'][2]['offered']=7900
        self.poses[25]['frame']=24
        self.poses[24]=self.poses.pop(25)
        self.roster['roster'][2]['frame']=24
        self.assertEqual(self.evaluate()['missions'][1]['startup_offers'],2)

    def test_same_timestamps_different_teardown_orders(self):
        from replay_missions import scenarios
        cases=scenarios([10,11,15,241,300],100)
        self.assertEqual([i for i,b in cases['only_before'] if b],[15])
        self.assertEqual([i for i,b in cases['only_after'] if b],[241])
        self.assertFalse(any(b for i,b in cases['not_seen']))
        dense=[10]+[i for i,b in cases['continuous']]+[300]
        self.assertTrue(all(y-x<100 for x,y in zip(dense,dense[1:])))
        self.assertRaises(ValueError,scenarios,[10,11,15,94],100)
        self.assertRaises(ValueError,scenarios,[10,11,15,241,510,600],100)

    def test_machine_results_must_match_the_actual_pose_sequence(self):
        from replay_missions import measured_windows
        rows=[(q['frame'],q['offered'],q['adaptive_budget_us'],q['adaptive_budget_us']//1000+
               (q['adaptive_budget_us']==33333)) for q in self.offers]
        self.assertEqual(measured_windows(self.poses,rows,1000),[10,25])
        for data in (rows[1:],rows+rows[:1],rows[::-1],[(10,2000,50000,51)]+rows[1:],
                     rows[:1]+[(11,2999,33333,34)]+rows[2:]):
            self.assertRaises(ValueError,measured_windows,self.poses,data,1000)

    def test_saved_gate_rejects_truncated_or_cross_run_counts(self):
        import struct
        raw=b''.join(struct.pack('<12IQ2I8Q',q['frame'],q['owner'],9,2,2,0,0,1,0,0,0,
                     q['adaptive_budget_us']<<16,q['offered'],0,0,q['start'],0,1,1,0,
                     q['presented'],q['sequence'],q['hash']) for q in self.offers)
        h=dict(written=8,read=8,requests=8)
        result=check.counted(raw,h,8)
        self.assertTrue(check.budgets(self.poses,self.roster,result,1000)['enhanced_reset'])
        for v,header in [(raw[:-1],h),(raw,dict(h,requests=7)),(raw,dict(h,read=7))]:
            self.assertRaises(ValueError,check.counted,v,header,8)

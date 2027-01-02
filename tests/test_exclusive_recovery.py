"""Offline evidence must not treat an old device, frame or first offer as current."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import verify_recovery as vr


class Recovery(unittest.TestCase):
    def test_negative_controls_require_a_real_drop_and_new_identity(self):
        messages=['software=1 signal=1','removed=887A0005','recreated=1 signal=1']
        self.assertEqual('887A0005',vr.check_device(messages))
        for bad in ([],messages[:-1],messages[::-1],messages*2,
                    [messages[0],'removed=00000000',messages[2]],
                    ['software=0 signal=1',*messages[1:]]):
            with self.assertRaises(ValueError):
                vr.check_device(bad)

    def test_gate_windows_use_current_publications_and_only_one_tick_source_rounding(self):
        records=[(10,100,1,100100),(11,100,1,100100),(12,100,1,100100)]
        # The shape must be independently checked, never inferred from the gate.
        with self.assertRaises(ValueError):
            vr.clock_check(records,[],10000000,[])
        expected=[(1,10000,50000,500000),(2,10010000,33333,333334),
                  (7,30150000,50000,500000),(8,40150000,33333,333334)]
        issued=[(x[0],x[1]) for x in expected]
        self.assertEqual([1,7],vr.clock_check(expected,issued,10000000,[1,7]))
        for i in range(4):
            q=expected.copy()
            q[2]=tuple(value+int(i==j) for j,value in enumerate(q[2]))
            with self.assertRaises(ValueError):
                vr.clock_check(q,issued,10000000,[1,7])

    def test_clock_cannot_grant_grace_to_a_retired_non_anchor(self):
        # Roster 1 and 2 was retired. Only 1 made a sealed request.
        self.assertEqual(([4],[4,2292]),vr.restart_cases([4,2292],True,1,2,2))
        self.assertEqual(([4],[4]),vr.restart_cases([4,2292],True,1,1,2))
        self.assertEqual(([4,2292],[4,2292]),vr.restart_cases([4,2292],True,1,3,2))
        self.assertEqual(([4],[4]),vr.restart_cases([4,2292],False,1,3,2))
        with self.assertRaises(ValueError):
            vr.restart_cases([4,2292],True,3,4,2)

    def test_retired_wingman_cannot_become_a_fresh_mission_leader(self):
        from test_exclusive_missions import MissionReview
        fixture=MissionReview()
        fixture.setUp()
        # Only owner 1 led the first mission. Owner 2 was present too.
        for pose in fixture.poses:
            if pose['frame']<=3:
                pose['instances'].append({'owner_epoch':2})
            else:
                pose['instances'][0]['owner_epoch']=3
        for scene,ids,_,calls,staged,end in fixture.scenes:
            if scene.frame<3:
                ids[2]=7
            if scene.frame>3:
                ids[3]=ids.pop(2)
                calls[0].owner=3
        fixture.trace['roster'][1]['last_epoch']=2
        fixture.trace['roster'][2]['epoch']=3
        self.assertEqual(2,fixture.report()['boundary']['last_epoch'])
        # A stale participant in staging alone also invalidates the boundary.
        fixture.scenes[4][4][2]=7
        with self.assertRaisesRegex(ValueError,'owner crossed'):
            fixture.report()
        fixture.scenes[4][4].clear()
        fixture.poses[2]['instances'][0]['owner_epoch']=2
        fixture.trace['roster'][2]['epoch']=2
        with self.assertRaisesRegex(ValueError,'fresh intact'):
            fixture.report()

    def test_wrong_or_truncated_device_proof_fails(self):
        for raw in (b'',bytes(80),b'not a scene'):
            with self.assertRaises(ValueError):
                vr.unpack(raw)


if __name__=='__main__':
    unittest.main()

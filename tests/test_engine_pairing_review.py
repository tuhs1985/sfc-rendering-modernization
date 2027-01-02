"""Pairing comparisons must split focus, preserve timeouts and refuse stale evidence."""
import sys
import json
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
from paired_review import focus_windows, window_report, timeline, owner_sets, read
from pairing_timing import ROW, summarize


def sample(t,focus,run=0):
    return dict(monotonic_ns=t*10**6, zoom=dict(foreground=focus,begin_ns=t*10**6,
                processes={'ue':dict(running_3d_100ns=run)}), processes={},gpus=[])


def pose(t,frame,owner=1):
    return dict(offered=t,frame=frame,instances=[dict(owner_epoch=owner,revision=owner)])


def image(t,idx,delay=3):
    return (t,t+1,t+2,t+2,t+2,t+delay,idx,idx)


class TrialReview(unittest.TestCase):
    def test_menu_transition_requires_two_new_outputs_and_no_forwarded_input(self):
        from paired_review import transition_report
        rows=[image(100,1),image(117,2),image(10122,3),image(10138,4)]
        state=dict(transitionCount=1,transitionResumed=1,transitionLast=2,transitionFirst=3,
                   transitionSecond=4,transitionBlockedAt=15,transitionResumedAt=15,
                   transitionPanels=42,transitionPhase=0,transitionGapMs=10005)
        def review(enabled=True,**overrides):
            return transition_report(dict(transition_check=True,final=dict(state,**overrides)),
                                     dict(transition_check=enabled),rows,1000)
        report=review()
        self.assertEqual(report['resumed'],1)
        self.assertEqual(report['last']['native_gap_ms'],10005)
        self.assertEqual(report['last']['to_second_output_ms'],10021)
        for invalid in (dict(transitionResumedAt=16),dict(transitionFirst=2),dict(transitionSecond=0),
                        dict(transitionSecond=3),dict(transitionSecond=6),dict(enabled=False)):
            with self.assertRaises(ValueError):
                review(**invalid)
        # A client exit during a wait is not a resumed mission.
        closed=review(transitionResumed=0,transitionPhase=2,transitionFirst=0,transitionSecond=0,
                      transitionResumedAt=0,transitionGapMs=0)
        self.assertEqual((closed['resumed'],closed['last']['to_second_output_ms']),(0,None))
        self.assertIsNone(transition_report(dict(final={}),{},rows,1000))

    def test_exit_observations_use_last_native_source_and_preserve_stall(self):
        from paired_review import source_tail
        def observed(t,owner,created=12):
            point=sample(t,owner)
            point['processes']={'sfc':dict(pid=17,creation_ticks=created)}
            return point
        points=[observed(1000,'ue'),observed(1210,'ue'),observed(1380,'none'),observed(1510,'other')]
        rows=[image(700,1),image(950,2),(1050,0,0,0,0,0,3,0)]
        result=dict(target_pid=17,normal_game_exit=True,result='PARTIAL')
        doc=dict(native_pid=17,requested=True,final=dict(error=8,command=1,held=0))
        stats=source_tail(points,rows,1000,result,doc)
        self.assertEqual(stats['last_observed_sfc_ms'],460)
        self.assertEqual(stats['samples_after_source'],3)
        self.assertTrue(stats['watchdog_after_input'])
        self.assertTrue(stats['normal_game_exit'])
        self.assertEqual(result['result'],'PARTIAL')
        self.assertEqual(doc['final']['error'],8)
        doc['final']['command']=0
        self.assertFalse(source_tail(points,rows,1000,result,doc)['watchdog_after_input'])
        self.assertIsNone(source_tail(points,rows[:1],1000,result,doc))
        self.assertIsNone(source_tail(points,rows,1000,result,dict(doc,native_pid=19)))
        for invalid in (observed(1020,'ue'),observed(1390,'ue',13),sample(1410,'other'),observed(1690,'ue')):
            self.assertIsNone(source_tail([points[0],invalid],rows,1000,result,doc))

    def test_exit_review_preserves_native_control_and_excludes_unobserved_end(self):
        from paired_review import source_tail
        rows=[image(100,1),image(300,2)]
        before,after=sample(230,'sfc'),sample(390,'sfc')
        for point in (before,after):
            point['processes']={'sfc':dict(pid=7,creation_ticks=15)}
        result=dict(target_pid=7,normal_game_exit=False)
        doc=dict(final=dict(error=0,command=0))
        stats=source_tail([before,after],rows,1000,result,doc)
        self.assertEqual(stats['last_observed_sfc_ms'],90)
        self.assertFalse(stats['normal_game_exit'])
        self.assertFalse(stats['watchdog_after_input'])
        self.assertIsNone(source_tail([after],rows,1000,result,doc))
        self.assertIsNone(source_tail([before],rows,1000,result,doc))
        self.assertIsNone(source_tail([],rows,1000,result,doc))

    def test_one_image_wait_separates_native_return_and_skips_counter_gaps(self):
        from paired_review import startup_activity
        def observation(t,focus,value,created=1):
            item=sample(t,focus,t*500)
            item['processes']={'sfc':dict(pid=23,creation_ticks=created,cpu=dict(core_percent=99)),
                               'ue':dict(pid=47,creation_ticks=8)}
            item['zoom']['processes']['sfc']=dict(running_3d_100ns=value)
            return item
        points=[observation(t,'ue',v) for t,v in
                [(200,0),(550,40),(600,70),(750,70),(1200,9000),(1350,9000)]]
        points.extend([observation(1500,'sfc',12000),observation(1650,'sfc',62000),
                       observation(1800,'sfc',93000,created=2)])
        report=startup_activity(points,[image(100,1)],1000,23,47)
        gap=report['waiting']
        self.assertEqual((gap['sampled_ms'],gap['sfc']['engine_3d_ms'],gap['ue']['engine_3d_ms']),(300,0,15))
        self.assertEqual(gap['sfc']['cpu_core_percent']['median'],99)
        self.assertEqual(report['native_return']['sfc']['engine_3d_ms'],5)
        self.assertIsNone(startup_activity(points,[image(100,1),image(410,2)],1000,23,47))
        self.assertIsNone(startup_activity(points,[image(100,1)],1000,47,23))
        self.assertIsNone(startup_activity([],[],1000,23,47))

    def test_missing_engine_samples_are_not_zero_and_late_focus_is_not_a_wait(self):
        from paired_review import startup_activity
        points=[sample(i,fg) for i,fg in [(650,'ue'),(800,'ue'),(920,'other'),(1030,'ue'),(1130,'ue')]]
        for p in points:
            p['processes']={'sfc':dict(pid=5,creation_ticks=2),'ue':dict(pid=9,creation_ticks=3)}
        report=startup_activity(points,[image(100,1)],1000,5,9)
        self.assertEqual(report['waiting']['sampled_ms'],150)
        self.assertIsNone(report['waiting']['sfc']['engine_3d_ms'])
        self.assertIsNone(report['native_return'])

    def test_menu_only_review_verifies_first_and_second_images_without_tactical_data(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            (root/'presentation').mkdir()
            (root/'performance').mkdir()
            (root/'performance/samples.jsonl').write_text(json.dumps(sample(1,'ue')))
            def inputs(n):
                raw=b''.join(ROW.pack(*image(t,i+1)) for i,t in enumerate((10,244)[:n]))
                final=dict(nativeEvents=n,shown=n,busy=0,outputs=n+721,repeats=721,published=n,
                           inputEvents=0,command=int(n==2),error=8 if n==1 else 0)
                trial=dict(presenter_trial='C',presenter_counters=final,final_report_complete=True,
                           result='PARTIAL',paired_control=dict(ue_first=True,tactical_pose_capture=False))
                report=dict(final=final,ue_first=True,requested=n==2,
                            timing=dict(summarize(raw,final,1000),frequency=1000))
                (root/'presentation/image-timing.bin').write_bytes(raw)
                (root/'presentation.json').write_text(json.dumps(report))
                (root/'result.json').write_text(json.dumps(trial))
            inputs(1)
            r=read(root)
            self.assertEqual((r['events'],r['unique_images'],r['repeats'],r['error']),(1,1,721,8))
            self.assertIsNone(r['first_gap_ms'])
            self.assertFalse(r['input_enabled'])
            self.assertIsNone(r['total_poses'])
            self.assertIsNone(r['second_present'])
            self.assertIsNone(r['second_attempt'])
            self.assertFalse(r['app_active_check'])
            receipt=root/'ReShade.full-support.log'
            message='[SFC] SFC paired second Present returned gap_ms=16038 stopped=1 native_foreground=1 recovery_attempt_ms=71\n'
            receipt.write_text(message)
            after=read(root)
            self.assertEqual(after['second_present'],dict(gap_ms=16038,stopped=True,native_foreground=True,
                                                          recovery_attempt_ms=71))
            self.assertEqual(after['unique_images'],1)
            self.assertFalse(after['input_enabled'])
            entry=message.replace('returned','entered').replace('16038','16030')
            receipt.write_text(entry+message+'SFC paired application activation notice delivered, UE foreground.\n')
            observed=read(root)
            self.assertEqual(observed['second_attempt']['gap_ms'],16030)
            self.assertEqual(observed['second_present']['gap_ms'],16038)
            self.assertTrue(observed['app_notice_delivered'])
            self.assertFalse(observed['brief_focus_check'])
            self.assertIsNone(observed['brief_return'])
            report=json.loads((root/'presentation.json').read_bytes())
            report['brief_focus_check']=True
            (root/'presentation.json').write_text(json.dumps(report))
            with self.assertRaisesRegex(ValueError,'Inconsistent brief focus policy'):
                read(root)
            inputs(1)
            receipt.write_text(entry+entry+message)
            self.assertIsNone(read(root)['second_attempt'])
            receipt.write_text(message*2)
            self.assertIsNone(read(root)['second_present'])
            receipt.write_text(message.replace('71','-1'))
            self.assertIsNone(read(root)['second_present']['recovery_attempt_ms'])
            report=json.loads((root/'presentation.json').read_bytes())
            report['loading_check']=True
            (root/'presentation.json').write_text(json.dumps(report))
            with self.assertRaisesRegex(ValueError,'loading policy'):
                read(root)
            report.update(loading_check=False,app_active_check=True)
            (root/'presentation.json').write_text(json.dumps(report))
            with self.assertRaisesRegex(ValueError,'activation policy'):
                read(root)
            inputs(2)
            self.assertEqual(read(root)['first_gap_ms'],234)
            self.assertTrue(read(root)['input_enabled'])
            report=json.loads((root/'presentation.json').read_bytes())
            report['ue_first']=False
            (root/'presentation.json').write_text(json.dumps(report))
            with self.assertRaisesRegex(ValueError,'Unexpected trial'):
                read(root)
            inputs(2)
            (root/'presentation/image-timing.bin').write_bytes(b'')
            with self.assertRaises(ValueError):
                read(root)

    def test_focus_return_requires_one_distinct_native_marker(self):
        from paired_review import startup_log
        with tempfile.TemporaryDirectory() as temp:
            log=Path(temp)/'ReShade.log'
            line='[session] SFC paired brief focus second return after_ms=11 offered=1\n'
            log.write_text(line)
            self.assertEqual(startup_log(log)['brief_return'],dict(after_ms=11,offered=True))
            log.write_text(line*2)
            self.assertIsNone(startup_log(log)['brief_return'])
            log.write_text(line.replace('offered=1','offered=0'))
            self.assertFalse(startup_log(log)['brief_return']['offered'])

    def test_focus_requires_both_ends_and_gap_is_not_a_mission(self):
        a=[sample(100,'sfc'),sample(200,'ue'),sample(300,'ue'),sample(400,'other'),
           sample(500,'ue'),sample(600,'ue'),sample(1200,'ue'),sample(1300,'ue')]
        self.assertEqual(focus_windows(a,'ue',1000),[(200,300),(500,600),(1200,1300)])
        with self.assertRaises(ValueError):
            focus_windows(a+[a[0]],'ue',1000)
        self.assertEqual(owner_sets([pose(10,1),pose(60,2),pose(5000,3),pose(5050,4,3)]),
                         [[1,1],[3,3]])

    def test_repeats_and_skips_are_not_counted_as_fresh_outputs(self):
        poses=[pose(i,j) for j,i in enumerate([110,130,150,170,190])]
        rows=[image(111,1),(131,0,0,0,0,0,2,0),image(151,3),image(171,4)]
        report=window_report(poses,rows,[sample(110,'ue',300),sample(190,'ue',50300)],1000,'ue')
        self.assertEqual(report['tactical_poses'],5)
        self.assertEqual(report['source_images'],4)
        self.assertEqual(report['unique_images'],3)
        self.assertEqual(report['full_slots'],1)
        self.assertEqual(report['unique_ms']['worst'],40)
        self.assertEqual(report['over_33_3ms'],1)
        self.assertEqual(report['resources']['ue']['engine_3d_ms'],5)
        self.assertIsNone(report['resources']['sfc']['engine_3d_ms'])

    def test_split_after_pause_preserves_long_interval_without_timing_unobserved_images(self):
        poses=[pose(11,1),pose(27,2),pose(45,3),pose(61,4)]
        self.assertEqual(timeline(poses),[(11,61)])
        rows=[image(12,1),image(28,2),image(60,3)]
        r=window_report(poses,rows,[sample(11,'ue'),sample(61,'ue')],1000,'ue')
        self.assertEqual(r['source_images'],3)
        self.assertEqual(r['unique_images'],2)
        self.assertEqual(r['leaving_or_unobserved'],1)
        self.assertEqual(r['unique_ms']['worst'],16)

    def test_native_has_no_ue_clock_and_no_made_up_gpu_costs(self):
        report=window_report([pose(20,1),pose(60,2)],[(41,0,0,0,0,0,1,0)],
                             [sample(20,'sfc'),sample(60,'sfc')],1000,'sfc',native=True)
        self.assertEqual(report['full_slots'],0)
        self.assertIsNone(report['unique_ms'])
        self.assertIsNone(report['over_33_3ms'])
        self.assertEqual(report['source_images'],1)
        self.assertIsNone(report['resources']['ue']['engine_3d_ms'])

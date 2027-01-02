import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/ue_wrapper'))
import performance_monitor as pm
from run_break_material_trial import MissionTimingTrial


def frame(number=27):
    view = [[1., 0., 0., -8.], [0., 1., 0., 1.], [0., 0., 1., -2.], [0., 0., 0., 1.]]
    model = [row[:] for row in view]
    model[2][3] = -6.
    return dict(frame=number, sequence=2**33+number, offered=71234, cohort_hash=2**63+1,
                camera=(view, view, (200.,30.,1720.,1020.,860.,510.)),
                instances=[dict(owner_epoch=7,revision=31,model=model)])


class ZoomTimingTests(unittest.TestCase):
    def test_only_opted_in_combined_diagnostic_collects_zoom(self):
        self.assertIs(getattr(pm.Observer, 'zoom', None), False)
        self.assertIs(MissionTimingTrial.zoom, False)
        from run_break_material_trial import trial_options
        self.assertEqual(trial_options(['--two-missions', '--zoom', '--execute']),
                         (MissionTimingTrial, True, ['--execute']))
        self.assertEqual(trial_options(['--two-missions']), (MissionTimingTrial, False, []))
        with self.assertRaises(ValueError):
            trial_options(['--zoom'])

    def test_snapshot_round_trip_is_detached_and_unique_even_when_frame_repeats(self):
        from zoom_timing import ZoomTrace, read_poses
        trace = ZoomTrace()
        first = frame()
        trace.observe(None)
        trace.observe(first)
        trace.observe(first)
        first['instances'][0]['model'][2][3] = 500.
        second = frame()
        second['sequence'] += 1
        second['instances'].append(dict(owner_epoch=9,revision=45,model=second['camera'][0]))
        trace.observe(second)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'poses.bin'
            self.assertEqual(trace.save(path)['records'], 2)
            a,b = list(read_poses(path))
            self.assertEqual(a, frame())
            self.assertEqual(b, second)
            path.write_bytes(path.read_bytes()[:-2])
            with self.assertRaises(ValueError):list(read_poses(path))

    def test_overflow_and_bad_pose_never_partially_write_or_raise_into_play(self):
        from zoom_timing import ZoomTrace, read_poses
        trace = ZoomTrace(limit=400)
        trace.observe(frame())
        trace.observe(frame(28))
        trace.observe(frame(28))
        trace.observe(dict(frame(29),camera=None))
        trace.observe(dict(frame(30),camera=()))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'poses.bin'
            report = trace.save(path)
            self.assertLessEqual(path.stat().st_size,400)
            self.assertEqual(list(read_poses(path)), [frame()])
            self.assertEqual(report['dropped'], 1)
            self.assertEqual(report['errors'], 1)

    def test_only_count_matching_3d_and_preserve_missing_counters(self):
        from zoom_timing import running_3d
        self.assertEqual(running_3d({'a_engtype_3d':410,'b_engtype_copy':870}),410)
        self.assertEqual(running_3d({'a_engtype_3d':0}),0)
        self.assertIsNone(running_3d({}))
        self.assertIsNone(running_3d({'a_engtype_3d':410,'b_engtype_3d':910}))

    def test_zoom_summary_does_not_average_pstates_or_clock_masks(self):
        with tempfile.TemporaryDirectory() as tmp:
            recording = pm.Recording(tmp)
            self.assertTrue(recording.write(dict(zoom={'begin_ns':17},gpus=[
                dict(pstate=5,clock_reasons=1024,graphics_mhz=800)])))
            summary = recording.finish('stop')
            self.assertEqual(list(summary['metrics']),['gpus.0.graphics_mhz'])
            self.assertIn('3D', summary['scope'])
            self.assertNotIn('No per-process GPU attribution',summary['scope'])

    def test_monitor_records_startup_then_restores_zoom_interval(self):
        from zoom_timing import INTERVAL
        with tempfile.TemporaryDirectory() as tmp:
            marker=Path(tmp)/'asset.bin'
            cadence=pm.StartupCadence(marker,steady=INTERVAL)
            self.assertEqual(cadence.interval(5),INTERVAL)
            marker.touch()
            self.assertEqual(cadence.interval(6),.025)
            self.assertEqual(cadence.interval(9.9),.025)
            self.assertEqual(cadence.interval(10),INTERVAL)

    def test_combined_run_saves_pose_data_even_on_stopping_error(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from run_break_material_trial import BreakMaterialTrial
        from zoom_timing import read_poses
        with tempfile.TemporaryDirectory() as tmp:
            session=MissionTimingTrial([])
            session.zoom=True
            session.metadata={}
            session.work=Path(tmp)
            session.performance=pm.Observer(session.work/'performance')
            session.metadata['performance_monitor']={}
            reader=SimpleNamespace(owner_slots={0:(7,31)},retired_epochs={})
            session.service=SimpleNamespace(last=frame(),reader=reader)
            session.tactical_started=None
            with patch.object(BreakMaterialTrial, '_initialize', return_value=None):
                session._initialize()
            self.assertTrue(session.performance.zoom)
            with patch.object(BreakMaterialTrial, 'enforce', return_value=None):
                session.enforce()
                reader.retired_epochs[7]=28
                session.enforce()
            with patch.object(BreakMaterialTrial, '_stop_extensions', side_effect=RuntimeError('shutdown')):
                with self.assertRaisesRegex(RuntimeError,'shutdown'):
                    session._stop_extensions()
            self.assertEqual(list(read_poses(session.work/'zoom-poses.bin')),[frame()])
            report=json.loads((session.work/'zoom-poses.json').read_text())
            self.assertEqual(report['records'],1)
            self.assertEqual(report['roster'],[
                dict(kind='first intact',epoch=7,frame=27,offered=71234),
                dict(kind='empty',last_epoch=7,retired_frame=28)])
            self.assertFalse(report['roster_limit_reached'])

    @unittest.skipUnless(sys.platform=='win32','Windows performance child')
    def test_reads_gpu_class_for_own_pid_without_changing_it(self):
        from zoom_timing import ZoomSamples
        import ctypes as C
        sensor=ZoomSamples(pm.Windows(os.getpid()))
        try:
            expected=C.c_int()
            if not sensor.priority or sensor.priority(-1,C.byref(expected)):
                self.skipTest('D3DKMT GPU scheduling query unavailable')
            sample=sensor.sample(dict(sfc=os.getpid()))
            self.assertEqual(sample['zoom']['processes']['sfc']['gpu_priority'],expected.value)
            after=C.c_int()
            self.assertEqual(sensor.priority(-1,C.byref(after)),0)
            self.assertEqual(expected.value,after.value)
        finally:
            sensor.close()

    @unittest.skipUnless(sys.platform=='win32','Windows performance child')
    def test_real_child_records_focus_without_unrelated_process_identity_and_stops(self):
        with tempfile.TemporaryDirectory() as tmp:
            monitor = pm.Observer(tmp)
            monitor.zoom = True
            monitor.targets(sfc=os.getpid())
            monitor.start()
            try:
                path=Path(tmp)/'samples.jsonl'
                end=time.monotonic()+6
                while time.monotonic()<end:
                    if path.exists() and path.read_bytes().count(b'\n')>=3:break
                    time.sleep(.05)
            finally:
                report=monitor.stop()
            self.assertEqual(report['stop_reason'],'stop',report.get('error'))
            self.assertEqual(report['helper_exit'],0)
            samples=[json.loads(line) for line in path.read_text().splitlines()]
            self.assertGreaterEqual(len(samples),3)
            self.assertLess(samples[2]['monotonic_ns']-samples[0]['monotonic_ns'],1_500_000_000)
            for sample in samples:
                info=sample['zoom']
                self.assertIn(info['foreground'],('sfc','other','none'))
                self.assertIn('notification_state',info)
                self.assertEqual(set(info['processes']),{'sfc'})
                self.assertIn('gpu_priority',info['processes']['sfc'])
                self.assertIn('running_3d_100ns',info['processes']['sfc'])
                for gpu in sample['gpus']:
                    self.assertIn('pstate',gpu)
                    self.assertIn('clock_reasons',gpu)

if __name__ == '__main__':
    unittest.main()

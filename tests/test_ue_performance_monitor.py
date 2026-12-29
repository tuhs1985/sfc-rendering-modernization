import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/ue_wrapper'))
import performance_monitor as pm


class PerformanceTests(unittest.TestCase):
    def test_cpu_units_and_first_sample(self):
        self.assertIsNone(pm.cpu_usage(None, (10, 20), 8))
        self.assertEqual(pm.cpu_usage((10, 20), (12, 21), 8),
                         dict(core_percent=50.0, machine_percent=6.25))
        self.assertIsNone(pm.cpu_usage((10, 20), (10, 21), 8))

    def test_system_kernel_includes_idle(self):
        self.assertEqual(pm.system_cpu((20, 80, 20), (30, 160, 40)), 90)
        self.assertIsNone(pm.system_cpu(None, (30, 160, 40)))

    def test_bound_never_exceeds_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            out = pm.Recording(Path(d), limit=250)
            while out.write(dict(time=1, system=dict(cpu_percent=25))):
                pass
            report = out.finish('byte_limit')
            self.assertLessEqual((Path(d) / 'samples.jsonl').stat().st_size, 250)
            self.assertEqual(report['stop_reason'], 'byte_limit')
            self.assertEqual(report['metrics']['system.cpu_percent']['max'], 25)
            self.assertTrue((Path(d) / 'summary.json').exists())

    def test_missing_fields_are_not_zero(self):
        with tempfile.TemporaryDirectory() as d:
            out = pm.Recording(Path(d))
            out.write(dict(system=dict(cpu_percent=None), gpus=[]))
            report = out.finish('stop')
            self.assertNotIn('system.cpu_percent', report['metrics'])

    def test_startup_sampling_is_bounded_and_requires_first_asset(self):
        with tempfile.TemporaryDirectory() as d:
            marker=Path(d)/'asset.bin'
            cadence=pm.StartupCadence(marker)
            self.assertEqual(cadence.interval(20),1)
            marker.touch()
            self.assertEqual(cadence.interval(21),.025)
            self.assertEqual(cadence.interval(24.99),.025)
            self.assertEqual(cadence.interval(25),1)
            self.assertEqual(cadence.interval(80),1)

    def test_worker_stop_and_cleanup(self):
        class Backend:
            closed = False
            def alive(self): return True
            def sample(self, targets): return dict(system=dict(cpu_percent=10), gpus=[])
            def close(self): self.closed = True
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d); (folder / 'stop').touch(); backend = Backend()
            report = pm.collect(folder, backend, interval=.01, seconds=1)
            self.assertEqual(report['stop_reason'], 'stop')
            self.assertTrue(backend.closed)

    def test_worker_failure_is_local(self):
        class Backend:
            closed = False
            def alive(self): return True
            def sample(self, targets): raise OSError('sensor unavailable')
            def close(self): self.closed = True
        with tempfile.TemporaryDirectory() as d:
            backend=Backend();report=pm.collect(Path(d),backend,interval=.01,seconds=1)
            self.assertEqual(report['stop_reason'], 'sensor_error')
            self.assertIn('sensor unavailable', report['error'])
            self.assertTrue(backend.closed)

    def test_parent_exit(self):
        class Backend:
            def alive(self): return False
            def close(self): pass
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(pm.collect(Path(d), Backend(), seconds=1)['stop_reason'], 'parent_exit')

    def test_observer_failure_does_not_escape(self):
        with tempfile.TemporaryDirectory() as d:
            observer = pm.Observer(Path(d))
            (Path(d) / 'targets.pending').mkdir()
            observer.targets(sfc=123)
            self.assertIsNotNone(observer.error)
            (Path(d) / 'summary.json').write_text('{partial')
            self.assertEqual(observer.stop()['stop_reason'], 'unavailable')

    def test_normal_launcher_does_not_import_sampler(self):
        import subprocess
        result = subprocess.run([sys.executable, '-B', '-c',
            "import sys;sys.path.insert(0,'tools/ue_wrapper');import run_calibration_session;"
            "assert 'performance_monitor' not in sys.modules;assert 'run_performance_session' not in sys.modules"],
            cwd=Path(__file__).resolve().parents[1],capture_output=True,text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_unresponsive_owned_helper_is_terminated(self):
        from unittest.mock import Mock
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            observer = pm.Observer(Path(d))
            observer.process = Mock(returncode=1)
            observer.process.wait.side_effect = [subprocess.TimeoutExpired('owned sampler', 3), None]
            report = observer.stop()
            observer.process.terminate.assert_called_once_with()
            self.assertIn('owned helper terminated', report['helper_error'])

    def test_performance_session_stops_observer_when_renderer_stop_fails(self):
        from unittest.mock import Mock, patch
        from run_performance_session import PerformanceSession
        from run_break_session import BreakSession
        session = PerformanceSession.__new__(PerformanceSession)
        session.performance = Mock()
        session.performance.stop.return_value = {'stop_reason': 'stop'}
        with patch.object(BreakSession, '_stop_extensions', side_effect=RuntimeError('fixture stop failure')):
            with self.assertRaises(RuntimeError):session._stop_extensions()
        session.performance.stop.assert_called_once_with()
        self.assertEqual(session.performance_result['stop_reason'], 'stop')


if __name__ == '__main__': unittest.main()

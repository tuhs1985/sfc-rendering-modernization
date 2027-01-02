"""Regression for 030319. Exercise launch ordering without opening SFC or UE."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
import native_control
import coordinator
import paired_game


class PairedStartupTests(unittest.TestCase):
    def setUp(self):
        self.stack=contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.work=Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.stack.enter_context(patch.object(paired_game.reports,'current_folder',None))
        self.reader=self.stack.enter_context(patch.object(native_control,'SourceReader'))
        self.trace=self.stack.enter_context(patch.object(native_control,'NativeTrace'))
        self.configure=self.stack.enter_context(patch.object(coordinator.Session,'_configure_controller'))
        self.launch=self.stack.enter_context(patch.object(coordinator.Session,'_launch_controller'))
        self.gate=self.stack.enter_context(patch.object(coordinator,'wait_live_gate'))
        self.trace.return_value.trace.save.return_value={}
        self.trace.return_value.trace.records=0
        self.trace.return_value.roster.rows=[]
        self.trace.return_value.roster.full=False

    def trial(self, mode='C', first=True):
        c=paired_game.GameComparison(mode,[],pointer_check=mode=='C',ue_first=first)
        c.work=self.work
        c.performance=Mock()
        c.performance.stop.return_value={}
        c.inspection_summary={}
        c.metadata={}
        c.control={'ue_first':first}
        c.pid=72
        c.observer_bus=Mock() if mode=='B' else None
        c.controller=c.service=c.exit_monitor=c.error=None
        c.receiver=Mock()
        c.deadline=time.monotonic()+5
        c.last_output_check=time.monotonic()
        if mode=='C':
            c.presenter=Mock(pid=72,closed=False,activated=False,host=Mock(pid=91))
            c.presenter.host.poll.return_value=None
            c.presenter.poll.return_value={'error':0,'stop':0}
        return c

    def test_only_immediately_verified_process_exit_can_follow_waiting_chain_retirement(self):
        for verified in (False,True):
            c=self.trial()
            c.transition_check=True
            p=c.presenter
            p.report={}
            p.activated=True
            p.poll.return_value=dict(error=9,stop=0,sourceReady=0,command=1,transitionPhase=2,
                                     transitionCount=1,transitionResumed=0,held=0,invalid=0,inputError=0)
            def finish():
                p.closed=True
                return {'final':p.poll.return_value}
            p.finish.side_effect=finish
            c.exit_monitor=Mock()
            c.exit_monitor.check.side_effect=[None,coordinator.NormalGameExit() if verified else None]
            if verified:
                with self.assertRaises(coordinator.NormalGameExit):
                    c.enforce()
            else:
                c.enforce()
            self.assertEqual(c.paired_failed,not verified)
            p.finish.assert_called_once()
            self.assertEqual(c.exit_monitor.check.call_count,2)

    def test_stop_immediately_then_check_only_the_bound_process_for_shutdown(self):
        for signalled in (False,True):
            c=self.trial()
            p=c.presenter
            p.activated=True
            p.poll.return_value=dict(error=0,stop=1)
            p.report={'focus_stop':dict(window=39,tick=100,source=2047)}
            c.exit_monitor=Mock(handle=425)
            wait=c.exit_monitor.kernel.WaitForSingleObject
            wait.return_value=0 if signalled else 258
            c.exit_monitor.check.side_effect=[None,coordinator.NormalGameExit()]
            with patch.object(paired_game,'tick_ms',return_value=110):
                if signalled:
                    with self.assertRaises(coordinator.NormalGameExit):
                        c.enforce()
                    self.assertFalse(c.paired_failed)
                else:
                    c.enforce()
                    self.assertTrue(c.paired_failed)
            wait.assert_called_once_with(425,490)
            self.assertEqual(c.exit_monitor.check.call_count,2 if signalled else 1)

    def test_one_frame_then_camera_start_failure_cannot_abort_ue_first(self):
        # Use Session.run's actual device, controller, observation and cleanup order.
        c=self.trial()
        p=c.presenter
        shown=[]
        def present(auto,tactical):
            self.assertFalse(tactical)
            shown.append(len(shown)+1)
            p.activated=len(shown)>=2
            return dict(shown=shown[-1],error=0,stop=0)
        p.poll.side_effect=present
        def stopped_camera(pid,controller,enforce,timeout):
            self.trace.return_value.poll.side_effect=ValueError('Source process stopped or changed')
            enforce()
        self.gate.side_effect=stopped_camera
        c._prepare=lambda:True
        c.channel=Mock()
        c.channel.snapshot.return_value=dict(gamePid=c.pid,ready=1,error=0,startupVerified=1,startupRestored=1)
        c.launcher=Mock()
        c.launcher.poll.return_value=None
        c.host=c.timing_relay=None
        c.normal=c.proxy_restored=False
        c.result={}
        for name in ('_initialize','_install_proxy','_start_host','_wait_host','_prepare_game',
                     '_launch_game','_snapshot','_collect','_close_mappings','_verify_files','_base_result'):
            setattr(c,name,Mock())
        c._restore_graphics=Mock(side_effect=lambda:setattr(c,'proxy_restored',True))
        def menu():
            self.assertTrue(p.activated)
            self.assertGreaterEqual(len(shown),2)
            c.launcher.poll.return_value=0
            raise coordinator.NormalGameExit()
        c._observe=menu
        def finish():
            return dict(host_exit=0,requested=p.activated,timing={'complete':True},
                        final=dict(inputEvents=2,shown=len(shown),nativeEvents=len(shown),held=0,error=0))
        p.finish.side_effect=finish
        # Stub the device hash lookup only. No device or production file access.
        def fail(exc):
            raise exc
        with patch.object(coordinator,'digest',return_value='a'*64),patch.object(c,'_failure',side_effect=fail):
            c.run()
        p.bind.assert_called_once_with(c.pid)
        self.reader.assert_not_called()
        self.trace.assert_not_called()
        self.configure.assert_not_called()
        self.launch.assert_not_called()
        self.gate.assert_not_called()
        c._restore_graphics.assert_called_once()
        c._verify_files.assert_called_once()
        self.assertTrue(c.normal)
        self.assertFalse((self.work/'zoom-poses.json').exists())
        self.assertEqual(json.loads((self.work/'result.json').read_bytes())['result'],'TRIAL_REVIEW_REQUIRED')

    def test_delivery_never_attaches_a_tactical_reader_during_boot(self):
        c=self.trial()
        c.pointer_check=False
        c.timing_check=True
        c._after_launch()
        c._configure_controller()
        self.reader.assert_not_called()
        self.configure.assert_not_called()
        c.presenter.activated=True
        c._start_controller()
        self.reader.assert_called_once()
        self.launch.assert_called_once()
        self.gate.assert_called_once()
        c.performance.targets.assert_called_with(coordinator=paired_game.os.getpid(),sfc=72,ue=91)

    def test_timing_is_explicit_and_incompatible_with_pointer_readback(self):
        self.assertFalse(paired_game.launch_options(['B']).timing_check)
        self.assertTrue(paired_game.launch_options(['B','--timing-check']).timing_check)
        for args in [['C','--timing-check'],['C','--ue-first','--timing-check','--pointer-check']]:
            with self.assertRaises(ValueError):
                paired_game.launch_options(args)

    def test_native_and_staged_controls_still_collect_poses(self):
        for mode in ('B','C'):
            with self.subTest(mode=mode):
                c=self.trial(mode,False)
                c._after_launch()
                c._configure_controller()
                c._start_controller()
                self.assertIs(c.tap,self.trace.return_value)
                self.assertEqual(c.session_stage,'tactical')
        for operation in (self.reader,self.trace,self.configure,self.launch,self.gate):
            self.assertEqual(operation.call_count,2)

    def test_unbound_presenter_cannot_start_the_ue_first_trial(self):
        c=self.trial()
        c.presenter.pid=73
        with self.assertRaisesRegex(RuntimeError,'not bound'):
            c._start_controller()
        self.launch.assert_not_called()

    def test_lost_display_stops_and_cannot_be_reported_as_input_ready(self):
        c=self.trial()
        p=c.presenter
        p.poll.return_value=dict(error=8,stop=1,shown=1,nativeEvents=1)
        p.report={}
        def finish():
            p.closed=True
            return dict(host_exit=0,requested=False,timing={'complete':True},
                        final=dict(nativeEvents=1,inputEvents=0,held=0,error=8,shown=1))
        p.finish.side_effect=finish
        c._start_controller()
        c._begin_observation()
        self.assertTrue(c.paired_failed)
        self.assertNotIn('UE input ready',sys.stdout.getvalue())
        self.assertIn('No second game image',sys.stdout.getvalue())
        self.assertIn('No second game image',p.report['startup_failure'])
        p.bus.set.assert_called_once_with('stop',1)
        self.launch.assert_not_called()
        c.normal=c.proxy_restored=True
        c.result={}
        c._report()
        self.assertEqual(c.result['result'],'PARTIAL')

    def test_only_a_resolved_quit_is_collectible_after_a_native_focus_stop(self):
        for clean,restored,age,draw,expected in (
                (True,True,500,0,'TRIAL_REVIEW_REQUIRED'),
                (True,True,501,0,'PARTIAL'),
                (True,True,110,1,'PARTIAL'),
                (True,False,110,0,'PARTIAL'),
                (False,True,110,0,'PARTIAL')):
            with self.subTest(clean=clean,restored=restored,age=age,draw=draw):
                c=self.trial()
                c.work=self.work/f'{clean}-{restored}-{age}-{draw}'
                c.work.mkdir()
                c.normal=clean
                c.proxy_restored=restored
                c.result={}
                c.verified_exit_tick=100+age
                c.presenter.finish.return_value=dict(
                    requested=True,ue_first=True,host_exit=0,timing={'complete':True},
                    focus_events=2,brief_grants=1,focus_violations=1,
                    focus_stop=dict(window=39,tick=100,source=2047),
                    final=dict(nativeWindow=39,latestShown=2047,latestSource=2047,nativeEvents=2047,
                               shown=2047,command=1,stop=1,held=0,invalid=0,inputError=0,error=0,
                               retiredSource=2047,retiredTick=155,postStopDraw=draw))
                c._stop_extensions()
                self.assertIsNone(c.error)
                with patch.object(paired_game.reports,'save'):
                    c._report()
                self.assertEqual(c.result['result'],expected)
                saved=json.loads((c.work/'presentation.json').read_bytes())
                self.assertEqual(saved['focus_events'],2)
                self.assertEqual('shutdown_focus' in saved,clean and age<=500 and not draw)

    def test_observer_shutdown_failure_does_not_escape_or_erase_previous_error(self):
        c=self.trial()
        c.error='first error'
        c.performance.stop.side_effect=RuntimeError('telemetry shutdown failed')
        c.presenter.finish.side_effect=RuntimeError('presentation shutdown failed')
        c._stop_extensions()
        for detail in ('first error','telemetry shutdown failed','presentation shutdown failed'):
            self.assertIn(detail,c.error)

    def test_trace_cleanup_failure_still_stops_performance_sampling(self):
        c=self.trial('C',False)
        c._after_launch()
        c.tap.reader.close.side_effect=RuntimeError('trace shutdown failed')
        c.presenter.finish.return_value={}
        c._stop_extensions()
        c.performance.stop.assert_called_once()
        self.assertIn('trace shutdown failed',c.error)

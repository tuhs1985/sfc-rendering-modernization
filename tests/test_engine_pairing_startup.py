"""UE-first startup and recovery never need the player to click in SFC first."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
import paired_session as session
from paired_game import GameComparison, launch_options, criteria
from coordinator import Session
import presenter_test as fixture


class UeFirst(unittest.TestCase):
    def test_mission_pause_is_separate_and_requires_qualified_windows(self):
        from paired_game import TRANSITION_CASES
        opts=['C','--ue-first','--loading-check','--app-active-check','--brief-focus-check']
        self.assertFalse(launch_options(opts).transition_check)
        self.assertTrue(launch_options(opts+['--transition-check']).transition_check)
        for bad in (['B'],opts[:-1],['C']):
            with self.assertRaises(ValueError):
                launch_options(bad+['--transition-check'])
        prior=dict(ue_first=True,loading_check=True,app_active_check=True,brief_focus_check=True)
        old=set(criteria([],[],'observer','host',**prior))
        new=set(criteria([],[],'observer','host',**prior,transition_check=True))
        self.assertEqual(new-old,TRANSITION_CASES)
        self.assertTrue({'first-gap','first-gap-timeout','first-gap-cancel','first-gap-idle'}<=new-old)
        self.assertEqual(set(fixture.window_cases(new-old)),new-old)

    def test_only_an_armed_focus_preserving_wait_may_pause_alignment_timeout(self):
        s=dict(transitionPhase=2,controlReady=0,hostActive=1,nativeActive=0,command=1,
               held=0,stop=0,error=0,transitionCount=1,transitionResumed=0)
        self.assertTrue(session.waiting_for_images(s,True))
        self.assertFalse(session.waiting_for_images(s,False))
        for k,v in dict(transitionPhase=0,command=0,hostActive=0,nativeActive=1,error=8,
                        controlReady=1,held=1,transitionResumed=1,stop=1).items():
            self.assertFalse(session.waiting_for_images(dict(s,**{k:v}),True),k)

    def test_brief_focus_is_opt_in_and_needs_both_controls(self):
        from paired_game import startup_environment
        args=['C','--ue-first','--loading-check','--app-active-check']
        self.assertFalse(launch_options(args).brief_focus_check)
        self.assertTrue(launch_options(args+['--brief-focus-check']).brief_focus_check)
        for invalid in (args[:-1],['B'],['C','--ue-first']):
            with self.assertRaises(ValueError):
                launch_options(invalid+['--brief-focus-check'])
        env={'SFC_PAIR_BRIEF_FOCUS':'1','user':'keep'}
        startup_environment(env,ue_first=True,app_active_check=True)
        self.assertNotIn('SFC_PAIR_BRIEF_FOCUS',env)
        startup_environment(env,ue_first=True,app_active_check=True,brief_focus_check=True)
        self.assertEqual(env['SFC_PAIR_BRIEF_FOCUS'],'1')
        startup_environment(env,ue_first=False,app_active_check=False)
        self.assertEqual(env,{'user':'keep'})
        self.assertEqual(set(criteria([],[],'obs','host',ue_first=True,loading_check=True,
                              app_active_check=True,brief_focus_check=True))-
                         set(criteria([],[],'obs','host',ue_first=True,loading_check=True,
                              app_active_check=True)),{'first-focus','first-focus-timeout','first-focus-cancel'})

    def test_only_one_verified_foreground_grant_and_a_fresh_image_after_return(self):
        s=dict(nativeWindow=4,hostWindow=6,nativeActive=1,skipped=3,command=0,error=0,
               stop=0,switchRequest=5,shown=1,interaction=4)
        self.assertTrue(session.unexpected_focus(s,1))
        self.assertTrue(session.granted_event(s,1,4,901,900))
        self.assertTrue(session.granted_event(s,1,4,5,0xfffffff0)) # clock wrap
        for changes,count,hwnd,tick in (({},2,4,901),({},1,8,901),({},1,4,899),
                ({'skipped':0},1,4,901),({'switchRequest':3},1,4,901),({'switchRequest':4},1,4,901)):
            self.assertFalse(session.granted_event(dict(s,**changes),count,hwnd,tick,900))
        s.update(hostActive=1,nativeActive=0,hostPlaced=2,nativeOccluded=0,
                 sourceReady=1,hostReady=1,controlReady=1,startPermit=1,windowGuard=3,
                 switchRequest=7,width=1920,height=1080,nativeClientW=1920,nativeClientH=1080,
                 shown=2,latestShown=2)
        def ready(after=None):
            return session.controls_ready(s,self.size,6,self.box,self.box,resume_after=after)
        self.assertFalse(ready())
        self.assertFalse(ready(2))
        s.update(shown=3,latestShown=3)
        self.assertTrue(ready(2))
        s.update(switchRequest=6)
        self.assertFalse(ready(2))

    size=(1920,1080)
    box=dict(client=[1920,1080],origin=[0,0],iconic=False,dpi=96,topmost=False)
    panel=dict(box,topmost=True)
    loading=dict(error=0,stop=0,phase=1,hostWindow=11,hostPlaced=2,hostActive=1,
                 ack=2,outputs=2,controlReady=0,hostReady=0,nativeEvents=0,consumerAlive=5)

    def test_only_opt_in_C_can_hold_the_child(self):
        self.assertFalse(launch_options(['C']).ue_first)
        self.assertTrue(launch_options(['C','--ue-first']).ue_first)
        with self.assertRaises(ValueError):
            launch_options(['B','--ue-first'])

    def test_loading_diagnostic_is_per_launch_and_requires_ue_first(self):
        self.assertFalse(launch_options(['C','--ue-first']).loading_check)
        self.assertTrue(launch_options(['C','--ue-first','--loading-check']).loading_check)
        for mode in ('B','C'):
            with self.assertRaises(ValueError):
                launch_options([mode,'--loading-check'])
            with self.assertRaises(ValueError):
                GameComparison(mode,[],loading_check=True)
        with self.assertRaises(ValueError):
            session.Presenter('.',loading_check=True)
        self.assertFalse(launch_options(['C','--ue-first']).loading_check)

    def test_app_activation_requires_explicit_loading_check_and_is_scoped_to_the_child(self):
        from paired_game import startup_environment
        args=['C','--ue-first','--loading-check']
        self.assertTrue(launch_options(args+['--app-active-check']).app_active_check)
        self.assertFalse(launch_options(args).app_active_check)
        with self.assertRaises(ValueError):
            launch_options(['C','--ue-first','--app-active-check'])
        with self.assertRaises(ValueError):
            GameComparison('C',[],ue_first=True,app_active_check=True)
        with self.assertRaises(ValueError):
            criteria([],[],'obs','host',ue_first=True,app_active_check=True)
        env={'SFC_PAIR_APP_ACTIVE':'1','SFC_PAIR_FIRST':'1','unrelated':'keep'}
        startup_environment(env,ue_first=False,app_active_check=False)
        self.assertEqual(env,{'unrelated':'keep'})
        startup_environment(env,ue_first=True,app_active_check=True)
        self.assertEqual(env['SFC_PAIR_APP_ACTIVE'],'1')
        startup_environment(env,ue_first=True,app_active_check=False)
        self.assertEqual(env,{'SFC_PAIR_FIRST':'1','unrelated':'keep'})

    def test_isolated_launch_preserves_all_copied_client_checks(self):
        # Any future changes to validation/timeouts in the ordinary launcher
        # must be carried across to this experimental launcher explicitly.
        import ast, inspect, textwrap
        def body(method):
            return ast.parse(textwrap.dedent(inspect.getsource(method))).body[0].body
        common=body(Session._launch_game)
        self.assertIn('return_launcher.exe',ast.unparse(common))
        trial=body(GameComparison._launch_game)
        self.assertEqual(ast.unparse(trial[0]),'if not self.ue_first:\n    return super()._launch_game()')
        expected=ast.unparse(common).replace("BIN / 'return_launcher.exe'",'self._client_launcher()')
        self.assertEqual(ast.unparse(trial[1:]),expected)

    def test_preflight_exercises_the_paired_launcher_without_a_game(self):
        import paired_game as game
        from unittest.mock import patch
        with patch.object(game,'digest',return_value='A'*64),patch.object(game.sp,'run') as call:
            call.return_value.stdout='LAUNCH_PREFLIGHT_PASS no_process_created=1 package_bound=0\n'
            call.return_value.returncode=0
            game.check_startup_client()
            command=call.call_args.args[0]
            self.assertEqual(command[:2],[str(game.stage_present.LAUNCH),'--check-game'])
            self.assertEqual(command[2:],[str(game.TEST/'StarFleetOP.exe'),str(game.stage_present.BINARY),
                                         game.CLIENT,'A'*64])
            for code,output in [(1,call.return_value.stdout),(0,'LAUNCH_PREFLIGHT_PASS'),(0,'')]:
                call.return_value.returncode=code
                call.return_value.stdout=output
                with self.assertRaises(ValueError):
                    game.check_startup_client()

    def test_loading_frames_require_a_visible_verified_focused_host(self):
        start=session.may_start
        self.assertTrue(start(self.loading,self.size,11,self.panel,True))
        self.assertFalse(start(self.loading,self.size,11,self.box,True))
        for field,bad in [('error',1),('stop',1),('phase',0),('hostWindow',0),('hostPlaced',3),
                          ('ack',1),('hostActive',0),('nativeEvents',1),('consumerAlive',-1)]:
            with self.subTest(field=field):
                self.assertFalse(start(dict(self.loading,**{field:bad}),self.size,11,self.panel,True))
        for fg,h,ok in [(12,self.panel,True),(11,self.panel,False),(11,None,True),
                        (11,dict(self.panel,client=[1280,720]),True),(11,dict(self.panel,iconic=True),True)]:
            self.assertFalse(start(self.loading,self.size,fg,h,ok))

    def test_first_input_requires_live_images_and_matching_coordinates(self):
        state=dict(self.loading,nativeWindow=22,hostReady=1,controlReady=1,nativeEvents=2,
                   shown=2,latestShown=2,sourceReady=1,nativeClientW=1920,nativeClientH=1080,windowGuard=2,
                   nativeActive=0,nativeOccluded=0,width=1920,height=1080,interaction=0,startPermit=1,switchRequest=0)
        accept=session.controls_ready
        self.assertTrue(accept(state,self.size,11,self.box,self.box))
        self.assertTrue(accept(dict(state,windowGuard=3),self.size,11,self.box,self.box))
        for guard in (-1,0,1,4):
            self.assertFalse(accept(dict(state,windowGuard=guard),self.size,11,self.box,self.box))
        resumed=dict(state,switchRequest=3,interaction=2)
        self.assertTrue(accept(resumed,self.size,11,self.box,self.box))
        self.assertFalse(accept(resumed,self.size,0,self.box,self.box))
        for bad in (dict(switchRequest=3),dict(switchRequest=1,interaction=1),dict(switchRequest=-1)):
            self.assertFalse(accept(dict(state,**bad),self.size,11,self.box,self.box))
        self.assertFalse(accept(state,self.size,11,self.panel,self.box))
        for field,bad in [('controlReady',0),('shown',1),('hostActive',0),('nativeOccluded',1),
                          ('startPermit',0),('nativeActive',1),('nativeClientW',1919)]:
            self.assertFalse(accept(dict(state,**{field:bad}),self.size,11,self.box,self.box))
        for bad in (dict(origin=[10,33]),dict(dpi=144),dict(client=[1920,1060]),dict(iconic=True)):
            self.assertFalse(accept(state,self.size,11,self.box,dict(self.box,**bad)))
        self.assertFalse(accept(state,self.size,44,self.box,self.box))

    def test_staged_evidence_cannot_qualify_ue_first(self):
        self.assertIn('first',criteria([],[],'obs','host',ue_first=True))
        self.assertNotIn('first',criteria([],[],'obs','host'))

    def test_cancel_must_relinquish_loading_window_before_starting_the_peer(self):
        cancel=dict(mode='first-cancel',passed=True,observer='obs',receipt='host',
                    ue_first=True,focus_violations=0,cancel_verified=True,
                    final=dict(ack=3,nativeEvents=0,startPermit=0,error=0,stop=1))
        missing=lambda run:criteria([run],[],'obs','host',ue_first=True)
        self.assertIn('first-cancel',missing(cancel))
        complete=dict(cancel,loading_deactivated=True)
        self.assertNotIn('first-cancel',missing(complete))
        for change in (dict(ack=0),dict(nativeEvents=1),dict(startPermit=1),dict(error=2)):
            self.assertIn('first-cancel',missing(dict(complete,final=dict(cancel['final'],**change))))

    def test_one_image_failure_requires_clean_recovery_before_input(self):
        from paired_game import startup_inputs
        state=dict(error=8,stop=1,nativeEvents=1,published=1,shown=1,command=0,inputEvents=0,held=0)
        trial=dict(mode='first-one',passed=True,observer='obs',receipt='host',ue_first=True,
                   boot_verified=True,guard_before_create=True,probe_ignored=True,activation_blocked=True,
                   recovery_visible=True,focus_violations=0,tactical_pose_capture=False,requested=False,
                   activation_notices=1,background_only=True,
                   startup_failure='No second game image reached the bridge. Input stayed off.',
                   supervisor_inputs=startup_inputs(),final=state)
        def accepted(run):
            return 'first-one' not in criteria([run],[],'obs','host',ue_first=True)
        self.assertTrue(accepted(trial))
        self.assertFalse(accepted(dict(trial,loading_check=True)))
        cutoff=dict(trial,mode='first-timeout',loading_check=True,startup_timeout_s=18.02,
                    second_present=dict(gap_ms=16000,stopped=True,native_foreground=True,recovery_attempt_ms=22),
                    final=dict(state,skipped=4500,error=0))
        def timeout_passes(run):
            return 'first-timeout' not in criteria([run],[],'obs','host',ue_first=True,loading_check=True)
        self.assertTrue(timeout_passes(cutoff))
        def application_timeout(run):
            return 'first-app-timeout' not in criteria([run],[],'obs','host',ue_first=True,
                                                       loading_check=True,app_active_check=True)
        app=dict(cutoff,mode='first-app-timeout',app_active_check=True,app_notices=1,
                 app_order_verified=True,app_notice_delivered=True,second_attempt=dict(
                    gap_ms=15996,stopped=True,native_foreground=True,recovery_attempt_ms=18))
        self.assertTrue(application_timeout(app))
        for change in (dict(app_notices=2),dict(app_notice_delivered=False),dict(app_order_verified=False),
                       dict(app_active_check=False),dict(second_attempt=None),dict(second_attempt=dict(
                           app['second_attempt'],gap_ms=16001)),dict(second_attempt=dict(
                           app['second_attempt'],stopped=False))):
            self.assertFalse(application_timeout(dict(app,**change)),change)
        for change in (dict(startup_timeout_s=2),dict(startup_timeout_s=23),dict(loading_check=False),
                       dict(second_present=None),dict(second_present=dict(cutoff['second_present'],stopped=False)),
                       dict(second_present=dict(cutoff['second_present'],native_foreground=False)),
                       dict(final=dict(cutoff['final'],skipped=0)),dict(final=dict(cutoff['final'],inputEvents=1))):
            self.assertFalse(timeout_passes(dict(cutoff,**change)))
        for k,v in [('recovery_visible',False),('startup_failure',''),('supervisor_inputs',{}),
                    ('focus_violations',1),('requested',True),('tactical_pose_capture',True),
                    ('activation_notices',0),('background_only',False)]:
            self.assertFalse(accepted(dict(trial,**{k:v})),k)
        for k,v in [('error',0),('stop',0),('command',1),('inputEvents',1),('held',1),
                    ('nativeEvents',2),('published',0),('shown',0)]:
            self.assertFalse(accepted(dict(trial,final=dict(state,**{k:v}))),k)

    def test_window_suite_is_complete_and_never_starts_sfc(self):
        normal=criteria([],[],'obs','host',pointer=True,ue_first=True)
        missing=criteria([],[],'obs','host',pointer=True,ue_first=True,loading_check=True)
        self.assertEqual(set(missing)-set(normal),{'first-slow','first-timeout','first-after'})
        extra=criteria([],[],'obs','host',pointer=True,ue_first=True,loading_check=True,app_active_check=True)
        self.assertEqual(set(extra)-set(missing),{'first-app','first-app-timeout'})
        self.assertEqual(set(fixture.window_cases(extra)),set(extra)-{'runtime'})
        self.assertIn('first-one',missing)
        self.assertEqual(set(fixture.window_cases(missing)),set(missing)-{'runtime'})
        self.assertEqual(fixture.window_cases(['first','first-cancel','first-repeat']),
                         ['first-cancel','first','first-repeat'])
        self.assertEqual(fixture.window_cases([]),[])
        with self.assertRaises(ValueError):
            fixture.window_cases(['--execute'])

    def test_verifier_proves_images_first_and_resumes_only_missing_cases(self):
        from unittest.mock import patch
        with (patch('builtins.print'),patch.object(fixture,'verify_package',return_value='host'),
              patch('stage_present.receipt',return_value=('observer',{})),
              patch('paired_game.criteria') as missing, patch('proof.run') as image,
              patch.object(fixture,'require_artifact_space') as space,patch.object(fixture,'run') as windows):
            missing.side_effect=[['runtime','first-early'],['first-early'],[]]
            fixture.verify_windows()
            image.assert_called_once_with('runtime',1920,1080,'host')
            self.assertGreaterEqual(space.call_args_list[0].args[1],1920*1080*32+24*1024**2)
            windows.assert_called_once_with('first-early','host')
            missing.side_effect=[['first-one'],[]]
            fixture.verify_windows()
            image.assert_called_once()
            windows.assert_called_with('first-one','host')
            missing.side_effect=[['runtime','first'],['runtime','first']]
            with self.assertRaisesRegex(ValueError,'image'):
                fixture.verify_windows()
            self.assertEqual(windows.call_count,2)

    def test_focus_checks_only_count_unexpected_takeovers(self):
        normal=dict(stop=0,error=0,nativeActive=0)
        self.assertTrue(session.unexpected_focus(dict(normal,nativeActive=1),0))
        self.assertTrue(session.unexpected_focus(normal,1))
        self.assertFalse(session.unexpected_focus(dict(normal,stop=1),1))
        self.assertFalse(session.unexpected_focus(dict(normal,error=8),1))

    def test_approved_startup_focus_does_not_count_again_on_native_takeover(self):
        from unittest.mock import Mock
        p=object.__new__(session.Presenter)
        p.activated=p.brief_focus_check=True
        p.first_shown_tick=42
        p.focus_watch=Mock(count=2,first_window=39,first_event=53,last_window=39,last_event=30100)
        p.focus_watch.poll.return_value=2
        p.report={'brief_grants':1}
        s=dict(nativeWindow=39,nativeActive=0,command=1,shown=1458,latestShown=1464,
               latestSource=1464,nativeEvents=1464,switchRequest=7,error=0,stop=0)
        p.bus=Mock()
        p.bus.status.return_value=s
        self.assertFalse(p.observe_focus(s))
        p.bus.set.assert_called_once_with('stop',1)
        self.assertNotIn('startup_failure',p.report)
        self.assertEqual((p.report['focus_events'],p.report['focus_violations']),(2,1))
        self.assertEqual(p.report['focus_stop'],dict(window=39,tick=30100,source=1464))

    def test_shutdown_needs_same_final_source_and_timely_verified_exit(self):
        from paired_session import confirm_terminal_focus
        def record():
            return dict(requested=True,ue_first=True,focus_events=2,brief_grants=1,focus_violations=1,
                        focus_stop=dict(window=39,tick=0xfffffff0,source=2047),
                        final=dict(nativeWindow=39,latestShown=2047,latestSource=2047,nativeEvents=2047,
                                   command=1,stop=1,held=0,invalid=0,inputError=0,error=0,
                                   retiredSource=2047,retiredTick=39,postStopDraw=0))
        good=record()
        self.assertTrue(confirm_terminal_focus(good,119))
        self.assertEqual(good['focus_violations'],0)
        self.assertEqual(good['focus_events'],2)
        self.assertEqual(good['shutdown_focus']['retirement_ms'],55)
        for tick in (None,0xffffffe0,600,24450):
            self.assertFalse(confirm_terminal_focus(record(),tick))
        for key,value in dict(focus_events=3,brief_grants=0,requested=False,ue_first=False,
                              startup_failure='focus lost',focus_violations=2).items():
            self.assertFalse(confirm_terminal_focus(dict(record(),**{key:value}),119),key)
        for key,value in dict(error=8,held=1,invalid=1,inputError=1,command=0,nativeWindow=40,
                              latestShown=2046,nativeEvents=2048,latestSource=2048,retiredSource=0,
                              postStopDraw=1,retiredTick=0xffffff00,stop=0).items():
            report=record()
            report['final'][key]=value
            self.assertFalse(confirm_terminal_focus(report,119),key)
            self.assertEqual(report['focus_violations'],1)

    def test_task_switching_and_exit_regressions_are_mandatory(self):
        missing=criteria([],[],'obs','pkg',ue_first=True)
        self.assertTrue({'first-takeover','first-shutdown'}<=set(missing))
        self.assertTrue({'first-takeover','first-shutdown'}<=set(fixture.CASES))

    def test_native_focus_before_a_source_is_counted_even_in_the_stop_sample(self):
        stopped=dict(stop=1,error=0,startPermit=1,command=0,nativeEvents=0,nativeActive=0)
        self.assertTrue(session.unexpected_focus(stopped,1))
        self.assertFalse(session.unexpected_focus(stopped,0))
        for change in (dict(command=1),dict(startPermit=0),dict(nativeEvents=3),dict(error=8)):
            self.assertFalse(session.unexpected_focus(dict(stopped,**change),1))

    def test_first_native_activation_survives_delayed_delivery_and_clock_wrap(self):
        watch=object.__new__(session.NativeFocus)
        watch.count=0
        watch.first_event=None
        watch.release_tick=0xfffffff0
        watch.note(None,3,0,0,0,0,0x10)
        watch.note(None,3,0,0,0,0,0x32)
        self.assertEqual(watch.count,2)
        report={}
        state=dict(interaction=1,fullscreen=1,nativeEvents=2,shown=0,switchRequest=0,
                   controlReady=0,command=0,stop=1,error=0)
        watch.observe(state,report,0x40)
        self.assertEqual(report['first_native_focus_ms'],32)
        self.assertEqual(report['last_native_focus_ms'],66)
        self.assertEqual(report['startup_observed_ms'],
                         dict(interaction=80,fullscreen=80,nativeEvents=80,stop=80,second_source=80))
        watch.observe(dict(state,shown=2,switchRequest=3),report,0x50)
        self.assertEqual(report['startup_observed_ms']['shown'],96)
        self.assertEqual(report['startup_observed_ms']['second_output'],96)
        self.assertEqual(report['startup_observed_ms']['interaction'],80)
        watch.release_tick=None
        empty={}
        watch.observe(state,empty,0x50)
        self.assertEqual(empty,{})

    def test_only_retry_a_known_native_border_reset_once(self):
        prior=dict(self.box,origin=[10,33],screen=[0,0,1940,1123])
        applied=session.moved_rect(prior,(-10,-33))
        placement=dict(window=39,prior=prior,applied=applied,verified=True)
        check=session.border_reset
        self.assertEqual(check(placement,39,prior,0),'retry')
        self.assertEqual(check(placement,39,prior,1),'stop')
        self.assertIsNone(check(placement,39,dict(prior,origin=[12,35]),0))
        self.assertIsNone(check(placement,39,applied,0))
        self.assertIsNone(check(placement,73,prior,0))
        self.assertIsNone(check(dict(placement,verified=False),39,prior,0))

    def test_early_or_incomplete_runs_do_not_qualify(self):
        first=dict(mode='first',passed=True,observer='obs',receipt='host')
        missing=lambda run:criteria([run],[],'obs','host',ue_first=True)
        self.assertIn('first',missing(first))
        first.update(ue_first=True,start=dict(state=self.loading,host=self.panel),
                     final=dict(fullscreen=1,inputError=0,held=0,shown=90,
                                nativeActive=0,startPermit=1,switchRequest=0,error=0,windowGuard=2),
                     pre_switch=dict(host=self.box,native=self.box),
                     corners=[[0,0],[1919,0],[1919,1079],[0,1079]],checked_points=8,
                     native_behind=True,guard_before_create=True,guard_released=True,
                     focus_violations=0,boot_verified=True,activation_blocked=True,probe_ignored=True,
                     activation_notices=1,background_only=True)
        self.assertNotIn('first',missing(first))
        for change in (dict(background_only=False),dict(activation_notices=None),
                       dict(activation_notices=0),dict(activation_notices=2)):
            self.assertIn('first',missing(dict(first,**change)))
        self.assertIn('first',missing(dict(first,guard_before_create=False)))
        self.assertIn('first',missing(dict(first,guard_released=False)))
        self.assertIn('first',missing(dict(first,final=dict(first['final'],windowGuard=1))))
        for mode in ('first-early','first-popup'):
            self.assertIn(mode,missing(first))
            trial=dict(first,mode=mode,focus_events=0,veto_before_graphics=True)
            self.assertIn(mode,missing(trial))
            trial.update(final=dict(first['final'],windowGuard=3,interaction=3))
            if mode=='first-early':
                self.assertIn(mode,missing(trial))
                trial.update(device_checks=5,first_frame_wait_ms=2200,foreground_before_frame=True)
                # The old window-only receipt did not exercise the session
                # coordinator that stopped UE on the first image in 030319.
                self.assertIn(mode,missing(trial))
                from paired_game import startup_inputs
                trial.update(supervisor_inputs=startup_inputs(),tactical_pose_capture=False,
                             pre_switch=dict(first['pre_switch'],state=dict(shown=2,controlReady=1)))
                from paired_game import handoff_proven
                slow=dict(trial,mode='first-slow',loading_check=True,loading_gap_ms=6000,
                          second_present=dict(gap_ms=6012,stopped=False,native_foreground=False),
                          loading_outputs=1200,foreground_before_second=True,
                          final=dict(trial['final'],skipped=1200))
                self.assertTrue(handoff_proven(slow))
                app=dict(trial,mode='first-app',loading_check=True,app_active_check=True,app_notices=1,
                         app_order_verified=True,app_notice_delivered=True,
                         second_attempt=dict(gap_ms=9,stopped=False,native_foreground=False),
                         second_present=dict(gap_ms=16,stopped=False,native_foreground=False))
                self.assertTrue(handoff_proven(app))
                for change in (dict(app_notices=0),dict(app_active_check=False),dict(app_order_verified=False),
                               dict(app_notice_delivered=False),dict(second_attempt=None),dict(second_present=None),
                               dict(second_attempt=dict(app['second_attempt'],native_foreground=True)),
                               dict(pre_switch=dict(app['pre_switch'],state=dict(shown=1,controlReady=1)))):
                    self.assertFalse(handoff_proven(dict(app,**change)),change)
                self.assertFalse(handoff_proven(dict(trial,app_notices=1)))
                for change in (dict(loading_check=False),dict(loading_gap_ms=1999),
                               dict(second_present=None),dict(second_present=dict(slow['second_present'],gap_ms=1700)),
                               dict(loading_outputs=0),dict(foreground_before_second=False),
                               dict(final=dict(trial['final'],skipped=0))):
                    self.assertFalse(handoff_proven(dict(slow,**change)))
                self.assertIn(mode,missing(dict(trial,background_only=False,local_activation=True)))
                for change in (dict(supervisor_inputs={}),dict(tactical_pose_capture=True),
                               dict(pre_switch=dict(trial['pre_switch'],state=dict(shown=1,controlReady=1)))):
                    self.assertIn(mode,missing(dict(trial,**change)))
                for change in (dict(device_checks=4),dict(first_frame_wait_ms=2199),
                               dict(foreground_before_frame=False)):
                    self.assertIn(mode,missing(dict(trial,**change)))
            self.assertNotIn(mode,missing(trial))
            self.assertIn(mode,missing(dict(trial,veto_before_graphics=False)))
            self.assertIn(mode,missing(dict(trial,focus_events=1)))
        resumed=dict(first,final=dict(first['final'],switchRequest=3,interaction=2))
        self.assertIn('first',missing(resumed))
        verified=dict(switchRequest=3,interaction=2,hostActive=1,controlReady=1,nativeActive=0,latestShown=2)
        self.assertNotIn('first',missing(dict(resumed,pre_switch=dict(first['pre_switch'],state=verified))))
        for key,bad in [('switchRequest',1),('interaction',0),('hostActive',0),('controlReady',0),
                        ('nativeActive',1),('latestShown',0)]:
            held=dict(verified,**{key:bad})
            self.assertIn('first',missing(dict(resumed,pre_switch=dict(first['pre_switch'],state=held))))
        for kind in (1,2,-1):
            self.assertIn('first',missing(dict(first,final=dict(first['final'],switchRequest=kind))))
        self.assertIn('first',missing(dict(first,start=dict(state=self.loading,host=self.box))))
        self.assertIn('first',missing(dict(first,checked_points=4)))
        self.assertIn('first',missing(dict(first,native_behind=False)))
        self.assertIn('first-repeat',missing(dict(first,mode='first-repeat')))
        self.assertIn('first-quiet',missing(first))
        quiet=dict(first,mode='first-quiet',activation_blocked=False,activation_notices=0,
                   final=dict(first['final'],interaction=0))
        self.assertNotIn('first-quiet',missing(quiet))
        self.assertIn('first-quiet',missing(dict(quiet,activation_notices=1)))
        self.assertIn('first-quiet',missing(dict(quiet,final=dict(quiet['final'],interaction=1))))
        def repeat(x,y):
            prior=dict(self.box,origin=[x,y],screen=[0,0,1920+2*x,1080+x+y])
            applied=session.moved_rect(prior,(-x,-y))
            entry=dict(window=77,prior=prior,applied=applied,verified=True)
            return dict(first,mode='first-repeat',border_reset=True,border_retries=1,
                        placements=[dict(entry,restore='native reset'),dict(entry,restore='verified')])
        self.assertNotIn('first-repeat',missing(repeat(10,33)))
        self.assertIn('first-repeat',missing(repeat(8,31)))
        unconfirmed=repeat(10,33)
        unconfirmed['placements'][1]['restore']='unconfirmed'
        self.assertIn('first-repeat',missing(unconfirmed))
        for key,bad in [('hostActive',0),('ack',1),('nativeEvents',1)]:
            invalid=dict(first,start=dict(first['start'],state=dict(self.loading,**{key:bad})))
            self.assertIn('first',missing(invalid))
        for field,value in [('focus_violations',1),('probe_ignored',False),('boot_verified',False),
                            ('checked_points',0),('activation_blocked',False),('corners',[]),
                            ('pre_switch',dict(native=dict(self.box,origin=[10,33]),host=self.box)),
                            ('final',dict(first['final'],fullscreen=0))]:
            self.assertIn('first',missing(dict(first,**{field:value})))

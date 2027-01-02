"""Checks for the isolated A/D comparison. Never start the game."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
import stage_host


class Staging(unittest.TestCase):
    def test_callback_trace_only_in_paired_fixture(self):
        from duplex_replay import cadence
        self.assertEqual(cadence('A',480),360)
        self.assertEqual(cadence('D',480),480)
        self.assertRaises(ValueError,cadence,'D',0)
        self.assertRaises(ValueError,cadence,'D',361)
        src=(stage_host.HERE/'PairedDisplay.cpp').read_text()
        staged=stage_host.duplex_display(src)
        self.assertIn('Pump.Record(',staged)
        self.assertIn('Pump.Save(',staged)
        self.assertNotIn('Pump.Record(',src)
        self.assertRaises(ValueError,stage_host.duplex_display,src+src)

    def test_diagnostic_overlay_gate_cannot_remove_a_capture(self):
        root=stage_host.ROOT/'src/ue_wrapper'/stage_host.PRIVATE
        for name in ('SFCRegistryMode.cpp','SFCOutputProducer.cpp','PairedTiming.h'):
            src=((stage_host.HERE if name.endswith('.h') else root)/name).read_text()
            staged=stage_host.stage_markers(name,src)
            self.assertNotIn('SFCPairProbe::',src)
            self.assertIn('SFCPairProbe::',staged)
            for text in ('SceneWorld->Capture();','Producer.Submit(', 'Cmd.CopyTexture(',
                         'AddViewportWidgetContent(','Synchronize(Snapshot','publish_reserved(Packet)'):
                self.assertEqual(src.count(text),staged.count(text))
            self.assertRaises(ValueError,stage_host.stage_markers,name,src+src)
        self.assertRaises(ValueError,stage_host.stage_markers,'other','')

    def test_post_slate_probe_is_same_tick_and_has_a_receipt(self):
        from duplex_replay import verify_order
        src=(stage_host.ROOT/'src/ue_wrapper'/stage_host.PRIVATE/'SFCRegistryMode.cpp').read_text()
        staged=stage_host.stage_markers('SFCRegistryMode.cpp',src)
        self.assertIn('GFrameCounter!=Issued',staged)
        self.assertIn('OnPostTick().AddWeakLambda',staged)
        self.assertNotIn('CancelPost()',staged)
        self.assertIn('MoveTemp(SFCPairProbe::Queued)',staged)
        main=(stage_host.ROOT/'src/ue_wrapper'/stage_host.PRIVATE/'SFCInspectionMode.cpp').read_text()
        self.assertIn('CancelPost()',stage_host.entry(main,True).split('::EndPlay(')[1])
        self.assertEqual(src.count('SceneWorld->Capture();'),staged.count('SceneWorld->Capture();'))
        self.assertEqual(src.count('GameOutput->AfterCapture('),staged.count('GameOutput->AfterCapture('))
        verify_order(False,'0 56 0')
        verify_order(True,'1 56 56')
        for text in ('1 1 0','1 0 0','0 6 6','1 7 8'):
            self.assertRaises(ValueError,verify_order,True,text)

    def test_pump_observations_bracket_callback_without_claiming_gpu_time(self):
        from duplex_metrics import pump_stats
        rows=[dict(origin=9,end=40,display='returned'),dict(origin=30,end=50,display='returned')]
        calls=[(1,0,0),(10,0,0),(17,1,0),(27,1,1),(33,1,1),(44,2,1),(55,2,2)]
        s=pump_stats(calls,rows,1000)
        self.assertEqual((s['calls'],s['interval_ms']['worst']),(5,11))
        self.assertRaises(ValueError,pump_stats,calls[::-1],rows,1000)
        self.assertRaises(ValueError,pump_stats,calls[:2],rows,1000)

    def test_new_entry_keeps_source_mode_ticking_and_requires_diagnostics(self):
        mode=(stage_host.ROOT/'src/ue_wrapper'/stage_host.PRIVATE/'SFCInspectionMode.cpp').read_text()
        c=stage_host.entry(mode,False)
        d=stage_host.entry(mode,True)
        self.assertIn('if (StartPairedDisplay()) { SetActorTickEnabled(false); return; }',c)
        self.assertNotIn('SFCDuplexProof',c)
        for name in ('SFCDiagnostics','SFCNativeCohort','SFCNativeReplacement','SFCNoMainView'):
            self.assertIn(name,d.split('Started=FPlatformTime')[0])
        self.assertNotIn('SetActorTickEnabled(false)',d.split('Started=FPlatformTime')[0])
        self.assertIn('!StartPairedDisplay()',d)
        self.assertIn('NativeProbeHz=360.f',d)
        self.assertIn('RenderOffscreen',d)
        self.assertEqual(d.count('StartPairedDisplay()'),2)
        self.assertRaises(ValueError,stage_host.entry,mode+mode,True)

    def test_only_a_trace_with_proof_and_delivery_binds_the_duplex_lab(self):
        source=(stage_host.HERE/'paired_link.h').read_text()
        lab=stage_host.duplex_link(source)
        self.assertIn('ctl.flags!=(Proof|Trace|Delivery)',lab)
        self.assertNotIn('mode==StartupFlags',lab)
        self.assertIn('GetCurrentProcessId()',lab)
        self.assertIn('ctl.session[0]',lab)
        self.assertNotIn('ctl.flags!=(Proof|Trace|Delivery)',source)
        self.assertRaises(ValueError,stage_host.duplex_link,source+source)
        self.assertRaises(ValueError,stage_host.duplex_link,'')
        self.assertNotEqual(stage_host.DUPLEX/'package/Windows',stage_host.PACKAGE)

    def test_no_shipping_command_line_guess_or_extra_wait(self):
        from duplex_replay import verify_schedule
        verify_schedule('default','0 1 0 1 0')
        verify_schedule('no-lag','1 1 0 0 0')
        verify_schedule('no-wait','2 1 0 1 -1')
        verify_schedule('combined','3 1 0 0 -1')
        for s in ('1 1 0 1 0','0 1 0 1 0','1 1 0 0 1',''):
            self.assertRaises(ValueError,verify_schedule,'no-lag',s)

    def test_retiring_a_stale_frame_still_releases_its_fence(self):
        from duplex_metrics import joined
        dropped=((128,129,131,0,133,0,1,1),(0,0,0,0,0,1,1,0))
        data=[Report.request()]
        self.assertEqual(joined(data,1000,[dropped])[0]['display'],'superseded')
        self.assertIsNone(joined(data,1000,[dropped])[0]['late'])
        self.assertRaises(ValueError,joined,data,1000,[(dropped[0],(0,0,1,135,136,1,1,0))])
        self.assertRaises(ValueError,joined,data,1000,[((128,129,131,0,130,0,1,1),dropped[1])])

    def test_only_d_changes_schedule_and_unshown_rows_still_count(self):
        from duplex_replay import effective_mode
        from duplex_metrics import verify_skips
        self.assertEqual(effective_mode('A','combined'),'default')
        self.assertEqual(effective_mode('D','combined'),'combined')
        rows=[dict(display=x) for x in ('returned','busy','superseded','pending')]
        verify_skips(dict(skipped=1),rows,True)
        self.assertRaises(ValueError,verify_skips,dict(skipped=0),rows,True)
        self.assertRaises(ValueError,verify_skips,dict(skipped=1),rows,False)


class Fixture(unittest.TestCase):
    def test_departure_does_not_signal_regular_receiver_stop(self):
        source=(stage_host.ROOT/'tests/ue_bridge_simulator.cpp').read_text()
        block=source.split('CloseHandle(timer);',1)[1].split('receiver->stop();',1)[0]
        self.assertIn('#ifdef SFC_SIM_DUPLEX',block)
        self.assertIn('SFC_SIM_DEPART_SOURCE',block)
        self.assertIn('SFC_PAIR_LINK',block)
        self.assertIn('writeResult(true)',block)
        self.assertIn('std::_Exit(0)',block)
        self.assertTrue(block.rstrip().endswith('#endif'))

    def test_second_channel_has_no_wait_or_access_to_the_game(self):
        tests=stage_host.ROOT/'tests'
        source=(tests/'ue_bridge_simulator.cpp').read_text()
        ext=(tests/'paired_duplex.h').read_text()
        self.assertLess(source.index('fixture->frame('),source.index('duplex.publish('))
        self.assertLess(source.index('receiver->step('),source.index('duplex.publish('))
        self.assertIn('image.submit(',ext)
        self.assertIn('ResolveSubresource',ext)
        self.assertIn('link.stopping()',ext)
        for token in ['->Wait(', 'WaitForSingleObject(', 'Sleep(', 'SetForegroundWindow', 'SendInput']:
            self.assertNotIn(token,ext)
        self.assertIn('second[index].ms',source)
        self.assertIn('SFC_SIM_DUPLEX',source)


class Report(unittest.TestCase):
    def test_ue_stops_on_its_own_before_coordinator_signals(self):
        from duplex_metrics import source_departure
        state=dict(consumerAlive=-3,error=9,stop=0,nativeEvents=270,shown=208,
                   inputEvents=0,invalid=0,held=0,controlReady=0)
        receipt=dict(start=10,end=750000010,code=0,prior=None,without_stop=True)
        self.assertEqual(source_departure(state,receipt)['observed_exit_ms'],750.)
        self.assertEqual(source_departure(dict(state,error=0),receipt)['reason'],'CleanExitAfterLoss')
        for change in (dict(error=8),dict(stop=1),dict(consumerAlive=-2),dict(held=1)):
            self.assertRaises(ValueError,source_departure,dict(state,**change),receipt)
        for change in (dict(end=4_100_000_010),dict(code=1),dict(end=3),dict(without_stop=False),dict(prior=0)):
            self.assertRaises(ValueError,source_departure,state,dict(receipt,**change))
            self.assertRaises(ValueError,source_departure,dict(state,error=0),dict(receipt,**change))

    @staticmethod
    def request(**kw):
        return dict(dict(elapsed_ms=0,frame=200001,pose=0,start=100,finish=128,offered=104,
                         deadline=134,members=2,outcome=2),**kw)

    def test_render_uses_original_deadline_including_last_display_hop(self):
        from duplex_metrics import joined
        trace=(128,129,131,132,133,133,1,1)
        detail=(0,0,43,134,135,1,1,0)
        r=joined([self.request()],1000,[(trace,detail)])[0]
        self.assertTrue(r['inserted'])
        self.assertEqual(r['age_ms'],35)
        self.assertEqual(r['extra_ms'],7)
        self.assertTrue(r['late'])
        self.assertFalse(joined([self.request(deadline=135)],1000,[(trace,detail)])[0]['late'])
        first=(0,0,0,134,135,1,1,0)
        self.assertTrue(joined([self.request()],1000,[(trace,first)])[0]['late'])
        for bad in [(trace,detail[:2]+(43,130,135,1,1,0)),
                    (trace[:6]+(2,1),detail), (trace,detail[:6]+(3,0))]:
            with self.assertRaises(ValueError):
                joined([self.request()],1000,[bad])
        with self.assertRaises(ValueError):
            joined([self.request(finish=127)],1000,[(trace,detail)])

    def test_count_busy_unseen_and_fallback_without_a_false_success(self):
        from duplex_metrics import joined
        busy=((128,0,0,0,0,0,1,0),(0,)*8)
        r=joined([self.request()],1000,[busy])[0]
        self.assertEqual(r['display'],'busy')
        self.assertIsNone(r['late'])
        self.assertFalse(joined([self.request(outcome=3)],1000,[busy])[0]['inserted'])
        self.assertEqual(joined([self.request()],1000,[])[0]['display'],'unbound')
        self.assertEqual(joined([self.request()],1000,None)[0]['display'],'unmeasured')

    def test_offscreen_and_duplex_use_one_process_and_one_quality_configuration(self):
        from duplex_replay import host_arguments
        original=['shipping','-windowed','-ResX=1280','-ResY=800','-RenderOffscreen',
                  '-SFCPaceOffscreen','-SFCNativeReplacement','-SFCNativeCohort','-SFCAppearance=profile']
        self.assertEqual(host_arguments(original,False),original)
        paired=host_arguments(original,True)
        self.assertNotIn('-RenderOffscreen',paired)
        for opt in ('-fullscreen','-vsync','-SFCDuplexProof','-SFCPaceOffscreen','-SFCAppearance=profile'):
            self.assertIn(opt,paired)
        with self.assertRaises(ValueError):
            host_arguments(paired,True)

    def test_only_the_bound_fixture_can_claim_duplex_instead_of_offscreen(self):
        import duplex_replay as dr
        check=dr.gate.simulator_presentation
        lab=dr.DUPLEX/'runs/test/2/work/trial'
        self.assertEqual(check(False,None,None,None),'offscreen')
        self.assertEqual(check(True,dr.RENDERER,dr.FIXTURE,lab),'synthetic-duplex')
        ordinary=dr.simulator.UE/'Shipping/package/Windows/SFCUEWrapper.exe'
        for triple in ((ordinary,dr.FIXTURE,lab),(dr.RENDERER,ordinary,lab),
                       (dr.RENDERER,dr.FIXTURE,dr.simulator.UE)):
            self.assertRaises(ValueError,check,True,*triple)

    def test_failed_host_needs_new_native_decisions_after_process_exit(self):
        from duplex_metrics import after_exit
        rows=[dict(origin=t,frame=200000+t,inserted=False,display='unbound',outcome=4) for t in range(101,123)]
        self.assertEqual(after_exit(rows,1000,100000000)['continued'],22)
        self.assertRaises(ValueError,after_exit,rows,1000,119000000)
        rows[-2]['inserted']=True
        self.assertRaises(ValueError,after_exit,rows,1000,100000000)

    def test_a_delayed_peer_is_identified_without_treating_old_images_as_timely(self):
        from duplex_metrics import disruption
        states=[[1,dict(shown=50,nativeEvents=55,busy=3)],[1.4,dict(shown=50,nativeEvents=77,busy=23)]]
        rows=[dict(age_ms=None,display='busy',inserted=True,late=None) for _ in range(80)]
        for i,age in ((55,402),(56,381),(78,19)):
            rows[i].update(display='returned',age_ms=age,late=age>33)
        result=disruption(rows,states)
        self.assertEqual((result['busy'],result['late_after_hold'],result['advanced']),(20,2,22))
        self.assertRaises(ValueError,disruption,rows[:77],states)

    def test_one_counterbalanced_pair_for_each_recorded_pose_range(self):
        import duplex_replay as dr
        matrix=dr.schedule('AD',None)
        self.assertEqual([p[0] for p in matrix],['AD','DA']*5)
        self.assertEqual([i for _,(a,b) in matrix for i in range(a,b+1)],list(range(333,1169)))
        self.assertEqual(dr.schedule('DA',3),[('DA',(510,606))])
        self.assertRaises(ValueError,dr.schedule,'D',None)

    def test_reject_silent_presenter_and_missing_deadline(self):
        from duplex_metrics import require_delivery
        s=dict(nativeEvents=60,published=50,busy=10,shown=50,hostActive=1,hostPlaced=2,
               error=0,invalid=0,controlReady=0,held=0,inputEvents=0,width=1920,height=1080)
        rows=[dict(display='returned',late=False,offered=42)]*40
        require_delivery(s,rows)
        for values in (dict(shown=0),dict(width=1280),dict(controlReady=1),dict(busy=11)):
            self.assertRaises(ValueError,require_delivery,dict(s,**values),rows)
        self.assertRaises(ValueError,require_delivery,s,[dict(display='returned',late=None,offered=0)])


class Counterbalance(unittest.TestCase):
    def test_each_pose_gets_one_vote_no_matter_how_often_it_was_rendered(self):
        from duplex_compare import compare_poses
        a={100:[3]*20,101:[10,12],102:[5]}
        d={100:[4],101:[9],103:[10]}
        stats=compare_poses(a,d)
        self.assertEqual(stats['common'],2)
        self.assertEqual(stats['only_a'],[102])
        self.assertEqual(stats['only_d'],[103])
        self.assertEqual(stats['decision_delta_ms']['median'],-.5)
        self.assertEqual(stats['faster_d'],1)

    def test_reject_fault_or_mixed_inputs(self):
        from duplex_compare import match
        a=dict(standalone=True,role='A',fault='none',first=333,last=420,level=0,
               inputs={'a':'hash'},completed_workload=True,unchanged=True,verified={'packed_images':True})
        d=dict(a,role='D')
        match(a,d)
        for wrong in [dict(role='A'),dict(fault='hold'),dict(inputs={}),dict(level=1),
                      dict(unchanged=False),dict(verified=None),dict(last=429)]:
            self.assertRaises(ValueError,match,a,dict(d,**wrong))


class FenceObservation(unittest.TestCase):
    def test_late_worker_never_implies_a_negative_polling_wait(self):
        from duplex_metrics import split_ready
        raw=[((10,11,19,20,21,22,1,1),(0,0,1,23,24,1,1,0)),
             ((30,31,39,40,41,42,2,2),(0,0,2,43,44,2,1,0))]
        samples=[(1,15,1),(2,41,2)]
        out=split_ready(raw,samples,1000,1,2)
        self.assertEqual(out['paired'],2)
        self.assertEqual(out['observed_before_ue'],1)
        self.assertEqual(out['after_ready_lower_bound_ms']['median'],2)
        self.assertEqual(out['to_ready_upper_bound_ms']['median'],6)
        self.assertRaises(ValueError,split_ready,raw,[(1,15,2),(2,41,1)],1000,1,2)
        self.assertRaises(ValueError,split_ready,raw,[(2,40,2),(2,41,2)],1000,1,2)

    def test_no_measurement_can_wait_for_a_gpu_on_the_producer_thread(self):
        h=(stage_host.ROOT/'tests/paired_fence_observer.h').read_text()
        self.assertIn('SetEventOnCompletion',h)
        self.assertIn('WaitForMultipleObjects',h)
        self.assertNotIn('->Wait(',h)
        self.assertNotIn('INFINITE',h)
        self.assertIn('std::thread',h)

    def test_latency_experiments_cannot_be_compared_as_the_same_run(self):
        from duplex_compare import match
        base=dict(standalone=True,role='A',fault='none',first=333,last=420,level=0,
                  inputs={'a':'hash'},completed_workload=True,unchanged=True,verified={'packed_images':True})
        for new in ({'latency':'no-lag'},{'fence':True}):
            self.assertRaises(ValueError,match,base,dict(base,role='D',**new))

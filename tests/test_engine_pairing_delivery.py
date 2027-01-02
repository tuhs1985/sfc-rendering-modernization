import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
from pairing_timing import ROW, LIMIT
from paired_delivery import (initialize, analyze, DETAIL, HEAD, ACTION, ACTION_LIMIT,
                             NATIVE, HOST, TOTAL)


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.key = '00abcd11'*4
        self.raw = b''.join(ROW.pack(*x) for x in [
            (10,11,12,13,14,15,1,1), (30,31,32,33,34,35,2,2),
            (44,0,0,0,0,0,3,0), (70,71,72,73,74,75,4,3)])
        self.state = dict(nativeEvents=4,published=3,shown=3,busy=1,outputs=10,repeats=6)
        self.blob = bytearray(TOTAL)
        self.blob[:HEAD.size] = initialize(self.key,1000,True)
        self.counts(1,1)
        ACTION.pack_into(self.blob,NATIVE,23,24,1,1)
        ACTION.pack_into(self.blob,HOST,20,21,1,1)
        for i,detail in enumerate([
            (9,12,60,16,17,1,1,0xff000001),
            (29,34,63,36,37,2,1,0xff010002),
            (43,46,0,0,0,0,0,0),
            (69,74,68,76,78,1,2,0xff010004)]):
            DETAIL.pack_into(self.blob,HEAD.size+DETAIL.size*i,*detail)

    def counts(self,a,b):
        h=list(HEAD.unpack_from(self.blob))
        h[7:9]=[a,b]
        HEAD.pack_into(self.blob,0,*h)

    def run_report(self):
        return analyze(self.raw,self.blob,self.state,1000,self.key)

    def test_unique_presents_are_not_refreshes(self):
        result=self.run_report()
        self.assertTrue(result['complete'],result)
        self.assertEqual((result['unique'],result['drops'],result['repeats']),(3,1,6))
        self.assertEqual(result['markers'],3)
        self.assertEqual(result['intervals_over_33ms'],1)
        self.assertEqual(result['present_intervals_ms']['worst'],41)
        self.assertEqual(result['input_to_present_ms']['median'],17)
        self.assertEqual(result['native_to_present_ms']['median'],14)
        self.assertEqual(result['route_to_native_ms']['median'],3)
        self.assertEqual(result['age_ms']['worst'],9)
        self.assertEqual(result['post_overlay_age_ms']['worst'],8)

    def test_lost_route_does_not_create_a_fake_latency(self):
        self.counts(1,0)
        r=self.run_report()
        self.assertIsNone(r['input_to_present_ms'])
        self.assertEqual(r['unmatched'],1)

    def test_reject_wrong_session_clock_or_extent(self):
        for args in [(self.blob,1000,'ff'*16),(self.blob,999,self.key),(self.blob[:-1],1000,self.key)]:
            with self.assertRaises(ValueError):
                analyze(self.raw,args[0],self.state,args[1],args[2])

    def test_no_false_pass_for_bad_marker_clock_frame_or_slot(self):
        for field,value in enumerate([71,60,63,70,0,3,1,0xff000004]):
            with self.subTest(field=field):
                pos=HEAD.size+3*DETAIL.size
                detail=list(DETAIL.unpack_from(self.blob,pos))
                orig=detail[field]
                detail[field]=value
                DETAIL.pack_into(self.blob,pos,*detail)
                self.assertFalse(self.run_report()['complete'])
                detail[field]=orig
                DETAIL.pack_into(self.blob,pos,*detail)
        self.counts(ACTION_LIMIT+1,1)
        self.assertFalse(self.run_report()['complete'])

    def test_true_native_baseline_uses_its_own_return(self):
        self.raw=b''.join(ROW.pack(t,0,0,0,0,0,i,0) for i,t in enumerate([10,30],1))
        self.state.update(native_only=True,nativeEvents=2,published=0,shown=0,busy=0,outputs=0,repeats=0)
        self.blob=bytearray(TOTAL)
        self.blob[:HEAD.size]=initialize(self.key,1000,False)
        self.counts(1,0)
        ACTION.pack_into(self.blob,NATIVE,20,21,1,0)
        DETAIL.pack_into(self.blob,64,8,17,0,0,0,0,0,0)
        DETAIL.pack_into(self.blob,128,29,34,0,0,0,0,0,0)
        r=self.run_report()
        self.assertTrue(r['complete'],r)
        self.assertEqual(r['unique'],2)
        self.assertEqual(r['input_to_present_ms']['median'],14)
        self.assertEqual(r['drops'],0)
        self.assertIsNone(r['ue_present_ms'])

    def test_mapping_is_opt_in(self):
        from proof import Bus, SIZE, TRANSITION_OFFSET
        with self.assertRaises(ValueError):
            Bus(delivery=True)
        for timed,extended,size in [(False,False,SIZE),(True,False,TRANSITION_OFFSET+64),
                                    (True,True,TRANSITION_OFFSET+64+TOTAL)]:
            bus=Bus(timed=timed,delivery=extended)
            try:
                self.assertEqual(bus.size,size)
                if extended:
                    bus.bind(100,200,22)
                    self.assertEqual(int.from_bytes(bus.read(12,4),'little'),54)
                    self.assertEqual(bus.read(TRANSITION_OFFSET+64,4),HEAD.pack(*HEAD.unpack_from(self.blob))[:4])
            finally:
                bus.close()

    def test_tactical_filters_stop_at_gaps_and_use_actual_returns(self):
        from paired_review import delivery_window
        rows=list(ROW.iter_unpack(self.raw))
        r=delivery_window([(9,38),(42,79)],rows,self.blob,1000,False)
        self.assertEqual(r['source'],4)
        self.assertEqual(r['unique'],3)
        self.assertEqual(r['full_slots'],1)
        self.assertEqual(r['present_intervals_ms']['n'],1)
        self.assertEqual(r['present_intervals_ms']['median'],20)
        self.assertEqual(r['age_ms']['worst'],9)
        self.assertEqual(r['max_drop_streak'],1)
        short=delivery_window([(10,36)],rows,self.blob,1000,False)
        self.assertEqual(short['unique'],0)
        self.assertEqual(short['leaving'],1)

    def test_compare_only_contiguous_similar_camera_views(self):
        from paired_review import view_spans
        def pose(i,z,w=1720):
            matrix=[[1,0,0,0],[0,1,0,0],[0,0,1,z],[0,0,0,1]]
            view=[[1,0,0,0],[0,1,0,0],[0,0,-1,0],[0,0,0,1]]
            return dict(frame=i,offered=i*10,instances=[dict(model=matrix)],
                        camera=(view,view,(1920-w,30,w,1020,w/2,510)))
        views=view_spans([pose(1,10),pose(2,10),pose(3,79.6),pose(4,79.6),pose(5,79.6,1920),
                          pose(6,79.6,1920),pose(8,10),pose(9,10)],[(10,35),(36,90)])
        self.assertEqual(views['1 hull | 200,30 1720x1020 | maximum'],[(10,20),(80,90)])
        self.assertEqual(views['1 hull | 200,30 1720x1020 | 80'],[(30,35),(36,40)])
        self.assertEqual(views['1 hull | 0,30 1920x1020 | 80'],[(50,60)])

    def test_tampering_cannot_survive_offline_recheck(self):
        import tempfile
        import json
        from paired_delivery import verify
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            report=self.run_report()
            (folder/'image-timing.bin').write_bytes(self.raw)
            (folder/'delivery.bin').write_bytes(self.blob)
            (folder/'delivery.json').write_text(json.dumps(report))
            self.assertEqual(verify(folder,self.state,1000,report),report)
            self.blob[HEAD.size+56]^=1
            (folder/'delivery.bin').write_bytes(self.blob)
            with self.assertRaises(ValueError):
                verify(folder,self.state,1000,report)

    def test_diagnostic_writer_is_quiet_by_default(self):
        import tempfile
        from proof import Bus, SIZE
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            bus=Bus(timed=True)
            try:
                bus.bind(100,200,22)
                bus.write(SIZE,self.raw)
                self.assertTrue(bus.timing(folder,self.state)['complete'])
                self.assertIsNone(bus.delivery_report)
                self.assertEqual([p.name for p in folder.iterdir()],['image-timing.bin'])
            finally:
                bus.close()

    def test_both_gameplay_reports_require_saved_valid_timing(self):
        import json
        import tempfile
        from paired_review import delivery_summary
        from paired_delivery import verify
        for native in (False,True):
            with self.subTest(native=native), tempfile.TemporaryDirectory() as temp:
                folder=Path(temp)
                evidence=folder if native else folder/'presentation'
                evidence.mkdir(exist_ok=True)
                data=bytearray(self.blob)
                data[:HEAD.size]=initialize(self.key,1000,False)
                state=dict(self.state)
                raw=self.raw
                if native:
                    state.update(native_only=True,published=0,shown=0,busy=0,outputs=0,repeats=0)
                    raw=b''.join(ROW.pack(t,0,0,0,0,0,i,0)
                                 for i,t in enumerate([10,30,44,70],1))
                for i in range(4):
                    pos=HEAD.size+DETAIL.size*i
                    start=16 if native else 56
                    data[pos+start:pos+64]=bytes(64-start)
                report=analyze(raw,data,state,1000,self.key)
                (folder/'zoom-poses.json').write_text('{"roster":[]}')
                (evidence/'image-timing.bin').write_bytes(raw)
                (evidence/'delivery.bin').write_bytes(data)
                (evidence/'delivery.json').write_text(json.dumps(report))
                self.assertTrue(verify(evidence,state,1000,report)['complete'])
                control=dict(timing_check=True,timing_receipt='test',tactical_pose_capture=True)
                doc=dict(final=state,delivery=report)
                result=delivery_summary(folder,doc,control,native,[],list(ROW.iter_unpack(raw)),[],1000)
                self.assertEqual(result['delivery']['unique'],4 if native else 3)
                self.assertIsNone(result['tactical']['age_ms'])
                control['timing_check']=False
                with self.assertRaises(ValueError):
                    delivery_summary(folder,doc,control,native,[],[],[],1000)

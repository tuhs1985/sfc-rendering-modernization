import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
from paired_compare import burden, contract, phase_end, focus_intersections


def sample(ms,role,cpu,ticks,pid=7):
    return dict(zoom={'foreground':role,'begin_ns':ms*1000000,
                      'processes':{'sfc':{'running_3d_100ns':ticks}}},
                processes={'sfc':dict(cpu={'core_percent':cpu},pid=pid,
                          creation_ticks=pid,working_set_bytes=200)},gpus=[])


class Compare(unittest.TestCase):
    def test_raw_stop_must_match_delivery_session_and_supervisor(self):
        from paired_compare import window_tail
        from pairing_timing import STOP
        from paired_delivery import initialize
        session=initialize('0'*15+'1'+'0'*15+'2',1000,False)
        doc=dict(native_pid=9,host_pid=7,final=dict(latestShown=2,stop=1))
        rows=[(90,0,0,0,0,0,1,1),(100,0,0,0,0,0,2,2)]
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'user/Saved/paired-window-stop.bin'
            path.parent.mkdir(parents=True)
            def tail():
                return window_tail(Path(d),doc,session,rows,1000)
            self.assertIsNone(tail())
            doc['window_stop']=dict(signal='close',source=2,when=7800,phase=2,held=0,foreground='ue')
            self.assertRaises(ValueError,tail)
            for low,when in [(3,7800),(2,99),(2,7800)]:
                path.write_bytes(STOP.pack(0x31545350,16,1,low,when,9,7,2,2,1,0))
                doc['window_stop']['when']=when
                if low!=2 or when<100:
                    self.assertRaises(ValueError,tail)
            self.assertEqual(tail()['after_source_ms'],7700)
            doc['window_stop']['signal']='application_inactive'
            self.assertRaises(ValueError,tail)

    def test_cost_subtracts_counters_within_each_span_only(self):
        data=[sample(i,'sfc',cpu,t) for i,cpu,t in
              ((0,0,0),(100,100,500000),(200,50,1000000),(500,80,5000000),(600,75,5250000))]
        out=burden([data[:3],data[3:]],1000,True)
        self.assertAlmostEqual(out['engine_ms_per_second'],125/.3)
        self.assertEqual(out['samples'],5)
        self.assertAlmostEqual(out['core_equivalents'],.75)
        self.assertEqual(out['peak_combined_working_set'],200)

    def test_no_restart_or_absent_gpu_sample_becomes_zero(self):
        r=burden([[sample(0,'sfc',0,2000),sample(20,'sfc',90,9000,pid=8)]],1000,True)
        self.assertIsNone(r['engine_ms_per_second'])
        self.assertIsNone(r['core_equivalents'])
        self.assertIsNone(r['vram_used_bytes'])

    def test_unrelated_focus_at_exit_remains_partial(self):
        s=[sample(7000,'ue',20,1),sample(7720,'other',20,2)]
        report=phase_end(s,0,1000,dict(transitionPhase=2,transitionCount=2,transitionResumed=1,
                    postStopDraw=0,retiredSource=0,error=0))
        self.assertEqual(report['first_external_focus_ms'],7720)
        self.assertEqual(report['unresolved_waits'],1)
        self.assertNotIn('intent',report)

    def test_never_bridge_focus_or_mission_boundaries(self):
        self.assertEqual(focus_intersections([(100,200),(250,410)],[(10,140),(171,370)]),
                         [(100,140),(171,200),(250,370)])

    def test_drift_fails_closed(self):
        with self.assertRaises(ValueError):
            contract(dict(presenter_trial='B'),dict(presenter_trial='C'))

import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
from paired_session import ready, activation, recovery


class TestHandoff(unittest.TestCase):
    def setUp(self):
        self.frame = dict(error=0,stop=0,sourceReady=1,hostReady=1,controlReady=1,shown=2,
                         latestShown=10,hostPlaced=2,hostWindow=101,nativeWindow=123,
                         hostActive=0,nativeActive=1,nativeOccluded=0,held=0,
                         nativeClientW=1920,nativeClientH=1080,width=1920,height=1080)

    def test_no_activation_behind_another_application_or_during_recovery(self):
        self.assertTrue(ready(self.frame,(1920,1080)))
        self.assertTrue(activation(self.frame,(1920,1080),123))
        for k,v in dict(error=1,stop=1,sourceReady=0,hostReady=0,controlReady=0,shown=1,
                        latestShown=0,hostPlaced=1,hostWindow=0,nativeWindow=0,
                        nativeActive=0,nativeOccluded=1,nativeClientW=0,width=1280).items():
            self.assertFalse(activation(dict(self.frame,**{k:v}),(1920,1080),123),k)
        self.assertFalse(activation(self.frame,(1920,1080),456))

    def test_recovery_never_takes_another_app_or_unverified_client(self):
        self.assertTrue(recovery(self.frame,101,True))
        self.assertFalse(recovery(self.frame,101,False))
        self.assertFalse(recovery(self.frame,456,True))
        self.assertFalse(recovery(self.frame,123,True))
        self.assertFalse(recovery(dict(self.frame,hostWindow=0),0,True))

    def test_wait_for_native_startup_then_one_handoff(self):
        from paired_session import handoff_reason
        s=dict(self.frame,interaction=0)
        self.assertIsNone(handoff_reason(s,False))
        self.assertIsNone(handoff_reason(dict(s,interaction=10),False))
        self.assertEqual(handoff_reason(dict(s,interaction=10,latestShown=11),False),'native interaction')
        self.assertEqual(handoff_reason(s,True),'first tactical image')

    def test_align_only_equal_live_clients_without_chasing_a_moved_window(self):
        from paired_session import alignment
        a=dict(screen=[0,0,1920,1080],origin=[0,0],client=[1920,1080],dpi=96,iconic=False)
        b=dict(a,screen=[0,0,1940,1123],origin=[10,33])
        self.assertIsNone(alignment(a,a))
        self.assertEqual(alignment(a,b),(-10,-33))
        self.assertEqual(alignment(a,dict(b,origin=[8,29])),(-8,-29))
        self.assertEqual(alignment(dict(a,origin=[-1920,0],screen=[-1920,0,0,1080]),
                                   dict(b,origin=[-1910,33],screen=[-1920,0,20,1123])),(-1930,-33))
        for kwargs in (dict(iconic=True),dict(dpi=144),dict(client=[1600,900]),
                       dict(screen=[100,50,2040,1173],origin=[110,83])):
            with self.subTest(change=kwargs):
                self.assertIsNone(alignment(a,dict(b,**kwargs)))

    def test_restore_owned_placement_only_while_still_at_the_expected_position(self):
        from paired_session import moved_rect, can_restore
        b=dict(screen=[0,0,1940,1123],origin=[10,33],client=[1920,1080],dpi=96,iconic=False)
        moved=moved_rect(b,(-10,-33))
        self.assertEqual(moved['screen'],[-10,-33,1930,1090])
        self.assertEqual(moved['origin'],[0,0])
        self.assertEqual(b['origin'],[10,33])
        self.assertTrue(can_restore(moved,moved))
        for changed in (b,None,dict(moved,dpi=120),dict(moved,iconic=True),dict(moved,client=[800,600])):
            self.assertFalse(can_restore(changed,moved))

    def test_fragment_ids_do_not_start_or_hide_the_next_mission(self):
        from native_control import RosterTrace
        def scene(f,*owners):
            return dict(frame=f,offered=100*f,camera=True,instances=[dict(owner_epoch=i) for i in owners])
        events=RosterTrace()
        piece=0x80000123
        events.observe({6:(piece,5)}, {}, scene(1,piece))
        self.assertEqual(events.rows,[])
        events.observe({2:(2,3),6:(piece,5)}, {}, scene(2,2,piece))
        events.observe({2:(2,3),6:(piece,5)}, {2:25},scene(25,piece))
        self.assertEqual(events.rows,[dict(kind='first intact',epoch=2,frame=2,offered=200)])
        events.observe({2:(2,3),6:(piece,5)}, {2:25,piece:29},scene(27,piece))
        self.assertEqual(events.rows[1],dict(kind='empty',last_epoch=2,retired_frame=29))
        events.observe({2:(3,6)}, {2:25,piece:29},scene(27,piece))
        events.observe({2:(3,6)}, {2:25,piece:29},scene(80,3))
        self.assertEqual(events.rows[2],dict(kind='first intact',epoch=3,frame=80,offered=8000))
        self.assertEqual(len(events.rows),3)

    def test_record_transition_evidence_without_treating_a_pause_or_partial_loss_as_a_reset(self):
        from native_control import RosterTrace
        events=RosterTrace()
        def scene(frame,epoch):
            return dict(frame=frame,sequence=frame+1,offered=frame*5000000,camera=True,
                        instances=[{'owner_epoch':epoch}])
        events.observe({0:(1,1),1:(2,3)}, {},scene(1,1))
        events.observe({0:(1,1),1:(2,3)}, {2:2},scene(600,1))
        events.observe({0:(1,1),1:(3,4)}, {2:2},scene(601,3))
        self.assertEqual(len(events.rows),1)
        events.observe({0:(1,1),1:(3,4)}, {1:650,2:2,3:650},None)
        events.observe({0:(1,1),1:(3,4)}, {1:650,2:2,3:650},None)
        self.assertEqual(len(events.rows),2)
        self.assertEqual(events.rows[1],dict(kind='empty',last_epoch=3,retired_frame=650))
        events.observe({0:(4,1)}, {1:650,2:2,3:650},dict(scene(701,4),instances=[]))
        self.assertEqual(len(events.rows),2)
        events.observe({0:(4,1)}, {1:650,2:2,3:650},scene(702,4))
        self.assertEqual(events.rows[-1],dict(kind='first intact',epoch=4,frame=702,offered=3510000000))
        self.assertEqual(len(events.rows),3)

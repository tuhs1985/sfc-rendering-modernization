"""The observer never changes the admission or exit decision."""
import sys
from pathlib import Path
import struct
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))


class Stopping(unittest.TestCase):
    def setUp(self):
        self.header=[0x31545350,0x1c,1,2,123456,77,88,2,97,3,0]
        self.token=f'{1:016x}{2:016x}'

    def decode(self,fields):
        from pairing_timing import window_stop
        raw=struct.pack('<IIQQQ6I',*fields)
        return window_stop(raw,self.token,77,88,dict(stop=1,latestShown=98))

    def test_close_and_three_focus_signals_are_distinct(self):
        for message,signal in [(0x10,'close'),(8,'keyboard_focus_lost'),(6,'window_inactive'),(0x1c,'application_inactive')]:
            data=self.header.copy()
            data[1]=message
            self.assertEqual(self.decode(data),dict(signal=signal,source=97,when=123456,
                foreground='other',phase=2,held=0))
        data[1]=0x10
        data[7]=0
        data[9]=1
        self.assertEqual(self.decode(data)['foreground'],'ue')

    def test_unverified_stop_cannot_supply_reason(self):
        from pairing_timing import window_stop
        for i,bad in [(0,0),(1,3),(2,4),(3,5),(4,0),(5,78),(6,89),(7,0),(7,4),(8,0),(8,99),(9,4)]:
            data=self.header.copy()
            data[i]=bad
            self.assertRaises(ValueError,self.decode,data)
        raw=struct.pack('<IIQQQ6I',*self.header)
        for v,stop in [(raw+b'?',1),(raw[:-1],1),(raw,0)]:
            self.assertRaises(ValueError,window_stop,v,self.token,77,88,dict(stop=stop,latestShown=98))

    def test_transition_fixtures_require_their_own_signal(self):
        from paired_game import transition_proven
        for mode,signal in [('first-gap-cancel','application_inactive'),('first-gap-close','close')]:
            state=dict(stop=1,transitionCount=1,transitionPanels=5,transitionLast=97,
                transitionStartMs=2000,transitionActionMs=2300,transitionBlockedAt=2,
                transitionResumed=0,transitionPhase=2,testMouse=2,inputEvents=2,latestShown=97)
            doc=dict(mode=mode,requested=True,blocked_input=True,gap_source=97,final=state,
                     recovery_visible=True,end_gap_ms=2400)
            self.assertFalse(transition_proven(doc))
            witness=dict(signal=signal,source=97,phase=2,held=0)
            self.assertTrue(transition_proven(dict(doc,window_stop=witness)))
            for change in (dict(phase=0),dict(source=96),dict(held=1),dict(signal='keyboard_focus_lost')):
                self.assertFalse(transition_proven(dict(doc,window_stop=dict(witness,**change))))

    def test_fixture_close_can_only_return_focus_after_command(self):
        from paired_game import fixture_close_focus
        row=dict(mode='first-gap-close',focus_events=1,focus_violations=0,close_sent_ms=8060,
                 first_native_focus_ms=4100,close_prior_events=1,last_native_focus_ms=4100,
                 window_stop=dict(signal='close',foreground='ue'),final=dict(nativeWindow=18,stop=1))
        self.assertTrue(fixture_close_focus(row))
        after=dict(row,focus_events=2,last_native_focus_ms=8063,close_last_window=18)
        self.assertTrue(fixture_close_focus(after))
        for change in (dict(mode='first-gap-cancel'),dict(focus_events=3),dict(focus_violations=1),
                       dict(close_prior_events=2),dict(last_native_focus_ms=8059),dict(close_last_window=17),
                       dict(window_stop=dict(signal='application_inactive',foreground='ue')),
                       dict(window_stop=dict(signal='close',foreground='sfc'))):
            self.assertFalse(fixture_close_focus(dict(after,**change)))

    def test_binary_rollback_must_match_the_before_image(self):
        from stage_host import preserve_presenter
        with tempfile.TemporaryDirectory() as tmp:
            previous=Path(tmp)/'previous.exe'
            previous.write_bytes(b'known previous')
            saved=preserve_presenter(previous,Path(tmp)/'rollback')
            self.assertEqual(saved,preserve_presenter(previous,saved.parent))
            saved.write_bytes(b'wrong content')
            self.assertRaises(ValueError,preserve_presenter,previous,saved.parent)

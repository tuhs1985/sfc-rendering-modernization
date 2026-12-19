import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
from run_layout_session import LayoutService
from run_break_session import BreakCheckoutService
from deferred_library import LayoutChoices
from layout_trace import LayoutTrace
from check_progressive_gpu import FirstApplied


class LayoutRecording(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        self.lib=NS(choices=LayoutChoices(),ready={},maps={})
        self.reader=NS(session='one',retired_epochs={},origins={1:dict(model_filename='fca')})
        self.service=LayoutService.__new__(LayoutService)
        self.service.__dict__.update(surfaces=NS(library=self.lib),reader=self.reader,last=None,folder=self.folder)

    def test_poll_stop_and_reuse(self):
        s=self.service
        with patch.object(BreakCheckoutService,'start'),patch.object(BreakCheckoutService,'stop'),patch.object(BreakCheckoutService,'poll'):
            LayoutService.start(s)
            s.last=dict(frame=12,sequence=1,instances=[dict(owner_epoch=1,revision=1)])
            LayoutService.poll(s)
            LayoutService.poll(s)
            pick=lambda owner:self.lib.choices.choose('one',owner,'fca',(0,1),self.reader.retired_epochs)
            self.assertEqual([pick(1),pick(2),pick(1)],[0,1,0])
            self.reader.retired_epochs[1]=44
            self.lib.choices.retire('one',self.reader.retired_epochs)
            LayoutService.poll(s)
            self.assertEqual(pick(3),0)
            LayoutService.stop(s)
        events=[json.loads(line) for line in (self.folder/'layout-events.jsonl').read_bytes().splitlines()]
        self.assertEqual([e['event'] for e in events],['first_scene','choice','choice','choice','released','retired','choice'])
        self.assertEqual(events[-1]['unused'],[1])
        self.assertTrue(events[3]['repeated'])
        self.assertFalse(s.trace_report['error'])

    def test_cap_never_changes_selection(self):
        t=LayoutTrace(self.service)
        with patch('layout_trace.LIMIT',1):
            self.assertEqual([t.choose('one',i,'fca',[0,1],{}) for i in (1,2)],[0,1])
        self.assertFalse(t.data)
        self.assertEqual(t.dropped,2)

    def test_release_requires_exact_applied_key_and_revision(self):
        folder=self.folder/'service/definitions'
        folder.mkdir(parents=True)
        side=dict(owner_epoch=3,asset=dict(revision=7),ue_surface_damage=dict(lookup='map',cards='art',geometry_key='custom'))
        (folder/'a.surface.json').write_text(json.dumps(side))
        for rev,key,ok in [(7,'ordinary',False),(6,'custom',False),(7,'custom',True)]:
            event=dict(owner=3,revision=rev,surface_bound=True,surface_layout_key=key)
            (self.folder/'applied-damage.jsonl').write_text(json.dumps(event))
            self.assertEqual(FirstApplied(self.folder,3)(),ok)

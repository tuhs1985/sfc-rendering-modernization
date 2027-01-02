"""Check the private wider diagnostic and its rejection paths without OP."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import contact_origins as atlas
import contact_trace as ct
import observe_contact as obs
import world_commands as wc


def command(reader,name,*a):
    reader.incoming(1,name,list(a)+[0]*(8-len(a)))


def start(tag=119,mode=1,count=2):
    s=wc.Samples(effects=True)
    command(s,'open')
    command(s,'immediate',1,tag,0 if mode==1 else 2)
    command(s,'accepted',1,0,0,count,0,0,0,tag)
    command(s,'device',1,5 if mode==2 else 2,mode,count,0,0,1,1)
    command(s,'applied',1,0,0,1)
    return s


def point(s,i):
    command(s,'world_point',*wc.WORDS.unpack(wc.POINT.pack(i,i+1.,42.,.5,0xff234567,0.,0.,0.)))


class Effects(unittest.TestCase):
    def test_explicit_selection_only(self):
        for args in ([],['--text'],['--world']):
            self.assertFalse(obs.ContactTrial(args).effects)
        probe=obs.ContactTrial(['--effects'])
        self.assertTrue(probe.effects and probe.world)
        self.assertEqual(probe.probe_id,ct.EFFECTS_PROBE)
        self.assertEqual(probe.argv,[])
        self.assertEqual(obs.ContactTrial(['--effects','--execute']).argv,['--execute'])
        for args in (['--effects','--world'],['--text','--effects'],['--effects','--suppress']):
            with self.assertRaises(ValueError):
                obs.ContactTrial(args)

    def test_candidate_and_reviewed_indices_are_distinct(self):
        self.assertEqual(len(atlas.LABELS),67)
        self.assertEqual(sum(bool(v[1]) for v in atlas.LABELS.values()),3)
        self.assertTrue(atlas.LABELS[119][1])
        self.assertFalse(atlas.LABELS[152][1])
        self.assertEqual(len(set(wc.TAGS)&set(wc.DIRECT)),0)
        self.assertNotIn(200,atlas.LABELS)
        self.assertNotIn(103,atlas.LABELS)
        with self.assertRaises(ValueError):
            atlas.verify(dict(sections=[]),b'')

    def test_only_tactical_points_can_start_before_a_grid_or_ship(self):
        for tag in (152,0):
            with self.assertRaises(ValueError):
                command(start(tag),'world_start',1,tag or 200,1,1)
        with self.assertRaises(ValueError):
            command(start(mode=2),'world_start',1,119,1,1)
        s=start()
        command(s,'world_start',1,119,1,1)
        command(s,'world_draw',1,119,2,0)
        point(s,0)
        point(s,1)
        command(s,'result',1,2,0)
        self.assertEqual(s.report()['geometry'],{'site_119':1})
        self.assertFalse(s.main)
        self.assertEqual(s.items[1]['operations'][0]['topology'],1)

    def test_failed_wrong_count_and_mixed_work(self):
        for tag,n in ((119,1),(152,2)):
            s=start()
            command(s,'world_start',1,119,1,1)
            with self.assertRaises(ValueError):
                command(s,'world_draw',1,tag,n,0)
        s=start()
        command(s,'world_start',1,119,1,1)
        command(s,'world_draw',1,119,2,0)
        point(s,0)
        point(s,1)
        command(s,'result',1,2,0x80004005)
        self.assertEqual(s.report()['rejections'],{'failed_draw':1})
        self.assertFalse(s.items[1]['operations'])
        command(s,'immediate',2,152,7)
        command(s,'accepted',2,0,0,6,0,0,0,152)
        command(s,'accepted',3,2,6,3,0,0,256,1)
        command(s,'device',2,1,4,7,9,0,1,1)
        command(s,'applied',2,0,0,1)
        with self.assertRaises(ValueError):
            command(s,'world_draw',2,152,9,0)

    def test_local_cue_can_only_follow_an_unlinked_primary(self):
        for extended,kind,linked in ((False,1,0),(True,4,0),(True,1,1)):
            s=wc.Samples(effects=extended)
            command(s,'open')
            command(s,'placed',1,1,kind,linked,linked)
            with self.assertRaises(ValueError):
                command(s,'world_cue',1)
        s=wc.Samples(effects=True)
        command(s,'open')
        command(s,'placed',1,1,1)
        self.assertFalse(s.main)
        command(s,'world_cue',1)
        self.assertTrue(s.main)
        self.assertEqual(s.report()['local_cues'],1)
        with self.assertRaises(ValueError):
            command(s,'world_cue',1)

    def test_inherited_stage_and_revision_cannot_supply_stale_content(self):
        def sample(*extra):
            s=wc.Samples(effects=True)
            command(s,'texture',15,24,0,0,1,0,7,23)
            # Inherited state may precede the scene.
            command(s,'open')
            for row in extra:
                command(s,*row)
            command(s,'immediate',1,119,0)
            command(s,'accepted',1,0,0,2,24,0,0,119)
            command(s,'device',1,2,1,2,0,15,1,1)
            command(s,'applied',1,0,0,1,24)
            command(s,'world_start',1,119,1,1)
            command(s,'world_draw',1,119,2,0)
            point(s,0)
            point(s,1)
            command(s,'result',1,2,0)
            return s.items[1]['operations'][0],s.report()['producers']['119']
        op,info=sample(('content',13,24,7,11,23))
        self.assertEqual(op['binding'],(7,23))
        self.assertEqual(info['atlas'],'reviewed')
        self.assertEqual((info['ranges'],info['returned'],info['sampled'],info['vertices']),(1,1,1,2))
        for row in (('image',1),('retire',29,24),('retire',30),
                    ('content',13,24,7,11,24),('texture',15,24,0,0,1,0x80004005,7,23),
                    ('texture',16,24,0,0,1,0,7,23),('texture',15,22,0,0,1,0,7,23)):
            op,info=sample(row)
            self.assertIsNone(op['binding'])
            self.assertEqual(info['unresolved_binding'],1)

    def test_mixed_owners_in_either_order_never_acquire_a_producer(self):
        for reverse in (True,False):
            s=wc.Samples(effects=True)
            command(s,'open')
            command(s,'immediate',1,152,7)
            spans=[(0,152),(256,1)]
            if reverse:
                spans.reverse()
            for i,(flags,tag) in enumerate(spans):
                command(s,'accepted',1,0,3*i,3,0,0,flags,tag)
            command(s,'device',1,1,4,4,6,0,1,1)
            command(s,'applied',1,0,0,1)
            command(s,'result',1,1,0)
            self.assertEqual(s.report()['mixed_batches'],1)
            info=s.report()['producers']['152']
            self.assertEqual(info['atlas'],'lead')
            self.assertNotIn('requests',info)

    def test_unrecognised_ordinals_never_determine_a_role(self):
        s=start()
        with self.assertRaises(ValueError):
            command(s,'accepted',1,0,0,2,0,0,0,152)
        with self.assertRaises(ValueError):
            command(s,'immediate',2,222,7)
        with self.assertRaises(ValueError):
            command(s,'immediate',1,0,0)

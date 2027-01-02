"""Exercise private, sampled OP shape and glyph commands without launching SFC."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import contact_trace as ct
import observe_contact
import review_contact
import world_commands as wc


def event(name,*values):
    return (1,ct.NAMES.index(name),*values,*([0]*(8-len(values))))


def point(i,x=8.):
    return event('world_point',*wc.WORDS.unpack(wc.POINT.pack(i,x,12.,0.25,0xff112233,0.,0.,0.)))


class WorldInputs(unittest.TestCase):
    def setUp(self):
        self.scene=SimpleNamespace(seq=1,frame=0,start=10,finish=20)
        self.rows=[event('open',0,0,12,0,1),event('accepted',3,0,0,2,0,0,0,9),
                   event('device',1,5,2,2,0,0,1,1),event('applied',1),
                   event('world_start',1,9,1,1),event('world_draw',1,9,2,0),
                   point(0),point(1,32.),event('result',1,5,0),event('closed',1,1,0,0,2,24)]

    def run_grid(self,version=74):
        samples=wc.Samples()
        info=dict(events=len(self.rows),version=version,unresolved=0,prelude=0,
                  other_thread=0,outstanding=0,untracked=0,lost=0)
        return review_contact.analyze(self.rows,info,[(self.scene,None,None,[],None,None)],
                                      samples=samples if version==74 else None),samples

    def test_grid_before_ship_needs_complete_submission(self):
        report,s=self.run_grid()
        self.assertEqual(report['commands']['geometry'],{'grid':1})
        self.assertFalse(report['gaps'])
        self.assertEqual(s.items[1]['operations'][0]['points'][1],(1,32.,12.,0.25,0xff112233,0.,0.,0.))
        self.rows[-2]=event('result',1,5,0x80004005)
        report,s=self.run_grid()
        self.assertEqual(report['commands']['rejections'],{'failed_draw':1})
        self.assertFalse(s.items[1]['operations'])

    def test_no_cross_version_or_invented_attributes(self):
        for v in (72,73):
            with self.assertRaises(ValueError):
                self.run_grid(v)
        for k,bad in [(1,event('accepted',3,0,0,2,0,0,256,9)),(3,event('applied',2)),
                      (4,event('world_start',2,9,1,1)),(5,event('world_draw',2,9,2,0)),
                      (6,point(0,float('nan'))),(7,point(2)),(7,event('result',1,5,0)),
                      (8,event('result',2,5,0))]:
            old=self.rows[k]
            self.rows[k]=bad
            with self.subTest(k=k),self.assertRaises(ValueError):
                self.run_grid()
            self.rows[k]=old

    def test_only_letter_after_valid_ship_and_pen(self):
        mask=bytes([0,1,255,253])
        key=wc.fingerprint(mask)
        self.assertEqual(wc.lookup({'A':[(0,0,1,2,2,mask)]}),{(2,2,key):mask})
        letter=event('world_letter',0,111,0,0,1920,1080,key&0xffffffff,key>>32)
        journal=[event('open',0,0,12,0,1),event('placed',1,1,1,1,1,0,0,2),
                 event('world_start',1,0,1,1),event('glyph',28,2,1,2,0xffffffff,0,2,2),letter]
        def read(rows):
            reader=wc.Samples()
            for seq,k,*data in rows:
                reader.incoming(seq,ct.NAMES[k],data)
            return reader.report(),reader.items[1]['operations']
        stats,commands=read(journal)
        self.assertEqual(stats['letters'],1)
        self.assertEqual((commands[0]['x'],commands[0]['key']),(-1,key))
        self.assertNotIn(str(key),str(stats))
        for invalid in (journal[:-1],journal[:1]+journal[2:],journal[:-2]+[letter],
                        journal[:3]+[event('cursor')]+journal[3:],
                        journal[:-1]+[event('world_letter',0,1,6,0,3,1,0,0)]):
            with self.assertRaises(ValueError):
                read(invalid)

    def test_separate_opt_in_single_mission_and_read_only_default(self):
        p=observe_contact.ContactTrial(['--world'])
        self.assertEqual((p.probe_id,p.missions,p.argv),(ct.WORLD_PROBE,1,[]))
        self.assertFalse(observe_contact.ContactTrial(['--text']).world)
        self.assertFalse(observe_contact.ContactTrial([]).world)
        self.assertEqual(observe_contact.ContactTrial(['--world','--execute']).argv,['--execute'])
        for args in [['--world','--text'],['--text','--world'],['--world','--suppress']]:
            with self.assertRaises(ValueError):
                observe_contact.ContactTrial(args)

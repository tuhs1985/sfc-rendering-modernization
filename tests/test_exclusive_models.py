"""An unnamed native draw does not grant a ship identity or a gameplay role."""
import struct
import json
import tempfile
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
from test_exclusive_observation import record
from test_exclusive_visibility import IDENTITY
import observation as o
import draw_visibility as dv


def trace(n=1,alt=False):
    scene=record(owner=False)
    struct.pack_into('<III',scene,56,n,0,n)
    offset=o.HEADER.size+256
    if n: scene[offset+480:offset+640]=scene[offset:offset+160]
    calls=b''.join(dv.DETAIL.pack(1,10,3 if alt else 4,0,0,i,3,0 if alt else 1,109+i,0,0,bytes(68),0)
                   for i in range(1,n+1))
    close=dv.DETAIL.pack(1,10,6,0,0,0,0,0 if alt else 130,141,0,0,bytes(68),0)
    return scene,calls+close


def sample(ordinal=1,route=1,flags=63,name=b'dart.mod',pose=IDENTITY):
    return struct.pack('<6IQ68s68s',1,10,ordinal,route,30,flags,109+ordinal,pose,name)


class Models(unittest.TestCase):
    def read(self,raw,n=1,alt=False):
        from review_models import compare
        return compare(*trace(n,alt),raw)

    def test_three_draws_do_not_create_three_ship_owners(self):
        result=self.read(sample()+sample(2)+sample(3,2,name=b'field.mod'),3)
        self.assertEqual((3,1,3),(result['calls'],result['scenes'],result['peak_per_scene']))
        self.assertEqual({'dart.mod':2,'field.mod':1},result['basenames'])
        self.assertEqual({'manager_visual':2,'second_visual':1},result['routes'])
        self.assertFalse(result['visibility_proven'] or result['suppression_allowed'])
        self.assertEqual(3,result['named_same_view'])
        self.assertEqual(0,result['unmatched'])
        self.assertEqual(0,self.read(b'',0)['calls'])

    def test_same_name_is_counted_per_draw_and_gaps_do_not_join(self):
        from review_models import compare
        def advance(row,delta):
            stamp=110+delta*100
            return struct.pack('<6IQ68s68s',1+delta,10+delta,row,1,30,63,stamp+row-1,IDENTITY,b'dart.mod')
        scenes=bytearray()
        journal=bytearray()
        samples=bytearray()
        for delta in range(3):
            s,t=trace(0 if delta==1 else 2)
            f=o.FIELDS(*o.HEADER.unpack_from(s))
            s[:o.HEADER.size]=o.HEADER.pack(*f._replace(seq=1+delta,frame=10+delta,
                start=f.start+delta*100,finish=f.finish+delta*100,
                first=f.first+delta*100,last=f.last+delta*100))
            scenes+=s
            for row in dv.DETAIL.iter_unpack(t):
                e=dv.Event(*row)
                journal+=dv.DETAIL.pack(*e._replace(scene=1+delta,frame=10+delta,tick=e.tick+delta*100))
                if e.kind==dv.UNRESOLVED: samples+=advance(e.ordinal,delta)
        result=compare(scenes,journal,samples)
        self.assertEqual([(10,10,{'dart.mod':2}),(12,12,{'dart.mod':2})],
                         [(s['first'],s['last'],s['names']) for s in result['intervals']])
        self.assertEqual(2,result['interval_count'])

    def test_saved_model_file_is_required_by_new_collector(self):
        from types import SimpleNamespace
        scene,draws=trace(1)
        from test_exclusive_fleet import expand
        fake=SimpleNamespace(read_closed=lambda pid:(expand(scene),dict(pid=pid,thread=7,hz=10,
                                 abandoned=0,dropped=0,orphans=0)),
                             read_draws=lambda pid,retain:(draws,dict(dropped=0)),
                             read_models=lambda pid,retain:(sample(),dict(dropped=0)))
        with tempfile.TemporaryDirectory() as temporary:
            folder=Path(temporary)
            stats=dict(records=0,errors=0,dropped=0,waiting_dropped=0,waiting=[])
            (folder/'zoom-poses.json').write_text(json.dumps(stats))
            summary=o.Observation.collect(fake,folder,7)
            self.assertEqual(1,summary['models']['calls'])
            self.assertEqual(1,summary['draws']['unknown_calls'])
            self.assertFalse(summary['visibility_proven'])
            (folder/'model-draws.bin.z').write_bytes(sample()[:-1])
            with self.assertRaises(ValueError):o.review(folder)

    def test_unknown_alternate_and_other_views_stay_separate(self):
        self.assertEqual(1,self.read(sample(route=4,flags=57,name=b''),alt=True)['alternate'])
        a=self.read(sample(route=0,flags=24,name=b''))
        self.assertEqual((1,1,{}),(a['unmatched'],a['other_view'],a['basenames']))
        a=self.read(sample(flags=59,name=b''))
        self.assertEqual((0,1),(a['named_same_view'],a['unnamed']))
        a=self.read(sample(flags=31))
        self.assertEqual((1,0),(a['other_view'],a['named_same_view']))
        a=self.read(sample(flags=55,pose=bytes(68)))
        self.assertEqual((1,0),(a['missing_pose'],a['named_same_view']))

    def test_never_join_ambiguous_or_untrusted_evidence(self):
        for i in (0,4,8,12,16,20,24):
            data=bytearray(sample())
            struct.pack_into('<I',data,i,0xffffffff)
            with self.subTest(i=i), self.assertRaises(ValueError):
                self.read(data)
        for raw in (b'',sample()[:-1],sample()*2,sample(2),sample(route=4),
                    sample(flags=62),sample(flags=61),sample(flags=47),sample(flags=59),
                    sample(flags=63,route=0),sample(flags=55),sample(flags=0,name=b'')):
            with self.subTest(raw=raw[:28]), self.assertRaises(ValueError):
                self.read(raw)
        for label in (b'../a.mod',b'absolute\\a.mod',b'A:xx.mod',b'.mod',b'x.mod\0evil',b'a.txt',
                      b'a.MOD',b'\xff.mod',b'v'*64+b'.mod',b'a\n.mod',b''):
            with self.subTest(label=label), self.assertRaises(ValueError):
                self.read(sample(name=label))

    def test_separate_mapping_is_bounded_and_frozen(self):
        class Memory:
            def validate(self): return False
            def read(self,offset,size):
                if offset==32: return struct.pack('<I',17)
                if offset==o.Observation.model_offset: return struct.pack('<II',*counts.pop(0))
                self_size=offset==o.Observation.model_start and size==168
                if not self_size: raise AssertionError('wrong model extent')
                return sample()
        self.assertEqual(65,o.Observation.version)
        counts=[(1,0)]*2
        self.assertEqual(sample(),o.Observation.read_models(Memory(),17))
        for counts in ([(1,0),(2,0)],[(1,1)],[(o.Observation.model_limit+1,0)]):
            with self.assertRaises(ValueError): o.Observation.read_models(Memory(),17)
        with self.assertRaises(ValueError): o.Observation.read_models(Memory(),18)


if __name__=='__main__':
    unittest.main()

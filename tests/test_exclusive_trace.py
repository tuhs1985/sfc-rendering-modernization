"""An unchanged final image is not evidence of zero hidden rendering."""
from types import SimpleNamespace
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import operation_trace as w


def known(hidden=False,wrong=False,out=True):
    # Distinct resources for colour, depth, resolve, both 565 planes, CPU, display.
    rows=[('zclear',2),('indexed',1,2,0,0,0,6,1)]
    if hidden:
        rows.append(('draw',8,2,0,0,0,4,1))
    rows.extend([('resolve',1,3,0,0,28),('draw',4,0,5,3,0,4,1),
                 ('copy',5 if wrong else 4,6),('map',6,1),('unmap',6),
                 ('map',6,2),('unmap',6),('copy',6,4),('draw',1,0,0,4,5,4,1)])
    if out:
        rows.append(('resolve',1,7,0,0,28))
    rows.append(('present',7 if out else 0))
    return rows


def encode(rows,i=1,start=1000):
    return b''.join(w.EVENT.pack(start+j,i,w.OPS.index(k),*args,*([0]*(8-len(args))))
                    for j,(k,*args) in enumerate(rows))


def route(rows,ordinal=1,errors=0):
    from collections import Counter
    c=Counter(e[0] for e in rows)
    return SimpleNamespace(ordinal=ordinal,end=1000*ordinal+len(rows)-1,errors=errors,
        draws=c['draw']+c['indexed'],indexed=c['indexed'],copies=c['copy'],
        resolves=c['resolve'],maps=c['map'],matched=int(rows[-1][1]!=0))


class Trace(unittest.TestCase):
    def check(self,rows,errors=0):
        return w.analyze(encode(rows),[route(rows,errors=errors)])

    def test_roles_are_not_inferred_from_matching_output(self):
        r=self.check(known())
        self.assertEqual((1,1,1),(r['frames'],r['routes'],r['submitted_scene_draws']))
        self.assertEqual(0,r['different_target_draws'])
        self.assertEqual(1,r['unclassified_scene_draws'])
        self.assertFalse(r['suppression_allowed'])
        self.assertFalse(r['verified_gpu_execution'])
        self.assertEqual(1,self.check(known(True))['different_target_draws'])
        self.assertEqual(0,self.check(known(wrong=True),32)['routes'])
        self.assertEqual(1,self.check(known(out=False))['routes'])
        self.assertEqual(0,self.check(known(out=False))['to_display'])

    def test_reorder_or_alias_breaks_dependency(self):
        for index,row in [(2,('resolve',1,1,0,0,28)),(3,('draw',4,0,5,9,0,4,1)),
                          (4,('copy',5,6)),(5,('map',6,2)),(6,('unmap',9)),
                          (8,('unmap',6,1)),(10,('draw',1,0,0,5,4,4,1)),
                          (11,('resolve',8,7,0,0,28)),(12,('present',9))]:
            case=known()
            case[index]=row
            with self.subTest(row=row):
                self.assertEqual(0,self.check(case)['routes'])

    def test_recording_gaps_and_wrong_totals_are_rejected(self):
        rows=known()
        data=encode(rows)
        for stream in [b'',data[:-1],data[:-w.EVENT.size],encode(rows,2),data+data,
                       encode(rows[:3])+encode(rows[3:]),encode(known(True))]:
            with self.assertRaises(ValueError):
                w.analyze(stream,[route(rows)])
        with self.assertRaises(ValueError):
            w.analyze(data,[])
        with self.assertRaises(ValueError):
            w.analyze(encode(rows)+encode(rows,2,2000),[route(rows),route(rows,3)])

    def test_no_silent_erasure_of_offscreen_or_unknown_work(self):
        rows=known()
        rows[1:1]=[('clear',8),('region',8,1),('indirect',9),('query_start',0),
                   ('query_end',0),('query_read',0),('dispatch',0)]
        r=self.check(rows)
        self.assertEqual(1,r['counts']['region'])
        self.assertEqual(1,r['counts']['query_read'])
        self.assertGreater(r['unsupported'],0)
        self.assertFalse(r['suppression_allowed'])
        self.assertFalse(r['verified_gpu_execution'])

    def test_only_the_known_fixture_can_read_the_final_display_after_present(self):
        tail=[('copy',7,10),('map',10,1),('unmap',10),('destroy',10)]
        closed=encode(known())
        self.assertEqual({'destroy':1},w.review_tail(closed,encode([('destroy',9)],2,2000),1,False))
        self.assertEqual(1,w.review_tail(closed,encode(tail,2,2000),1,True)['copy'])
        for rows,fixture in [(tail,False),(tail[:-2],True),([('copy',8,10)]+tail[1:],True),
                            (tail+[('draw',1)],True),(tail+[('clear',7)],False)]:
            with self.assertRaises(ValueError):
                w.review_tail(closed,encode(rows,2,2000),1,fixture)
        for blob in [encode(tail,3,2000),encode(tail,2,50),encode(tail,2,2000)[:-1]]:
            with self.assertRaises(ValueError):
                w.review_tail(closed,blob,1,True)

    def test_all_auxiliary_input_slots_are_recorded_and_follow_the_same_clock(self):
        rows=known()
        rows.insert(1,('ps',122,0,0,0,0,0,9))
        r=self.check(rows)
        self.assertEqual(1,r['routes'])
        self.assertEqual([127],r['additional_ps_slots'])
        self.assertEqual(3,r['draws_with_additional_ps'])
        self.assertEqual(0,r['extra_written_dependencies'])
        rows.insert(2,('clear',9))
        self.assertEqual(3,self.check(rows)['extra_written_dependencies'])
        for bad in (('ps',128,0),('ps',1,9),('ps',3,9)):
            with self.assertRaises(ValueError):
                self.check([bad]+known())
        late=route(rows)
        late.end+=100
        with self.assertRaises(ValueError):
            w.analyze(encode(rows),[late])

    def test_bounds_and_post_exit_integrity(self):
        rows=known()
        data=encode(rows)
        z=w.compress(data)
        self.assertEqual(data,w.unpack(z,len(data)))
        for bad,n in [(z[:-1],len(data)),(z+z,len(data)),(z,len(data)-1),
                      (z,len(data)+1),(z,2**32),(b'',0)]:
            with self.assertRaises(ValueError):
                w.unpack(bad,n)


if __name__=='__main__':
    unittest.main()

"""Match multiple clocks without treating an adjacent draw as an owner's."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import operation_trace as op
import work_join as link
from test_exclusive_trace import encode,known


def marked(rows):
    out=[]
    for row in rows:
        if row[0] in ('draw','indexed'):
            out.append(('range',11,3 if row[0]=='indexed' else 0,0))
        out.append(row)
    return out


def example():
    rows=known()
    rows[2:2]=[('indexed',1,2,0,0,0,3,1),('indexed',1,2,0,0,0,3,1)]
    data=encode(marked(rows))
    events=next(op.frames(data))
    ticks=lambda name:[e.tick for e in events if op.OPS[e.op]==name]
    route=SimpleNamespace(first=ticks('indexed')[0],resolve=ticks('resolve')[0],
                         read=ticks('map')[0],write=ticks('map')[1],
                         unpack=ticks('draw')[-1],end=events[-1].tick,ordinal=1,matched=1,
                         draws=5,indexed=3,resolves=2,maps=2,copies=2,errors=0)
    a,b,c=ticks('indexed')
    record=link.Scene(1,a-1,b+1,a+1,(a+1,))
    return route,record,data


class Binding(unittest.TestCase):
    def test_bounded_range_never_claims_ownership(self):
        r,s,data=example()
        q=link.join([r],data,{0:s})
        self.assertEqual(q['draws'],{'before_wrappers':1,'within_scene':1,'after_scene':1,'conversion':2})
        self.assertEqual(q['unattributed'],3)
        self.assertFalse(q['suppression_allowed'])
        self.assertEqual(q['ranges'],5)
        self.assertEqual(q['with_wrappers'],1)
        self.assertGreater(q['dependencies']['copy -> cpu_read'],0)

    def test_duplicate_wrong_offset_and_invalid_timing_are_rejected(self):
        r,s,data=example()
        for label in ('first','read','write','resolve','unpack'):
            bad=SimpleNamespace(**vars(r))
            setattr(bad,label,getattr(bad,label)+1)
            with self.subTest(label=label),self.assertRaises(ValueError):
                link.join([bad],data,{0:s})
        for ss in ({1:s},{0:s._replace(finish=r.resolve+1)},{0:s._replace(ticks=(s.start-1,))}):
            with self.assertRaises(ValueError):
                link.join([r],data,ss)
        for i in (1,3,5):
            with self.assertRaises(ValueError):
                op.analyze(data[:i*48]+data[(i+1)*48:],[r],ranges=True)

    def test_no_model_witness_still_counts_work(self):
        r,s,data=example()
        q=link.join([r],data,{})
        self.assertEqual(q['unattributed'],3)
        self.assertEqual(q['draws']['no_scene'],3)
        self.assertEqual(link.join([r],data,{0:s._replace(ticks=(),primary=0)})['draws']['no_wrapper'],3)


if __name__=='__main__':
    unittest.main()

"""The optional OP source-control recipe requires no game assets to check."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import stage_source_recovered as ref
from source_records import ROW,ENTER,PIECE,RETURN,END


class Recovered(unittest.TestCase):
    def test_reject_foreign_source_before_using_it(self):
        with self.assertRaises(ValueError):
            ref.extract(b'sample from another version')

    def test_mixed_batch_reversal_and_omission(self):
        def ranges(i):
            return [(r[2],r[5],r[6]) for r in ref.events(i) if r[1]==PIECE]
        self.assertEqual([(1,0,6),(2,6,6)],ranges(0)[:2])
        self.assertEqual([(2,0,6),(1,6,6)],ranges(10)[:2])
        self.assertEqual([2,5,6,7],[x[0] for x in ranges(1)])
        self.assertEqual([1,5,6,7],[x[0] for x in ranges(8)])
        self.assertEqual(450,sum(r[1]==RETURN for i in range(90) for r in ref.events(i)))

    def test_all_expanded_fans_have_the_original_area_and_order(self):
        for i in range(90):
            expected=ref.order.recipe(i)
            for j,(actual,original) in enumerate(zip(ref.fans(i),expected,strict=True)):
                for k in range(0,len(original),6):
                    corners=original[k:k+6]
                    indices=(0,1,2,3,4,5) if i%10==7 and j==1 else (2,0,1,3,4,5)
                    self.assertEqual(actual[k:k+6],[corners[c] for c in indices])

    def test_index_witness_rejects_the_other_producers_fan(self):
        # Same positions and counts can be indexed differently.
        import struct
        values=[bytearray(),bytearray()]
        commands=[]
        for scene in range(1,91):
            commands.append((scene,6,0,3))
            for data,layout in zip(values,(ref.indices,ref.order.original_indices)):
                data.extend(ref.order.BOUND.pack(scene,6,32,0,42,0,0,3))
                data.extend(struct.pack('<6I',*(i+3 for i in layout(scene,0))))
                data.extend(bytes(6*32))
        ref.order.batches(values[0],commands,indices=ref.indices)
        ref.order.batches(values[1],commands)
        with self.assertRaises(ValueError):
            ref.order.batches(values[0],commands)
        with self.assertRaises(ValueError):
            ref.order.batches(values[1],commands,indices=ref.indices)
        self.assertEqual(ref.indices(8,1),(0,1,2,2,1,3))
        self.assertEqual(ref.indices(8,0),(0,1,2,0,2,3))

    def test_verify_each_return_and_owner_even_with_right_totals(self):
        raw=bytearray().join(ROW.pack(*r) for i in range(90) for r in ref.events(i))
        self.assertEqual(495,ref.inspect(raw)['lists'])
        for kind in (ENTER,PIECE,RETURN,END):
            offset=next(i for i,r in enumerate(ROW.iter_unpack(raw)) if r[1]==kind)*ROW.size+8
            raw[offset]^=1
            with self.assertRaises(ValueError):
                ref.inspect(raw)
            raw[offset]^=1
        for bad in (raw[:-1],raw+raw[-ROW.size:]):
            with self.assertRaises(ValueError):
                ref.inspect(bad)

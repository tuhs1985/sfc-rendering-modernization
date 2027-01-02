from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
import review_gate_order as audit


def group():
    return [[f,k,12 if k%2==0 else 6,0,int(k%2==1 or k<2),*([0]*8),
             *([6] if k%2 else [12] if k<2 else [6,6])]
            for f in (1,2) for k in range(6)]


class GateOrder(unittest.TestCase):
    def test_order_and_partition_are_separate(self):
        self.assertEqual(audit.compare(group(),[(12,6)]*2),
                         dict(checked=72,different_partitions=4,scenes=2))

    def test_truncation_alias_and_missing_field(self):
        rows=group()
        for bad in (rows[1:],rows[:-1],rows[::-1],rows+rows[:1],rows[:6]*2):
            with self.assertRaises(ValueError):
                audit.compare(bad,[(12,6)]*2)
        for field,value in [(0,2),(1,3),(2,6),(3,1),(4,1),(5,1),(12,1),(13,0),(13,7)]:
            rows=group()
            rows[2][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                audit.compare(rows,[(12,6)]*2)

    def test_partition_control_only_adds_points(self):
        import struct
        from review_gate_partition import pad
        points=bytes(range(96))
        raw=struct.pack('<I',2)+b''.join(struct.pack('<5I',5,k,k,(k-1)*3,3)+points
                                          for k in (1,2))
        for delta in (0,3):
            data,counts,sizes=pad(raw,delta)
            self.assertEqual(counts,{5:24570+2*delta})
            self.assertEqual(sizes,[(32760+2*delta,8190)])
            i=4
            unpacked={1:b'',2:b''}
            while i<len(data):
                _,owner,_,_,n=struct.unpack_from('<5I',data,i)
                unpacked[owner]+=data[i+20:i+20+32*n]
                i+=20+32*n
            for owner,stream in unpacked.items():
                self.assertEqual(stream[:96],points)
                self.assertEqual(stream[96:],points[:32]*(len(stream)//32-3))
        with self.assertRaises(ValueError):
            pad(raw,1)
        with self.assertRaises(ValueError):
            pad(raw[:-1],0)

    def test_owner_control_preserves_others(self):
        import struct
        chunk=struct.pack('<4fII2f',4,5,.33,.5,1,1,.25,.5)*3
        raw=struct.pack('<I',2)+b''.join(struct.pack('<5I',11,k,1,(k-1)*3,3)+chunk
                                           for k in (1,2))
        self.assertEqual(audit.vary(raw,'repeat'),raw)
        self.assertEqual(audit.vary(raw,'fca')[:140],raw[:140])
        self.assertNotEqual(audit.vary(raw,'fca')[140:],raw[140:])
        self.assertEqual(audit.vary(raw,'kff')[120:],raw[120:])
        with self.assertRaises(ValueError):
            audit.vary(raw,'unsupported')

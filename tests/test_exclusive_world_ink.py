"""Synthetic font containers only. No game files or native writer are needed."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import world_ink as ink


def bft(x=-2,y=1,advance=4,w=2,h=2):
    header=struct.pack('<3I',12,9,33)
    empty=struct.pack('<5i',-999,1234,3,0,0)
    return header+empty*32+struct.pack('<5i',x,y,advance,w,h)+bytes([0,1,128,255])


class BitmapFont(unittest.TestCase):
    def test_bearing_and_original_coverage(self):
        face=ink.glyphs(bft())
        self.assertEqual(len(face),33)
        self.assertEqual(face[0],(-999,1234,3,0,0,b''))
        self.assertEqual(face[32],(-2,1,4,2,2,bytes([0,1,128,255])))

    def test_reject_mismatched_and_impossible_metrics(self):
        data=bft()
        for body in (b'',data[:12],data[:-1],data+b'0',data[:8]+struct.pack('<I',4000)+data[12:],
                     bft(w=-2),bft(h=257),bft(advance=-1),bft(x=300),bft(y=-257),
                     struct.pack('<I',8)+data[4:],bft(w=9)):
            with self.subTest(length=len(body)), self.assertRaises(ValueError):
                ink.glyphs(body)

    def test_format_does_not_change_placement_or_mask(self):
        glyph=(-1,2,4,2,2,bytes([0,1,128,255]))
        fonts={f'Federation{i}':[glyph]*256 for i in (14,16,24)}
        for face in fonts.values():
            face[32]=(0,0,3,0,0,b'')
        alpha,beta=(ink.layout(fonts,six) for six in (False,True))
        self.assertEqual(len(alpha),35)
        self.assertEqual([a[:4]+a[5:] for a in alpha],[b[:4]+b[5:] for b in beta])
        self.assertEqual({a[4] for a in alpha},{0,1023,32767})
        self.assertEqual({b[4] for b in beta},{0,2047,65535})
        self.assertTrue(any(a[0]<a[5][0] for a in alpha))

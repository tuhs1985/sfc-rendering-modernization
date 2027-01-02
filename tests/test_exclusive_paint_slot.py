"""Ordering, closure, pixel and write-isolation controls for the offline paint test."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import world_paint_slot as slot
import world_paint_window as w


def fixture():
    rows=[]
    def row(label,*args):
        rows.append([10,w.C.NAMES.index(label),*args]+[0]*(8-len(args)))
    def gate(site,value=0):
        row('gate',site,value,1,len(rows)*10)
    row('open',1)
    gate(49)
    gate(44)
    gate(1,1)
    row('device',2,1)
    row('result',2,1)
    for n in (47,45,50,57,55):
        gate(n)
    row('surface',14,2,1,7,0,1,3840,1)
    row('surface',14,2,1,7,1,2,3840,1)
    row('glyph',28,2,1,7)
    row('surface',15,2,1,7,2,1,3840,1)
    row('surface',15,2,1,7,1,0,0,1)
    gate(56)
    row('closed',1,1,0,0,0,0,0,1)
    gate(48)
    row('cursor',21,2,1,7,0,0)
    row('writer',19,2,1,11,0,0)
    row('writer',19,2,1,12,0,1,1)
    row('cursor',21,2,1,12,0,1)
    gate(53)
    gate(24)
    gate(23,1)
    row('cursor',22,1,1,12,0,0)
    row('cursor',22,1,1,12,0,1)
    gate(58)
    gate(46)
    return np.array(rows,dtype='<u4')


class Windows(unittest.TestCase):
    def test_valid_nested_access(self):
        t=w.check(fixture(),10,1,10000000)
        self.assertEqual((t['matched_pens'],t['max_nesting'],t['cursor_copies']),(1,2,1))
        self.assertEqual(t['us']['guarded_paint']['median'],6)

    def test_bad_order_results_and_target(self):
        for index,col,value in [(5,4,8),(7,3,2),(10,2,56),(11,9,0),(11,8,1920),
                                (12,5,8),(13,3,1),(14,7,0),(17,9,2),(20,3,1),(21,8,0),
                                (23,3,1),(25,3,0),(27,3,2)]:
            a=fixture()
            with self.subTest(index=index):
                self.assertNotEqual(a[index,col],value)
                a[index,col]=value
                with self.assertRaises(ValueError):
                    w.check(a,10,1,10000000)

    def test_late_device_and_early_paint(self):
        for row,other in [(4,8),(13,16),(20,15),(21,24),(11,12)]:
            a=fixture()
            a[[row,other]]=a[[other,row]]
            with self.assertRaises(ValueError):
                w.check(a,10,1,10000000)

    def test_low_counter_wrap(self):
        a,b=[np.array([k],dtype='<u4') for k in (0xfffffff0,24)]
        self.assertEqual(w.timing(a,b,10000000)['max'],4.)
        with self.assertRaises(ValueError):
            w.timing(b,a,10000000)


class Pens(unittest.TestCase):
    def test_full_colour_needs_writer_coverage_even_if_word_is_unchanged(self):
        base=np.full((2,5,3),[6,2,5],np.uint8)
        packed=slot.layers.packed(base,True)
        support=np.zeros(packed.shape,bool)
        support[0,1]=True
        packed[1,4]=0xffff  # retained panel outside tactical view
        out,info=slot.preserve(base,packed,support,(0,0,4,2))
        self.assertEqual(info['hidden_rgb_writes'],1)
        self.assertEqual(info['recovered_rgb'],7)
        self.assertTrue(np.array_equal(out[1,4],[255,255,255]))
        self.assertTrue(np.array_equal(out[0,1],[0,0,0]))
        self.assertTrue(np.array_equal(out[0,0],base[0,0]))
        packed[1,0]=1
        with self.assertRaises(ValueError):
            slot.preserve(base,packed,support,(0,0,4,2))

    def test_per_pixel_and_clipped_cursor_oracles(self):
        words=np.full((slot.H,slot.W),111,np.uint16)
        expected=np.zeros_like(words)
        expected[30:1050,200:]=111
        before=expected.copy()
        expected[-1,-1]=0x1234
        cursor=np.full((32,32),0x1234,np.uint16)
        args=(words,(200,30,1720,1020),[],False,cursor,(slot.W-1,slot.H-1))
        self.assertEqual(slot.compare([expected,before],*args)['cursor_opaque'],1)
        for op in (0,1):
            planes=[expected.copy(),before.copy()]
            planes[op][5,12]=10
            with self.assertRaises(ValueError):
                slot.compare(planes,*args)

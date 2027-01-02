"""Verify layer math with local generated words. No actors or capture files."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import world_layers as layers


class Foreground(unittest.TestCase):
    def test_colours_round_trip_both_depths(self):
        for six in (False,True):
            values=np.arange(65536 if six else 32768,dtype=np.uint16).reshape(-1,128)
            np.testing.assert_array_equal(layers.packed(layers.decoded(values,six),six),values)

    def test_respects_clip_and_preserves_ue_colour_outside_ink(self):
        rgb=np.full((8,10,3),123,dtype=np.uint8)
        mask=bytes([0,255,0,255,255,128])
        pen=dict(kind='letter',image=1,generation=5,role=2,mode=28,x=-1,y=2,
                 colour=0xffff,clip=(0,2,1,6),w=3,h=2,key=42)
        result,data=layers.labels(rgb,[pen],{(3,2,42):mask})
        self.assertEqual((data['covered_pixels'],data['modified_pixels']),(2,2))
        rgb[2:4,0]=255
        np.testing.assert_array_equal(result,rgb)

    def test_no_fabricated_letter_or_cross_target_carry(self):
        a=np.zeros((12,12,3),dtype=np.uint8)
        p=dict(kind='letter',image=1,generation=1,role=2,mode=28,x=0,y=1,
               colour=0xffff,clip=(0,0,10,10),w=1,h=1,key=41)
        for other in (dict(p,mode=27),dict(p,image=2)):
            out,_=layers.labels(a,[p,other],{(1,1,41):bytes([255])})
            np.testing.assert_array_equal(out,a)
        out,d=layers.labels(a,[p,dict(p,role=1)],{})
        self.assertEqual((d['missing_mask'],d['front_omitted']),(1,1))
        np.testing.assert_array_equal(out,a)

    def test_grid_is_relative_to_the_active_view_only(self):
        source=np.zeros((2160,3840,4),dtype=np.uint8)
        points=[(0,-80,14,.5,0xff123456),(1,42,14,.5,0xff123456)]
        result,c=layers.grid(source.tobytes(),(20,10,10,10),[dict(kind='grid',points=points)])
        self.assertEqual(c,dict(lines=1,samples=40))
        source[7:9,:20,:3]=[0x56,0x34,0x12]
        self.assertEqual(result,source.tobytes())

    def test_front_behind_and_empty_depth(self):
        p=[[1,0,0,0],[0,1,0,0],[0,0,-.5,0],[0,0,1,0]]
        v=dict(viewport=[20,10,4,4],projection=p)
        depth=np.zeros((2160,3840),'<f4')
        depth[:3,:3]=4.
        shapes=[dict(kind='shield',points=[(0,20,10,z),(1,24,10,z),(2,20,14,z)]) for z in (.2,.9)]
        row=layers.effect_coverage(v,depth.tobytes(),shapes)['shield']
        self.assertEqual((row['nearer_or_equal'],row['behind'],row['no_hull']),(9,9,54))

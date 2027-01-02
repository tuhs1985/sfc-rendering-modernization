"""Offline tests for scene-local placement and projected effects."""
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import world_encounter as encounter
import world_effects as fx


class Occurrence(unittest.TestCase):
    def setUp(self):
        m=np.eye(4).tolist()
        self.words=tuple(sum(m,[]))
        self.view=dict(view=m,projection=m,viewport=[3,4,20,30],mission=1,frame=5,scene=12,
                       draws=[dict(owner=2,ordinal=3)])
        self.camera=self.words*2+(3,4,20,30,10,15)
        self.pose=struct.pack('<16fI',*self.words,256)

    def test_lost_label_stays_distinct(self):
        t=SimpleNamespace(kind=1,owner=2,revision=2,outcome=1,flags=0,pose=self.pose)
        native=(1,2,2,0,0,44)
        problem=(1,0,0,0,0,0)
        self.assertEqual(encounter.match(t,native,[],None),'native_link')
        self.assertEqual(encounter.match(t,problem,[3,24],'xmn.mod'),'xmn.mod')
        for args in [(problem,[],None),(problem,[6],None),(problem,[6],'missile.mod'),
                     (problem,[2],'xwp.mod'),(native,[],'xmn.mod'),((1,1,2,0,0,44),[],None)]:
            with self.assertRaises(ValueError):
                encounter.match(t,*args)
        t.flags=1
        with self.assertRaises(ValueError):
            encounter.match(t,problem,[9],'xwp.mod')

    def row(self,o):
        return ('xmn.mod',(12,5,o,2,198,63,100,self.pose,b'xmn.mod'))

    def test_different_slots_same_geometry(self):
        self.assertFalse(encounter.add(self.view,[self.row(2),self.row(4)],self.camera))
        self.assertEqual([(x['ordinal'],x['owner']) for x in self.view['draws']],[(2,7),(3,2),(4,8)])

    def test_reject_camera_conflict_and_duplicate(self):
        for args in [([self.row(2)],self.camera[:-1]),([self.row(3)],self.camera),
                     ([self.row(4),self.row(4)],self.camera),([self.row(i) for i in (2,4,5)],self.camera)]:
            with self.assertRaises(ValueError):
                encounter.add(self.view,*args)
            self.assertEqual(len(self.view['draws']),1)


class Markers(unittest.TestCase):
    def test_rgba_and_invalid_material(self):
        raw=struct.pack('<I4B5I',4,27,218,118,255,0,0,0,0,0)
        read=encounter.material_colours
        self.assertEqual(read(raw*3),[(27,218,118,255)]*3)
        for bad in (raw*2,b'\x03'+raw[1:]+raw*2,raw[:7]+b'\x00'+raw[8:]+raw*2,
                    raw*2+raw[:-1]+b'\x01'):
            with self.assertRaises(ValueError):
                read(bad)

    def test_narrow_tip_needs_actual_pixel_centres(self):
        footprint=encounter.session.render.tiny_footprint
        points=np.array([[4.,.1],[3.,9.],[5.,9.]])
        corners=[(i,) for i in range(3)]
        hit=np.zeros((10,8),bool)
        hit[5:9,3:5]=True
        self.assertEqual(footprint(points,corners,[0,1,2],hit),8)
        hit[4,3]=True
        hit[5,3]=False
        with self.assertRaises(ValueError):
            footprint(points,corners,[0,1,2],hit)
        hit[4,3]=False
        with self.assertRaises(ValueError):
            footprint(points,corners,[0,1,2],hit)

    def test_only_confirmed_occlusion_counts(self):
        test=encounter.session.render.check_occlusion
        view=dict(viewport=[0,0,2,1],projection=[[0]*4,[0]*4,[0,-1,0,15.897722721099854/30500.]])
        alone=np.array([[0,4,4,4],[0,0,0,0]],'<f4')
        ids=np.array([[0,3,4,3],[0,0,0,0]],'<f4')
        full=alone.copy()
        full[0,2]=2
        mask,c=test(view,alone,full,ids,3)
        self.assertEqual((mask.sum(),c['nearer'],c['visible']),(3,1,2))
        for i,v in [(2,0),(2,4),(2,5),(1,3)]:
            bad=full.copy()
            bad[0,i]=v
            with self.assertRaises(ValueError):
                test(view,alone,bad,ids,3)


class Projected(unittest.TestCase):
    def setUp(self):
        self.view=dict(viewport=(1,1,4,3),projection=[[0]*4,[0]*4,[0,-1,0,15.897722721099854/30500.]])
        self.image=np.zeros((5,6,3),np.uint8)
        self.depth=np.zeros((10,12),'<f4')
        self.tex={'shield':np.full((256,256,3),40,np.uint8)}
        corners=[(0,1,1),(1,5,1),(2,5,4),(3,1,4)]
        rows=[(i,x,y,.5,0xffffffff,1,.4,.3) for i,x,y in corners]
        self.quad=dict(kind='shield',order=2,request=7,points=[rows[i] for i in (0,1,2,0,2,3)],
                       binding=(160,160),stage=(1,169,0))

    def draw(self,*ops):
        return fx.draw(self.image,self.view,self.depth.tobytes(),ops,self.tex)

    def test_sampling_ties_and_reverse_winding(self):
        for pts in [self.quad['points'],self.quad['points'][::-1]]:
            out,stats=self.draw({**self.quad,'points':pts})
            self.assertEqual(stats['shield']['over_sky'],48)
            self.assertTrue((out[1:4,1:5]==40).all())
            self.assertEqual(np.count_nonzero(out),36)

    def test_occluded_samples_are_not_brightened(self):
        self.depth[:,:4]=4.
        self.depth[:,4:6]=1.25
        out,stats=self.draw(self.quad)
        self.assertEqual(stats['shield']['behind'],24)
        self.assertEqual(stats['shield']['over_hull'],12)
        self.assertFalse(out[:,:3].any())
        self.assertTrue((out[1:4,3:5]==40).all())
        self.depth[:]=4
        self.assertFalse(self.draw(self.quad)[0].any())

    def test_half_coverage_no_fake_writes(self):
        self.depth[:,::2]=4.
        self.image[:]=246
        out,_=self.draw(self.quad)
        self.assertTrue((out[1:4,1:5]==250).all())
        self.assertTrue((self.image==246).all())
        self.assertTrue((self.draw()[0]==self.image).all())

    def test_bad_membership_fails_closed(self):
        for key,value in [('binding',(160,0)),('points',self.quad['points'][:-1]),('stage',(0,0,0))]:
            with self.assertRaises(ValueError):
                self.draw({**self.quad,key:value})
        with self.assertRaises(ValueError):
            self.draw(self.quad,self.quad)
        with self.assertRaises(ValueError):
            self.draw(dict(kind='letter',order=1),self.quad)

    def test_native_v_and_bilinear_mix(self):
        im=self.tex['shield']
        im[:128]=20
        a=np.array([0.,.5,1.])
        self.assertEqual(fx.texels(im,a,a)[:,0].tolist(),[40.,30.,20.])


if __name__=='__main__':
    unittest.main()

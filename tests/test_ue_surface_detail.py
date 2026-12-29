"""Offline image quality controls must leave numeric and unqualified data alone."""
import sys
from pathlib import Path
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import assess_surface_detail as detail


class DetailTests(unittest.TestCase):
    def test_flat_step_and_isolation(self):
        owners=np.ones((16,16),np.uint8)
        colour=np.zeros((16,16,3),np.uint8)
        colour[:,:8]=12
        colour[:,8:]=244
        self.assertTrue(np.array_equal(detail.sharpen(colour,owners,1),colour))
        colour[5:9,8:]=85
        # A pure colour on the other ship may not sharpen this ship's edge.
        owners[:,8:]=2
        self.assertTrue(np.array_equal(detail.sharpen(colour,owners,1)[:,7:9],colour[:,7:9]))
        self.assertTrue(np.array_equal(detail.sharpen(colour,owners,0),colour))
        owners[:,:8]=0
        self.assertTrue(np.array_equal(detail.sharpen(colour,owners,1)[:,:9],colour[:,:9]))
        with self.assertRaises(ValueError):detail.sharpen(colour,owners,1.1)

    def test_guard(self):
        owners=np.ones((18,18),np.uint8)
        depth=np.full((18,18),500.,np.float32)
        cover=np.full((12,12),8,np.uint8)
        self.assertEqual(detail.eligible(cover,owners,depth,150)[5,5],1)
        for plane,value in [(cover,7),(owners,2),(depth,507.)]:
            coord=(5,5) if plane is cover else (8,8)
            old=plane[coord]
            plane[coord]=value
            self.assertEqual(detail.eligible(cover,owners,depth,150)[5,5],0)
            plane[coord]=old

    def test_variance(self):
        rough=np.full((8,8),.3,dtype='f4')
        flat=np.broadcast_to([0.,0.,1.],(8,8,3)).copy()
        self.assertTrue(np.allclose(detail.variance_mip(rough,None),.3))
        self.assertTrue(np.allclose(detail.variance_mip(rough,flat),.3))
        flat[::2,:,0]=.6
        flat[::2,:,2]=.8
        adjusted=detail.variance_mip(rough,flat)
        self.assertTrue((adjusted>.3).all())
        self.assertTrue((adjusted<=1.).all())
        self.assertTrue(np.all(rough==.3))
        mask=np.zeros_like(rough)
        mask[1::2]=1.
        self.assertTrue(np.allclose(detail.variance_mip(rough,flat,mask),.3))

if __name__=='__main__':
    unittest.main()

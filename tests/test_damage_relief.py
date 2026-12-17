"""Verify inspector conventions and the exact data reaching the UE material."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
import damage_selection as selection
import damage_relief as relief


class ReliefTest(unittest.TestCase):
    def test_inspector_frame(self):
        # Source axes -Z, X and Y become UE X, Y and Z.
        xyz=np.array([[[0,0,0],[0,0,-1],[1,0,0]]],float)
        normals=np.tile([0,1,0],(1,3,1))
        frame=relief.orientations(xyz,normals)
        for mirror in (False,True):
            for angle in np.arange(13)*2*np.pi/13:
                u=np.array([np.cos(angle),np.sin(angle)])
                v=np.array([-u[1],u[0]])*(-1 if mirror else 1)
                uv=np.vstack(([0,0],np.column_stack((u,v))))
                code=frame(0,np.eye(3),uv,np.array([[.2,.3,.5]]))[0]
                self.assertEqual(code>=512,mirror)
                theta=(code%512)*2*np.pi/512
                np.testing.assert_allclose([np.cos(theta),np.sin(theta)],u,atol=.0062)

    def test_released_sheet_channels(self):
        folder=ROOT/'art/damage/Progressive-01'
        pack=selection.cards.Pack(folder/'pack.json',(0,.05))
        with tempfile.TemporaryDirectory() as tmp:
            digest=pack.planes(Path(tmp))
            planes=np.fromfile(Path(tmp)/(digest+'.planes'),np.uint8).reshape(3,3,1024,1024,4)
        self.assertEqual(len(pack.relief),12)
        for i,key in enumerate(sorted(pack.stamps)):
            y,x=divmod(i,4)
            for tier,(normal,height) in enumerate(pack.relief[key]):
                cell=planes[tier,:,256*y:256*y+256,256*x:256*x+256]
                np.testing.assert_array_equal(cell[2,:,:,1::-1],normal[:,:,:2])
                np.testing.assert_array_equal(cell[2,:,:,3].astype(int)*256+cell[1,:,:,3],height)
                self.assertTrue(np.any(height<32768))
                self.assertTrue(np.any(normal[:,:,0]!=128))
                np.testing.assert_array_equal(cell[0,:,:,3],np.rint(pack.stamps[key].tiers[tier][:,:,3]*255))

    def test_reject_wrong_height_precision(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            spec={'normal':'DirectX tangent space','height':'linear 16-bit, 32768 neutral',
                  'roughness':'linear','levels':[dict(tier=t,normal='n.png',height='h.png') for t in relief.TIERS]}
            (root/'pack.json').write_text('{"stamps":[]}')
            self.assertEqual(relief.read(root/'pack.json'),{})
            (root/'relief.json').write_text(json.dumps(spec))
            Image.new('RGB',(1024,1024)).save(root/'n.png')
            Image.new('L',(1024,1024)).save(root/'h.png')
            with self.assertRaises(ValueError):
                relief.read(root/'pack.json')

"""Offline colour and numeric-plane checks for the ship SMAA review."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
from check_internal_smaa import unpack, W, H, MODES
from sample_internal_reference import block, merge
from score_internal_smaa import load_frame, neighbours, timing, KEYS, accumulate, reduce
from check_smaa_orbit import rotate


class InteriorOptions(unittest.TestCase):
    def test_independent_modes_and_snapshot(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/rendering/ue'))
        import appearance_profile as ap
        src = ap.defaults()
        key = 'quality_interior_aa'
        src['values'].pop(key, None)
        self.assertEqual(ap.validate(src)['values'][key], 'Off')
        self.assertNotIn(key,src['values'])
        self.assertEqual(ap.interior_aa(None),0)
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            for n,mode in enumerate(('Off','Adaptive','Bends only')):
                for scale in ('100%','125%','150%','200%'):
                    for tri in ('Off','Triangle coverage'):
                        src['values'].update(quality_interior_aa=mode,quality_aa=tri,
                                             quality_scale=scale,quality_sampling='Anisotropic 16x')
                        path=folder/'profile.json'
                        ap.save_atomic(path,src)
                        before=path.read_bytes()
                        snap=ap.load(ap.snapshot_from_environment({'SFC_UE_APPEARANCE_PROFILE':str(path)},folder))
                        self.assertEqual(snap,src)
                        self.assertEqual(ap.interior_aa(snap),n)
                        self.assertEqual(ap.triangle_coverage(snap),tri!='Off')
                        self.assertEqual(path.read_bytes(),before)
        src['values'][key]='Triangle coverage'
        with self.assertRaises(ValueError):
            ap.validate(src)

    def test_embedded_shaders_reject_unverified_inputs(self):
        from build_interior_aa import bake
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            bad = folder/'Shaders/SweetFX/SMAA.fxh'
            bad.parent.mkdir(parents=True)
            bad.write_text('unverified')
            with self.assertRaisesRegex(ValueError,'Unqualified'):
                bake(folder,folder/'ShipInteriorData.h')
            self.assertFalse((folder/'ShipInteriorData.h').exists())


class InteriorEvidence(unittest.TestCase):
    def test_sparse_visibility_and_rgb(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'output.bin'
            row = np.array([[0x88000005,0xff215321], [0x04000007,0x802171bb]],'<u4')
            row.tofile(path)
            packed, rgb = unpack(path)
            np.testing.assert_array_equal(packed,row[:,0])
            np.testing.assert_array_equal(rgb,[[33,83,33],[33,113,187]])
            for bad in (row[::-1],row[:0],[[0x88000001,0]],[[0x08000000+W*H,0xff000000]],
                        [[0x18000002,0xff000000]], [[0x81000001,0x20000000]]):
                np.asarray(bad,dtype='<u4').tofile(path)
                with self.assertRaises(ValueError):
                    unpack(path)

    def test_full_blocks_only_no_tint_from_another_owner(self):
        raw = np.array([[p|1<<24,0xff112233,0x3f800000] for p in (2,3,2+2*W,3+2*W)],'<u4')
        idx, ids, rgb, _, _ = block(raw)
        np.testing.assert_array_equal(idx,[1])
        np.testing.assert_array_equal(ids,[1])
        np.testing.assert_array_equal(rgb,[[68,136,204]])
        self.assertEqual(len(block(raw[:-1])[0]),0)
        raw[1,0] ^= 3<<24
        self.assertEqual(len(block(raw)[0]),0)

    def test_reference_merge_is_intersection_with_matching_ids(self):
        def make(indices,ids):
            return (np.array(indices),np.array(ids),np.full((2,3),1020,'u2'),
                    np.array([40,60]),np.array([50,65]))
        a,b = make([4,9],[1,2]),make([9,11],[2,1])
        result = merge(a,b)
        np.testing.assert_array_equal(result[0],[9])
        np.testing.assert_array_equal(result[2],[[2040]*3])
        np.testing.assert_array_equal(result[3],[40])
        np.testing.assert_array_equal(result[4],[65])
        self.assertEqual(len(merge(a,make([4,9],[2,1]))[0]),0)

    def test_no_row_wrap(self):
        offsets = neighbours(np.array([0,1,W-1,W,W*H-1],'u4'))
        np.testing.assert_array_equal(offsets,[[1,3],[-1,-1],[-1,-1],[-1,-1],[-1,-1]])

    def test_nonmatching_frames_and_timings_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            np.savez(folder/'internal-64.npz',packed=[3],**{key:[0] for key in MODES})
            with self.assertRaises(ValueError):
                load_frame(folder,64,'internal',{(64,'internal'):dict(digest='wrong')})
            (folder/'timings.jsonl').write_text(json.dumps(dict(mode='base',repeat=1,tick=64)))
            with self.assertRaises(ValueError):
                timing(folder)

    def test_weight_by_number_of_pixels(self):
        stats = {}
        accumulate(stats,'x',np.zeros((3,len(KEYS),3)))
        accumulate(stats,'x',np.full((1,len(KEYS),3),2))
        self.assertTrue(all(r == 1 for r in reduce(stats)['x']['rms'].values()))

    def test_orbit_preserves_model_and_camera_range(self):
        m = np.eye(4)
        m[:3,3] = [4,2,-6]
        asset = {'frames':[{'view': np.eye(4).tolist(), 'model': m.tolist()}]}
        rotate(asset,5)
        frame = asset['frames'][0]
        np.testing.assert_array_equal(frame['model'],m)
        np.testing.assert_allclose((frame['view'] @ m)[:,3],m[:,3])
        self.assertFalse(np.allclose(frame['view'],np.eye(4)))


if __name__ == '__main__':
    unittest.main()

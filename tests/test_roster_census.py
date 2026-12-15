import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import roster_census as rc


class CensusTests(unittest.TestCase):
    def test_roster(self):
        rows = ['Race\tClass Type\tGeometry', 'F\tSPECIAL\tassets/models/rock.mod',
                'F\tSPECIAL\tassets/models/fca.mod', 'F\tCARRIER\tASSETS/MODELS/FCA.MOD',
                'F\tFRIGATE\tassets/models/fca.mod', 'F\tPLANET\tassets/models/moon.mod']
        self.assertEqual(rc.catalog(rows, False), {'assets/models/fca.mod': ['ship','ship']})
        with self.assertRaises(ValueError):
            rc.catalog(rows+['F\tCARRIER\tassets/models/../../outside.mod'], False)

    def test_contacts(self):
        mesh = np.array([[[0.,0,0],[2,0,0],[0,2,0]],
                         [[.5,0,-1],[.5,1,1],[.5,1,-1]]])
        self.assertEqual(rc.crossings(mesh, [0,1]), 1)
        self.assertEqual(rc.crossings(mesh, [0,0]), 0)
        mesh[1,:,2] += 1.00001
        self.assertEqual(rc.crossings(mesh, [0,1]), 0)

    def test_occluded(self):
        outer,faces = rc.w.box((0,0,0),(1,1,1))
        inner,_ = rc.w.box((.2,.2,.2),(.8,.8,.8))
        xyz = np.concatenate([np.array(ps)[faces] for ps in (outer,inner)])
        ids = np.arange(24)
        mask = rc.expose(xyz,xyz.mean(1),ids,12)
        np.testing.assert_array_equal(mask, ids<12)


class ScopeTests(unittest.TestCase):
    def test_fighter_only_ignored_shared_pf_retained(self):
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            game = Path(root)
            specs = game/'Assets/Specs'
            specs.mkdir(parents=True)
            (specs/'shiplist.txt').write_text('Class Type\tGeometry\nPF\tassets/models/b.mod\n')
            (specs/'ftrlist.txt').write_text('Race\tGeometry\nF\tassets/models/a.mod\nF\tassets/models/b.mod\n')
            models,excluded = rc.inventory(game)
            self.assertEqual(dict(models),{'assets/models/b.mod':['pf']})
            self.assertEqual(excluded['assets/models/a.mod'],'fighter only')

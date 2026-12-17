"""Local captured FCA acceptance, skipped without the development census."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/ue_wrapper'))
import prepare_curved_layouts as offline


@unittest.skipUnless((offline.w.OUT/'fca-census.proxy.json').exists(), 'local FCA evidence')
class FCAContacts(unittest.TestCase):
    def test_all_painted_contacts(self):
        from unittest.mock import patch
        import fca_contacts
        from check_fca_coverage import visible_samples, coverage
        original = fca_contacts.extend
        baseline = []
        def capture(model, uv, regions, atlas, tile):
            result = original(model, uv, regions, atlas, tile)
            baseline.extend((uv.astype(np.float32), regions[:,0].copy()))
            return result
        with patch.object(fca_contacts, 'extend', capture):
            key, model, data = next(offline.generate())
        entry = json.loads(data)
        from fca_contacts import contacts, inspect_contacts
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            path = Path(folder).resolve()
            offline.activate(path, [(key,model,data)])
            digest = offline.cache.selection(path)[key]
            layout = offline.cache.read_entry(path,key,digest,model)
        q = offline.q
        atlas = q.textures()[0]
        report = inspect_contacts(model, entry, atlas)
        uv = np.asarray(layout.uv,dtype=np.float32).reshape(-1,3,2)
        region = np.asarray(layout.regions)[::3]
        _,_,_,ids,weights = contacts(model)
        self.assertEqual(len(ids),1738)
        endpoints = weights @ uv[ids]
        for i in range(0,len(ids),24):
            v = endpoints[i:i+24]
            coords = np.linspace(v[:,:,0],v[:,:,1],129,axis=2)
            raw = q.sample(atlas,coords,region[ids[i:i+24],None])
            fields = q.masked_channels(raw)
            self.assertLess(abs(fields[:,0]-fields[:,1]).max(), .05)
        for pair in ('18/26', '21/27', '0/3', '2/15', '0/11', '0/12', '15/23'):
            self.assertGreater(report[pair]['both'], 0, pair)
        self.assertEqual(len(report), 14)
        for pair,row in report.items():
            self.assertLess(row['jump'], .08, pair)
            self.assertGreater(row['both'], 0, pair)
        original_uv, original_region = baseline
        existing = original_region >= 0
        np.testing.assert_array_equal(uv[existing], original_uv[existing])
        np.testing.assert_array_equal(region[existing], original_region[existing])
        xyz = np.asarray(model.positions)[np.asarray(model.triangles)]
        samples = list(visible_samples(xyz, size=560, count=24))
        gain = coverage(samples, uv, region, atlas) / coverage(samples, *baseline, atlas)
        np.testing.assert_allclose(gain, 1.25, rtol=0, atol=.01)
        self.assertEqual(entry['stats']['accepted'], 35)

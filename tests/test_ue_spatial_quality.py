"""Old snapshots must remain native. No settings writes."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/rendering/ue'))
import appearance_profile as ap

class Quality(unittest.TestCase):
    def test_missing(self):
        p=ap.defaults()
        for key in ('quality_scale','quality_sampling'):p['values'].pop(key,None)
        v=ap.validate(p)['values']
        self.assertEqual((v['quality_scale'],v['quality_sampling']),('100%','Original'))
        self.assertNotIn('quality_scale',p['values'])

    def test_scales(self):
        p=ap.defaults()
        for scale in (100,125,150,200):
            p['values']['quality_scale']=f'{scale}%'
            self.assertEqual(ap.spatial_scale(ap.validate(p)),str(scale))
        p['values']['quality_scale']='400%'
        with self.assertRaises(ValueError):ap.validate(p)

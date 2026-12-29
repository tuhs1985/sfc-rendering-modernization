"""Inspector AA protocol/definition checks; no GPU, settings or shared stage writes."""
import sys
import json
import base64
import io
from PIL import Image
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/model_inspector'))
import ue_preview as ue
import inspector_mcp as mcp

class InspectorAA(unittest.TestCase):
    def test_quality_snapshot(self):
        import copy
        base=ue.appearance.defaults()
        pristine=copy.deepcopy(base)
        with patch.object(ue,'profile',return_value=base):
            self.assertEqual(ue.preview_settings({}),base)
            for scale,sampling in zip(('100%','125%','150%','200%'),('Original','Anisotropic 4x','Anisotropic 8x','Anisotropic 16x')):
                data=dict(quality_scale=scale,quality_sampling=sampling)
                self.assertEqual(mcp.validate('set_ship_quality',data),data)
                actual=ue.preview_settings(dict(data,quality_aa='Triangle coverage'))
                expected=copy.deepcopy(base)
                expected['values'].update(data,quality_aa='Triangle coverage')
                self.assertEqual(actual,expected)
            for data in (dict(quality_sampling='Unbounded'),dict(quality_scale='300%'),dict(quality_aa='DLAA')):
                with self.assertRaises(ValueError):ue.preview_settings(data)
            with self.assertRaises(ValueError):mcp.validate('set_ship_quality',dict(quality_scale='125%',quality_sampling='Original',save=True))
        self.assertEqual(base,pristine)

    def test_protocol_modes(self):
        for m in ('Off','Adaptive','Bends only'):
            self.assertEqual(mcp.validate('set_interior_aa',{'mode':m}),{'mode':m})
            self.assertEqual(ue.preview_settings(dict(quality_interior_aa=m))['values']['quality_interior_aa'],m)
        for args in ({},{'mode':'Triangle coverage'},{'mode':False},{'mode':'Adaptive','save':True}):
            with self.assertRaises(ValueError):mcp.validate('set_interior_aa',args)
        for mode in ('Off','Triangle coverage'):
            self.assertEqual(mcp.validate('set_ship_aa',{'mode':mode}),{'mode':mode})
        for args in ({},{'mode':'SMAA'},{'mode':True},{'mode':'Off','save':True}):
            with self.assertRaises(ValueError):mcp.validate('set_ship_aa',args)

    def test_png_response_reports_actual_resolve_and_preserves_pixels(self):
        scratch=ue.ROOT/'artifacts/inspector-aa'
        scratch.mkdir(exist_ok=True,parents=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temp:
            for applied in (False,True):
                with patch.object(ue,'ROOT',Path(temp)),patch.object(ue,'profile',return_value=ue.appearance.defaults()),patch.object(ue,'render',return_value=(Image.new('RGB',(4,3),(0,0,0)),{'inspector_triangle_aa_applied':applied})):
                    result=json.loads(ue.main(dict(quality_aa='Triangle coverage',quality_interior_aa='Adaptive',include_receipt=True)))
                self.assertEqual(result['requested_interior_aa'],'Adaptive')
                self.assertEqual(result['effective_interior_aa'],'Off')
                self.assertEqual(result['effective_aa'],'Triangle coverage' if applied else 'Off')
                image=Image.open(io.BytesIO(base64.b64decode(result['png'])))
                self.assertEqual(image.size,(4,3))
                self.assertEqual(image.tobytes(),bytes(36))

    def test_generation_geometry_and_camera_are_independent_of_aa(self):
        scratch=ue.ROOT/'artifacts/inspector-aa'
        scratch.mkdir(exist_ok=True,parents=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temp:
            folder=Path(temp);model=folder/'fixture.mod';model.write_bytes(b'fixture')
            request=dict(model=str(model),position=[0,0,10],direction=[0,0,-1],width=64,height=48)
            data=dict(materials=[dict(faces=1,diffuse=None,illumination=None)],
                      polygons=[[0,0]],points=[[0,0,0],[1,0,0],[0,1,0]],corners=[])
            settings=ue.appearance.defaults()
            with patch.object(ue,'inspect',return_value=data):
                off=ue.definition(folder,request,settings)
                request['quality_aa']='Triangle coverage'
                enabled=ue.definition(folder,request,settings)
            self.assertFalse(off['inspector_triangle_aa'])
            self.assertTrue(enabled['inspector_triangle_aa'])
            for name in ('asset','positions','indices','frames','source_packet_sha256'):
                self.assertEqual(off[name],enabled[name])
            self.assertNotEqual(off['session'],enabled['session'])

if __name__=='__main__':unittest.main()

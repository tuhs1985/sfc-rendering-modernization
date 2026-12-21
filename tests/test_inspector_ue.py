import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/model_inspector'))
import ue_preview as ue
from compare_orbits import compare
from PIL import Image


class TestPreview(unittest.TestCase):
    def test_stage_inspector_against_current_engine(self):
        import build_preview
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp, patch.object(build_preview,'STAGE',Path(tmp)):
            build_preview.stage()
            graph=next(Path(tmp).rglob('BuildBridgeCommandlet.cpp')).read_text()
            appearance=next(Path(tmp).rglob('SFCAppearance.cpp')).read_text()
            self.assertIn('InspectorEffects(Path)',appearance)
            self.assertIn('r.Lumen.DiffuseIndirect.SSAO',appearance)
            self.assertIn('AmbientOcclusionPower=1.f+4.f*InspectorDepth',appearance)
            self.assertIn('ContactShadowLength=InspectorContact',appearance)
            self.assertIn('AmbientOcclusionIntensity=InspectorAO',appearance)
            self.assertIn('AmbientOcclusionFadeDistance=10000000.f',appearance)
            self.assertIn('Gate(Damage)',graph)
            self.assertIn('Recess(Damage,InspectorRough,DamageSI)',graph)
            self.assertEqual(graph.count('LitArt->B.Connect(0,Sum(DamageEmissions))'),1)

    def test_neutral_sky_rotation_without_direct_lights(self):
        from inspection_maps import studio_sky, studio_lights
        sky=np.frombuffer(studio_sky(0,1),np.uint8).reshape(6,16,16,4)
        self.assertTrue((sky[...,0]==sky[...,2]).all())
        soft=np.frombuffer(studio_sky(0,0),np.uint8).reshape(6,16,16,4)
        self.assertEqual(soft[...,0].min(),soft[...,0].max())
        self.assertEqual(studio_sky(0,0),studio_sky(0))
        self.assertEqual(studio_sky(120,0),studio_sky(0,0))
        self.assertGreater(sky[1,...,0].mean(),sky[0,...,0].mean())
        self.assertNotEqual(studio_sky(0,1),studio_sky(120,1))
        self.assertEqual(studio_sky(0),studio_sky(360))
        settings=ue.profile(None)
        studio_lights(settings["values"],{},[])
        ue.appearance.validate(settings)
        for i in range(2):
            self.assertFalse(settings["values"][f"light{i}_enabled"])

    def test_invalid_directions_and_packed_ids(self):
        from inspection_maps import prepare
        data=dict(points=[[0,0,0],[1,0,0],[0,0,1]],
                  corners=[(i,[0,0,0],[0,0]) for i in (0,0,1,0,1,2,0,1,2)],
                  polygons=[(1,0),(0,3),(1,6)],piece_ids=[3,2,1],materials=[dict(faces=1),dict(faces=2)])
        request=dict(inspection=dict(mode="normals",shading="faceted"))
        maps=prepare(data,request,ue.profile(None))
        self.assertEqual(maps[1].getpixel((3,12)),(255,0,255))
        self.assertEqual(maps[1].getpixel((11,12)),(128,255,128))
        request.update(inspection=dict(mode="break_pieces",shading="imported"),
                       legend=[dict(id=i,colour=f"#00000{i}") for i in (1,2,3)])
        maps=prepare(data,request,ue.profile(None))
        self.assertEqual(maps[1].getpixel((3,12)),(0,0,3))
        self.assertEqual(maps[1].getpixel((11,12)),(0,0,1))
        self.assertEqual(maps[0].getpixel((3,3)),(0,0,2))

    def test_unrestricted_orbit(self):
        last=None
        for angle in np.linspace(-2*np.pi,2*np.pi,721):
            c,s=np.cos(angle),np.sin(angle)
            view=np.array(ue.camera([0,s,c],[0,-s,-c],800,400,[0,c,-s])['view'])
            np.testing.assert_allclose(view[:3,:3]@view[:3,:3].T,np.eye(3),atol=1e-10)
            if last is not None:self.assertLess(np.max(np.abs(view-last)),.02)
            last=view

    def test_orbit_rejects_frozen_images_and_silent_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for mode in ('cpu','file','gpu'):
                result=dict(mode=mode,useGpu=mode!='cpu',Width=8,Height=8,Bins=[40]*8,Last=9490)
                (root/f'orbit-{mode}.json').write_text(json.dumps(result))
                for kind,value in [('initial',80),('end',100)]:
                    Image.new('RGB',(8,8),(value,20,20)).save(root/f'orbit-{mode}-{kind}.png')
            self.assertEqual(len(compare(root)),3)
            Image.new('RGB',(8,8),(80,20,20)).save(root/'orbit-gpu-end.png')
            with self.assertRaisesRegex(ValueError,'frozen'):compare(root)
            result['useGpu']=False
            (root/'orbit-gpu.json').write_text(json.dumps(result))
            with self.assertRaisesRegex(ValueError,'transport'):compare(root)

    def test_game_heading_and_light_offset_preserve_framing(self):
        request=dict(position=[5,3,6],direction=[-5,-3,-6],width=800,height=400)
        view=ue.camera(**request)['view']
        zero=np.array(ue.scene_camera(request)['model'])
        np.testing.assert_allclose(zero@[0,1,0,0],[0,0,1,0])
        np.testing.assert_allclose(zero@[1,0,0,0],[-1,0,0,0])
        for angle in (-180,-90,0,45,90,180):
            f=ue.scene_camera(dict(request,rig_degrees=angle))
            np.testing.assert_allclose(np.array(f['view'])@f['model'],view,atol=1e-12)
            self.assertAlmostEqual(np.linalg.det(f['model']),1)
        quarter=np.array(ue.scene_camera(dict(request,rig_degrees=90))['model'])
        # Increasing profile azimuth from 180 to 270 turns -world X to -world Y.
        np.testing.assert_allclose(quarter.T@[-1,0,0,0],zero.T@[0,-1,0,0],atol=1e-12)

    def test_camera(self):
        frame=ue.camera([3,1,4],[-3,-1,-4],800,400)
        v=np.array(frame['view'])
        np.testing.assert_allclose(v@[3,1,4,1],[0,0,0,1],atol=1e-10)
        p=np.array(frame['projection'])
        clip=p@v@[0,0,0,1]
        np.testing.assert_allclose(clip[:2],[0,0],atol=1e-9)
        self.assertGreater(clip[3],0)
        self.assertAlmostEqual(p[1,1]/p[0,0],2)
        with self.assertRaises(ValueError):ue.camera([0]*3,[0]*3,1,1)

    def test_bends_across_a_joint_but_stops_at_gap(self):
        # Two panels at right angles, then a nearby disconnected copy.
        pts=[[0,0,0],[1,0,0],[0,1,0],[0,0,1],[0,.01,1],[0,.01,0],[1,.01,0]]
        mesh=dict(positions=pts,corners=[[i,None,None] for i in (0,1,2,1,0,3,4,5,6)],indices=list(range(9)))
        uv=ue.chart(mesh,dict(face=0,point=[.2,.2,0],right=[1,0,0],normal=[0,0,1]),2,2)
        np.testing.assert_allclose(uv[0],uv[4])
        np.testing.assert_allclose(uv[1],uv[3])
        self.assertAlmostEqual(np.linalg.norm(uv[5]-uv[4]),.5)
        self.assertTrue((uv[6:]==0).all())

    def test_breakup_controls_validated_then_omitted_for_intact_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'profile.json'
            data=ue.appearance.defaults()
            p.write_text(json.dumps(data))
            expected=ue.profile(p)
            data['values'].update(emissive_break_enabled=True,emissive_break_peak=3,
                                  emissive_break_rate=12,emissive_break_duration=.5)
            original=json.dumps(data)
            p.write_text(original)
            self.assertEqual(ue.profile(p),expected)
            self.assertEqual(p.read_text(),original)
            for key,value in [('enabled',1),('peak',3.1),('rate',True),('duration',.4),
                              ('rate',float('nan')),('unexpected',1)]:
                invalid=json.loads(original)
                invalid['values']['emissive_break_'+key]=value
                p.write_text(json.dumps(invalid))
                with self.subTest(key=key), self.assertRaises(ValueError):
                    ue.profile(p)

    def test_profile_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'art.json'
            data=ue.appearance.defaults()
            data['values']['damage_surface_density']=2
            p.write_text(json.dumps(data))
            before=p.read_bytes()
            profile=ue.profile(p)
            # The shared validator now fills optional gameplay fields with defaults.
            self.assertEqual(profile['values']['damage_surface_density'],
                             ue.appearance.defaults()['values']['damage_surface_density'])
            self.assertEqual(profile['values']['damage_projection_mode'],'SFC-derived')
            self.assertEqual(before,p.read_bytes())
            data['values']['unexpected']=True
            p.write_text(json.dumps(data))
            with self.assertRaises(ValueError):ue.profile(p)

import sys
import unittest
from pathlib import Path
from struct import pack, pack_into
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/assets'))
import sfc_mod_materials as mod
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/model_inspector'))
import load_model


def chunk(tag,data):
    return tag+pack('<I',len(data))+data+bytes(-len(data)%4)


def model(names=b'hull\x00glow\x00',flags=33,group=0,quad=False):
    record=pack('<I20xI',flags,0)
    if flags&32:
        record+=pack('<II',0,5)
    mats=record+pack('<I20xI',1,0)
    poly=bytearray(140 if quad else 112)
    pack_into('<4sIII',poly,0,b'POLY',len(poly)-8,4 if quad else 3,group)
    for i in range(3):
        pack_into('<I5f',poly,28+i*28,i,0,1,0,i*.25,.125)
    geo=pack('<II4sI9f',3,1,b'VTXS',36,0,0,0,1,0,0,0,0,1)+poly
    if quad:
        pack_into('<I5f',poly,112,3,0,1,0,.75,.375)
        geo=pack('<II4sI12f',4,1,b'VTXS',48,0,0,0,1,0,0,1,0,1,0,0,1)+poly
    body=bytes(36)+chunk(b'STRS',names)+chunk(b'MATS',mats)+chunk(b'MOD0',geo)
    return b'MDLS'+pack('<I',len(body))+body


class Inspection(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'Hüll space.mod'
        self.path.write_bytes(model())

    def test_clay_studio_and_ground(self):
        import ue_preview as ue
        import copy
        self.path.write_bytes(model(quad=True))
        request=dict(model=str(self.path),position=[3,2,1],direction=[-3,-2,-1],width=640,height=360,
                     inspection=dict(mode="clay",roughness=.95,shading="imported",clay_colour="#aaaaaa",
                                     lighting="studio",spotlight=True,ground_shadow=True))
        settings=ue.profile(None)
        baseline=copy.deepcopy(settings)
        scene=ue.definition(self.path.parent,request,settings)
        ue.appearance.validate(settings)
        self.assertEqual(settings["values"]["light1_type"],"Spot")
        self.assertTrue(settings["values"]["light1_shadows"])
        self.assertLess(settings["values"]["light1_intensity"],.001)
        self.assertFalse(settings["values"]["light0_enabled"])
        self.assertEqual(settings["values"]["gi_method"],"Lumen")
        self.assertEqual(settings["values"]["reflection_method"],"None")
        self.assertEqual(settings["values"]["specular"],.1)
        self.assertEqual(settings["values"]["metallic"],0)
        self.assertEqual(settings["values"]["roughness"],.95)
        self.assertEqual(len(scene["positions"]),8)
        self.assertLess(max(p[1] for p in scene["positions"][4:]),0)
        self.assertEqual(scene["indices"][:6],list(range(6)))
        request["inspection"]["lighting"]="profile"
        settings=copy.deepcopy(baseline)
        clean=ue.definition(self.path.parent,request,settings)
        self.assertEqual(len(clean["positions"]),4)
        for key in baseline["values"]:
            if key.startswith(("light","sky")):
                self.assertEqual(settings["values"][key],baseline["values"][key])

    def test_clay_and_diagnostic_corners(self):
        import ue_preview as ue
        self.path.write_bytes(model(quad=True))
        request=dict(model=str(self.path),position=[3,2,1],direction=[-3,-2,-1],width=640,height=360,
                     edits={"0:0":"unreadable.bmp"},inspection=dict(mode="clay",roughness=.23,
                     shading="faceted",clay_colour="#335577"))
        profile=ue.profile(None)
        scene=ue.definition(self.path.parent,request,profile)
        self.assertEqual(scene["ue_emission"],{})
        self.assertEqual(scene["ue_roughness"],{})
        self.assertEqual(profile["values"]["roughness"],.23)
        self.assertEqual(scene["indices"],list(range(6)))
        self.assertEqual(list(scene["corners"][0][1]),[0,1,0])
        self.assertEqual((self.path.parent/scene["images"]["0"]["file"]).read_bytes(),bytes([119,85,51,255]))
        request["inspection"]["mode"]="clay_wireframe"
        wire=ue.definition(self.path.parent,request,profile)
        self.assertNotEqual(scene["asset"]["content"],wire["asset"]["content"])
        self.assertEqual(wire["corners"][0][2],wire["corners"][3][2])
        self.assertEqual(wire["corners"][2][2],wire["corners"][5][2])

    def test_quad_material_display_and_stamp(self):
        from surface_chart import chart
        self.path.write_bytes(model(group=1,quad=True))
        self.path.with_name('Hull.BMP').touch()
        view=load_model.scene(self.path,0)
        self.assertEqual(view['polygons'],((1,0),(1,3)))
        self.assertEqual([m['faces'] for m in view['materials']],[0,2])
        self.assertEqual(view['materials'][1]['diffuse']['status'],'resolved')
        self.assertEqual(view['corners'][-1],(3,(0.,1.,0.),(.75,.625)))
        mesh=dict(positions=view['points'],corners=view['corners'],indices=list(range(6)))
        anchor=dict(face=1,point=[.4,0,.6],normal=[0,1,0],right=[1,0,0])
        uv=chart(mesh,anchor,2,2)
        self.assertTrue(uv[:3].any() and uv[3:].any())
        self.assertEqual(uv[[0,2]].tolist(),uv[[3,4]].tolist())

    def test_missing_and_unused(self):
        a,b=mod.inspect(self.path)['materials']
        self.assertEqual((a['faces'],b['faces']),(1,0))
        self.assertEqual(a['illumination']['name'],'glow')
        self.assertIsNone(a['diffuse']['path'])

    def test_duplicate_and_asymmetric(self):
        for suffix in ('bmp','png'):
            self.path.with_name('Hull.'+suffix).touch()
        data=mod.inspect(self.path)
        self.assertEqual(data['materials'][0]['diffuse']['status'],'ambiguous')
        self.assertEqual(data['corners'][2][2],(.5,.125))
        self.assertEqual(load_model.display_uv((.5,.125)),(.5,.875))

    def test_inactive_and_local(self):
        self.path.write_bytes(model(flags=3))
        self.path.with_name('Hull.BMP').touch()
        row=mod.inspect(self.path)['materials'][0]
        self.assertIsNone(row['illumination'])
        self.assertEqual(Path(row['diffuse']['path']).name,'Hull.BMP')

    def test_invalid(self):
        for raw in (model()[:-3],model(group=4),model(b'../x\x00',1),model(b'abc',1)):
            self.path.write_bytes(raw)
            with self.assertRaises(ValueError):
                mod.inspect(self.path)

    def test_lod(self):
        with self.assertRaises(ValueError):
            mod.inspect(self.path,1)

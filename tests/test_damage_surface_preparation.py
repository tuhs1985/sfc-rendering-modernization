import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/rendering/ue'))
from appearance_profile import defaults
from damage_projection import ProjectionFrames
from damage_surface_preparation import SurfacePreparation


def fixture():
    points=((0.,0.,0.),(2.,0.,0.),(0.,3.,0.),(0.,0.,4.))
    faces=((0,2,1),(0,1,3),(0,3,2),(1,2,3))
    def asset(points,faces,key):
        return NS(positions=points,corners=tuple((v,(0,0,1),(0,0)) for face in faces for v in face),
                  polygons=tuple((0,i*3) for i in range(len(faces))),geometry_content=key)
    return NS(session='A',assets={'a':asset(points,faces,'a'),
             'b':asset(tuple(tuple(v/2 for v in p) for p in points),faces[1:2],'b')},
             revisions={1:('a',1,0,0),2:('b',2,0,0),3:('a',3,0,0)},
             origins={1:{'fragment':None},2:{'fragment':{'parent_owner_epoch':1}},3:{'fragment':None}})


class PreparationTests(unittest.TestCase):
    def test_optional_density_and_size_controls_reach_layout(self):
        appearance=defaults()
        appearance['values'].update(damage_surface_density=1.5,damage_surface_scar_scale=1.25)
        p=SurfacePreparation(appearance)
        layout=p._layout(fixture().assets['a'])
        self.assertEqual(layout.stats['density'],1.5)
        self.assertEqual(layout.stats['scar_scale'],1.25)
        self.assertEqual(layout.stats['nominal_scar_tile_m'],125)
        appearance['values'].pop('damage_surface_density')
        appearance['values'].pop('damage_surface_scar_scale')
        legacy=SurfacePreparation(appearance)
        self.assertEqual((legacy.options['density'],legacy.options['scar_scale']),(1,1))

    def test_manifest_is_lazy_optional_and_failures_keep_base(self):
        appearance=defaults()
        appearance['values'].update(damage_surface_density=1.5,damage_surface_scar_scale=1.25)
        p=SurfacePreparation(appearance)
        p.set_manifest('missing-originals.json')
        self.assertFalse(p._footprint_attempted)
        reader=fixture();frames=ProjectionFrames()
        with patch('damage_footprint.load',side_effect=ValueError('unsupported atlas')) as loader:
            self.assertIsNone(p.prepare(reader,1,frames.frame(reader,1)))
            self.assertIsNone(p.prepare(reader,3,frames.frame(reader,3)))
        self.assertEqual(loader.call_count,1)
        self.assertEqual(p.footprint_error,'unsupported atlas')
        with self.assertRaises(ValueError):p.set_manifest('changed.json')

    def test_default_controls_never_read_optional_manifest(self):
        p=SurfacePreparation(defaults());p.set_manifest('missing-originals.json')
        with patch('damage_footprint.load',side_effect=AssertionError('unexpected IO')):
            p._layout(fixture().assets['a'])
        self.assertFalse(p._footprint_attempted)

    def test_manifest_footprints_are_loaded_once_for_geometry_cache(self):
        from damage_footprint import Footprint
        appearance=defaults()
        appearance['values'].update(damage_surface_density=1.5,damage_surface_scar_scale=1.25)
        p=SurfacePreparation(appearance);p.set_manifest('originals.json')
        dummy=Footprint((), 'identity',(.01,.07),(),(309.,738.,720.))
        fake=NS(uv=(),regions=(),stats={'accepted':0})
        reader=fixture()
        with patch('damage_footprint.load',return_value=dummy) as loader,patch('damage_surface.build',return_value=fake) as fitter:
            self.assertIs(p._layout(reader.assets['a']),fake)
            self.assertIs(p._layout(reader.assets['a']),fake)
        self.assertEqual(loader.call_count,1)
        self.assertIs(fitter.call_args.kwargs['footprint'],dummy)
        with self.assertRaises(ValueError):p.set_manifest('changed.json')

    def test_shared_asset_reuses_layout_across_owners(self):
        reader=fixture();frames=ProjectionFrames();p=SurfacePreparation(defaults())
        a=p.prepare(reader,1,frames.frame(reader,1))
        b=p.prepare(reader,3,frames.frame(reader,3))
        self.assertEqual(a,b)
        self.assertEqual(len(p.layouts),1)

    def test_empty_layouts_cannot_alias_different_geometry(self):
        reader=fixture();frames=ProjectionFrames();p=SurfacePreparation(defaults())
        empty=NS(uv=(),regions=(),stats={})
        p._layout=lambda _:empty
        a=p.prepare(reader,1,frames.frame(reader,1))
        reader.origins[2]={'fragment':None}
        b=p.prepare(reader,2,frames.frame(reader,2))
        self.assertNotEqual(a['geometry_key'],b['geometry_key'])

    def test_piece_inherits_parent_face_corner_order(self):
        reader=fixture();frames=ProjectionFrames();p=SurfacePreparation(defaults())
        uv=tuple((i/20,i/30) for i in range(12))
        p._layout=lambda _:NS(uv=uv,regions=(0,)*12,stats={})
        piece=p.prepare(reader,2,frames.frame(reader,2))
        self.assertEqual(piece['uv'],uv[3:6])
        self.assertIsNone(p.prepare(reader,2,dict(qualified=False)))


if __name__=='__main__':unittest.main()

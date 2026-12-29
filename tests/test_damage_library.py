import copy
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src/rendering/ue'),str(ROOT/'tools/ue_wrapper'),str(ROOT/'src/assets')]
import damage_library as lib
from damage_identity import Geometry


def digest(n):
    return hashlib.sha256(str(n).encode()).hexdigest()


MODEL=Geometry(((0.,0.,0.),(1.,0.,0.),(0.,1.,0.)),((0,0),),
               tuple((i,(0.,0.,1.),(0.,0.)) for i in range(3)))
PROFILE={'values':dict(damage_projection_tile=100,damage_projection_variation=0,
                       damage_feather_start_percent=1,damage_feather_percent=7,
                       **{'damage_projection_'+k+'_'+i:0 for k in ('rotation','offset') for i in 'xyz'})}


class LibraryTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.art=[digest(i) for i in range(18)]

    def key(self,profile=PROFILE,**kwargs):
        args=dict(geometry=MODEL,lod=0,scale=19.,family=0,images=self.art,variant=0)
        args.update(kwargs)
        return lib.layout_key(profile=profile,**args)

    def test_station_scale_preserves_ship_and_small_hull_behavior(self):
        for family in range(3):
            self.assertEqual(lib.scar_factor(152.5,family),.5)
            self.assertEqual(lib.scar_factor(305,family),1)
        self.assertAlmostEqual(lib.scar_factor(1584,1),2.279,places=3)
        self.assertEqual(lib.scar_factor(1220,1),2)
        self.assertEqual(lib.scar_factor(1220,0),1)
        self.assertEqual(lib.scar_factor(1220,2),1)
        for span in (0,-1,float('inf'),float('nan')):
            with self.assertRaises(ValueError):
                lib.scar_factor(span,1)

    def test_aa_does_not_change_preparation(self):
        import appearance_profile as appearance
        import prepared_materials
        p=appearance.defaults()
        def keys():
            rough=prepared_materials._roughness('assets/models/fca/fca.bmp',digest(31),digest(32),8,8,p['values'])
            return self.key(p),rough
        old=keys()
        for scale in ('100%','125%','150%','200%'):
            for aa in ('Off','Triangle coverage'):
                p['values'].update(quality_aa=aa,quality_interior_aa="Adaptive" if aa=="Off" else "Bends only",quality_scale=scale,quality_sampling='Anisotropic 16x')
                self.assertEqual(old,keys())

    def test_material_only_changes(self):
        p=copy.deepcopy(PROFILE)
        p['values'].update(light_intensity=18,damage_illumination_strength=7,
                           damage_surface_density=1.,damage_surface_scar_scale=1.)
        self.assertEqual(self.key(),self.key(p))
        for name in ('damage_feather_start_percent','damage_feather_percent','damage_surface_density',
                     'damage_surface_scar_scale','damage_projection_tile','damage_projection_rotation_z'):
            q=copy.deepcopy(p)
            q['values'][name]+=.5
            self.assertNotEqual(self.key(),self.key(q),name)

    def test_identity(self):
        self.assertNotEqual(self.key(card=digest('pack')),self.key(card=digest('changed pack')))
        self.assertNotEqual(self.key(card=digest('pack')),self.key())
        for changes in (dict(lod=1),dict(scale=20.),dict(family=1),dict(family=2),
                        dict(variant=1),dict(geometry=Geometry(MODEL.points,MODEL.polygons,MODEL.corners[::-1]))):
            self.assertNotEqual(self.key(),self.key(**changes))
        for i in range(18):
            art=self.art.copy()
            art[i]=digest('new')
            self.assertNotEqual(self.key(),self.key(images=art))

    def test_packet_boundary(self):
        from types import SimpleNamespace
        import damage_lookup as lookup
        import numpy as np
        packet=SimpleNamespace(model='Assets/Models/test/test.mod',positions=MODEL.points,
                               polygons=MODEL.polygons,corners=MODEL.corners)
        layout=digest('chart')
        data=lookup.encode(layout,np.ones((1,1,4),'<u2'),np.full((1,3,2),.5))
        sha=lib.digest(data)
        path=self.root/(sha+'.atlas')
        path.write_bytes(data)
        row=lib.entry(packet.model,digest(1),0,0,0,self.key(),layout,sha)
        root=lib.index(self.root,[row])
        def resolve(**kw):
            args=dict(source=digest(1),lod=0,family=0,variant=0,metres=19.,
                      images=self.art,profile=PROFILE)
            args.update(kw)
            return lookup.resolve(self.root,root,packet,**args)
        self.assertEqual(resolve()[0],sha)
        for bad in (dict(lod=1),dict(family=1),dict(variant=1),dict(source=digest(2)),
                    dict(images=self.art[::-1]),dict(metres=1)):
            self.assertIsNone(resolve(**bad))
        packet.corners=packet.corners[::-1]
        self.assertIsNone(resolve())
        packet.corners=MODEL.corners
        path.write_bytes(data[:-1])
        self.assertIsNone(resolve())
        path.unlink()
        self.assertIsNone(resolve())

    def test_sharded_refresh(self):
        key=self.key()
        rows=[lib.entry(f'fleet/{i}.mod',digest(i),0,0,0,key,digest('layout')) for i in range(600)]
        self.assertGreater(len(lib.encode(rows)),65536)
        old=lib.index(self.root,rows)
        pages=list(self.root.glob('*.json'))
        self.assertGreater(len(pages),1)
        self.assertTrue(all(p.stat().st_size<=65536 for p in pages))
        self.assertLess(len(lib.encode(old)),65536)
        self.assertEqual(old,lib.index(self.root,list(reversed(rows))))
        for row in rows:
            self.assertEqual(lib.lookup(self.root,old,row['path'],0,0,0,row['source'],key),digest('layout'))
        revised=lib.index(self.root,rows[1:]+[lib.entry('new.mod',digest(0),0,0,0,key,digest('layout'))])
        self.assertIsNone(lib.lookup(self.root,revised,'fleet/0.mod',0,0,0,digest(0),key))
        self.assertEqual(lib.lookup(self.root,revised,'NEW.MOD',0,0,0,digest(0),key),digest('layout'))
        self.assertIsNone(lib.lookup(self.root,revised,'new.mod',0,0,0,digest(19),key))
        self.assertIsNone(lib.lookup(self.root,revised,'new.mod',0,0,0,digest(0),digest(12)))
        self.assertEqual(len(list(lib.entries(self.root,old))),600)

    def test_bad_paths_conflicts_and_corruption(self):
        for path in ('../a.mod','/a.mod','C:/a.mod','nested/../a.mod','a.mod:ads','foo./a.mod'):
            with self.assertRaises(ValueError):
                lib.entry(path,digest(0),0,0,0,digest(1),digest(2))
        row=lib.entry('a.mod',digest(0),0,0,0,digest(1),digest(2))
        with self.assertRaises(ValueError):
            lib.index(self.root,[row,row])
        idx=lib.index(self.root,[row])
        next(self.root.glob('*.json')).write_bytes(b'{}')
        with self.assertRaises(ValueError):
            list(lib.entries(self.root,idx))

    def test_chart_round_trip_and_invalid_weights(self):
        key=self.key()
        row=[0,[[1,0,0],[0,1,0],[0,0,1]],[[0,0],[0,1],[1,0]]]
        payload=dict(schema=lib.SCHEMA,key=key,faces=1,charts=[dict(region=1,rows=[row])])
        sha=lib.store(self.root,lib.encode(payload))
        self.assertEqual(lib.read_layout(self.root,key,sha,1),payload)
        with self.assertRaises(ValueError):
            lib.read_layout(self.root,key,sha,2)
        row[1][0][0]=.1
        sha=lib.store(self.root,lib.encode(payload))
        with self.assertRaises(ValueError):
            lib.read_layout(self.root,key,sha,1)

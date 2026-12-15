"""Asset-free regression tests for the launch-time surface damage mapper."""
from collections import Counter
import math
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src/rendering/ue'))
from damage_projection import mesh, METRES_PER_UNIT
from damage_projection_alignment import Mesh
from damage_surface import build, Surface, SCARS, _fit, _spread


class DamageSurfaceTests(unittest.TestCase):
    def fold(self, material=1, uv=0):
        return mesh(SimpleNamespace(
            positions=[(0,0,0), (2,0,0), (1,.5,0), (2,0,0), (0,0,0), (1,0,.5)],
            corners=[(i, (0,0,1) if i<3 else (0,1,0), (uv,i)) for i in range(6)],
            polygons=[(0,0), (material,3)]))

    def test_crosses_ninety_degree_fold_without_material_or_uv_dependencies(self):
        stamp = build(self.fold())
        self.assertEqual(stamp.stats['accepted'], 1)
        self.assertEqual(stamp.regions, (0,)*6)
        a,b,c,d,e,f = stamp.uv
        self.assertEqual((a,b), (e,d))
        self.assertAlmostEqual(math.dist(c,f)*18.75, METRES_PER_UNIT)
        self.assertIs(stamp, build(self.fold(material=5, uv=17)))

    def test_scale_rotation_and_no_clamping_of_outside_uvs(self):
        triangle = Mesh(((0,0,0),(1,0,0),(0,1,0)), ((0,1,2),))
        a,b,c = build(triangle, tile=10).uv
        self.assertLess(a[0], 0)
        self.assertGreater(b[0], 1)
        self.assertAlmostEqual(math.dist(a,b)*10, METRES_PER_UNIT)
        a,b,c = build(triangle, tile=15, rotation=(0,0,90)).uv
        self.assertAlmostEqual(a[0], b[0])
        self.assertAlmostEqual(math.dist(a,b)*15, METRES_PER_UNIT)

    def test_ambiguous_edge_and_degenerate_get_no_filler(self):
        m = Mesh(((0,0,0),(1,0,0),(0,1,0),(0,-1,0),(0,0,1)),
                 ((0,1,2),(0,1,3),(0,1,4),(1,1,2)))
        result = build(m, tile=1000)
        self.assertEqual(result.regions, (-1,)*12)
        self.assertEqual(result.stats['degenerate'], 1)
        self.assertGreater(result.stats['reasons']['ambiguous'], 0)

    def test_closed_fold_rejected(self):
        tetra = Mesh(((0,0,0),(1,0,0),(0,1,0),(0,0,1)),
                     ((0,1,2),(1,2,3),(0,2,3),(0,1,3)))
        self.assertEqual(build(tetra, tile=1000).stats['accepted'], 0)

    def test_narrow_cylinder_retries_full_scar_without_cuts(self):
        n = 8
        points = [(.2*math.cos(i*math.tau/n), .2*math.sin(i*math.tau/n), z)
                  for z in (-1,1) for i in range(n)]
        faces = [f for i in range(n) for j in [(i+1)%n]
                 for f in ((i,j,i+n),(j,j+n,i+n))]
        result = build(Mesh(points,faces))
        self.assertGreater(result.stats['reasons']['fold'], 0)
        self.assertGreater(result.stats['retries'], 0)
        self.assertEqual(result.stats['fit_scales'], {'0.25':1})
        self.assertEqual(result.stats['nominal_tile_m'], 100)
        self.assertGreater(result.stats['faces'], 2)
        # Every edge inside artwork support must join two identically
        # mapped faces. Check physical scale on all unrolled triangles.
        shared = {}
        for i, face in enumerate(faces):
            region = result.regions[3*i]
            if region < 0:
                continue
            x, y, radius = SCARS[region]
            uv = result.uv[3*i:3*i+3]
            for j, a in enumerate(face):
                b = face[j-1]
                self.assertAlmostEqual(math.dist(uv[j],uv[j-1])*25,
                                       math.dist(points[a],points[b])*METRES_PER_UNIT)
                p, q = (complex(u*256-x-.5, v*256-y-.5) for u,v in (uv[j],uv[j-1]))
                delta = q-p
                t = max(0, min(1, -(p*delta.conjugate()).real/abs(delta)**2))
                if abs(p+t*delta) <= radius:
                    edge = tuple(sorted((a,b)))
                    shared.setdefault(edge, []).append((region, {a:p,b:q}))
        self.assertTrue(shared)
        for sides in shared.values():
            self.assertEqual(len(sides), 2)
            self.assertEqual(sides[0], sides[1])

    def test_alternate_motif_preserves_mass_before_smaller_tier(self):
        # Centroid clearance 18.86 m admits the compact burst (17.33 m)
        # but neither the full slash nor the other first-tier motif.
        side = 80 / METRES_PER_UNIT
        triangle = Mesh(((0,0,0),(side,0,0),(0,side,0)), ((0,1,2),))
        result = build(triangle)
        self.assertEqual(result.regions, (2,)*3)
        self.assertEqual(result.stats['fit_scales'], {'0.625':1})
        self.assertEqual(result.stats['retries'], 2)
        self.assertAlmostEqual(result.stats['estimated_heavy_m2'], 720*.625**2)
        self.assertAlmostEqual(math.dist(*result.uv[:2])*62.5, 80)

    def test_mass_target_can_stop_before_count_budget(self):
        side = 80 / METRES_PER_UNIT
        points = [(i*10+x,y,0) for i in range(5) for x,y in ((0,0),(side,0),(0,side))]
        faces = [(i,i+1,i+2) for i in range(0,len(points),3)]
        stats = build(Mesh(points, faces)).stats
        self.assertEqual(stats['budget'], 5)
        self.assertEqual(stats['accepted'], 4)
        self.assertLess(3*720*.625**2, stats['target_m2'])
        self.assertGreaterEqual(stats['estimated_heavy_m2'], stats['target_m2'])

    def test_pressure_uses_shortest_local_paths_and_adds_paint(self):
        graph = {0:[(1,9),(2,2)], 1:[(3,7)], 2:[(1,2)], 3:[], 4:[]}
        pressure = Counter()
        _spread(0, graph, pressure, 10, 1.)
        self.assertAlmostEqual(pressure[1], .6)
        _spread(2, graph, pressure, 10, .5)
        self.assertAlmostEqual(pressure[1], 1.)
        self.assertAlmostEqual(pressure[3], .05)
        self.assertEqual(pressure[4], 0)

    def test_open_boundary_cannot_cut_source_support(self):
        triangle = Mesh(((0,0,0),(1,0,0),(0,1,0)), ((0,1,2),))
        result = build(triangle, tile=1000)
        self.assertEqual(result.regions, (-1,)*3)
        self.assertEqual(result.stats['accepted'], 0)
        self.assertEqual(set(result.stats['reasons']), {'boundary'})

    def test_same_geometry_deterministic_without_normals_or_owner(self):
        points = [(i*3+x,y,0) for i in range(240) for x,y in ((0,0),(1,0),(0,1))]
        faces = [(i,i+1,i+2) for i in range(0,len(points),3)]
        m = Mesh(points, faces)
        a = build(m, tile=90)
        self.assertTrue({-1,0,1,2}.issubset(a.regions))
        self.assertNotEqual(a.regions, build(m, tile=90, offset=(15,0,0)).regions)
        self.assertNotEqual(a.regions, build(m, tile=90, variation=30).regions)
        for tile in range(10,20):
            build(m, tile=tile)
        self.assertEqual(a, build(Mesh(points,faces,[(0,0,-1)]*len(faces)), tile=90))

    def test_large_planar_patch_uses_shared_coordinates(self):
        n = 38
        points = [(i*.01,j*.01,0) for i in range(n) for j in range(n)]
        triangles = [t for i in range(n-1) for j in range(n-1) for a in [i*n+j]
                     for t in [(a,a+1,a+n),(a+n,a+1,a+n+1)]]
        surface = Surface(points, triangles, METRES_PER_UNIT)
        seed = len(triangles)//2-1
        charts = surface.unfold(seed, 3*1.15, set())
        patch, reason = _fit(surface, charts, 3)
        self.assertIsNone(reason)
        self.assertGreater(len({v for i in patch for v in triangles[i]}), 512)
        self.assertAlmostEqual(math.dist(*patch[seed][:2]), .01*METRES_PER_UNIT, places=6)

    def test_density_and_scar_size_are_independent_and_cached(self):
        side = 50 / METRES_PER_UNIT
        points = [(i*10+x,y,0) for i in range(120)
                  for x,y in ((0,0),(side,0),(0,side))]
        faces = [(i,i+1,i+2) for i in range(0,len(points),3)]
        geometry = Mesh(points, faces)
        base = build(geometry)
        self.assertIs(base, build(geometry, density=1, scar_scale=1))
        dense = build(geometry, density=1.5)
        large = build(geometry, scar_scale=1.25)
        both = build(geometry, density=1.5, scar_scale=1.25)
        self.assertAlmostEqual(dense.stats['target_m2'],dense.stats['baseline_estimated_heavy_m2']*1.5)
        self.assertAlmostEqual(large.stats['target_m2'],large.stats['baseline_estimated_heavy_m2'])
        self.assertAlmostEqual(both.stats['target_m2'],both.stats['baseline_estimated_heavy_m2']*1.5)
        self.assertFalse(both.stats['footprint_qualified'])
        self.assertGreater(dense.stats['accepted'], base.stats['accepted'])
        self.assertIs(both, build(geometry, density=1.5, scar_scale=1.25))

    def test_scar_scale_changes_physical_uv_footprint(self):
        side = 1000 / METRES_PER_UNIT
        triangle = Mesh(((0,0,0),(side,0,0),(0,side,0)), ((0,1,2),))
        base = build(triangle)
        large = build(triangle, scar_scale=1.25)
        self.assertEqual(large.placements[0].tile,base.placements[0].tile*1.25)
        self.assertAlmostEqual(math.dist(*base.uv[:2])/math.dist(*large.uv[:2]), 1.25)

    def test_adjustment_keeps_baseline_marks_and_never_uses_tiny_additions(self):
        side = 50 / METRES_PER_UNIT
        points = [(i*10+x,y,0) for i in range(120)
                  for x,y in ((0,0),(side,0),(0,side))]
        faces = [(i,i+1,i+2) for i in range(0,len(points),3)]
        geometry = Mesh(points,faces)
        base = build(geometry)
        dense = build(geometry,density=1.5)
        target = build(geometry,density=1.5,scar_scale=1.25)
        self.assertTrue(base.placements)
        for old,new in zip(base.placements,target.placements):
            self.assertEqual((old.seed,old.region),(new.seed,new.region))
            self.assertGreaterEqual(new.tile,old.tile)
        for mark in base.placements:
            for face in mark.faces:
                self.assertEqual(base.uv[3*face:3*face+3],dense.uv[3*face:3*face+3])
                self.assertEqual(base.regions[3*face:3*face+3],dense.regions[3*face:3*face+3])
        self.assertGreaterEqual(dense.stats['estimated_heavy_m2'],base.stats['estimated_heavy_m2'])
        self.assertGreaterEqual(target.stats['estimated_heavy_m2'],base.stats['estimated_heavy_m2'])
        from damage_surface import INK
        for added in target.placements[len(base.placements):]:
            self.assertGreaterEqual(INK[added.region]*(added.tile/100)**2+1e-10,
                                    target.stats['minimum_added_paint_m2'])
        self.assertEqual(target.stats['coverage_shortfall_m2'],
                         max(0,target.stats['target_m2']-target.stats['estimated_heavy_m2']))

    def test_lower_density_size_and_empty_geometry_are_supported(self):
        side = 50 / METRES_PER_UNIT
        points = [(i*10+x,y,0) for i in range(30)
                  for x,y in ((0,0),(side,0),(0,side))]
        geometry = Mesh(points,[(i,i+1,i+2) for i in range(0,len(points),3)])
        base = build(geometry)
        fewer = build(geometry,density=.5)
        self.assertLess(fewer.stats['accepted'],base.stats['accepted'])
        self.assertAlmostEqual(fewer.stats['target_m2'],fewer.stats['baseline_estimated_heavy_m2']*.5)
        self.assertEqual(fewer.placements,base.placements[:len(fewer.placements)])
        side = 1000 / METRES_PER_UNIT
        triangle = Mesh(((0,0,0),(side,0,0),(0,side,0)),((0,1,2),))
        original = build(triangle)
        small = build(triangle,scar_scale=.5)
        self.assertEqual(small.placements[0].tile,original.placements[0].tile*.5)
        self.assertAlmostEqual(small.stats['estimated_heavy_m2'],
                               original.stats['estimated_heavy_m2']*.25)
        self.assertEqual(build(Mesh((),()),density=1.5,scar_scale=1.25).placements,())

    def test_empty_and_invalid_controls(self):
        self.assertEqual(build(Mesh((),())).regions, ())
        for kw in (dict(tile=0), dict(rotation=(1,2)), dict(variation=math.nan),
                   dict(density=0), dict(density=math.inf), dict(scar_scale=-1),
                   dict(scar_scale=math.nan)):
            with self.assertRaises(ValueError):
                build(self.fold(), **kw)

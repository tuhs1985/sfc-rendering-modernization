"""Source-free alpha/packing regressions; original game artwork stays private."""
import copy,json,sys,tempfile,unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src/rendering/ue'),str(ROOT/'src/assets')]
from damage_footprint import Footprint,alpha,clip,PARTS,from_mask,load,cross
from damage_surface import SCARS,Surface,_shape_fit,_shape_unfold,_basis,build
from damage_projection import METRES_PER_UNIT
from damage_projection_alignment import Mesh
from damage_resources import PAIRS


def tiny_footprint(extra=()):
    image=np.zeros((256,256),dtype=np.uint8)
    for x,y in [(47,52),(122,183),(194,131),*extra]:image[y,x]=255
    return from_mask(image>0,'synthetic',(.01,.07),(),image,SCARS)


class FootprintTests(unittest.TestCase):
    def test_dense_rows_keep_pixel_support_and_wrap(self):
        from damage_footprint import support_runs
        mask=np.zeros((256,256),dtype=bool)
        mask[0,:]=True
        mask[1,[0,1,5,255]]=True
        self.assertEqual(list(support_runs(mask)),[(0,0,255),(1,0,1),(1,5,5),(1,255,255)])

    def test_native_alpha_fixture_and_hard_threshold_match(self):
        # Expected bytes from the actual ue_damage_alpha_tests.cpp fixture.
        rgb=np.arange(14,dtype=np.uint8)[:,None]*np.ones((1,3),dtype=np.uint8)
        self.assertEqual(alpha(rgb,0,.05).tolist(),[0,4,17,36,60,87,116,146,175,202,225,242,252,255])
        rgb=np.array([[0,0,0],[5,0,0],[0,6,0],[255,0,0]],dtype=np.uint8)
        self.assertEqual(alpha(rgb,.02,.02).tolist(),[0,0,255,255])
        self.assertEqual(alpha(np.array([[0,0,1]],dtype=np.uint8),0,0).tolist(),[255])

    def test_wrap_is_applied_before_shader_partition(self):
        footprint=tiny_footprint(((60,0),))
        polygon=np.asarray(footprint.hulls[1]);edge=np.roll(polygon,-1,axis=0)-polygon
        self.assertTrue((cross(edge,np.array([60,255.4])-polygon)>=-1e-8).all())
        self.assertEqual(hash(footprint),hash(tiny_footprint(((60,0),))))

    def test_diagonal_ties_are_conservative_for_both_regions(self):
        rect=[(59,74),(61,74),(61,76),(59,76)]
        for region in (0,1):
            poly=rect
            for normal,bound in PARTS[region]:poly=clip(poly,normal,bound)
            self.assertTrue(poly)
            self.assertTrue(any(abs(x+y-135)<1e-8 for x,y in poly))

    def test_manifest_validates_all_nine_and_pins_exact_original_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);rgb=np.zeros((256,256,3),dtype=np.uint8)
            for x,y,_ in SCARS:rgb[y,x]=255
            for primary,_ in PAIRS:Image.fromarray(rgb).save(root/primary)
            rows=[dict(family=i//3,severity=i%3,primary=a,companion=b) for i,(a,b) in enumerate(PAIRS)]
            doc=dict(schema='sfc.damage-originals.v1',root=str(root),pairs=rows)
            path=root/'manifest.json';path.write_text(json.dumps(doc),encoding='utf-8')
            first=load(path,.01,.07)
            self.assertEqual(len(first.source_hashes),9)
            self.assertEqual(first,load(path,.01,.07))
            self.assertNotEqual(first.digest,load(path,.02,.07).digest)
            changed=rgb.copy();changed[52,47]=254;Image.fromarray(changed).save(root/PAIRS[0][0])
            self.assertNotEqual(first.digest,load(path,.01,.07).digest)
            Image.new('RGB',(128,128)).save(root/PAIRS[0][0])
            with self.assertRaisesRegex(ValueError,'atlas'):load(path,.01,.07)
            doc['pairs']=rows[:-1];path.write_text(json.dumps(doc),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'nine'):load(path,.01,.07)

    def test_source_reads_are_bounded_before_allocation(self):
        from damage_footprint import _read_bounded
        from io import BytesIO
        stream=BytesIO(b'abcdef')
        with patch.object(Path,'open',return_value=stream):
            with self.assertRaisesRegex(ValueError,'bounded'):_read_bounded('source',3)
        with patch.object(Path,'open',return_value=BytesIO(b'abc')):
            self.assertEqual(_read_bounded('source',3),b'abc')

    def test_single_face_support_and_no_two_scars_per_face(self):
        footprint=tiny_footprint();scale=1000/METRES_PER_UNIT
        geometry=Mesh(((0,0,0),(scale,0,0),(0,scale,0)),((0,1,2),))
        surface=Surface(geometry.positions,geometry.triangles,METRES_PER_UNIT)
        charts=_shape_unfold(surface,0,0,125,_basis((0,0,0)),footprint)
        accepted,reason=_shape_fit(surface,charts,35,0,125,_basis((0,0,0)),set(),footprint)
        self.assertIsNone(reason);self.assertEqual(set(accepted),{0})
        _,reason=_shape_fit(surface,charts,35,0,125,_basis((0,0,0)),{0},footprint)
        self.assertEqual(reason,'overlap')

    def test_final_guard_requires_kept_neighbors_and_connected_support(self):
        # Duplicate planar charts isolate final guards from fitting failures.
        surface=Surface(((0,0,0),(2,0,0),(0,2,0)),((0,1,2),(0,1,2)),1)
        chart={0:-1-1j,1:1-1j,2:-1+1j};charts={0:chart,1:chart}
        footprint=tiny_footprint()
        with patch('damage_footprint.intersects',return_value=np.array([True,False])),patch('damage_footprint.edge_intersections',return_value=np.ones((2,3),dtype=bool)):
            _,reason=_shape_fit(surface,charts,1,0,100,_basis((0,0,0)),set(),footprint)
        self.assertEqual(reason,'frontier')
        with patch('damage_footprint.intersects',return_value=np.array([True,True])),patch('damage_footprint.edge_intersections',return_value=np.zeros((2,3),dtype=bool)):
            _,reason=_shape_fit(surface,charts,1,0,100,_basis((0,0,0)),set(),footprint)
        self.assertEqual(reason,'disconnected')

    def test_qualified_growth_is_cached_and_coverage_not_count_driven(self):
        footprint=tiny_footprint();side=1000/METRES_PER_UNIT
        geometry=Mesh(((0,0,0),(side,0,0),(0,side,0)),((0,1,2),))
        before=copy.deepcopy(geometry)
        base=build(geometry)
        self.assertIs(base,build(geometry,footprint=footprint))
        result=build(geometry,density=1.5,scar_scale=1.25,footprint=footprint)
        self.assertEqual(result.stats['accepted'],base.stats['accepted'])
        self.assertEqual(result.stats['added_count'],0)
        self.assertAlmostEqual(result.stats['achieved_coverage_multiplier'],1.5625)
        self.assertEqual(result.stats['paired_size_multiplier_quantiles'],[1.25]*3)
        self.assertIs(result,build(geometry,density=1.5,scar_scale=1.25,footprint=footprint))
        different=replace(footprint,digest='changed-original')
        self.assertIsNot(result,build(geometry,density=1.5,scar_scale=1.25,footprint=different))
        self.assertEqual(before,geometry)


    def test_rotated_offset_anchor_fits_where_centroid_cannot(self):
        from damage_surface import _adjust
        # A narrow 12 x 48 m face rejects all three centered horizontal
        # motifs. A rigid -135 degree turn about the second anchor fits.
        side = 1000/METRES_PER_UNIT
        large = Mesh(((0,0,0),(side,0,0),(0,side,0)), ((0,1,2),))
        base = build(large)
        base = replace(base, uv=base.uv+((0,0),)*3, regions=base.regions+(-1,)*3,
                       candidates=(0,1))
        positions = large.positions + tuple((x/METRES_PER_UNIT,y/METRES_PER_UNIT,0)
                                            for x,y in ((1200,0),(1212,0),(1200,48)))
        fp = tiny_footprint(tuple((x+23,y) for x,y,_ in SCARS))
        args = (positions, ((0,1,2),(3,4,5)), 100, (0,0,0), 2, 1, base, fp)
        result = _adjust(*args)
        self.assertEqual(result, _adjust(*args))
        self.assertEqual(result.placements[0], base.placements[0])
        self.assertEqual(result.placements[1].faces, (1,))
        self.assertEqual(result.placements[1].tile, 100)
        self.assertEqual(result.stats['packing']['alternate_added'], 1)
        self.assertFalse(result.stats['packing']['rollback'])
        uv = np.asarray(result.uv[3:])
        np.testing.assert_allclose(np.array([.16,.68,.16])@uv, np.array([47.5,52.5])/256)
        np.testing.assert_allclose(uv[1]-uv[0], np.array([-.12,.12])/np.sqrt(2))
        self.assertEqual(result.regions, (0,)*6)

    def test_repack_rolls_back_all_outputs_and_retains_cache(self):
        import damage_surface
        side = 1000/METRES_PER_UNIT
        geometry = Mesh(((0,0,0),(side,0,0),(0,side,0)), ((0,1,2),))
        fp = tiny_footprint()
        options = dict(footprint=fp,scar_scale=1.25)
        before = build(geometry,density=1.5,**options)
        self.assertNotIn('packing',before.stats)
        real = damage_surface._repack
        def move_then_fail(surface,vertices,placements,occupied,blocked,seeds,
                           sizes,needed,limit,fit,replace_mark,append):
            mark = placements[0]
            moved = fit(mark.seed,mark.region,mark.tile,set(),np.pi/2,[.16,.16,.68])
            replace_mark(0,mark.seed,moved)
            return real(surface,vertices,placements,occupied,blocked,seeds,
                        sizes,needed,limit,fit,replace_mark,append)
        with patch.object(damage_surface,'_repack',side_effect=move_then_fail):
            result = build(geometry,density=3.85,**options)
        self.assertIs(result,build(geometry,density=3.85,**options))
        self.assertEqual((result.placements,result.uv,result.regions),
                         (before.placements,before.uv,before.regions))
        stats = result.stats['packing']
        self.assertTrue(stats['rollback'])
        self.assertEqual(stats['added'],0)
        self.assertLessEqual(stats['trials'],stats['compact_limit']+
                             stats['freed_limit']+stats['alternate_limit'])
        json.dumps(result.stats,allow_nan=False)

    def test_repack_reuses_only_unblocked_qualified_candidates(self):
        from damage_surface import Placement,_repack
        # A successful alternate moves a two-face chart onto one face.
        # Replay the released neighbour only; never overwrite its blocker.
        surface = Surface(((0,0,0),(1,0,0),(0,1,0),(1,1,0)),((0,1,2),(1,3,2)),1)
        marks = [Placement(0,0,100,(0,1))]
        occupied = {0,1}
        blocked = [(0,0,100,{0:None}), (1,0,100,{1:None})]
        def fit(seed,region,tile,forbidden,angle,anchor):
            return {0:None} if seed==0 else None
        def replace_mark(index,seed,trial):
            occupied.clear()
            occupied.update(trial)
        added = []
        stats = _repack(surface,np.asarray(surface.positions),marks,occupied,blocked,
                        [0,1],[(0,100)],1,2,fit,replace_mark,lambda *x:added.append(x))
        self.assertEqual(stats['cache_hits'],1)
        self.assertEqual(added,[blocked[1]])
        self.assertEqual(stats['alternate_trials'],0)


if __name__=='__main__':unittest.main()

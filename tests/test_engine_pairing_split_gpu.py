"""Deny incomplete or misleading device-side layer evidence before comparison."""
from io import BytesIO
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))


class Translation(unittest.TestCase):
    def test_order_and_ownership_are_not_counts(self):
        import translated_review as t
        baseline=t.expected(0)
        branch=t.expected(3)
        self.assertEqual(baseline[0][:3], (30,2,12))
        self.assertEqual(branch[0][:3], (12,2,6))
        self.assertEqual(branch[1][:3], (22,2,6))
        for i in (1,2,5,7,8,11):
            with self.subTest(i=i), self.assertRaises(ValueError):
                rows=list(branch)
                rows[i],rows[i+1]=rows[i+1],rows[i]
                t.require_trace(3,31,4,0,rows)

    def test_unsupported_hud_and_lost_draw_must_recover(self):
        import translated_review as t
        for mode in (4,6):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                t.require_trace(mode,31,4,0,t.expected(mode))
        with self.assertRaises(ValueError):
            t.require_trace(3,30,4,0,t.expected(3))

    def test_bad_files_never_become_passing_checks(self):
        import translated_review as t
        for prefix in (b'', b'abc', struct.pack('<7I',0,0,0,0,0,0,0xffffffff),
                       struct.pack('<7I',0,1,0,0,0,0,14)):
            with self.assertRaises(ValueError):
                t.review(BytesIO(prefix))

    def test_all_samples_matter_including_depth_and_alpha(self):
        import translated_review as t
        row=bytes(64)
        for byte in (0,3,4,32,63):
            changed=bytearray(row)
            changed[byte]=1
            self.assertEqual(t.different(row,changed),1)
        with self.assertRaises(ValueError):
            t.different(row,row[:-1])

    def test_packed_glyph_has_holes_edges_and_overlapping_writes(self):
        from translated_review import label
        data=struct.pack('<H',0x438f)*3072
        def render(hud):
            return memoryview(label(data,hud,0xc904)).cast('H')
        left,forward,reverse,matching=map(render,range(5,9))
        self.assertEqual(left[64*15+16],0x438f)   # clipped ink
        self.assertEqual(left[64*16+18],0x438f)   # hole
        self.assertEqual(left[64*15+17],0xfff6)   # solid
        self.assertNotIn(left[64*15+18],(0x438f,0xfff6))  # partial
        self.assertNotEqual(forward,reverse)
        self.assertEqual(matching[64*16+16],0xc904)
        self.assertNotEqual(matching,memoryview(data).cast('H'))
        full=struct.pack('<H',0xc904)*3072
        self.assertEqual(label(full,8,0xc904),full)
        for wrong in (1,4,9,22):
            with self.assertRaises(ValueError):
                label(data,wrong,0xc904)

    def test_glyph_admission_requires_all_controls(self):
        from layer_receipt import require_translated
        route=dict(records=324,paired_route=324,complete_to_buffer=0)
        reference=dict(cases=27,renders=324,ambiguous_histories=3,pre_hud_mirror=27,
                  pre_hud_removal=27,original_unchanged=270,mirror_matches=27,removal_matches=27,
                  restored=108,bad_reuse_cases=24,ordered_pairs=3,glyph_collisions=3,
                  batch_mirrors=27,batch_removals=54,batch_restored=54)
        require_translated(route,reference)
        for key in reference:
            with self.assertRaises(ValueError):
                require_translated(route,{**reference,key:reference[key]-1})
        with self.assertRaises(ValueError):
            require_translated({**route,'records':105},reference)

    def test_batched_selection_needs_current_spans_and_matching_draws(self):
        import translated_review as t
        a,b=(14,1,6),(14,2,6)
        for mode in range(7,12):
            self.assertEqual(t.expected(mode)[0][:3],(30,2,12))
        for mode,spans,start,count in ((7,a+b,0,12),(8,a+b,0,6),(9,b+a,6,6),
                                       (10,a+(0,0,0),0,0),(11,a+(13,2,6),0,0)):
            t.require_spans(14,mode,(*spans,start,count))
            for bad in ((*spans,6-start,count),(*spans,start,3),(*spans[:3],0,19,6,start,count)):
                with self.assertRaises(ValueError):
                    t.require_spans(14,mode,bad)
        for mode in (10,11):
            with self.assertRaises(ValueError):
                t.require_trace(mode,31,5,0,t.expected(mode))

    def test_merged_or_split_must_still_cover_the_exact_span(self):
        import translated_review as t
        for mode,first,calls in ((7,21,6),(8,21,5),(9,11,5),(8,23,5),(9,23,5)):
            split=t.expected(mode,first)
            self.assertEqual([r[:3] for r in split[:2]],[(first,2,6),(30,2,6)])
            t.require_trace(mode,31,calls,0,split)
            partial=split.copy()
            partial[1]=(30,2,3,28,40,0,8)
            for bad in (split[1:],split+split[:1],partial):
                with self.assertRaises(ValueError):
                    t.require_trace(mode,31,calls,0,bad)
        with self.assertRaises(ValueError):
            t.require_trace(9,31,5,0,t.expected(8,21))

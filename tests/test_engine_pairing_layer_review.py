"""Protect the distinction between scene changes and failed UI conversions."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))


class RecordedLayers(unittest.TestCase):
    def data(self):
        import layer_survey as ls
        def row(i,flag=0):
            t=i*100
            return ls.Packet(t+1,t+3,t+4,t+5,t+6,t+7,20,18,2,2,2,10,0,
                             1920,1080,8,27,57,33,0,1,i,3 if flag else 1,flag)
        def pose(i,width):
            return dict(frame=i+3,offered=i*100+2,camera=(None,None,(1920-width,30,width,1020,0,0)))
        return ([row(1),row(2),row(3,14),row(4),row(5,14),row(6)],
                [pose(i,1720 if i<3 else 1920) for i in range(2,6)],
                [9,108,208,308,408,508,608])

    def test_single_warmup_and_menu_gaps_are_excluded(self):
        from review_layers import timeline
        a=timeline(*self.data(),10000)
        self.assertEqual((a['combat'],a['through_buffer'],a['single_scene']),(4,4,2))
        self.assertEqual(a['viewport_changes'],1)
        self.assertEqual([x['viewport_changed'] for x in a['exceptions']],[True,False])
        self.assertEqual(a['native_intervals_ms']['n'],3)
        self.assertEqual(a['native_intervals_ms']['worst'],10.)
        self.assertAlmostEqual(a['resolve_to_read_ms']['median'],.1)
        self.assertFalse(a['can_replace'])

    def test_earlier_targets_do_not_hide_a_bad_ending(self):
        from review_layers import timeline
        rows,poses,stamp=self.data()
        rows[2]=rows[2]._replace(matched=0)
        a=timeline(rows,poses,stamp,10000)
        self.assertEqual((a['through_buffer'],a['single_scene']),(3,2))
        self.assertFalse(a['exceptions'][0]['to_buffer'])

    def test_reject_gaps_false_joins_and_changed_identity(self):
        from review_layers import timeline
        rows,poses,stamp=self.data()
        for a,b,c in [(rows,poses,stamp[1:]),(rows,poses,stamp[:3]+[306]+stamp[4:]),
                      (rows,poses[::2],stamp),(rows,poses+[poses[-1]],stamp),
                      (rows,[dict(poses[0],offered=200)]+poses[1:],stamp),
                      (rows,[poses[0],dict(poses[1],frame=15)]+poses[2:],stamp)]:
            with self.assertRaises(ValueError):
                timeline(a,b,c,10000)

    def test_opt_in_gap_review_excludes_unknown_pose_and_cross_gap_latency(self):
        from review_layers import timeline
        rows,poses,stamp=self.data()
        del poses[1]  # Actual B-ink sequence starts at 5, then jumps to 7.
        with self.assertRaises(ValueError):
            timeline(rows,poses,stamp,10000)
        report=timeline(rows,poses,stamp,10000,segments=True)
        self.assertFalse(report['can_replace'])
        self.assertEqual(report['combat'],3)
        self.assertEqual(report['gaps'],[dict(first_frame=6,last_frame=6,first_ordinal=3,last_ordinal=3)])
        a,b=report['segments']
        self.assertEqual(a['first_frame'],5)
        self.assertIsNone(a['native_intervals_ms'])
        self.assertEqual((b['first_frame'],b['last_frame'],b['native_intervals_ms']['n']),(7,8,1))
        self.assertEqual(b['viewport_changes'],0)
        self.assertNotIn('native_intervals_ms',report)

    def test_segmented_review_never_repairs_bad_identity_or_clock(self):
        from review_layers import timeline
        rows,poses,stamp=self.data()
        for bad in ([poses[0],poses[0]],poses[::-1],[poses[0],dict(poses[2],frame=6)],
                    [poses[0],dict(poses[1],frame=7)],[dict(poses[0],offered=200)]):
            with self.assertRaises(ValueError):
                timeline(rows,bad,stamp,10000,segments=True)
        rows[2]=rows[2]._replace(ordinal=222)
        with self.assertRaises(ValueError):
            timeline(rows,[poses[0],poses[-1]],stamp,10000,segments=True)

    def test_projection_uses_view_and_homogeneous_divide(self):
        from review_layers import projected_centres
        camera=((1,0,0,-3),(0,1,0,0),(0,0,1,0),(0,0,0,1))
        lens=((2,0,0,0),(0,3,0,0),(0,0,1,0),(0,0,-1,0))
        def origin(z):
            return dict(owner_epoch=1,model=((1,0,0,7),(0,1,0,1),(0,0,1,z),(0,0,0,1)))
        pose=dict(camera=(camera,lens,None),instances=[origin(-4)])
        self.assertEqual(projected_centres(pose),[(1,2.,.75)])
        pose['instances']=[origin(0)]
        self.assertEqual(projected_centres(pose),[(1,None,None)])

    def test_hidden_pass_checks_the_exposed_colour_and_depth(self):
        import struct
        from review_texture_pass import check_exposure, FRAME
        pixels=bytearray(FRAME)
        offset=(16*64+12)*64
        pixels[offset:offset+64]=struct.pack('<4Bf',255,0,0,255,.6)*8
        check_exposure(pixels,1,0)
        # A stale version of the same resource, or a single wrong depth
        # sample, should fail even though the binding and dimensions match.
        with self.assertRaises(ValueError):
            check_exposure(pixels,1,2)
        pixels[offset+63]^=1
        with self.assertRaises(ValueError):
            check_exposure(pixels,1,0)

    def test_distinguish_transient_target_from_arbitrary_writes(self):
        from layer_tail import Event, secondary
        base=Event('draw',1,(10,),20,(30,))
        extra=Event('draw',1,(30,),0,(40,50),4)
        self.assertEqual(secondary([base,extra,base],10,20),([30],0,0))
        clear=Event('clear colour',1,(30,))
        self.assertEqual(secondary([base,clear,base],10,20),([],1,0))
        for bad in (extra._replace(depth=20),extra._replace(count=6),
                    extra._replace(reads=(10,)),extra._replace(reads=(20,)),
                    extra._replace(writes=(0,)),extra._replace(reads=(0,))):
            self.assertEqual(secondary([base,bad,base],10,20),([],0,1))
        self.assertEqual(secondary([base,extra,base._replace(reads=(90,))],10,20),([],0,1))
        self.assertEqual(secondary([base,extra,clear,base],10,20),([],1,1))

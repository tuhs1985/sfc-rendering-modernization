"""Independent reference checks for the isolated native-layer feasibility probe."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))


class NativeLayers(unittest.TestCase):
    def test_recorded_effect_order_requires_same_view_epoch_and_present(self):
        from survey_order import summarize
        def draw(index,opaque=False,target=1):
            return (index,(42,15),(target,5),1,'opaque' if opaque else 'additive')
        report=summarize([[draw(1),draw(2,True),draw(3),draw(4,True)],
                          [draw(5),draw(6,True,2)], [draw(7)], [draw(8,True)]],{1,3,5,7})
        self.assertEqual(report['sampled_followed_on_context'],3)
        self.assertEqual(report['sampled_followed_on_same_views'],2)
        self.assertEqual(report['frames_with_interleave'],1)
        self.assertEqual(report['max_following_opaque'],2)
        self.assertEqual(report['frames'],4)
        self.assertRaises(ValueError,summarize,[[draw(1,True)]],{1})
        self.assertRaises(ValueError,summarize,[[draw(1)]],{1,2})

    def test_recorded_effect_order_excludes_unknown_and_unbound_targets(self):
        from survey_order import summarize
        rows=[(i,(1,1),None,1,'opaque' if i%2==0 else 'additive') for i in (1,2,3,4)]
        report=summarize([rows],{1})
        self.assertEqual(report['sampled_followed_on_context'],1)
        self.assertEqual(report['sampled_followed_on_same_views'],0)
        self.assertEqual(report['frames_with_interleave'],0)

    def test_target_slots_ignore_null_bindings_and_track_depthless_tail(self):
        from survey_order import summarize
        effect=(1,1,(20,0,0,0,42),1,'additive')
        dual=(2,1,(21,22,0,0,0),2,'other')
        single=(3,1,(24,0,0,0,0),1,'other')
        for last,expected in [(single,1),((3,1,None,1,'other'),0),((3,1,(24,42),1,'other'),0)]:
            report=summarize([[effect,dual,last]],{1})
            self.assertEqual(report['dual_then_single_tail'],expected)
            self.assertEqual(report['sampled_before_tail'],expected)

    @staticmethod
    def versioned_fixture():
        import struct
        from paired_layers import sdk_manifest,EVENT
        manifest=list(sdk_manifest())
        raw,versions=bytearray(),bytearray()
        for row in manifest:
            if row[0]==3:
                versions.extend(struct.pack('<8f',*(c/255 for c in row[2:6]),row[6]/8,0,0,0))
                row=(3,1,0,0,0,0,len(versions)//32,0,0)
            raw.extend(EVENT.pack(*row))
        return manifest,raw,versions

    def test_zero_length_updates_need_exact_ordered_gpu_data(self):
        from paired_layers import sdk_check,EVENT
        manifest,raw,versions=self.versioned_fixture()
        self.assertEqual(sdk_check(raw,versions)['unsized_updates'],880)
        for bad in (b'',versions[:-1],versions+b'0',versions[32:]+versions[:32]):
            self.assertRaises(ValueError,sdk_check,raw,bad)
        for i in (0,16,31,len(versions)-1):
            corrupt=versions.copy()
            corrupt[i]^=1
            self.assertRaises(ValueError,sdk_check,raw,corrupt)
        n=next(i for i,r in enumerate(manifest) if r[0]==3)
        for i in range(1,9):
            corrupt=raw.copy()
            corrupt[n*EVENT.size+4*i]^=1
            self.assertRaises(ValueError,sdk_check,corrupt,versions)

    def test_callback_branch_cannot_pass_by_observing_application_copies(self):
        from paired_layers import sdk_check,EVENT
        manifest,raw,versions=self.versioned_fixture()
        self.assertRaises(ValueError,sdk_check,raw,versions,True)
        for i,row in enumerate(manifest):
            if row[0] in (1,2) and row[1]==2:
                raw[i*EVENT.size]+=6
        self.assertRaises(ValueError,sdk_check,raw,versions)
        result=sdk_check(raw,versions,True)
        self.assertEqual(result['callbacks'],2240)
        self.assertEqual(result['draw']+result['indexed'],880)
        self.assertEqual(result['private_draws'],640)
        i=next(i for i,row in enumerate(manifest) if row[:2]==(2,2))
        for j in (0,1,2):
            corrupt=raw.copy()
            corrupt[i*EVENT.size+4*j]^=1
            self.assertRaises(ValueError,sdk_check,corrupt,versions,True)

    def test_native_sdk_trace_requires_unchanged_draws_and_updates(self):
        from paired_layers import sdk_check,EVENT
        manifest,raw,versions=self.versioned_fixture()
        result=sdk_check(raw,versions)
        self.assertEqual(result['updates'],880)
        self.assertEqual(result['indexed']+result['draw'],1520)
        self.assertEqual(result['copies'],320)
        self.assertEqual(result['clears'],160)
        for tag in (1,2,3,4,5,6):
            i=next(i for i,r in enumerate(manifest) if r[0]==tag)
            a=i*EVENT.size
            with self.assertRaises(ValueError):
                sdk_check(raw[:a]+raw[a+EVENT.size:],versions)
        # A changed scissor or dropped sample should invalidate the proof
        # even when display colours happen to be identical.
        i=next(i for i,r in enumerate(manifest) if r[0]==2)
        for field in (1,2,3,7,8):
            broken=bytearray(raw)
            broken[i*EVENT.size+field*4]^=1
            self.assertRaises(ValueError,sdk_check,broken,versions)
        self.assertRaises(ValueError,sdk_check,raw+b'1',versions)

    def test_unchanged_full_image_does_not_certify_the_draw_history(self):
        from paired_layers import branch_samples
        def branch(remove,skip,shift):
            return branch_samples(False,0,shift,remove,skip)
        self.assertEqual(branch(False,False,0),branch(False,True,0))
        self.assertNotEqual(branch(True,False,0),branch(True,True,0))
        self.assertNotEqual(branch(False,False,2),branch(False,True,2))
        self.assertEqual(branch(False,False,0)[2,12,0][-1],.5)
        self.assertEqual(branch(False,False,-1)[2,12,0][-1],1.)

    def test_mirrored_state_must_be_complete_and_current(self):
        from paired_layers import BRANCHES,STAMP,PIXEL,branch_samples,verify_branch
        raw=bytearray()
        for n,(inset,history,shift,omit,missing) in enumerate(BRANCHES,1):
            mask=1023-(16 if missing else 0)
            raw.extend(STAMP.pack(n,inset,history,shift,omit,mask,10-3*omit-missing,1-missing))
            native=branch_samples(inset,history,shift,False,False)
            side=branch_samples(inset,history,shift,omit,missing)
            for layer in native,side,native if missing else side:
                for v in layer.values():
                    raw.extend(PIXEL.pack(*v))
        proof=verify_branch(raw)
        self.assertEqual(proof['branches'],len(BRANCHES))
        self.assertEqual(proof['rejected'],len(BRANCHES)//2)
        self.assertGreater(proof['invisible_omissions'],0)
        self.assertEqual(proof['failed_recoveries'],0)
        for offset in (0,12,20,28,STAMP.size,len(raw)-1):
            changed=raw.copy()
            changed[offset]^=1
            self.assertRaises(ValueError,verify_branch,changed)
        for changed in (raw[:-1],raw+b'1'):
            self.assertRaises(ValueError,verify_branch,changed)

    def test_same_final_and_depth_can_hide_different_contributions(self):
        from paired_layers import reference
        for small in (False,True):
            for kind in ('pre','solid','native'):
                self.assertEqual(reference(small,0,kind),reference(small,1,kind))
            open_a=reference(small,0,'exposed')
            open_b=reference(small,1,'exposed')
            self.assertNotEqual(open_a,open_b)
            # x=3 changes the hidden draw, x=5 changes the blend over the background.
            self.assertEqual(open_a[2,3,0],(48,48,96,255,1.))
            self.assertEqual(open_b[2,3,0],(144,48,96,255,1.))
            self.assertEqual(open_a[2,5,0],(64,48,96,255,1.))
            self.assertEqual(open_b[2,5,0],(64,32,64,255,1.))

    def test_depth_samples_and_ui_order_matter(self):
        from paired_layers import reference
        full=reference(False,0,'native')
        self.assertEqual(full[2,2,0],(32,48,48,255,.125))
        self.assertEqual(full[2,3,0],(0,0,0,255,.5))
        self.assertEqual(full[2,9,0],(24,60,120,255,.25))
        self.assertEqual(full[2,12,0][-1],.5)
        self.assertEqual(full[2,13,0][-1],1.)
        self.assertEqual(full[2,12,1][-1],1.)
        self.assertNotEqual(reference(False,0,'wrong')[2,7,0],reference(False,0,'exposed')[2,7,0])
        self.assertEqual(reference(True,0,'native')[1,4,0],(0,48,96,255,1.))

    def test_independent_oracle_rejects_altered_hud_hidden_depth_or_recovery(self):
        from paired_layers import reference,verify,CASES
        frames={key:reference(*key) for key in CASES}
        self.assertEqual(verify(frames)['matching_complete_sources'],2)
        for kind,index in [('native',(2,7,0)),('pre',(2,2,0)),('ordered',(2,5,0)),('recovery',(1,7,2))]:
            f=frames[False,0,kind].copy()
            f[index]=(17,31,56,255,.25)
            with self.assertRaises(ValueError):
                verify({**frames,(False,0,kind):f})
        frames.pop((True,0,'solid'))
        self.assertRaises(ValueError,verify,frames)

    def test_no_truncated_or_appended_capture(self):
        from paired_layers import decode
        for raw in (b'',b'z'*55,b'z'*900000):
            self.assertRaises(ValueError,decode,raw)

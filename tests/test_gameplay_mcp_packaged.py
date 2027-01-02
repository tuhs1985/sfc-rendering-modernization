"""Read-only correlation of actual, retained x86 marker and packaged UE input evidence."""
import base64
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools/ue_wrapper'),str(ROOT/'tools/ue_wrapper/pairing')]
from gameplay_mcp import catalog, packaged
from gameplay_mcp.client import Client


class Source(unittest.TestCase):
    def test_unambiguous_ordinal(self):
        self.assertIn('packaged-first',catalog.APPROVED)
        self.assertFalse(set(catalog.APPROVED['packaged-first'].required()) & {'manifest.json','screen.png'})


@unittest.skipUnless((ROOT/'artifacts/engine-pairing/session/20261231-093032-292567-first/session.json').exists(),
                     'Private earlier packaged fixture required')
class Review(unittest.TestCase):
    def test_fresh_peer_returns_original_click_patches_and_confirmations(self):
        import pointer_review as pr
        from PIL import Image
        from presenter_test import POINTS,CORNERS
        run,files = catalog.snapshot('packaged-first')
        raw = files['user/Saved/pointer.bin']
        self.assertEqual(pr.verify_fixture(raw,POINTS+CORNERS,lambda i:files[f'corners-{i}.rgba']),8)
        with Client() as c:
            info=c.call('open_recording',source='packaged-first')
            session=info['session']
            report=c.call('get_trial_report',session=session)
            self.assertEqual(report['delivery']['markers'],108)
            self.assertEqual(report['delivery']['repeats'],527)
            self.assertFalse(report['mcp_commands'])
            self.assertIsNone(report['mission'])
            self.assertEqual(report['delivery']['unresolved'],0)
            self.assertEqual([x['seen'] for x in report['points']],[19,35,50,65,94,97,100,103])
            self.assertEqual([x['marked_response'] for x in report['points']],[21,36,51,66,96,99,102,105])
            for j,(event,rgb) in enumerate(pr.capture_rows(raw)):
                source=event['source']
                value=c.request('tools/call',dict(name='get_game_frame',arguments=dict(session=session,image=source)))
                patch=value['structuredContent']
                self.assertEqual(patch['pixels'],'patch')
                self.assertEqual(patch['origin'],event['origin'])
                self.assertEqual(patch['marked_response'],report['points'][j]['marked_response'])
                self.assertEqual(patch['point'],event['native'])
                self.assertEqual(patch['image'],source)
                encoded,=[x['data'] for x in value['content'] if x['type']=='image']
                tile=Image.open(io.BytesIO(base64.b64decode(encoded,validate=True)))
                self.assertTrue(tile.convert('RGB').tobytes()==rgb.tobytes())
            self.assertIsNone(c.call('get_game_frame',session=session,image=21)['pixels'])
            self.assertEqual(c.call('get_game_frame',session=session,image=109)['status'],'unavailable')
            self.assertEqual(c.call('get_camera',session=session,frame=19)['status'],'unavailable')
            self.assertEqual(c.call('get_visible_ships',session=session,frame=19)['status'],'unavailable')

    def test_mixed_clock_wrong_location_and_wrong_presentation_rejected(self):
        run,files = catalog.snapshot('packaged-first')
        for key,offset in [('user/Saved/pointer.bin',48),('user/Saved/pointer.bin',36),
                           ('delivery.bin',120),('image-timing.bin',54),('corners-97.rgba',192*4+25)]:
            modified = bytearray(files[key])
            modified[offset] ^= 1
            with self.assertRaises(ValueError,msg=(key,offset)):
                packaged.review({**files,key:bytes(modified)})

"""The cursor tip, native client point, and forwarded click are distinct measurements."""
import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
from pointer_review import locate, classify, capture_rows, verify_fixture, HEADER, SIDE, LIMIT, MAGIC


class TestCursor(unittest.TestCase):
    def setUp(self):
        self.rgb=np.random.default_rng(72).integers(0,256,(32,32,3),dtype=np.uint8)
        self.mask=np.zeros((32,32),dtype=bool)
        self.mask[1:24,3:17]=True
        self.shape=('test',self.rgb,self.mask,(3,6))
        self.image=np.zeros((SIDE,SIDE,3),dtype=np.uint8)

    def test_real_hotspot_and_black_background(self):
        self.image[5:37,80:112][self.mask]=self.rgb[self.mask]
        found=locate(self.image,[self.shape])
        self.assertEqual(found['tip'],[83,11])
        self.assertEqual(found['kind'],'test')
        self.assertIsNone(locate(self.image,[]))

    def test_reject_partial_or_ambiguous(self):
        self.assertIsNone(locate(self.image,[self.shape]))
        for y in (20,90):
            self.image[y:y+32,48:80]=self.rgb
        self.assertIsNone(locate(self.image,[self.shape]))

    def test_still_samples_required_and_do_not_fit_an_unverified_translation(self):
        base={'delta':[0,-30],'stable':True,'frame_match':True,'point':[26,55]}
        self.assertEqual(classify([base]*4)['status'],'too little spread')
        rows=[dict(base,point=[150,100+i*150]) for i in range(6)]
        self.assertEqual(classify(rows)['status'],'stable translation')
        self.assertEqual(classify([dict(r,stable=False) for r in rows])['status'],'too few samples')
        self.assertEqual(classify([dict(r,frame_match=False) for r in rows])['status'],'too few samples')
        self.assertEqual(classify([dict(r,delta=[0,-5*i]) for i,r in enumerate(rows)])['status'],'variable')
        self.assertEqual(classify([dict(r,delta=[0,0]) for r in rows])['status'],'aligned')

    def test_incomplete_unknown_or_oversize_capture_rejected(self):
        raw=bytes(HEADER.size+SIDE*SIDE*4)
        for data in [raw[:-1],raw,raw*(LIMIT+1)]:
            with self.assertRaises(ValueError):
                list(capture_rows(data))

    def test_distinguish_a_moved_client_from_a_bad_hotspot(self):
        rows=[]
        for i in range(5):
            x,y=(501,110+150*i)
            dx,dy=(-10,-33) if i else (0,0)
            rows.append(dict(point=[x,y],native=[x+dx,y+dy],routed=[x,y],tip=[x+dx,y+dy],
                             delta=[dx,dy],client_offset=[dx,dy],frame_match=True,stable=True))
        s=classify(rows)
        self.assertEqual(s['status'],'variable')
        self.assertEqual(s['exact_native_tips'],5)
        self.assertEqual(s['exact_routed_tips'],1)
        self.assertEqual(s['client_origins'],[[0,0],[-10,-33]])
        self.assertEqual(classify([dict(v,routed=v['native']) for v in rows])['exact_routed_tips'],5)
        self.assertNotIn('exact_native_tips',classify([dict(v,stable=False) for v in rows]))

    def test_marker_roi_and_exact_click_identity(self):
        from proof import reference
        frame=np.frombuffer(reference(1920,1080,0),np.uint8).reshape(1080,1920,4)
        meta=(MAGIC,1,87,1,550,3,3,400,12,124,108,220,108,220,108,220,0,0,1920,1080,1920,1080,96,96)
        raw=HEADER.pack(*meta)+frame[124:124+SIDE,12:12+SIDE].tobytes()
        self.assertEqual(verify_fixture(raw,[(108,220)]),1)
        with self.assertRaises(ValueError):
            verify_fixture(raw,[(108,240)])
        with self.assertRaises(ValueError):
            verify_fixture(raw[:-8]+bytes(8),[(108,220)])

    def test_upper_click_uses_same_native_frame_including_the_overlay(self):
        from proof import reference
        frame=np.frombuffer(reference(1920,1080,0),np.uint8).reshape(1080,1920,4)
        top=np.hstack((frame[:SIDE,:SIDE],frame[:SIDE,-SIDE:]))[:,:,[2,1,0,3]].copy()
        top[24,300,:3]=[11,23,99]
        meta=(MAGIC,1,28,1,550,3,3,400,1728,0,1919,0,1919,0,1919,0,0,0,1920,1080,1920,1080,96,96)
        pack=lambda:HEADER.pack(*meta)+top[:,SIDE:].tobytes()
        actual=pack()
        sample={3:top.tobytes()}
        self.assertEqual(verify_fixture(actual,[(1919,0)],sample.get),1)
        for native in (lambda _:None, lambda _:bytes(1), lambda _:bytes(top.nbytes)):
            with self.assertRaises(ValueError):
                verify_fixture(actual,[(1919,0)],native)
        top[24,300,1]^=1
        with self.assertRaises(ValueError):
            verify_fixture(pack(),[(1919,0)],sample.get)
        # A wrong underlying pattern in both images must still fail.
        top[171,320,2]^=1
        with self.assertRaises(ValueError):
            verify_fixture(pack(),[(1919,0)],lambda _:top.tobytes())

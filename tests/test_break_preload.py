import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'src/assets'),str(root/'src/rendering/ue')]
from break_preload import definitions


class BreakPreloadTests(unittest.TestCase):
    def setUp(self):
        self.asset=SimpleNamespace(content='a'*64,groups=[
            (0,35,'ships/a.bmp','1'*64,'ships/ai.bmp','2'*64,'role'),
            (1,3,'ships/b.bmp','3'*64,None,None,'role')])
        self.parent=dict(groups=[dict(group=i,primary=row[2]) for i,row in enumerate(self.asset.groups)],
                         images={},ue_image_pack=dict(version=1))
        self.compiled=dict(points=[],pieces=[dict(geometry='b'*64,corners=[],damage_uv=[],
                            materials=[(0,5,'b',None,[0,1,2]),(1,37,'a','ai',[3,4,5])])])

    def make(self):
        return next(definitions(self.compiled,self.parent,self.asset,dict(asset={},session='s')))

    def test_reordered_brk_materials_reuse_parent_images(self):
        _,body=self.make()
        self.assertEqual([g['primary'] for g in body['groups']],['ships/b.bmp','ships/a.bmp'])
        self.assertEqual(body['ue_image_pack']['parent_content'],self.asset.content)
        self.assertNotIn('ue_surface_damage',body)
        self.assertNotIn('parent_content',self.parent['ue_image_pack'])

    def test_changed_image_cannot_match_old_content(self):
        before,_=self.make()
        self.asset.groups[1]=(1,3,'ships/b.bmp','4'*64,None,None,'role')
        self.assertNotEqual(before,self.make()[0])

    def test_missing_or_ambiguous_parent_refuses_preload(self):
        self.asset.groups.append((2,3,'other/b.bmp','5'*64,None,None,'role'))
        with self.assertRaises(ValueError):
            self.make()
        self.asset.groups=self.asset.groups[:1]
        with self.assertRaises(KeyError):
            self.make()

"""Real MOD files and wire packets. Vary independent owner, source and content."""
from pathlib import Path
from struct import pack, pack_into
import json
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/p) for p in ('src/rendering/ue','src/transport','src/assets','src/runtime')]
import enhancement_store as store
import prepared_geometry as geo
import prepared_materials
from source_reader import SourceReader
from tests.test_model_inspector import model

MODEL = 'assets/models/test/test.mod'
BRK = MODEL.replace('.mod', '_brk.mod')
HULL = 'assets/models/test/hull.bmp'
GLOW = 'assets/models/test/glow.bmp'


def packet(*, x=1, epoch=7, piece=False, flags=33, name=None, first=0, span=1):
    h = [0]*64
    h[:2]=[0x314d4653,1]
    h[4]=epoch
    h[6]=5
    h[10]=12
    h[12]=13
    h[13]=0x42e55d
    h[16:20]=[3,1,3,1]
    h[29]=1
    points = pack('<9f',0,0,0,x,0,0,0,0,1)
    polys = pack('<9I',3,0,0,0,0,0,0,0,0)
    corners = b''.join(pack('<I5fI',i,0,1,0,i*.25,.125,0) for i in range(3))
    group = pack('<10I',0,flags,0,0,0,0,1,0,2,5)
    extra = {}
    if piece:
        h[4] |= 0x80000000
        h[8],h[13],h[14],h[20] = 9,0x42ea92,0x1000+4*first,1
        extra.update(break_piece=dict(schema='sfc.break.piece.v1', owner_epoch=h[4],parent_owner_epoch=6,
                      index=0,piece_count=1,first=first,count=1,total=first+1,primary_base=0x1000),
                     break_damage=dict(schema='sfc.break.damage.v1',owner_epoch=h[4],family=0,level=2))
    bodies=points+polys+corners+group
    h[2]=256+len(bodies)
    data=bytearray(pack('<64I',*h)+bodies)
    pack_into('<f',data,27*4,span)
    checksum=2166136261
    for v in data:
        checksum=((checksum^v)*16777619)&0xffffffff
    pack_into('<I',data,12,checksum)
    refs = dict(model_filename=name or (BRK if piece else MODEL),status=1,packet_fnv1a=checksum,
                owner_epoch=h[4],model=12,source=13,frame=5,resources=[dict(id=1,filename=HULL),
                dict(id=2,filename=GLOW)],groups=[dict(group=0,flags=flags,primary=1,secondary=2,
                primary_name_offset=0,secondary_name_offset=5)], **extra)
    return h[4],bytes(data),store.encode(refs)


class PreparedGeometry(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.game=Path(folder.name)
        self.wrapper=self.game/'SFCUE'
        self.wrapper.mkdir()
        self.library=store.Library(self.wrapper)
        (self.game/MODEL).parent.mkdir(parents=True)
        for name in (MODEL,BRK):
            (self.game/name).write_bytes(model())
        for name in (HULL,GLOW):
            Image.new('RGB',(2,2),'white').save(self.game/name)
        with self.library.build() as b:
            for name in (MODEL,BRK):
                geo.prepare(b,self.game,name)
            b.publish()

    def reader(self, enabled=True):
        service=prepared_materials.open_selected(self.wrapper) if enabled else None
        receiver=NS(retain_assets=False,break_models=True,name='Local\\SFCBridge_'+'a'*32)
        reader=SourceReader(receiver,self.game,12,enhancements=service)
        self.addCleanup(reader.close)
        return reader

    def test_image_appearance_and_removal_dont_rebuild_or_stale_the_model(self):
        path=self.game/HULL
        data=path.read_bytes()
        path.unlink()
        with self.library.build() as b:
            levels,hit=geo.prepare(b,self.game,MODEL)
            self.assertTrue(hit)
            self.assertEqual('missing',levels[0]['materials'][0]['diffuse']['status'])
            b.publish()
        path.write_bytes(data)
        with self.library.build() as b:
            levels,hit=geo.prepare(b,self.game,MODEL)
            self.assertTrue(hit)
            self.assertEqual('resolved',levels[0]['materials'][0]['diffuse']['status'])

    def test_original_and_rebound_meshes_match_transfers_without_conversion(self):
        reader=self.reader()
        for p in (packet(),packet(epoch=10),packet(piece=True),packet(piece=True,epoch=33)):
            expected=self.reader(False)._prepare_transfer(*p)
            with patch('mesh_decode._decode_arrays',side_effect=AssertionError('converted again')), \
                    patch('source_reader.projected_uv',side_effect=AssertionError('projected again')):
                actual=reader._prepare_transfer(*p)
            self.assertEqual(actual[0],expected[0])
            self.assertEqual(actual[2].content,expected[2].content)
            self.assertEqual(actual[2].damage_uv,expected[2].damage_uv)
            self.assertEqual(actual[2].corners,expected[2].corners)
            self.assertEqual(actual[1]['header'],expected[1]['header'])
            self.assertEqual(actual[1].get('piece'),expected[1].get('piece'))
            self.assertEqual(actual[2].indices_by_group,((0,(0,1,2)),))

    def test_mismatch_never_satisfies_live_geometry_or_binding(self):
        r=self.reader()
        for args in [dict(x=1.1),dict(flags=35),dict(name='assets/models/other/ship.mod'),
                     dict(piece=True,first=1),dict(span=30)]:
            p=packet(**args)
            live=r._prepare_transfer(*p)[2]
            self.assertEqual(live.content,self.reader(False)._prepare_transfer(*p)[2].content)
            self.assertFalse(live.indices_by_group)
        self.assertEqual(0,r.enhancements.counts['hit.mesh'])
        self.assertEqual(0,r.enhancements.counts['hit.piece'])

    def test_missing_breakup_keeps_intact_and_changed_model_is_not_reused(self):
        (self.game/BRK).unlink()
        self.assertFalse(self.reader()._prepare_transfer(*packet(piece=True))[2].indices_by_group)
        self.assertTrue(self.reader()._prepare_transfer(*packet())[2].indices_by_group)
        original=geo.inspection(prepared_materials.open_selected(self.wrapper),self.game,MODEL)
        self.assertEqual(3,len(original['corners']))
        raw=bytearray((self.game/MODEL).read_bytes())
        raw[10]=42
        (self.game/MODEL).write_bytes(raw)
        self.assertFalse(self.reader()._prepare_transfer(*packet())[2].indices_by_group)
        self.assertIsNone(geo.inspection(prepared_materials.open_selected(self.wrapper),self.game,MODEL))

    def test_no_caching_owner_checksum_reference_or_break_authority(self):
        r=self.reader()
        owner,raw,refs=packet(piece=True)
        r._prepare_transfer(owner,raw,refs)
        for p in [(owner-1,raw,refs),(owner,raw[:-1]+b'!',refs),
                  (owner,raw,store.encode(dict(json.loads(refs),owner_epoch=9))),
                  (owner,raw,store.encode(dict(json.loads(refs),break_piece=None)))]:
            with self.assertRaises(ValueError):
                r._prepare_transfer(*p)

    def test_nonfinite_or_invalid_packet_is_still_rejected(self):
        with self.assertRaises(ValueError):
            self.reader()._prepare_transfer(*packet(x=float('nan')))

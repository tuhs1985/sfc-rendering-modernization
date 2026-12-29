"""Compact player storage, legacy reads and estimation without a running game."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
import prepare_enhancements as worker
import prepared_materials as materials
import damage_lookup as lookup
import damage_library as lib
import library_cards as cards


class StorageTests(unittest.TestCase):
    def test_single_channel_is_reversible(self):
        pixels=bytes(c for v in range(256) for c in (v,v,v,255))
        raw,info=materials.pack_roughness(pixels,dict(width=16,height=16))
        self.assertEqual(raw,bytes(range(256)))
        self.assertEqual(materials.unpack_roughness(raw,info),pixels)
        for other in (pixels[:-1]+b'\x01',b'\x01'+pixels[1:]):
            self.assertEqual(materials.pack_roughness(other,{}),(other,{}))
        self.assertEqual(materials.unpack_roughness(pixels,{}),pixels)
        with self.assertRaises(ValueError):
            materials.unpack_roughness(raw[:-1],info)

    def test_sheet_identity_and_legacy(self):
        header=lib.encode([['stamp',1,1,[[256,256,'1'*64]]*3]])
        pack=SimpleNamespace(header=header,parts=[bytes(256*256*32*3)])
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t)
            sheet='a'*64
            ref=cards.Pack.store(pack,folder,planes=sheet)
            self.assertLess((folder/(ref+'.pack')).stat().st_size,1024)
            self.assertEqual(lookup.card_header(folder,ref,sheet),header)
            with self.assertRaises(ValueError):
                lookup.card_header(folder,ref,'b'*64)
            old=cards.Pack.store(pack,folder)
            self.assertEqual(lookup.card_header(folder,old,sheet),header)
            (folder/(ref+'.pack')).write_bytes(header)
            with self.assertRaises(ValueError):
                lookup.card_header(folder,ref,sheet)

    def test_station_has_one_original_and_no_custom_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            game=Path(tmp)
            path='assets/models/st/st.mod'
            (game/path).parent.mkdir(parents=True)
            (game/path).write_bytes(b'x')
            wrapper=game/'SFCUE'
            wrapper.mkdir()
            estimates=[worker.estimate(game,{path:1},n,custom,wrapper)['estimate_bytes']
                       for n,custom in [(1,False),(2,True),(4,True)]]
            self.assertEqual(len(set(estimates)),1)

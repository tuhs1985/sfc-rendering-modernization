"""Offline UE source checksum and sealed-frame tests. No game or GPU required."""
from pathlib import Path
import struct
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/rendering/ue'))
from source_reader import SourceReader
import multi_scene as wire
from owner_rebind import fnv

FCA = ROOT/'artifacts/alpha/qualification-inputs/private-fca-20261108/gate/LIVE-SCENE-001-asset-1.bin'
DLL = ROOT/'artifacts/d3d9-proof/mesh-checksum/mesh_checksum.dll'


class Frame:
    def __init__(self):
        self.guard = 2
        self.torn = False
        self.raw = bytearray(wire.FRAME_BYTES)
        struct.pack_into('<QQ4I', self.raw, 0, 10, 20, 3, 41, 7, 1)
        row = [0]*96
        row[1:8] = [41, 3, 0, 1, 12, 13, 7]
        row[48], row[94] = 1, 10
        struct.pack_into('<96I', self.raw, 32, *row)
        struct.pack_into('<6f', self.raw, 32+83*4, 0, 0, 800, 600, 400, 300)
        struct.pack_into('<Q', self.raw, len(self.raw)-8, fnv(self.raw[:-8]))

    def read(self, offset, size):
        if offset == wire.OFFSET:
            return struct.pack('<16I', wire.MAGIC, 3, wire.STORE_BYTES, 42,
                               *([0xaaaaaaaa]*4), *([0]*8))
        if offset == wire.OFFSET+36:
            return struct.pack('<I', 3)
        base = wire.OFFSET+64+3*wire.FRAME_SLOT
        if offset == base:
            return struct.pack('<I', self.guard)
        if offset != base+8 or size != wire.FRAME_BYTES:
            raise AssertionError('Unexpected source read')
        if self.torn:
            self.guard += 2
        return bytes(self.raw)


def reader(channel=None, breaks=False):
    return SourceReader(NS(retain_assets=False, name='Local\\SFCBridge_'+'a'*32,
                           channel=channel, break_models=breaks), ROOT, 42)


class NativeChecksums(unittest.TestCase):
    def test_break_enabled_reader_preserves_large_intact_mesh_budget(self):
        import json
        from break_scene import decode_runtime_mesh
        from mesh_decode import STRIDE
        triangles=18000
        h=[0]*64
        h[:2]=[0x314d4653,1];h[4]=41;h[6]=3;h[10]=12;h[12]=13;h[13]=0x0042e55d
        h[16:20]=[3,triangles,triangles*3,1]
        points=struct.pack('<9f',0,0,0,1,0,0,0,1,0)
        polygons=b''.join(struct.pack('<9I',3,0,0,0,0x3f800000,0,i*3,0,0) for i in range(triangles))
        face=b''.join(struct.pack('<I5fI',i,0,0,1,i==1,i==2,0) for i in range(3))
        group=[0,9,0,0,0,0,1,0,0,0]
        h[2]=256+len(points)+len(polygons)+len(face)*triangles+40
        raw=bytearray(struct.pack('<64I',*h)+points+polygons+face*triangles+struct.pack('<10I',*group))
        checksum=2166136261
        for byte in raw:checksum=((checksum^byte)*16777619)&0xffffffff
        struct.pack_into('<I',raw,12,checksum)
        refs=json.dumps(dict(status=1,packet_fnv1a=checksum,owner_epoch=41,frame=3,model=12,source=13,
                             groups=[dict(group=0,flags=9,primary=1,secondary=0,primary_name_offset=0,secondary_name_offset=0)])).encode()
        self.assertGreater(len(raw),STRIDE)
        with self.assertRaisesRegex(ValueError,'Packet byte bound'):
            decode_runtime_mesh(bytes(raw),refs,allow_break=True)
        target=reader(breaks=True)
        helper=NS(asset_identity=fnv,calculate=Mock(side_effect=AssertionError('Large packet reached legacy accelerator')))
        with patch.dict(sys.modules,mesh_checksum=helper):target.enable_native_checksums()
        with patch.object(target,'_prepare_decoded',return_value='asset'):
            _,data,asset=target._prepare_worker_transfer(41,bytes(raw),refs)
        helper.calculate.assert_not_called()
        self.assertEqual(data['header'][2],len(raw));self.assertEqual(len(data['corners']),triangles*3)
        self.assertEqual(asset,'asset')

    def test_default_frame_and_callback_keep_same_wire(self):
        channel = Frame()
        expected = wire.frame_snapshot(channel)
        self.assertEqual(expected, (3, (41, 12, 13, 7), bytes(channel.raw)))
        digest = Mock(side_effect=fnv)
        self.assertEqual(wire.frame_snapshot(channel, checksum=digest), expected)
        digest.assert_called_once_with(bytes(channel.raw[:-8]))
        self.assertEqual(wire.frame_snapshot(channel, include_identities=False)[1], ())
        self.assertIsNone(wire.frame_snapshot(channel, 4))

    def test_torn_or_corrupted_frame_rejected(self):
        channel = Frame()
        digest = Mock(side_effect=fnv)
        channel.torn = True
        self.assertIsNone(wire.frame_snapshot(channel, checksum=digest))
        digest.assert_not_called()
        channel.torn = False
        channel.raw[-9] ^= 1
        self.assertIsNone(wire.frame_snapshot(channel, checksum=digest))
        self.assertIsNone(wire.frame_snapshot(channel))

    def test_warm_once_and_use_sealed_anchor(self):
        channel = Frame()
        target = reader(channel)
        helper = NS(asset_identity=Mock(side_effect=fnv), calculate=Mock())
        with patch.dict(sys.modules, mesh_checksum=helper):
            target.enable_native_checksums()
            target.enable_native_checksums()
            helper.asset_identity.assert_called_once()
            snapshot = target.snapshot(owners_observed=True)
            self.assertEqual((snapshot['anchor'], snapshot['anchor_revision']), (41, 7))
            self.assertEqual(helper.asset_identity.call_count, 2)
            self.assertIsNone(target.snapshot(owners_observed=True))

    def test_failed_verification_installs_neither_callback(self):
        for digest in (Mock(side_effect=ValueError('Bad receipt')), Mock(return_value=0)):
            target = reader()
            with patch.dict(sys.modules, mesh_checksum=NS(asset_identity=digest, calculate=Mock())):
                with self.assertRaises(ValueError):
                    target.enable_native_checksums()
            self.assertIsNone(target._mesh_checksum)
            self.assertIsNone(target._frame_checksum)

    def test_large_negotiated_mesh_keeps_python_path(self):
        target = reader()
        helper = NS(asset_identity=fnv, calculate=Mock())
        with patch.dict(sys.modules, mesh_checksum=helper):
            target.enable_native_checksums()
        with patch('live_scene.decode_mesh', side_effect=ValueError('decoder reached')) as decode:
            for size, expected in ((2**21, helper.calculate), (2**21+1, None)):
                with self.assertRaisesRegex(ValueError, 'decoder reached'):
                    target._prepare_worker_transfer(41, bytes(size), b'{}')
                self.assertIs(decode.call_args.kwargs['checksum'], expected)
                self.assertEqual(decode.call_args.kwargs['max_bytes'], target.asset_budget.mesh_bytes)

    @unittest.skipUnless(DLL.is_file() and FCA.is_file(), 'Private saved FCA and native DLL required')
    def test_verified_native_saved_mesh_and_frame_parity(self):
        channel = Frame()
        target = reader(channel, breaks=True)
        packet, refs = FCA.read_bytes(), FCA.with_suffix('.json').read_bytes()
        self.assertEqual(len(packet), 808892)
        owner = struct.unpack_from('<I', packet, 16)[0]
        with patch.object(target, '_prepare_decoded', return_value=None):
            expected = target._prepare_worker_transfer(owner, packet, refs)
            target.enable_native_checksums()
            self.assertEqual(target._prepare_worker_transfer(owner, packet, refs), expected)
            bad = packet[:-1]+bytes([packet[-1]^1])
            with self.assertRaisesRegex(ValueError, 'Mesh checksum'):
                target._prepare_worker_transfer(owner, bad, refs)
        self.assertEqual(wire.frame_snapshot(channel, checksum=target._frame_checksum),
                         wire.frame_snapshot(channel))
        channel.raw[-9] ^= 1
        self.assertIsNone(wire.frame_snapshot(channel, checksum=target._frame_checksum))


if __name__ == '__main__':
    unittest.main()

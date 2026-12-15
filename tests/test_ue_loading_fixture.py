"""Offline model-loading replay checks. No UE, GPU or game process."""
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools/ue_wrapper'))
import compare_model_load as replay
from asset_stream import SLOT_BYTES


class Channel:
    def __init__(self):
        self.headers = {}
        self.commits = 0

    def read(self, offset, size):
        if offset == replay.native_gate.OFFSET:
            return struct.pack('<I', self.commits) + bytes(252)
        return self.headers.get(offset, bytes(size))[:size]

    def write(self, offset, data):
        if offset < 65536:
            self.headers[offset] = data


class FixtureReplay(unittest.TestCase):
    def test_streaming_holds_new_owner_without_interrupting_current_slot(self):
        channel = Channel()
        pending = [(bytes(SLOT_BYTES+1), b'{}', 1, 2), (bytes(256), b'{}', 2, 3)]
        feed = replay.gate.FixtureFeed(channel, pending, True, 3)
        with patch.object(replay.native_gate, 'header', side_effect=lambda raw: dict(commits=raw[0], frame=80)):
            feed()
            self.assertEqual(list(channel.headers), [256])
            channel.commits = 19
            feed()
            self.assertEqual(feed.streams[0][4], SLOT_BYTES)
            channel.headers[256] = struct.pack('<2I', 1, 1)
            feed()
            self.assertEqual(struct.unpack('<16I', channel.headers[256])[7], SLOT_BYTES)
            self.assertIsNone(feed.release)
            self.assertEqual(len(pending), 1)
            channel.commits = 20
            feed()
            self.assertEqual(struct.unpack('<16I', channel.headers[320])[4:8], (2, 3, 2, 0))
            self.assertEqual(feed.release, dict(commits_before_release=20, frame=80, owner=2, revision=3, slot=1))
            self.assertFalse(pending)

    def test_single_slot_protocol_also_waits(self):
        channel = Channel()
        feed = replay.gate.FixtureFeed(channel, [(bytes(256), b'{}', 6, 7)], False, 7)
        feed()
        self.assertFalse(channel.headers)
        channel.commits = 24
        with patch.object(replay.native_gate, 'header', return_value=dict(commits=24, frame=42)):
            feed()
        self.assertEqual(struct.unpack('<6I', channel.headers[256]), (1, 0, 256, 2, 6, 7))
        self.assertEqual(feed.release['commits_before_release'], 24)

    def test_bounds_are_in_memory_and_preserve_qualified_packets(self):
        mesh = bytearray(280)
        struct.pack_into('<I', mesh, 64, 2)
        struct.pack_into('<6f', mesh, 256, -2, 0, 0, 3, 0, 0)
        repaired, refs = replay.gate.fixture_damage_bounds(bytes(mesh), b'{}')
        self.assertEqual(struct.unpack_from('<2fI', repaired, 108), (3, -2, 1))
        self.assertEqual(mesh[116], 0)
        self.assertEqual(json.loads(refs)['packet_fnv1a'], struct.unpack_from('<I', repaired, 12)[0])
        self.assertEqual(replay.gate.fixture_damage_bounds(repaired, refs), (repaired, refs))
        struct.pack_into('<f', mesh, 256, float('nan'))
        with self.assertRaises(ValueError):
            replay.gate.fixture_damage_bounds(mesh, b'{}')

    def test_each_owner_must_have_matching_applied_surface(self):
        report = dict(seen_owners=6, invalid=0, partial=0, commits=60,
                      service=dict(ue_exit=0, definitions=6, surface_notifications=6, surface_failures={},
                                   surface_unqualified={}, unavailable_assets={}))
        registry = dict(admissions=6, rejected=0)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root/'service/definitions'
            folder.mkdir(parents=True)
            events = []
            with (root/'rows.bin').open('wb') as rows:
                for owner in range(1, 7):
                    rev = owner+1
                    rows.write(struct.pack('<I I 20x I 352x', 0, owner, rev))
                    stem = f'mesh-{owner}-{rev}'
                    base = dict(owner_epoch=owner, asset=dict(revision=rev))
                    if owner == 1:
                        base.update(corners=[0], damage_uv=[0])
                    else:
                        base.update(asset_reference='mesh-1-2.json')
                    surface = dict(asset_reference=stem+'.json', ue_damage_projection=dict(qualified=True),
                                   ue_surface_damage=dict(geometry_key=stem, uv=[0]))
                    (folder/(stem+'.json')).write_text(json.dumps(base))
                    (folder/(stem+'.surface.json')).write_text(json.dumps(surface))
                    events.append(dict(owner=owner, revision=rev, qualified=True,
                                       surface_bound=True, surface_layout_key=stem))
            applied = root/'applied-damage.jsonl'
            applied.write_text('\n'.join(map(json.dumps, events)))
            self.assertEqual(len(replay.verify_bindings(root, report, registry)), 6)
            with self.assertRaises(ValueError):
                replay.verify_bindings(root, report, dict(registry, rejected=1))
            events[-1]['surface_layout_key'] = 'stale'
            applied.write_text('\n'.join(map(json.dumps, events)))
            with self.assertRaisesRegex(ValueError, 'Wrong applied surface'):
                replay.verify_bindings(root, report, registry)

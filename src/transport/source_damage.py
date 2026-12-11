"""Optional original damage state and face projection, without backend policy.

Invalid enhancements return absent values locally; callers keep the base scene.
Raw scalar/family and mesh data retain native meaning, including repair.
"""
import math
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'assets'))
import damage_mapping


def state(words, owner, revision):
    """Detach an associated qualified five-word state, or return None."""
    try:
        raw = tuple(words)
        if (len(raw) != 5 or not all(type(w) is int and 0 <= w <= 0xffffffff for w in raw)
                or not owner or not revision or raw[:2] != (owner, revision)
                or raw[4] != 1 or raw[3] >= 3):
            return None
        scalar = struct.unpack('<f', struct.pack('<I', raw[2]))[0]
        if not math.isfinite(scalar):
            return None
        severity = -1 if scalar < .125 else 2 if scalar >= .625 else int(4 * scalar + .5) - 1
        return dict(owner_epoch=raw[0], revision=raw[1], scalar_bits=raw[2], scalar=scalar,
                    family=raw[3], severity=severity, qualified=raw[4], raw_words=raw)
    except (TypeError, ValueError, OverflowError, struct.error):
        return None


def projected_uv(mesh, packet):
    """Return separate source UV pairs from captured bounds and polygon normals.

    The mesh is already decoded for base admission. Bounds/mapping are optional,
    so malformed optional inputs never raise into scene preparation.
    """
    try:
        if mesh.get('source_kind') == 'break_piece' and not mesh.get('break_damage'):
            return ()
        header = mesh['header']
        nv, np, nc = header[16:19]
        if (header[29] != 1 or not 0 < nv <= 65536 or not np > 0
                or nc != 3 * np or len(mesh['points']) != nv
                or len(mesh['polygons']) != np or len(mesh['corners']) != nc):
            return ()
        upper, lower = struct.unpack('<2f', struct.pack('<2I', *header[27:29]))
        factor = damage_mapping.scale(upper, lower)
        offset = 256 + nv * 12
        if len(packet) < offset + np * 36:
            return ()
        result = []
        for i, (_, first) in enumerate(mesh['polygons']):
            if first != i * 3:
                return ()
            normal = struct.unpack_from('<3f', packet, offset + i * 36 + 8)
            for corner in mesh['corners'][first:first + 3]:
                index = corner[0]
                if type(index) is not int or not 0 <= index < nv:
                    return ()
                result.append(damage_mapping.projected_uv(mesh['points'][index], normal, factor))
        return tuple(result)
    except (AttributeError, KeyError, IndexError, TypeError, ValueError, OverflowError, struct.error):
        return ()

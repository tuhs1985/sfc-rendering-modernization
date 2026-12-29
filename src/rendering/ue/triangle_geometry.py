"""Immutable position/index data for the optional UE ship silhouette pass.

The normal catalogue retains authority for instance identity and pose. Only
the background worker touches these secondary mappings. No game file I/O.
"""
from array import array
from concurrent.futures import ThreadPoolExecutor
from math import isfinite
import re
import struct
import zlib
from live_bridge import Channel, NAME

INFO = struct.Struct('<4I32s')
HEADER = 32 + INFO.size
MAX_PAYLOAD = 128 * 1024 * 1024  # same upper bound as one admitted mesh packet


def mapping_name(session, pid, content):
    if (not NAME.fullmatch(session) or not 0 < pid <= 0xffffffff
            or not re.fullmatch('[0-9a-f]{64}', content) or not int(content, 16)):
        raise ValueError('Triangle mapping identity')
    return f'Local\\SFCUETri_{pid:08x}_{content}_{session[-32:]}'


class GeometryMap(Channel):
    version = 1
    name_pattern = re.compile(r'Local\\SFCUETri_[0-9a-f]{8}_[0-9a-f]{64}_[0-9a-f]{32}\Z')

    def __init__(self, name, size, *, create=False):
        if not HEADER < size <= HEADER + MAX_PAYLOAD:
            raise ValueError('Triangle mapping size')
        self.size = size
        super().__init__(name=name, create=create)


def encode(asset):
    # Match DefinitionPublisher's draw groups, including prepared corner order.
    nv = len(asset.positions)
    if not nv or 12 * nv > MAX_PAYLOAD:
        raise ValueError('Triangle vertex count')
    vertices = array('f', (v for point in asset.positions for v in point))
    if len(vertices) != 3 * nv or not all(map(isfinite, vertices)):
        raise ValueError('Triangle positions')
    groups = dict(getattr(asset, 'indices_by_group', ()))
    if not groups:
        for group, start in asset.polygons:
            groups.setdefault(group, []).extend((start, start+1, start+2))
    indices = array('I')
    for group, *_ in asset.groups:
        order = groups.get(group, ())
        if len(order) % 3 or 12 * nv + 4 * (len(indices) + len(order)) > MAX_PAYLOAD:
            raise ValueError('Triangle index count')
        for corner in order:
            if not 0 <= corner < len(asset.corners):
                raise ValueError('Triangle corner')
            vertex = asset.corners[corner][0]
            if not 0 <= vertex < nv:
                raise ValueError('Triangle vertex')
            indices.append(vertex)
    if not indices:
        raise ValueError('Missing triangles')
    return nv, len(indices), vertices.tobytes() + indices.tobytes()


class GeometryPool:
    def __init__(self, session, pid):
        self.session, self.pid = session, pid
        self.jobs = {}
        self.ready = self.failed = 0
        self.worker = ThreadPoolExecutor(1, thread_name_prefix='ship-coverage')

    def submit(self, content, asset):
        if content in self.jobs:
            return False
        try:
            self.jobs[content] = self.worker.submit(self._publish, content, asset)
            return True
        except (RuntimeError, MemoryError):
            self.failed += 1
            return False

    def _publish(self, content, asset):
        mapping = None
        try:
            name = mapping_name(self.session, self.pid, content)
            nv, ni, payload = encode(asset)
            mapping = GeometryMap(name, HEADER + len(payload), create=True)
            mapping.write(32, INFO.pack(self.pid, nv, ni, zlib.crc32(payload), bytes.fromhex(content)))
            mapping.write(HEADER, payload)
            # x86/x64 Windows, aligned final ready word. No further writes.
            mapping.write(12, struct.pack('<I', 1))
            self.ready += 1
            return mapping
        except Exception:
            if mapping:
                mapping.close()
            self.failed += 1
            return None

    def drain(self):
        self.worker.shutdown(wait=True)

    def close(self):
        self.worker.shutdown(wait=True, cancel_futures=True)
        for job in self.jobs.values():
            if not job.cancelled():
                mapping = job.result()
                if mapping:
                    mapping.close()
        self.jobs.clear()

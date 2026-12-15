"""Optional precomputed curved stamps. Only used by deferred surface preparation."""
import hashlib
import json
import math

SCHEMA = 'sfc.ue.curved-set.v1'


def folder(context):
    wrapper = context.package_root if context.release else context.code_root/'artifacts/ue-foundation'
    return wrapper/'data/curved-layouts'


def root():
    from runtime_context import CONTEXT
    return folder(CONTEXT)


def contained(directory):
    # Refuse redirected data directories, including Windows junctions.
    return directory.resolve() == directory.absolute()


def selection(directory):
    marker = directory/'enabled.json'
    if not marker.is_file() or not contained(marker):
        return {}
    with marker.open('rb') as handle:
        doc = json.loads(handle.read(65536))
    if doc.get('schema') != SCHEMA:
        return {}
    entries = doc['layouts']
    if not isinstance(entries,dict) or not all(
        isinstance(s,str) and len(s)==64 and all(c in '0123456789abcdef' for c in s)
        for pair in entries.items() for s in pair
    ):
        return {}
    return entries


def identity(model, options, footprint):
    import numpy as np
    h = hashlib.sha256(b'sfc.curved.v1')
    h.update(np.asarray(model.positions, dtype='<f8').tobytes())
    h.update(np.asarray(model.triangles, dtype='<u4').tobytes())
    h.update(json.dumps([len(model.positions),len(model.triangles),options,footprint.digest],
                        sort_keys=True).encode())
    return h.hexdigest()


def read(model, options, footprint):
    if footprint is None:
        return None
    directory = root()
    entries = selection(directory)
    if not entries:
        return None
    key = identity(model, options, footprint)
    if key not in entries:
        return None
    return read_entry(directory, key, entries[key], model)


def read_entry(directory, key, digest, model):
    path = directory / (digest + '.json')
    if not path.is_file() or not contained(path):
        return None
    count = len(model.triangles)*3
    with path.open('rb') as handle:
        raw = handle.read(65536 + count*128)
    data = raw
    if hashlib.sha256(data).hexdigest() != digest:
        return None
    entry = json.loads(data)
    if entry['key'] != key or len(entry['uv']) != count or len(entry['regions']) != count:
        return None
    regions = tuple(entry['regions'])
    uv = tuple(map(tuple, entry['uv']))
    if any(len(v)!=2 or not all(map(math.isfinite,v)) for v in uv):
        return None
    if any(type(r) is not int or r not in (-1,0,1,2) or r != regions[i-i%3]
           for i,r in enumerate(regions)):
        return None
    from damage_surface import Layout
    if not entry['stats'].get('curved') or entry['stats']['accepted'] <= 0:
        return None
    return Layout(uv, regions, entry['stats'])

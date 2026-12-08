"""One shutdown observation of existing native counters, never admission authority.

Mirrors tools/native_insertion/cohort_contract.h v2. No writes, retries, waits,
GPU work or per-frame sampling. Only explicit development checkout imports this.
"""
import struct

from scene_capacity import COHORT_OFFSET, OWNERS

CELL_BYTES = 64 + (64 + 52 * OWNERS)
OWNER_OFFSET = 64 + 3 * CELL_BYTES
STORE_BYTES = OWNER_OFFSET + 32 * OWNERS


def snapshot(receiver, reader):
    try:
        first = receiver.channel.read(COHORT_OFFSET, STORE_BYTES)
        second = receiver.channel.read(COHORT_OFFSET, STORE_BYTES)
    except (OSError, ValueError) as exc:
        return dict(status='unavailable', reason=str(exc)[:256])
    if len(first) != STORE_BYTES or len(second) != STORE_BYTES:
        return dict(status='invalid_length')
    if first != second:
        return dict(status='changed_during_snapshot')
    header = struct.unpack_from('<16I', first)
    if not header[0]:
        return dict(status='not_initialized')
    try:
        suffix = reader.session.rsplit('_', 1)[1]
        if len(suffix) != 32:
            raise ValueError('session length')
        session = tuple(int(suffix[i:i + 8], 16) for i in range(0, 32, 8))
    except (IndexError, ValueError):
        return dict(status='identity_mismatch')
    if (header[:4] != (0x31434e53, 2, STORE_BYTES, reader.source_pid)
            or header[4:8] != session):
        return dict(status='identity_mismatch')
    native = {}
    for i in range(OWNERS):
        row = struct.unpack_from('<8I', first, OWNER_OFFSET + i * 32)
        if not row[0]:
            continue
        key = row[:2]
        if key in native:
            return dict(status='duplicate_native_binding')
        native[key] = row
    owners = []
    for revision, (content, owner, model, source) in sorted(reader.revisions.items()):
        item = dict(owner_epoch=owner, revision=revision, model=reader.assets[content].model)
        row = native.get((owner, revision))
        if row is None:
            item['status'] = 'not_observed_in_native_counters'
        elif row[2:4] != (model, source):
            item['status'] = 'native_binding_mismatch'
        else:
            item.update(status='observed', inserted=row[4], suppressed=row[5],
                        unavailable=row[6], last_frame=row[7])
        owners.append(item)
    return dict(status='observed', inserted=header[8], suppressed=header[9],
                unavailable=header[10], omitted=header[11], owners=owners,
                scope='Native insertion counters, not proof of visible pixels; absent counters do not establish a rendering failure')

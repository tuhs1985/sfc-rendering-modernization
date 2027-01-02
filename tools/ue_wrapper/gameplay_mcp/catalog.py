"""Closed trials only. No globbing, client paths, attachment lookup or fallback search."""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import stat

ROOT = Path(__file__).resolve().parents[3]
RUNS = ROOT/'artifacts/remix-runtime/runs'
COMMON = ('manifest.json','result.json','zoom-poses.json','zoom-poses.bin',
          'performance/samples.jsonl','performance/targets.json','performance/summary.json')
MAX_BYTES = 72 * 1024 * 1024


@dataclass(frozen=True)
class Run:
    name: str
    arm: str
    digest: str
    retired_buffers: bool = False  # Only for an independently audited, pinned observation.

    def required(self):
        if self.arm == 'fixture-c':
            return ('session.json','delivery.bin','delivery.json','image-timing.bin',
                    'user/Saved/pointer.bin','corners-94.rgba','corners-97.rgba')
        if self.arm == 'A':
            return COMMON + ('NATIVE-GATE-001.bin','NATIVE-GATE-001.json','ue-source/appearance-profile.json')
        prefix = 'presentation/' if self.arm == 'C' else ''
        sources = COMMON + ('presentation.json',prefix+'image-timing.bin')
        if self.arm in ('005','WORK'):
            if self.arm=='WORK':
                sources += ('graphics-ops.json','graphics-ops.z')
            return sources + ('fleet-storage.json','outer-scenes.bin.z','owner-draws.bin.z',
                              'model-draws.bin.z','outer-scenes.json','layer-route.json','layer-route.bin')
        return sources + (prefix+'delivery.bin',prefix+'delivery.json')


# Exact previously reviewed inputs, including both halves of each delivery pair.
# Keep captures private. A new recording requires a separate local review.
APPROVED = {
    'work-001': Run('20270101-181415-254161-in-game', 'WORK',
        '8a0db668ef452e6e7a161e5fa73b5c704b0a280aa0723b8ad29306e5af59eddb', retired_buffers=True),
    'packaged-first': Run('20261231-093032-292567-first', 'fixture-c',
        'ea084782478c80c7bcc5c65c69a2f249de71d429d237b2ba52db1793ba072e98'),
    'native-b': Run('20261231-073416-134253-in-game', 'B',
        '987b5e3b211cc61e42c46cf42ef0b564ccbf9f65523bb53540dc7eb49721f5c7'),
    'paired-c': Run('20261231-073621-616628-in-game', 'C',
        '2db681f70083416ae3f2ad8d025f401659cef888017c007608cf9fa326002cf6'),
    'missions-005': Run('20270101-062330-635729-in-game', '005',
        'ebb00995ce159f0f4ff16b65d328aa9a1c2b1f2f5c90786300e7b5fb7fe8ff73'),
    'fleet-005': Run('20270101-054951-183832-in-game', '005',
        'bcb8909d6aaa9ed7aef0e2cfbe881f237167c674d5916e70e74a5698dc3751eb'),
    'enhanced-two': Run('20261231-130448-440498-in-game', 'A',
        '21ffab3b6c8f14a9c73907d271c013a7eb33cc83c578f62b8baec3f538faf0ff'),
    'enhanced-a': Run('20261230-204600-307606-in-game', 'A',
        'cabf287505917abd2240b280fbe8a7d5f3c58022073bb4a62fda300315fb31f8'),
}


def signature(files):
    digest = hashlib.sha256()
    for name, raw in sorted(files.items()):
        digest.update(name.encode('ascii') + b'\0' + hashlib.sha256(raw).digest())
    return digest.hexdigest()


def _regular(run, name):
    folder = ROOT/'artifacts/engine-pairing/session' if run.arm=='fixture-c' else RUNS
    path = folder/run.name/name
    for directory in reversed(path.parents):
        if directory == ROOT or ROOT not in directory.parents:
            continue
        attributes = directory.lstat()
        if not stat.S_ISDIR(attributes.st_mode) or _link(attributes):
            raise ValueError('Invalid recording directory')
    record = path.lstat()
    if (_link(record) or not stat.S_ISREG(record.st_mode) or record.st_nlink != 1
            or not 0 < record.st_size <= MAX_BYTES or path.resolve(strict=True) != path):
        raise ValueError('Unexpected recording source')
    return path, record.st_size


def _link(info):
    return (stat.S_ISLNK(info.st_mode) or
            bool(getattr(info,'st_file_attributes',0) & stat.FILE_ATTRIBUTE_REPARSE_POINT))


def present(run):
    try:
        return sum(_regular(run,n)[1] for n in run.required()) <= MAX_BYTES
    except (OSError, ValueError, RuntimeError):
        return False


def _inputs(run):
    data = {}
    remaining = MAX_BYTES
    for name in run.required():
        path, size = _regular(run,name)
        if size > remaining:
            raise ValueError('Oversize recording')
        with path.open('rb') as stream:
            raw = stream.read(size + 1)
        if len(raw) != size:
            raise ValueError('Recording changed during read')
        data[name] = raw
        remaining -= size
    return data


def snapshot(source):
    run = APPROVED[source]
    data = _inputs(run)
    # Parse the very bytes verified. Never reopen a file based on a manifest.
    if signature(data) != run.digest:
        raise ValueError('Recording identity mismatch')
    return run, data

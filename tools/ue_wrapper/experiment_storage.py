"""Development-only retention for completed 16-frame temporal experiments."""
from pathlib import Path
import hashlib
import os
import stat
import sys
import tempfile
import zipfile

ARTIFACTS = Path(__file__).resolve().parents[2]/'artifacts'
ALLOWED = {
    'ue-taa-audit': {'aft','aft-reset','bow','cross','cross-off'},
    'ue-upscaler-proof': {'baseline-off','repeat-off','aft','aft-off'},
}


def preflight(reserve=544*1024**2):
    runtime = str(Path(__file__).resolve().parents[1]/'remix_runtime')
    if runtime not in sys.path:
        sys.path.insert(0, runtime)
    from evidence_budget import require_artifact_space
    return require_artifact_space(ARTIFACTS, reserve)


def frame_bytes(path):
    if path.is_file():
        return path.read_bytes()
    with zipfile.ZipFile(path.parent/'frames.zip') as archive:
        return archive.read(path.name)


def regular(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
            getattr(info,'st_file_attributes',0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError(f'Unsafe experiment input: {path}')
    return info.st_size, info.st_mtime_ns, info.st_ino


def digest(stream):
    h = hashlib.sha256()
    for block in iter(lambda: stream.read(1024**2), b''):
        h.update(block)
    return h.digest()


def verify(archive, files):
    with zipfile.ZipFile(archive) as saved:
        if saved.namelist() != [p.name for p in files]:
            raise ValueError('Unexpected archived frame set')
        for path in files:
            with saved.open(path.name) as member, path.open('rb') as original:
                if digest(member) != digest(original):
                    raise ValueError(f'Frame verification failed: {path}')


def retire(folder):
    parts = folder.relative_to(ARTIFACTS).parts
    if (len(parts) != 3 or parts[1] not in ALLOWED.get(parts[0],()) or
            parts[2] not in ('scale150','scale200') or folder.resolve() != folder):
        raise ValueError(f'Outside offline capture scope: {folder}')
    files = [folder/f'frame-{i}.bin' for i in range(64,80)]
    target = folder/'frames.zip'
    if target.exists() or not all(p.is_file() for p in files):
        return
    before = {p:regular(p) for p in files}
    size = sum(v[0] for v in before.values())
    if not all(v[0] for v in before.values()):
        return
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        archive = Path(tmp)/'frames.zip'
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=1) as saved:
            for path in files:
                saved.write(path,path.name)
        if archive.stat().st_size >= size:
            return
        verify(archive,files)
        if folder.resolve() != folder or any(regular(p)!=before[p] for p in files):
            raise ValueError('Capture changed during retirement')
        # Exclusive publication. No overwrite if another process won the race.
        if os.name == 'nt':
            archive.rename(target)  # Windows refuses existing destinations.
        else:
            os.link(archive,target)
        for path in files:
            if regular(path) != before[path]:
                raise ValueError(f'Capture changed: {path}')
            path.unlink()
        print(f'Retired {folder}: saved {size-target.stat().st_size:,} bytes')

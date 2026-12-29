"""Immutable wrapper-local enhancements. Only the explicit builder writes.

The selected generation is a single atomically replaced pointer. Sessions pin
a snapshot, so no reader ever combines two builds or waits for a writer.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path, PureWindowsPath
import re
from stat import FILE_ATTRIBUTE_REPARSE_POINT, S_ISLNK
from tempfile import NamedTemporaryFile

from damage_library import checked, digest, encode

SCHEMA = 'sfc.ue.enhancements.v1'
# Bump only the producer whose output semantics changed.
VERSIONS = dict(mesh=1, materials=1, image=1, roughness=1, damage=1, atlas=1, piece=1, breakup=1)
INDEX_MAX = 32 * 1024**2
OBJECT_MAX = 256 * 1024**2
INVALID = (OSError, ValueError, TypeError, KeyError, IndexError, OverflowError, RecursionError)


def relative(name):
    """Canonical game, pack or wrapper key. Never resolve an unchecked path."""
    if not isinstance(name, str) or not name or len(name) > 1024:
        raise ValueError('Expected a local relative name')
    name = name.replace('\\', '/')
    for part in name.split('/'):
        if (not part or part.endswith((' ', '.')) or re.search(r'[\0-\x1f<>:"|?*]', part)
                or PureWindowsPath(part).is_reserved()):
            raise ValueError('Unsafe local name')
    return name.casefold()


def _safe(path):
    if str(path).startswith(('\\\\', '//')):
        raise ValueError('Expected a local folder')
    # Check ancestors first. Do not traverse a redirect to test its destination.
    for parent in (*reversed(path.parents), path):
        try:
            s = parent.lstat()
        except FileNotFoundError:
            break
        if getattr(s, 'st_file_attributes', 0) & FILE_ATTRIBUTE_REPARSE_POINT or S_ISLNK(s.st_mode):
            raise ValueError('Redirected enhancement path')
    return path


def local(root, name):
    relative(name)
    return _safe(Path(root) / name.replace('\\', '/'))


def read(path, maximum, expected=None):
    with _safe(path).open('rb') as stream:
        size = os.fstat(stream.fileno()).st_size
        if not 0 < size <= maximum:
            raise ValueError('Unexpected asset size')
        raw = stream.read(size + 1)
    if len(raw) != size or (expected is not None and digest(raw) != checked(expected)):
        raise ValueError('Changed or incomplete asset')
    return raw


def _atomic(path, raw):
    _safe(path)
    with NamedTemporaryFile(dir=path.parent, suffix='.pending', delete=False) as f:
        try:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            os.unlink(f.name)
            raise
    try:
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('Duplicate manifest key')
    return result


def document(raw):
    value = json.loads(raw, object_pairs_hook=_unique)
    if not isinstance(value, dict):
        raise ValueError('Expected an object')
    return value


def mod_order(ids):
    if not isinstance(ids, (list, tuple)) or len(ids) > 64:
        raise ValueError('Invalid mod selection')
    result = []
    for name in ids:
        key = relative(name)
        if not re.fullmatch(r'[a-z0-9][a-z0-9._-]{0,63}', key) or key in result:
            raise ValueError('Invalid or duplicate mod name')
        result.append(key)
    return result


def recipe(kind, name, source, *, lod=0, part='', inputs=None, options=None, mod=''):
    path = relative(name)
    if (kind not in VERSIONS or not path.startswith(('assets/models/', 'assets/textures/'))
            or type(lod) is not int or not 0 <= lod <= 65535
            or not isinstance(part, str) or len(part) > 128):
        raise ValueError('Invalid enhancement address')
    deps = {key: checked(sha) for key, sha in (inputs or {}).items()}
    return dict(kind=kind, name=path, lod=lod, part=part, source=checked(source),
                producer=VERSIONS[kind], inputs=deps, options=options or {},
                mod=mod_order([mod])[0] if mod else '')


def address(r):
    return digest(encode([r[k] for k in ('kind', 'name', 'lod', 'part', 'mod')]))


def _row_key(r):
    return digest(encode([SCHEMA, r]))


class Snapshot:
    """A miss is local to one address. An invalid root disables the generation."""
    def __init__(self, library, key, data):
        if data['schema'] != SCHEMA or not isinstance(data['entries'], dict) or not data['entries']:
            raise ValueError('Invalid enhancement manifest')
        self.library = library
        self.key = key
        self.mods = tuple(mod_order(data['mods']))
        self.entries = data['entries']
        self.damage = data.get('damage')
        self.attachments = data.get('attachments', {})

    def get(self, request):
        try:
            row = self.entries.get(address(request))
            if not row or row['recipe'] != request or request['producer'] != VERSIONS[request['kind']]:
                return None
            return self.library.payload(row), row['info']
        except INVALID:
            return None

    def match_file(self, game, request):
        try:
            read(local(game, request['name']), OBJECT_MAX, request['source'])
        except INVALID:
            return None
        return self.get(request)


class Library:
    def __init__(self, wrapper):
        self.wrapper = _safe(Path(wrapper).absolute())
        if (not self.wrapper.is_dir() or (self.wrapper/'Assets').exists()
                or (self.wrapper/'StarFleetOP.exe').exists()
                or any(p.casefold() in ('assets', 'savedgames') for p in self.wrapper.parts)):
            raise ValueError('Choose the wrapper folder, outside game assets')
        self.root = self.wrapper / 'data/enhancements'
        # The existing v2 selection is also consumed by the editor and launcher.
        # One replace switches damage, materials and geometry together.
        self.marker = self.wrapper / 'data/curved-layouts/v2-library/selected.json'

    def blob(self, sha):
        return self.root / 'objects' / checked(sha)

    def manifest(self, key):
        return self.root / 'generations' / (checked(key) + '.json')

    def payload(self, row):
        size = row['size']
        if type(size) is not int or not 0 < size <= OBJECT_MAX or not isinstance(row['info'], dict):
            raise ValueError('Invalid resource entry')
        raw = read(self.blob(row['sha']), size, row['sha'])
        if len(raw) != size:
            raise ValueError('Invalid resource length')
        return raw

    def _pointer(self, save_legacy=False):
        try:
            raw = read(self.marker, 65536)
        except FileNotFoundError:
            return None, None
        doc = document(raw)
        if doc.get('schema') == 'sfc.ue.damage-selection.v2' and 'enhancements' not in doc:
            if save_legacy:
                key = digest(raw)
                _atomic(self.manifest(key), raw)
                return key, None
            return None, None
        state = doc.get('enhancements', doc)
        if state['schema'] != SCHEMA:
            raise ValueError('Unsupported selection')
        return checked(state['active']), checked(state['previous']) if state['previous'] else None

    def _load(self, key):
        return Snapshot(self, key, document(read(self.manifest(key), INDEX_MAX, key)))

    def open(self):
        try:
            key, _ = self._pointer()
            return self._load(key) if key else None
        except INVALID:
            return None

    @contextmanager
    def build(self, mods=()):
        order = mod_order(mods)
        for folder in ('objects', 'recipes', 'generations'):
            _safe(self.root/folder).mkdir(parents=True, exist_ok=True)
        _safe(self.marker.parent).mkdir(parents=True, exist_ok=True)
        # The OS releases the lock even if the worker is terminated.
        with _safe(self.root/'writer.lock').open('a+b') as lock:
            lock.seek(0)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            job = Build(self, order)
            try:
                yield job
            finally:
                job.closed = True

    def _select(self, key, cancelled):
        active, _ = self._pointer(save_legacy=True)
        candidate = self._load(key)
        verified = set()
        for slot, row in candidate.entries.items():
            if cancelled():
                raise InterruptedError('Cancelled. Previous selection retained.')
            r = row['recipe']
            if (address(r) != slot or r['producer'] != VERSIONS[r['kind']]
                    or (r['mod'] and r['mod'] not in candidate.mods)):
                raise ValueError('Invalid prepared address')
            pair = (row['sha'], row['size'])
            if pair not in verified:
                self.payload(row)
                verified.add(pair)
        for name, sha in candidate.attachments.items():
            if cancelled():
                raise InterruptedError('Cancelled. Previous selection retained.')
            read(local(self.marker.parent, name), OBJECT_MAX, sha)
        if cancelled():
            raise InterruptedError('Cancelled. Previous selection retained.')
        if active != key:
            pointer = dict(schema=SCHEMA, active=key, previous=active,
                           mods=list(candidate.mods), resources=len(candidate.entries))
            value = dict(candidate.damage, enhancements=pointer) if candidate.damage else pointer
            payload = encode(value)
            if len(payload) > 65536:
                raise ValueError('Selection exceeds the launcher limit')
            _atomic(self.marker, payload)
        return key

    def rollback(self):
        with self.build():
            _, previous = self._pointer()
            if not previous:
                raise ValueError('No previous generation')
            raw = read(self.manifest(previous), INDEX_MAX, previous)
            if document(raw).get('schema') == 'sfc.ue.damage-selection.v2':
                _atomic(self.marker, raw)
                return previous
            return self._select(previous, lambda: False)


class Build:
    def __init__(self, library, mods):
        self.library = library
        self.mods = mods
        self.entries = {}
        self.attachments = {}
        self.built = 0
        self.reused = 0
        self.closed = False

    def attach(self, path):
        """Reference a verified immutable damage file without storing a second copy."""
        if self.closed or path.parent != self.library.marker.parent:
            raise ValueError('Expected a wrapper-local atlas file')
        name = relative(path.name)
        self.attachments[name] = digest(read(path, OBJECT_MAX))

    def _check(self, r):
        if self.closed or address(r) in self.entries or (r['mod'] and r['mod'] not in self.mods):
            raise ValueError('Duplicate or inactive enhancement entry')
        return self.library.root / 'recipes' / (_row_key(r) + '.json')

    def reuse(self, request):
        path = self._check(request)
        try:
            raw = read(path, 65536)
            if digest(raw[64:]).encode() != raw[:64]:
                return False
            row = document(raw[64:])
            if request != row['recipe']:
                return False
            raw=self.library.payload(row)
        except INVALID:
            return False
        if request['kind']=='roughness' and 'storage' not in row['info']:
            from prepared_materials import pack_roughness
            pixels,info=pack_roughness(raw,row['info'])
            if info.get('storage')=='r8':
                self.put(request,pixels,info)
                return True
        self.entries[address(request)] = row
        self.reused += 1
        return True

    def put(self, request, raw, info=None):
        path = self._check(request)
        if not 0 < len(raw) <= OBJECT_MAX:
            raise ValueError('Unexpected enhancement size')
        sha = digest(raw)
        blob = self.library.blob(sha)
        try:
            read(blob, len(raw), sha)
        except (OSError, ValueError):
            _atomic(blob, raw)
        row = dict(recipe=request, sha=sha, size=len(raw), info=info or {})
        payload = encode(row)
        if len(payload) > 65536-64:
            raise ValueError('Resource descriptor is too large')
        _atomic(path, digest(payload).encode() + payload)
        self.entries[address(request)] = row
        self.built += 1

    def publish(self, *, cancelled=lambda: False, damage=None):
        if not self.entries or self.closed:
            raise ValueError('Cannot select an empty or inactive build')
        raw = encode(dict(schema=SCHEMA, mods=self.mods, entries=self.entries, damage=damage,
                          attachments=self.attachments))
        if len(raw) > INDEX_MAX:
            raise ValueError('Enhancement manifest exceeds the supported size')
        key = digest(raw)
        path = self.library.manifest(key)
        if not _safe(path).is_file() or digest(read(path, INDEX_MAX)) != key:
            _atomic(path, raw)
        self.closed = True
        return self.library._select(key, cancelled)
